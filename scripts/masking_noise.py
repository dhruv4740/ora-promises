"""Separate the cost of masking from run-to-run noise, using the cached extraction runs only.

`gemini` (emails, phones and amounts masked) and `gemini_noredact` (no masking) ran the same
model at temperature 0. Where masking leaves a prompt byte identical, any difference between
the two runs is noise from rerunning the model. Where masking changed the prompt, a difference
may come from masking. No API calls. Writes results/masking_noise.md.

Usage: python scripts/masking_noise.py
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["GEMINI_API_KEYS"] = ""
os.environ["GEMINI_API_KEY"] = ""

import run_eval as R  # noqa: E402
from src.evaluate import extract_bootstrap_counts  # noqa: E402
from src.extractors.llm import LLMExtractor  # noqa: E402
from src.redact import collect_participant_names  # noqa: E402
from src.stats import f1_from_counts, paired_bootstrap_diff  # noqa: E402

BACKENDS = ["gemini", "gemini_noredact"]


def main() -> None:
    msgs = R.load_messages(R.DATA_DIR / "messages.jsonl")
    names = collect_participant_names(msgs)
    gold_p, gold_c = R.load_labels(R.DATA_DIR / "labels.json")
    ids = [m.id for m in msgs]
    prompts: dict[str, dict[str, str]] = {}
    raw: dict[str, dict[str, str]] = {}
    counts: dict[str, dict[str, tuple[int, int, int]]] = {}
    for b in BACKENDS:
        backend = R.make_backend(b, participant_names=names)
        cache = R.load_cache(R.RESULTS_DIR / f"cache_{backend.name}.json", no_cache=False)
        if any(mid not in cache["extract"] for mid in ids):
            sys.exit(f"{b}: extraction cache incomplete, run run_eval.py first")
        ex = LLMExtractor(backend, cache=cache["extract"], participant_names=names)
        hist: dict[str, list] = {}
        preds = []
        prompts[b] = {}
        for m in msgs:
            h = hist.setdefault(m.thread, [])
            prompts[b][m.id] = ex._build_prompt(m, h)[0]
            preds.extend(ex.extract(m, h))
            h.append(m)
        raw[b] = {mid: cache["extract"][mid].get("text", "") for mid in ids}
        counts[b] = extract_bootstrap_counts(ids, preds, gold_p, [], gold_c)["extraction"]

    a, b = BACKENDS
    same = [mid for mid in ids if prompts[a][mid] == prompts[b][mid]]
    changed = [mid for mid in ids if prompts[a][mid] != prompts[b][mid]]
    f1 = {k: f1_from_counts(*(sum(c[i] for c in counts[k].values()) for i in range(3))) for k in BACKENDS}
    d = paired_bootstrap_diff(ids, counts[a], counts[b], rounds=1000, seed=7)
    lines = [
        "# Masking cost versus rerun noise (extraction)",
        "",
        f"`{a}` masks emails, phones and amounts; `{b}` does not. Both ran `gemini-3.5-flash-lite` "
        "at temperature 0. A prompt counts as changed when masking altered the message or any of "
        "its 6 context messages. A scored outcome is the message's (TP, FP, FN) counts.",
        "",
        f"Extraction F1: `{a}` {f1[a]:.3f}, `{b}` {f1[b]:.3f}. Paired bootstrap difference "
        f"(`{a}` minus `{b}`, 1000 rounds, seed 7): {d['mean_diff']:+.3f} [{d['low']:+.2f}, {d['high']:+.2f}].",
        "",
        "| Prompts | Messages | Raw output differs | Scored outcome differs |",
        "| --- | --- | --- | --- |",
    ]
    detail = []
    for label, group in [("identical in both runs", same), ("changed by masking", changed)]:
        raw_diff = [mid for mid in group if raw[a][mid] != raw[b][mid]]
        out_diff = [mid for mid in group if counts[a][mid] != counts[b][mid]]
        lines.append(f"| {label} | {len(group)} | {len(raw_diff)} | {len(out_diff)} |")
        for mid in out_diff:
            detail.append(f"| {mid} | {label} | {counts[a][mid]} | {counts[b][mid]} |")
    lines += [
        "",
        "## Messages whose scored outcome differs",
        "",
        f"| Message | Prompts | {a} (TP, FP, FN) | {b} (TP, FP, FN) |",
        "| --- | --- | --- | --- |",
        *detail,
        "",
    ]
    text = "\n".join(lines)
    (R.RESULTS_DIR / "masking_noise.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
