# Ora Promises: Promise Extraction and Cross Source Closure

This repository extracts commitments from English, Romanized Hinglish, and Devanagari workplace messages across WhatsApp group chats, WhatsApp direct messages, emails, and a standup call transcript, resolves relative deadlines in IST (+05:30), and tracks when later messages keep, cancel, or move open promises across channels.

## How to Run

1. Install Python dependencies (Python 3.10 or newer; tested on 3.11.9):
   ```powershell
   pip install -r requirements.txt
   ```
2. Print the results table from committed cached outputs (runs in a few seconds with no model or API key needed):
   ```powershell
   python run_eval.py
   ```
3. For live runs (needs `ollama serve` running and a Gemini key; a full live run takes several hours on a laptop CPU and rewrites `results/`; PowerShell shown, use `export` in bash):
   ```powershell
   ollama pull qwen2.5:3b
   $env:GEMINI_API_KEY = "your_api_key_here"
   python run_eval.py --no-cache
   ```
   Backends: `ollama` (zero shot), `ollama_fewshot` (8 worked examples), `ollama_decide` (asks for the message category first; tuned on this set), `gemini` (masked), `gemini_noredact` (no masking), and `ollama_decide_close` (adds a category first closer; not in the default list). Optional flags: `--backends ollama,ollama_fewshot,ollama_decide,gemini,gemini_noredact` (also accepts `ollama_decide:<model>`, for example `ollama_decide:qwen3.5:2b`), `--limit N` (the first N messages in file order, which is one source; it rewrites `results/`, so use it only for a quick try), `--no-cache`. Optional settings: `GEMINI_API_KEYS` (comma separated keys, the next one is used when a key hits the free tier daily cap), `GEMINI_MIN_INTERVAL` (seconds between Gemini calls, default 6), `GEMINI_MODEL` (default `gemini-3.5-flash-lite`), `OLLAMA_MODEL` (default `qwen2.5:3b`). Without `--no-cache`, only calls missing from `results/cache_<backend>.json` are made.
4. Try one message live:
   ```powershell
   python scripts/try_message.py "kl shaam tak deck bhej dunga" --sender Kabir --to Yash
   ```
   It uses `ollama_decide` by default (needs Ollama running locally, or pass `--backend gemini` with `GEMINI_API_KEY` set) and prints the raw model reply, the parsed promises JSON list, and a summary line with the promise count, seconds, and input and output token counts.
5. Run unit tests:
   ```powershell
   python -m pytest
   ```

## Repo Layout

* [run_eval.py](run_eval.py): Evaluation entry point generating [results.md](results/results.md) and [metrics.json](results/metrics.json).
* [REPORT.md](REPORT.md): Two page summary report ([REPORT.pdf](REPORT.pdf) is the same text on A4).
* `src/`: Pipeline modules ([backends.py](src/backends.py), [schema.py](src/schema.py), [extractors/base.py](src/extractors/base.py), [extractors/llm.py](src/extractors/llm.py), [dates.py](src/dates.py), [closer.py](src/closer.py), [gate.py](src/gate.py), [redact.py](src/redact.py), [evaluate.py](src/evaluate.py), [stats.py](src/stats.py)).
* `data/`: [messages.jsonl](data/messages.jsonl) (294 messages) and [labels.json](data/labels.json) (94 gold promises, 53 closures, 40 hard negatives).
* `docs/`: [LABELLING_GUIDE.md](docs/LABELLING_GUIDE.md) (one page, also as [PDF](docs/LABELLING_GUIDE.pdf)), [ERROR_ANALYSIS.md](docs/ERROR_ANALYSIS.md), [LABEL_CHECK.md](docs/LABEL_CHECK.md) (my blind check of 30 hard labels), [DATASET_V2_NOTES.md](docs/DATASET_V2_NOTES.md), [WRITEUP_BRIEF.md](docs/WRITEUP_BRIEF.md) and the other briefs given to the AI tools ([RESEARCH_BRIEF.md](docs/RESEARCH_BRIEF.md), [DATASET_V2_BRIEF.md](docs/DATASET_V2_BRIEF.md), [DATASET_EXTENSION_BRIEF.md](docs/DATASET_EXTENSION_BRIEF.md), [EVAL_UPGRADE_BRIEF.md](docs/EVAL_UPGRADE_BRIEF.md)), [REVIEW_FIXES.md](docs/REVIEW_FIXES.md), and `docs/research/` ([hinglish_chat_research.md](docs/research/hinglish_chat_research.md), [licensing_and_data_terms.md](docs/research/licensing_and_data_terms.md), [local_model_choice.md](docs/research/local_model_choice.md)).
* `scripts/`:
  * [closing_breakdown.py](scripts/closing_breakdown.py): Closing recall by closure type and by where the closing message is, from committed predictions.
  * [due_breakdown.py](scripts/due_breakdown.py): Break down extraction due accuracy by relative date phrase family from committed predictions.
  * [early_closures.py](scripts/early_closures.py): How often a wrong early closure removed a promise before its real closing message (oracle run).
  * [error_details.py](scripts/error_details.py): Join every scored error with its message text and gold label, and count errors by type.
  * [local_sweep.py](scripts/local_sweep.py): Extraction only comparison of local models, from caches (live calls only for missing messages). The Params, Quant and License columns come from the running Ollama server, so run it with `ollama serve` up; without the server those cells read `?`.
  * [threshold_sweep.py](scripts/threshold_sweep.py): Extraction F1 of each backend at match thresholds from 0.3 to 0.8, from caches with no model calls.
  * [masking_noise.py](scripts/masking_noise.py): Separate the cost of masking from run to run noise, using the cached extraction runs only.
  * [probe_formats.py](scripts/probe_formats.py): Compare Ollama output constraints on the same prompts.
  * [try_message.py](scripts/try_message.py): Run one message through one backend and print the raw reply and parsed promises.
  * [validate_data.py](scripts/validate_data.py): Check `data/labels.json` against `data/messages.jsonl` and print dataset counts.
* `results/`: Committed evaluation tables, metrics, error reports, caches, predictions, and `results/archive/`.
* `tests/`: Unit test suite (including `tests/test_dates.py`).

## Main Results

Evaluated on 294 messages and 94 gold promises ([results.md](results/results.md)).

| Backend | Ext P | Ext R | Ext F1 | Strict F1 | Owner Acc | Counterparty Acc | Due Acc | Kind Acc | Tent F1 | Deleg F1 | Cancel F1 | Close Oracle F1 | Close E2E F1 | Med Lat (s) | p90 Lat (s) | Cost/1k ($) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ollama | 0.962 | 0.266 | 0.417 [0.30, 0.52] | 0.400 | 0.960 | 0.720 | 0.880 | 0.560 | 0.105 | 0.000 | 0.062 | 0.054 [0.01, 0.10] | 0.021 | 6.77 | 8.69 | $0.0000 |
| ollama_fewshot | 0.946 | 0.553 | 0.698 [0.61, 0.78] | 0.644 | 0.923 | 0.538 | 0.981 | 0.673 | 0.231 | 0.435 | 0.080 | 0.114 [0.05, 0.18] | 0.073 | 7.13 | 12.63 | $0.0000 |
| ollama_decide | 0.872 | 0.798 | 0.833 [0.77, 0.89] | 0.711 | 0.853 | 0.627 | 0.907 | 0.800 | 0.579 | 0.743 | 0.080 | 0.114 [0.05, 0.18] | 0.091 | 9.66 | 16.11 | $0.0000 |
| gemini | 0.807 | 0.979 | 0.885 [0.84, 0.93] | 0.885 | 1.000 | 0.848 | 0.978 | 0.826 | 0.750 | 0.381 | 0.800 | 0.766 [0.66, 0.85] | 0.750 | 0.72 | 1.56 | $0.4883 |
| gemini_noredact | 0.802 | 0.989 | 0.886 [0.84, 0.93] | 0.886 | 1.000 | 0.882 | 0.979 | 0.860 | 0.750 | 0.583 | 0.857 | 0.785 [0.67, 0.87] | 0.743 | 0.88 | 1.88 | $0.4943 |

`ollama_decide` was designed after reading errors on this set, so its row is optimistic (see Known Gaps).

Closing precision and recall for each mode, and paired bootstrap differences between backends, are in [results.md](results/results.md); closing recall by type (kept, cancelled, moved) and for closures in a different app from the promise is in [closing_breakdown.md](results/closing_breakdown.md). Masking emails, phones and amounts (`gemini` versus `gemini_noredact`) has no measurable extraction cost: a paired difference of -0.002 [-0.04, +0.03]; [masking_noise.md](results/masking_noise.md) compares this with rerun noise. On oracle closing F1 the paired difference is -0.019 [-0.06, +0.01]. Masking participant names too (`gemini_pseudo`, [pseudo_results.md](results/pseudo_results.md)) gives extraction F1 0.894 and oracle closing F1 0.762; `gemini` minus `gemini_pseudo` is -0.010 [-0.05, +0.03] on extraction and +0.004 [-0.03, +0.05] on oracle closing. See [REPORT.md](REPORT.md), [LABELLING_GUIDE.md](docs/LABELLING_GUIDE.md), [ERROR_ANALYSIS.md](docs/ERROR_ANALYSIS.md), and [DATASET_V2_NOTES.md](docs/DATASET_V2_NOTES.md) for full details.

Additional breakdowns:
* [due_breakdown.md](results/due_breakdown.md): Extraction due accuracy by relative date phrase family (`ollama_fewshot`, `ollama_decide`, `gemini`) and matched promises with wrong due dates.
* [local_sweep.md](results/local_sweep.md): Extraction only comparison of local models (`qwen2.5:3b` and `qwen3.5:2b`) across prompts, with precision, recall, F1, licence, and latency.
* [threshold_sweep.md](results/threshold_sweep.md): Extraction F1 of each backend at match thresholds from 0.3 to 0.8.
* [closer_experiment.md](results/closer_experiment.md): Closing with the category first closer (`ollama_decide_close`) and with `qwen3.5:2b`, rebuilt from caches.
* [early_closures.md](results/early_closures.md): How often a wrong early `kept` or `cancelled` closure removed a promise before its real closing message in the oracle run (`44 / 53` for `ollama`, `42 / 53` for `ollama_fewshot`, `3 / 53` for `gemini`).

## Known Gaps

* Circularity: the hosted model under test (Gemini) also drafted the dataset messages and labels, so a non Gemini hosted model is the first comparison to add.
* The privacy cascade gates extraction only (flagging 131 / 294 messages, exposing 292 / 294 with up to 6 context turns, cascade F1 0.929, extraction cost $0.1766 per 1,000 messages), not the closer (`closer_e2e_calls` is 280 for `gemini`, 95 for `ollama_fewshot`, 45 for `ollama`).
* The dataset is synthetic, written with Gemini from a research based specification, with labels drafted with Gemini, reviewed by Claude, and checked by `scripts/validate_data.py` (0 problems). I labelled 30 hard items blind as a check and agreed with the gold labels on 30 of 30 (Cohen's kappa 1.00, [LABEL_CHECK.md](docs/LABEL_CHECK.md)); that covers only the hardest items, not a full second annotation.
* Hard case subsets are small: 17 no due date, 12 `tentative`, 17 `delegated`, 10 `cancelled`, 10 `moved`, 10 `someone_should`, 13 `sarcasm`, 13 `request_or_question`, 2 `refusal`, 1 `past_update`, and 1 `hedge_on_assigned_task`.
* Quantitative percentages in [hinglish_chat_research.md](docs/research/hinglish_chat_research.md) are synthetic design targets, not measured empirical benchmarks.
* Reported API cost uses the paid list price ($0.30 input, $2.50 output per million tokens for `gemini-3.5-flash-lite`, checked 6 Dec 2026), while the actual evaluation ran on the free tier and cost $0.
* Local latency was measured on one 16 GB RAM laptop CPU with no GPU. The longest `qwen2.5:3b` answer in any run was 174 tokens (`ollama_decide`, `em_042`), under the 512 output token cap in `src/backends.py`, so the cap changes none of the local results.
* The closer returns at most one closure per message, while 2 messages in the dataset close two promises each (`wa_g_107`, `wa_dm_072`). Gemini answered both with a list of the two right closures (oracle), which the parser rejects, so all 4 were missed.
* `qwen2.5:3b` has 3.09B parameters (2.77B without embeddings, per its model card), slightly above a strict reading of the brief's 3B limit; `qwen3.5:2b` (1.9B language model plus a 0.33B vision encoder, Apache 2.0) is within it and reaches extraction F1 0.783 with the category first prompt and 0.390 with the 8 examples alone ([local_sweep.md](results/local_sweep.md)). `qwen2.5:3b` is licensed under the Qwen Research License (research and evaluation use only, not commercial shipping).
* Shortlist recall is 49 / 53 (0.924), missing 4 closures (`call_041`, `wa_dm_051`, `wa_g_073`, `wa_g_084`) where the closing message uses different words and often a different speaker from the original promise.
* `src/dates.py` returns `None` when trailing modifiers remain on an otherwise valid phrase (such as `"in 1 hour right after this call"` and `"kal 3pm se pehle"`), and the closer's shortlist (`shortlist_promises` in `src/closer.py`) still reads keywords as `[a-z0-9]+`, so a Devanagari closing message reaches a promise only when its sender owns that promise or the two share Latin words. The scorer's `tokenize()` in `src/evaluate.py` had the same ASCII limit until 7 Dec; fixing it added one extraction match each to `ollama_fewshot` (F1 0.685 to 0.698) and `ollama_decide` (0.822 to 0.833; `ollama_decide` was built after the fix, so 0.822 is its score under the old tokenizer) and one end to end closing match each; no other backend changed.
* Gemini at temperature 0 is not repeatable: on the 251 prompts that were identical in the `gemini` and `gemini_noredact` runs, 12 messages scored differently ([masking_noise.md](results/masking_noise.md)).
* The `ollama_decide` prompt (category first) was written after reading errors on this same evaluation set, so its row is tuned on the evaluation set. The untuned rows are the headline numbers.
* The caches are keyed by message id only. After a prompt change, old answers are reused unless you pass `--no-cache` or use a new spec name.
* `wa_g_039` is a label ambiguity: [LABELLING_GUIDE.md](docs/LABELLING_GUIDE.md) treats an uncertain `"dekh leta hu"` as `tentative`, while the label marks it as a hedge on P12. It is reported as is, not relabelled.
* A predicted promise matches a gold one in the same message when its `source_span` or `action` has token Jaccard 0.5 or more. Ext F1 does not check the owner; Strict F1 in [results.md](results/results.md) does (`ollama_decide`: 0.833 against 0.711), and due and kind are scored as accuracies on matched pairs (a due counts as right within 1 hour of the gold time). From 0.3 to 0.8 the three local prompts keep their order and stay below both Gemini rows; `gemini` goes from 0.894 to 0.837 and `ollama_decide` from 0.844 to 0.733 ([threshold_sweep.md](results/threshold_sweep.md)). A `moved` closure counts when its promise and type are right; whether its new deadline is right is reported separately in [closing_breakdown.md](results/closing_breakdown.md).
* Confidence intervals resample messages, not threads. Messages in one thread share context and closer state, so the intervals are likely too narrow.
* The keyword gate is a simulation on the cached `gemini` answers (`simulate_privacy_cascade` in [gate.py](src/gate.py)); it is not wired into the extractor, and its keywords were not tested on held out messages. Its F1 (0.929) is above the ungated run (0.885) because messages it does not send cannot be false alarms; recall is unchanged (0.979).
* [redact.py](src/redact.py) masks emails, phone numbers and amounts written with a currency marker (Rs, INR, USD, EUR, ₹, $). It does not mask URLs, shorthand amounts such as `45k`, or names (only `gemini_pseudo` masks names).
* The shared extraction prompt asks for a JSON array. Ollama runs enforce an object (`{"promises": [...]}`) through a JSON schema, because plain JSON mode mostly returned `{}`; Gemini runs use plain JSON mode and return the array. Whether aligning the prompt text with the schema helps the local model is untested.

## Credits

* Ollama, `qwen2.5:3b` (Qwen team, Qwen Research License), and `qwen3.5:2b` (Qwen team, Apache 2.0)
* Google Gemini API and `google-genai`
* `requests` and `pytest`
* The research used to write the dataset spec is listed with links in [hinglish_chat_research.md](docs/research/hinglish_chat_research.md). No outside dataset is included; every message here is synthetic.
* My part: I set the limits (free hosted API only, a local model on my laptop CPU), challenged the first dataset as too clean for how Hinglish chats really read and had it rebuilt messier, decided how the work was split between the AI tools, and labelled 30 hard items blind ([LABEL_CHECK.md](docs/LABEL_CHECK.md)).
* AI tools (allowed by the brief): Gemini through the Antigravity CLI drafted the messages, the labels, much of the code and these documents; Claude Code planned the work, reviewed the labels, edited the code and checked the documents against the result files.
