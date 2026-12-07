"""Sweep promise match thresholds on cached extraction answers without calling models.

Usage: python scripts/threshold_sweep.py
Writes results/threshold_sweep.md.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import run_eval as R  # noqa: E402
from src.evaluate import _prf, match_promises  # noqa: E402
from src.extractors.llm import LLMExtractor  # noqa: E402
from src.redact import collect_participant_names  # noqa: E402
from src.schema import Message, Promise  # noqa: E402

THRESHOLDS = (0.3, 0.4, 0.5, 0.6, 0.7, 0.8)
BACKENDS = ("ollama", "ollama_fewshot", "ollama_decide", "gemini", "gemini_noredact")


def load_cached_predictions(
    spec: str,
    messages: list[Message],
    participant_names: list[str],
) -> tuple[str, list[Promise]]:
    """Replay extraction from cache only; fail if any message is missing."""
    backend = R.make_backend(spec, participant_names=participant_names)
    cache_path = R.RESULTS_DIR / f"cache_{backend.name}.json"
    cache = R.load_cache(cache_path, no_cache=False)
    missing = [m.id for m in messages if m.id not in cache["extract"]]
    if missing:
        raise SystemExit(
            f"Missing {len(missing)} cached extraction entries for {backend.name} in {cache_path}"
        )

    extractor = LLMExtractor(backend, cache=cache["extract"], participant_names=participant_names)
    hist_by_thread: dict[str, list[Message]] = {}
    preds: list[Promise] = []
    for msg in messages:
        hist = hist_by_thread.setdefault(msg.thread, [])
        preds.extend(extractor.extract(msg, hist))
        hist.append(msg)
    return backend.name, preds


def score_thresholds(
    preds: list[Promise],
    gold_promises: list[Promise],
    thresholds: tuple[float, ...] = THRESHOLDS,
) -> dict[float, tuple[float, float, float]]:
    """Compute extraction precision, recall and F1 at each match threshold."""
    scores: dict[float, tuple[float, float, float]] = {}
    for thresh in thresholds:
        matched, fps, fns = match_promises(preds, gold_promises, threshold=thresh)
        p, r, f1 = _prf(len(matched), len(fps), len(fns))
        scores[thresh] = (round(p, 4), round(r, 4), round(f1, 4))
    return scores


def format_threshold_markdown(
    results: list[tuple[str, dict[float, tuple[float, float, float]]]],
    thresholds: tuple[float, ...] = THRESHOLDS,
) -> str:
    """Render results/threshold_sweep.md."""
    headers = ["Backend", *[f"{t:.1f}" for t in thresholds]]
    lines = [
        "# Extraction F1 across promise match thresholds",
        "",
        "Command: `python scripts/threshold_sweep.py`",
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for name, scores in results:
        cells = [f"{scores[t][2]:.3f}" for t in thresholds]
        lines.append("| " + " | ".join([name, *cells]) + " |")
    lines.extend(["", "The published results use threshold 0.5.", ""])
    return "\n".join(lines)


def main() -> None:
    messages = R.load_messages(R.DATA_DIR / "messages.jsonl")
    participant_names = collect_participant_names(messages)
    gold_promises, _ = R.load_labels(R.DATA_DIR / "labels.json")

    results: list[tuple[str, dict[float, tuple[float, float, float]]]] = []
    for spec in BACKENDS:
        name, preds = load_cached_predictions(spec, messages, participant_names)
        scores = score_thresholds(preds, gold_promises)
        results.append((name, scores))

    md = format_threshold_markdown(results)
    out_path = R.RESULTS_DIR / "threshold_sweep.md"
    out_path.write_text(md, encoding="utf-8")
    print(md)
    for name, scores in results:
        detail = ", ".join(
            f"{t:.1f}: P={scores[t][0]:.3f} R={scores[t][1]:.3f} F1={scores[t][2]:.3f}"
            for t in THRESHOLDS
        )
        print(f"{name}: {detail}")


if __name__ == "__main__":
    main()
