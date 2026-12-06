# Ora Promises: Promise Extraction and Cross Source Closure

This repository extracts commitments from English, Romanized Hinglish, and Devanagari workplace messages across WhatsApp group chats, WhatsApp direct messages, emails, and a standup call transcript, resolves relative deadlines in IST (+05:30), and tracks when later messages keep, cancel, or move open promises across channels.

## How to Run

1. Install Python dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
2. Print the results table from committed cached outputs (runs in a few seconds with no model or API key needed):
   ```powershell
   python run_eval.py
   ```
3. For live runs (PowerShell shown; use `export` in bash):
   ```powershell
   ollama pull qwen2.5:3b
   $env:GEMINI_API_KEY = "your_api_key_here"
   python run_eval.py --no-cache
   ```
   Optional flags: `--backends ollama,ollama_fewshot,gemini,gemini_noredact`, `--limit N`, `--no-cache`. Optional settings: `GEMINI_API_KEYS` (comma separated keys, the next one is used when a key hits the free tier daily cap), `GEMINI_MIN_INTERVAL` (seconds between Gemini calls, default 6), `GEMINI_MODEL` (default `gemini-3.5-flash-lite`), `OLLAMA_MODEL` (default `qwen2.5:3b`). Without `--no-cache`, only calls missing from `results/cache_<backend>.json` are made.
4. Run unit tests:
   ```powershell
   python -m pytest
   ```

## Repo Layout

* [run_eval.py](run_eval.py): Evaluation entry point generating [results.md](results/results.md) and [metrics.json](results/metrics.json).
* [REPORT.md](REPORT.md): Two page summary report ([REPORT.pdf](REPORT.pdf) is the same text on A4).
* `src/`: Pipeline modules ([backends.py](src/backends.py), [schema.py](src/schema.py), [extractors/base.py](src/extractors/base.py), [extractors/llm.py](src/extractors/llm.py), [dates.py](src/dates.py), [closer.py](src/closer.py), [gate.py](src/gate.py), [redact.py](src/redact.py), [evaluate.py](src/evaluate.py), [stats.py](src/stats.py)).
* `data/`: [messages.jsonl](data/messages.jsonl) (294 messages) and [labels.json](data/labels.json) (94 gold promises, 53 closures, 40 hard negatives).
* `docs/`: [LABELLING_GUIDE.md](docs/LABELLING_GUIDE.md) (one page), [ERROR_ANALYSIS.md](docs/ERROR_ANALYSIS.md), [DATASET_V2_NOTES.md](docs/DATASET_V2_NOTES.md), [WRITEUP_BRIEF.md](docs/WRITEUP_BRIEF.md), and `docs/research/` ([hinglish_chat_research.md](docs/research/hinglish_chat_research.md), [licensing_and_data_terms.md](docs/research/licensing_and_data_terms.md), [local_model_choice.md](docs/research/local_model_choice.md)).
* `scripts/`: [validate_data.py](scripts/validate_data.py), [error_details.py](scripts/error_details.py), [probe_formats.py](scripts/probe_formats.py), [masking_noise.py](scripts/masking_noise.py), [closing_breakdown.py](scripts/closing_breakdown.py).
* `results/`: Committed evaluation tables, metrics, error reports, caches, predictions, and `results/archive/`.
* `tests/`: Unit test suite (including `tests/test_dates.py`).

## Main Results

Evaluated on 294 messages and 94 gold promises ([results.md](results/results.md)).

| Backend | Ext P | Ext R | Ext F1 | Strict F1 | Owner Acc | Counterparty Acc | Due Acc | Kind Acc | Tent F1 | Deleg F1 | Cancel F1 | Close Oracle F1 | Close E2E F1 | Med Lat (s) | p90 Lat (s) | Cost/1k ($) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ollama | 0.962 | 0.266 | 0.417 [0.30, 0.52] | 0.400 | 0.960 | 0.720 | 0.880 | 0.560 | 0.105 | 0.000 | 0.062 | 0.054 [0.01, 0.10] | 0.021 | 6.77 | 8.69 | $0.0000 |
| ollama_fewshot | 0.946 | 0.553 | 0.698 [0.61, 0.78] | 0.644 | 0.923 | 0.538 | 0.981 | 0.673 | 0.231 | 0.435 | 0.080 | 0.114 [0.05, 0.18] | 0.073 | 7.13 | 12.63 | $0.0000 |
| gemini | 0.807 | 0.979 | 0.885 [0.84, 0.93] | 0.885 | 1.000 | 0.848 | 0.978 | 0.826 | 0.750 | 0.381 | 0.800 | 0.766 [0.66, 0.85] | 0.750 | 0.72 | 1.56 | $0.4883 |
| gemini_noredact | 0.802 | 0.989 | 0.886 [0.84, 0.93] | 0.886 | 1.000 | 0.882 | 0.979 | 0.860 | 0.750 | 0.583 | TODO_NOREDACT | TODO_NOREDACT | TODO_NOREDACT | 0.88 | 1.88 | TODO_NOREDACT |

Closing precision and recall for each mode, and paired bootstrap differences between backends, are in [results.md](results/results.md); closing recall by type (kept, cancelled, moved) and for closures in a different app from the promise is in [closing_breakdown.md](results/closing_breakdown.md). Masking emails, phones and amounts (`gemini` versus `gemini_noredact`) has no measurable extraction cost: a paired difference of -0.002 [-0.04, +0.03]; [masking_noise.md](results/masking_noise.md) compares this with rerun noise. `gemini_pseudo` (participant names masked) was not run. See [REPORT.md](REPORT.md), [LABELLING_GUIDE.md](docs/LABELLING_GUIDE.md), [ERROR_ANALYSIS.md](docs/ERROR_ANALYSIS.md), and [DATASET_V2_NOTES.md](docs/DATASET_V2_NOTES.md) for full details.

## Known Gaps

* Circularity: the hosted model under test (Gemini) also drafted the dataset messages and labels, so its recall (0.979) and F1 (0.885) are likely inflated.
* The privacy cascade gates extraction only (flagging 131 / 294 messages, exposing 292 / 294 with up to 6 context turns, cascade F1 0.929, extraction cost $0.1766 per 1,000 messages), not the closer (`closer_e2e_calls` is 280 for `gemini`, 95 for `ollama_fewshot`, 45 for `ollama`).
* The dataset is synthetic, written with Gemini from a research based specification, with labels drafted with Gemini, reviewed by Claude, and checked by `scripts/validate_data.py` (0 problems), by a single annotator with no inter annotator agreement pass.
* Hard case subsets are small: 17 no due date, 12 `tentative`, 17 `delegated`, 10 `cancelled`, 10 `moved`, 10 `someone_should`, 13 `sarcasm`, 13 `request_or_question`, 2 `refusal`, 1 `past_update`, and 1 `hedge_on_assigned_task`.
* Quantitative percentages in [hinglish_chat_research.md](docs/research/hinglish_chat_research.md) are synthetic design targets, not measured empirical benchmarks.
* Reported API cost uses the paid list price ($0.30 input, $2.50 output per million tokens for `gemini-3.5-flash-lite`, checked 6 Dec 2026), while the actual evaluation ran on the free tier and cost $0.
* Local latency was measured on one 16 GB RAM laptop CPU with no GPU. The `qwen2.5:3b` runs predate the 512 output token cap in `src/backends.py`; their longest answer was 165 tokens, so the cap does not change them.
* The closer returns at most one closure per message, while 2 messages in the dataset close two promises each (`wa_g_107`, `wa_dm_072`).
* `qwen2.5:3b` is licensed under the Qwen Research License (research and evaluation use only, not commercial shipping).
* Shortlist recall is 49 / 53 (0.924), missing 4 closures (`call_041`, `wa_dm_051`, `wa_g_073`, `wa_g_084`) where the closing message uses different words and often a different speaker from the original promise.
* `src/dates.py` returns `None` when trailing modifiers remain on an otherwise valid phrase (such as `"in 1 hour right after this call"` and `"kal 3pm se pehle"`), and the closer's shortlist (`shortlist_promises` in `src/closer.py`) still reads keywords as `[a-z0-9]+`, so a Devanagari closing message reaches a promise only when its sender owns that promise or the two share Latin words. The scorer's `tokenize()` in `src/evaluate.py` had the same ASCII limit until 7 Dec; fixing it moved `ollama_fewshot` extraction F1 from 0.685 to 0.698 and changed no other backend.
* Gemini at temperature 0 is not repeatable: on the 251 prompts that were identical in the `gemini` and `gemini_noredact` runs, 12 messages scored differently ([masking_noise.md](results/masking_noise.md)).
* `gemini_noredact` closing metrics and cost are pending (`TODO_NOREDACT`), and `gemini_pseudo` was not run.

## Credits

* Ollama and `qwen2.5:3b` (Qwen team, Qwen Research License)
* Google Gemini API and `google-genai`
* `requests` and `pytest`
* The research used to write the dataset spec is listed with links in [hinglish_chat_research.md](docs/research/hinglish_chat_research.md). No outside dataset is included; every message here is synthetic.
* AI tools (allowed by the brief): Gemini through the Antigravity CLI drafted the messages, the labels, much of the code and these documents; Claude Code planned the work, reviewed the labels, edited the code and checked the documents against the result files.
