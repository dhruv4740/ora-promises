"""Extraction only comparison of local models, from caches (live calls only for missing messages).

Usage: python scripts/local_sweep.py [--ids FILE] SPEC [SPEC ...]
SPEC is anything run_eval.make_backend accepts. Default: ollama ollama_fewshot.
Writes results/local_sweep.md only. With --ids (one message id per line, # comments allowed),
only those messages are extracted and scored, and the table goes to results/local_sweep_subset.md.
Thread history still comes from every earlier message, so subset prompts match full run prompts.
"""

import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import run_eval as R  # noqa: E402
from src.backends import BackendUnavailableError  # noqa: E402
from src.evaluate import evaluate_run  # noqa: E402
from src.extractors.llm import LLMExtractor  # noqa: E402
from src.redact import collect_participant_names  # noqa: E402


def model_facts(backend) -> tuple[str, str, str]:
    try:
        resp = requests.post(f"{backend.base_url}/api/show", json={"model": backend.model}, timeout=10)
        resp.raise_for_status()
        info = resp.json()
    except (requests.RequestException, ValueError):
        return "?", "?", "?"
    details = info.get("details") or {}
    lic = "?"
    for line in str(info.get("license") or "").splitlines():
        if line.strip():
            lic = line.strip()[:40]
            break
    return details.get("parameter_size") or "?", details.get("quantization_level") or "?", lic


def read_ids(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.strip().startswith("#")]


def main() -> None:
    args = sys.argv[1:]
    subset: set[str] | None = None
    subset_name = ""
    if "--ids" in args:
        i = args.index("--ids")
        ids_path = Path(args[i + 1])
        subset_name = ids_path.name
        subset = set(read_ids(ids_path))
        del args[i : i + 2]
    specs = args or ["ollama", "ollama_fewshot"]
    messages = R.load_messages(R.DATA_DIR / "messages.jsonl")
    participant_names = collect_participant_names(messages)
    gold_promises, gold_closures = R.load_labels(R.DATA_DIR / "labels.json")
    not_promises = R.load_not_promises(R.DATA_DIR / "labels.json")
    eval_msgs = messages
    if subset is not None:
        unknown = subset - {m.id for m in messages}
        if unknown:
            raise SystemExit(f"Unknown message ids in {subset_name}: {sorted(unknown)[:5]}")
        eval_msgs = [m for m in messages if m.id in subset]
        gold_promises = [p for p in gold_promises if p.msg_id in subset]
        gold_closures = [c for c in gold_closures if c.msg_id in subset]
        not_promises = [n for n in not_promises if n.get("msg_id") in subset]
    msg_ids = [m.id for m in eval_msgs]
    msg_sources = {m.id: m.source for m in eval_msgs}

    rows = [
        "| Backend | Model | Params | Quant | License | Ext P | Ext R | Ext F1 [95% CI] | Median (s) | p90 (s) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for spec in specs:
        backend = R.make_backend(spec, participant_names=participant_names)
        cache_path = R.RESULTS_DIR / f"cache_{backend.name}.json"
        cache = R.load_cache(cache_path, no_cache=False)
        if any(m.id not in cache["extract"] for m in eval_msgs) and not backend.is_available():
            print(f"[SKIP] {backend.name}: Ollama not reachable")
            continue
        extractor = LLMExtractor(backend, cache=cache["extract"], participant_names=participant_names)
        extractor.after_call = lambda: R.save_json(cache_path, cache)
        hist_by_thread: dict[str, list] = {}
        preds = []
        try:
            for msg in messages:
                hist = hist_by_thread.setdefault(msg.thread, [])
                if subset is None or msg.id in subset:
                    preds.extend(extractor.extract(msg, hist))
                hist.append(msg)
        except BackendUnavailableError as exc:
            print(f"[SKIP] {backend.name}: {exc}")
            continue
        finally:
            R.save_json(cache_path, cache)
        metrics, _ = evaluate_run(
            backend_name=backend.name,
            num_messages=len(eval_msgs),
            pred_promises=preds,
            gold_promises=gold_promises,
            pred_closures_oracle=[],
            pred_closures_e2e=[],
            gold_closures=gold_closures,
            extract_stats=extractor.stats,
            closer_oracle_stats=None,
            closer_e2e_stats=None,
            msg_ids=msg_ids,
            msg_sources=msg_sources,
            not_promises=not_promises,
        )
        ex, lat = metrics["extraction"], metrics["latency"]
        ci = ex["ci_95"]
        params, quant, lic = model_facts(backend)
        rows.append(
            f"| {backend.name} | {backend.model} | {params} | {quant} | {lic} | "
            f"{ex['precision']:.3f} | {ex['recall']:.3f} | {ex['f1']:.3f} [{ci['low']:.2f}, {ci['high']:.2f}] | "
            f"{lat['median_s']:.2f} | {lat['p90_s']:.2f} |"
        )

    scope = f", {len(eval_msgs)} message subset from {subset_name}" if subset is not None else ""
    out = (
        f"# Local model sweep (extraction only{scope})\n\n"
        "Same extraction prompt and pipeline as run_eval.py, from caches; closing not run here.\n\n"
        + "\n".join(rows)
        + "\n"
    )
    out_name = "local_sweep_subset.md" if subset is not None else "local_sweep.md"
    (R.RESULTS_DIR / out_name).write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
