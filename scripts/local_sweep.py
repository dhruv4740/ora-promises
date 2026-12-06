"""Extraction only comparison of local models, from caches (live calls only for missing messages).

Usage: python scripts/local_sweep.py SPEC [SPEC ...]
SPEC is anything run_eval.make_backend accepts. Default: ollama ollama_fewshot.
Writes results/local_sweep.md only.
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


def main() -> None:
    specs = sys.argv[1:] or ["ollama", "ollama_fewshot"]
    messages = R.load_messages(R.DATA_DIR / "messages.jsonl")
    participant_names = collect_participant_names(messages)
    gold_promises, gold_closures = R.load_labels(R.DATA_DIR / "labels.json")
    not_promises = R.load_not_promises(R.DATA_DIR / "labels.json")
    msg_ids = [m.id for m in messages]
    msg_sources = {m.id: m.source for m in messages}

    rows = [
        "| Backend | Model | Params | Quant | License | Ext P | Ext R | Ext F1 [95% CI] | Median (s) | p90 (s) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for spec in specs:
        backend = R.make_backend(spec, participant_names=participant_names)
        cache_path = R.RESULTS_DIR / f"cache_{backend.name}.json"
        cache = R.load_cache(cache_path, no_cache=False)
        if any(m.id not in cache["extract"] for m in messages) and not backend.is_available():
            print(f"[SKIP] {backend.name}: Ollama not reachable")
            continue
        extractor = LLMExtractor(backend, cache=cache["extract"], participant_names=participant_names)
        extractor.after_call = lambda: R.save_json(cache_path, cache)
        hist_by_thread: dict[str, list] = {}
        preds = []
        try:
            for msg in messages:
                hist = hist_by_thread.setdefault(msg.thread, [])
                preds.extend(extractor.extract(msg, hist))
                hist.append(msg)
        except BackendUnavailableError as exc:
            print(f"[SKIP] {backend.name}: {exc}")
            continue
        finally:
            R.save_json(cache_path, cache)
        metrics, _ = evaluate_run(
            backend_name=backend.name,
            num_messages=len(messages),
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

    out = (
        "# Local model sweep (extraction only)\n\n"
        "Same extraction prompt and pipeline as run_eval.py, from caches; closing not run here.\n\n"
        + "\n".join(rows)
        + "\n"
    )
    (R.RESULTS_DIR / "local_sweep.md").write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
