"""One-command evaluation runner: python run_eval.py [--backends ollama,gemini] [--limit N] [--no-cache]."""

import argparse
import json
from pathlib import Path
from typing import Any

from src.backends import Backend, BackendUnavailableError, GeminiBackend, GeminiNoRedactBackend, OllamaBackend
from src.closer import Closer
from src.evaluate import evaluate_run, format_results_table
from src.extractors.llm import LLMExtractor
from src.schema import Message, Promise, Closure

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


def make_backend(name: str) -> Backend:
    if name == "ollama":
        return OllamaBackend()
    if name == "gemini":
        return GeminiBackend()
    if name == "gemini_noredact":
        return GeminiNoRedactBackend()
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


def run_backend(
    backend_name: str,
    messages: list[Message],
    gold_promises: list[Promise],
    gold_closures: list[Closure],
    no_cache: bool,
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    backend = make_backend(backend_name)
    cache_path = RESULTS_DIR / f"cache_{backend_name}.json"
    cache = load_cache(cache_path, no_cache)

    # Check availability only if we might need live calls (no cache or missing entries)
    needs_live = no_cache or any(m.id not in cache["extract"] for m in messages)
    if needs_live and not backend.is_available():
        reason = (
            "GEMINI_API_KEY not set or google-genai missing"
            if backend_name.startswith("gemini")
            else "Ollama server not reachable at http://localhost:11434"
        )
        print(f"[SKIP] {backend_name}: {reason}")
        return None

    def autosave() -> None:
        save_json(cache_path, cache)

    extractor = LLMExtractor(backend, cache=cache["extract"])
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
        oracle_closer = Closer(backend, cache=cache["close_oracle"])
        oracle_closer.after_call = autosave
        pred_closures_oracle = oracle_closer.find_closures(messages, gold_copy)

        pred_copy = [Promise.from_dict(p.to_dict()) for p in pred_promises]
        e2e_closer = Closer(backend, cache=cache["close_e2e"])
        e2e_closer.after_call = autosave
        pred_closures_e2e = e2e_closer.find_closures(messages, pred_copy)
    except BackendUnavailableError as exc:
        print(f"[SKIP] {backend_name}: {exc}")
        return None
    finally:
        save_json(cache_path, cache)

    save_json(
        RESULTS_DIR / f"predictions_{backend_name}.json",
        {
            "backend": backend_name,
            "model": backend.model,
            "promises": [p.to_dict() for p in pred_promises],
            "closures_oracle": [c.to_dict() for c in pred_closures_oracle],
            "closures_e2e": [c.to_dict() for c in pred_closures_e2e],
        },
    )

    metrics, errors = evaluate_run(
        backend_name=backend_name,
        num_messages=len(messages),
        pred_promises=pred_promises,
        gold_promises=gold_promises,
        pred_closures_oracle=pred_closures_oracle,
        pred_closures_e2e=pred_closures_e2e,
        gold_closures=gold_closures,
        extract_stats=extractor.stats,
        closer_oracle_stats=oracle_closer.stats,
        closer_e2e_stats=e2e_closer.stats,
    )
    save_json(RESULTS_DIR / f"errors_{backend_name}.json", errors)
    return metrics, errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Run promise extraction and closure evaluation.")
    parser.add_argument(
        "--backends",
        default="ollama,gemini",
        help="Comma-separated backends to run (default: ollama,gemini)",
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

    messages = load_messages(DATA_DIR / "messages.jsonl")
    gold_promises, gold_closures = load_labels(DATA_DIR / "labels.json")

    if args.limit > 0:
        messages = messages[: args.limit]
        kept_ids = {m.id for m in messages}
        gold_promises = [p for p in gold_promises if p.msg_id in kept_ids]
        kept_pids = {p.pid for p in gold_promises}
        gold_closures = [
            c for c in gold_closures if c.msg_id in kept_ids and c.pid in kept_pids
        ]

    requested = [b.strip().lower() for b in args.backends.split(",") if b.strip()]
    all_metrics: list[dict[str, Any]] = []

    for name in requested:
        res = run_backend(name, messages, gold_promises, gold_closures, args.no_cache)
        if res is not None:
            metrics, _ = res
            all_metrics.append(metrics)

    if not all_metrics:
        print("No backends completed. Check Ollama server or GEMINI_API_KEY.")
        return

    table = format_results_table(all_metrics)
    print("\n" + table + "\n")

    results_md = (
        "# Evaluation Results\n\n"
        f"Evaluated on {len(messages)} messages and {len(gold_promises)} gold promises.\n\n"
        + table
        + "\n"
    )
    (RESULTS_DIR / "results.md").write_text(results_md, encoding="utf-8")


if __name__ == "__main__":
    main()
