"""One-command evaluation runner: python run_eval.py [--backends ollama,ollama_fewshot,ollama_decide,gemini,gemini_noredact] [--limit N] [--no-cache].

Backend specs also accept ollama:<model>, ollama_fewshot:<model> (few-shot prompts),
ollama_decide[:<model>] (few-shot prompts that ask for the message category before the promise list)
ollama_decide_close (ollama_decide plus a category first closer)
and ollama_think:<model> (thinking enabled, for models that support it)."""

import argparse
import json
from pathlib import Path
from typing import Any

from src.backends import (
    Backend,
    BackendUnavailableError,
    GeminiBackend,
    GeminiNoRedactBackend,
    GeminiPseudoBackend,
    OllamaBackend,
    sanitize_ollama_backend_name,
)
from src.closer import Closer
from src.evaluate import (
    compute_shortlist_recall,
    evaluate_run,
    extract_bootstrap_counts,
    format_results_markdown,
    format_results_table,
)
from src.extractors.llm import LLMExtractor
from src.gate import simulate_privacy_cascade
from src.redact import collect_participant_names
from src.schema import Closure, Message, Promise
from src.stats import compute_all_paired_differences

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"


def load_messages(path: Path) -> list[Message]:
    messages: list[Message] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                messages.append(Message.from_dict(json.loads(line)))
    return messages


def load_labels(path: Path) -> tuple[list[Promise], list[Closure]]:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    promises = [Promise.from_dict(p) for p in data["promises"]]
    closures = [Closure.from_dict(c) for c in data["closures"]]
    return promises, closures


def load_not_promises(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return list(data.get("not_promises", []))


def make_backend(name: str, participant_names: list[str] | None = None) -> Backend:
    raw = name.strip()
    low = raw.lower()
    if low == "ollama":
        return OllamaBackend()
    if low == "ollama_fewshot":
        # Same local model, with worked examples added to both prompts (ablation).
        backend = OllamaBackend(name="ollama_fewshot")
        backend.few_shot = True
        return backend
    if low == "ollama_decide":
        # Worked examples plus a category before the promise list (see src/extractors/llm.py).
        backend = OllamaBackend(name="ollama_decide")
        backend.few_shot = backend.decide = True
        return backend
    if low == "ollama_decide_close":
        # ollama_decide plus a category first closer (see src/closer.py).
        backend = OllamaBackend(name="ollama_decide_close")
        backend.few_shot = backend.decide = backend.close_decide = True
        return backend
    if low.startswith(("ollama_fewshot:", "ollama_think:", "ollama_decide:")):
        model = raw.split(":", 1)[1].strip()
        if not model:
            raise ValueError(f"Missing model name in backend spec: {name}")
        suffix = sanitize_ollama_backend_name(model)[len("ollama_"):]
        if low.startswith("ollama_fewshot:"):
            backend = OllamaBackend(model=model, name="ollama_fewshot_" + suffix)
            backend.few_shot = True
            return backend
        if low.startswith("ollama_decide:"):
            backend = OllamaBackend(model=model, name="ollama_decide_" + suffix)
            backend.few_shot = backend.decide = True
            return backend
        return OllamaBackend(model=model, name="ollama_think_" + suffix, think=True)
    if low.startswith("ollama:"):
        model = raw.split(":", 1)[1].strip()
        if not model:
            raise ValueError(f"Missing model name in backend spec: {name}")
        return OllamaBackend(model=model, name=sanitize_ollama_backend_name(model))
    if low == "gemini":
        return GeminiBackend()
    if low == "gemini_noredact":
        return GeminiNoRedactBackend()
    if low == "gemini_pseudo":
        return GeminiPseudoBackend(participant_names=participant_names)
    raise ValueError(f"Unknown backend: {name}")


def load_cache(path: Path, no_cache: bool) -> dict[str, dict[str, Any]]:
    if no_cache or not path.exists():
        return {"extract": {}, "close_oracle": {}, "close_e2e": {}}
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return {
        "extract": data.get("extract", {}),
        "close_oracle": data.get("close_oracle", {}),
        "close_e2e": data.get("close_e2e", {}),
    }


def save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)


def write_extractions_jsonl(
    path: Path,
    messages: list[Message],
    pred_promises: list[Promise],
) -> None:
    """Write one JSON line per message with its predicted promises."""
    by_msg: dict[str, list[dict[str, Any]]] = {}
    for p in pred_promises:
        by_msg.setdefault(p.msg_id, []).append(
            {
                "owner": p.owner,
                "counterparty": p.counterparty,
                "action": p.action,
                "due": p.due,
                "due_text": p.due_text,
                "source_span": p.source_span,
                "kind": p.kind,
                "confidence": p.confidence,
            }
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for msg in messages:
            line_obj = {
                "msg_id": msg.id,
                "promises": by_msg.get(msg.id, []),
            }
            fh.write(json.dumps(line_obj, ensure_ascii=False) + "\n")


def run_backend(
    backend_name: str,
    messages: list[Message],
    gold_promises: list[Promise],
    gold_closures: list[Closure],
    no_cache: bool,
    not_promises: list[dict[str, Any]] | None = None,
    participant_names: list[str] | None = None,
    artifacts: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    backend = make_backend(backend_name, participant_names=participant_names)
    bname = backend.name
    cache_path = RESULTS_DIR / f"cache_{bname}.json"
    cache = load_cache(cache_path, no_cache)

    # Check availability only if we might need live calls (no cache or missing entries)
    needs_live = no_cache or any(m.id not in cache["extract"] for m in messages)
    if needs_live and not backend.is_available():
        reason = (
            "GEMINI_API_KEY not set or google-genai missing"
            if backend.is_hosted
            else "Ollama server not reachable at http://localhost:11434"
        )
        print(f"[SKIP] {bname}: {reason}")
        return None

    def autosave() -> None:
        save_json(cache_path, cache)

    extractor = LLMExtractor(backend, cache=cache["extract"], participant_names=participant_names)
    extractor.after_call = autosave
    thread_histories: dict[str, list[Message]] = {}
    pred_promises: list[Promise] = []

    try:
        for msg in messages:
            hist = thread_histories.setdefault(msg.thread, [])
            extracted = extractor.extract(msg, hist)
            pred_promises.extend(extracted)
            hist.append(msg)

        # Clone gold promises so oracle closer mutations do not affect other backends
        gold_copy = [Promise.from_dict(p.to_dict()) for p in gold_promises]
        oracle_closer = Closer(backend, cache=cache["close_oracle"], participant_names=participant_names)
        oracle_closer.after_call = autosave
        pred_closures_oracle = oracle_closer.find_closures(messages, gold_copy)

        pred_copy = [Promise.from_dict(p.to_dict()) for p in pred_promises]
        e2e_closer = Closer(backend, cache=cache["close_e2e"], participant_names=participant_names)
        e2e_closer.after_call = autosave
        pred_closures_e2e = e2e_closer.find_closures(messages, pred_copy)
    except BackendUnavailableError as exc:
        print(f"[SKIP] {bname}: {exc}")
        return None
    finally:
        save_json(cache_path, cache)

    save_json(
        RESULTS_DIR / f"predictions_{bname}.json",
        {
            "backend": bname,
            "model": backend.model,
            "promises": [p.to_dict() for p in pred_promises],
            "closures_oracle": [c.to_dict() for c in pred_closures_oracle],
            "closures_e2e": [c.to_dict() for c in pred_closures_e2e],
        },
    )
    write_extractions_jsonl(RESULTS_DIR / f"extractions_{bname}.jsonl", messages, pred_promises)

    msg_ids = [m.id for m in messages]
    msg_sources = {m.id: m.source for m in messages}
    metrics, errors = evaluate_run(
        backend_name=bname,
        num_messages=len(messages),
        pred_promises=pred_promises,
        gold_promises=gold_promises,
        pred_closures_oracle=pred_closures_oracle,
        pred_closures_e2e=pred_closures_e2e,
        gold_closures=gold_closures,
        extract_stats=extractor.stats,
        closer_oracle_stats=oracle_closer.stats,
        closer_e2e_stats=e2e_closer.stats,
        msg_ids=msg_ids,
        msg_sources=msg_sources,
        not_promises=not_promises,
    )
    save_json(RESULTS_DIR / f"errors_{bname}.json", errors)

    if artifacts is not None:
        artifacts["pred_promises"] = pred_promises
        artifacts["extract_stats"] = extractor.stats
        artifacts["counts"] = extract_bootstrap_counts(
            msg_ids,
            pred_promises,
            gold_promises,
            pred_closures_oracle,
            gold_closures,
        )

    return metrics, errors


def _cached_gemini_for_cascade(
    messages: list[Message],
    artifacts_by_backend: dict[str, dict[str, Any]],
) -> tuple[list[Promise], dict[str, dict[str, Any]]] | None:
    """Return cached Gemini extraction predictions and stats without calling any model."""
    if "gemini" in artifacts_by_backend:
        gem = artifacts_by_backend["gemini"]
        return gem["pred_promises"], gem["extract_stats"]

    cache_path = RESULTS_DIR / "cache_gemini.json"
    if not cache_path.exists():
        return None
    cache = load_cache(cache_path, no_cache=False)
    if any(m.id not in cache["extract"] for m in messages):
        return None

    extractor = LLMExtractor(GeminiBackend(), cache=cache["extract"])
    thread_histories: dict[str, list[Message]] = {}
    preds: list[Promise] = []
    for msg in messages:
        hist = thread_histories.setdefault(msg.thread, [])
        preds.extend(extractor.extract(msg, hist))
        hist.append(msg)
    return preds, extractor.stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Run promise extraction and closure evaluation.")
    parser.add_argument(
        "--backends",
        default="ollama,ollama_fewshot,ollama_decide,gemini,gemini_noredact",
        help="Comma-separated backends to run (default: ollama,ollama_fewshot,ollama_decide,gemini,gemini_noredact); "
        "also ollama:<model>, ollama_fewshot:<model>, ollama_decide[:<model>], ollama_decide_close, ollama_think:<model>",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Evaluate only the first N messages (0 means all)",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Ignore cached raw responses and call backends fresh",
    )
    args = parser.parse_args()

    all_messages = load_messages(DATA_DIR / "messages.jsonl")
    participant_names = collect_participant_names(all_messages)
    messages = list(all_messages)
    gold_promises, gold_closures = load_labels(DATA_DIR / "labels.json")
    not_promises = load_not_promises(DATA_DIR / "labels.json")

    if args.limit > 0:
        messages = messages[: args.limit]
        kept_ids = {m.id for m in messages}
        gold_promises = [p for p in gold_promises if p.msg_id in kept_ids]
        kept_pids = {p.pid for p in gold_promises}
        gold_closures = [
            c for c in gold_closures if c.msg_id in kept_ids and c.pid in kept_pids
        ]
        not_promises = [np for np in not_promises if np["msg_id"] in kept_ids]

    requested = [b.strip() for b in args.backends.split(",") if b.strip()]
    all_metrics: list[dict[str, Any]] = []
    artifacts_by_backend: dict[str, dict[str, Any]] = {}

    for name in requested:
        run_artifacts: dict[str, Any] = {}
        res = run_backend(
            name,
            messages,
            gold_promises,
            gold_closures,
            args.no_cache,
            not_promises=not_promises,
            participant_names=participant_names,
            artifacts=run_artifacts,
        )
        if res is not None:
            metrics, _ = res
            all_metrics.append(metrics)
            artifacts_by_backend[metrics["backend"]] = run_artifacts

    if not all_metrics:
        print("No backends completed. Check Ollama server or GEMINI_API_KEY.")
        return

    msg_ids = [m.id for m in messages]
    paired_differences = compute_all_paired_differences(
        msg_ids,
        {b: art["counts"] for b, art in artifacts_by_backend.items()},
        rounds=1000,
        seed=7,
    )
    shortlist_recall = compute_shortlist_recall(messages, gold_promises, gold_closures)

    cascade_inputs = _cached_gemini_for_cascade(messages, artifacts_by_backend)
    privacy_cascade = (
        simulate_privacy_cascade(messages, gold_promises, cascade_inputs[0], cascade_inputs[1])
        if cascade_inputs is not None
        else None
    )

    table = format_results_table(all_metrics)
    print("\n" + table + "\n")

    results_md = format_results_markdown(
        num_messages=len(messages),
        num_gold_promises=len(gold_promises),
        results=all_metrics,
        paired_differences=paired_differences,
        shortlist_recall=shortlist_recall,
        privacy_cascade=privacy_cascade,
    )
    (RESULTS_DIR / "results.md").write_text(results_md, encoding="utf-8")

    save_json(
        RESULTS_DIR / "metrics.json",
        {
            "num_messages": len(messages),
            "num_gold_promises": len(gold_promises),
            "num_gold_closures": len(gold_closures),
            "backends": all_metrics,
            "paired_differences": paired_differences,
            "shortlist_recall": shortlist_recall,
            "privacy_cascade": privacy_cascade,
        },
    )


if __name__ == "__main__":
    main()
