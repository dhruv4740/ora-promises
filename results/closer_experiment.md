# Closer experiment: category first closer for the local model

`ollama_decide_close` keeps `ollama_decide` (`qwen2.5:3b`, the same cached extraction answers) and changes only the closer: it first asks what the new message does (kept, cancelled, moved, in progress, question, new promise or other) and names a promise only for the first three ([closer.py](../src/closer.py)). It was designed after reading this set's closing errors, so the gain is optimistic.

Made with `python run_eval.py --backends ollama_decide,ollama_decide_close` in a copy of the repo (the command rewrites `results/`), from the committed caches with no model calls. Latency is left out because other jobs shared the CPU during the live run.

| Backend | Close Oracle F1 [95% CI] | Close E2E F1 |
| --- | --- | --- |
| ollama_decide | 0.114 [0.05, 0.18] | 0.091 |
| ollama_decide_close | 0.186 [0.10, 0.27] | 0.147 |

## Closing counts

| Backend | Mode | P | R | F1 | TP | FP | FN | Checked | Closed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ollama_decide | oracle | 0.079 | 0.207 | 0.114 | 11 | 129 | 42 | 168 | 140 |
| ollama_decide | end to end | 0.066 | 0.151 | 0.091 | 8 | 114 | 45 | 138 | 122 |
| ollama_decide_close | oracle | 0.139 | 0.283 | 0.186 | 15 | 93 | 38 | 219 | 108 |
| ollama_decide_close | end to end | 0.113 | 0.207 | 0.147 | 11 | 86 | 42 | 189 | 97 |

## Paired differences

| Pair | Ext F1 Diff (95% CI) | Close Oracle F1 Diff (95% CI) |
| --- | --- | --- |
| ollama_decide - ollama_decide_close | +0.000 [+0.00, +0.00] | -0.073 [-0.15, -0.01] |

A negative difference means `ollama_decide_close` scored higher. The two share their extraction answers, so the extraction difference is 0.

Error counts from `python scripts/error_details.py ollama_decide ollama_decide_close` in the same copy (`ollama_decide` first): closed something when the message closes nothing 115 and 76 in oracle mode, 99 and 72 end to end; closed the wrong promise 14 and 16; missed kept 28 and 24; missed cancelled 7 and 7; missed moved 7 and 7 (oracle).

## qwen3.5:2b with the category first extractor and the original closer

Made with `python run_eval.py --backends ollama_decide:qwen3.5:2b` in a copy of the repo, from the committed cache with no model calls. Latency is left out: a second local model ran on the same CPU for about 10 minutes of the live run.

| Backend | Close Oracle F1 [95% CI] | Close E2E F1 |
| --- | --- | --- |
| ollama_decide_qwen3_5_2b | 0.197 [0.13, 0.26] | 0.191 |

### Closing counts

| Backend | Mode | P | R | F1 | TP | FP | FN | Checked | Closed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ollama_decide_qwen3_5_2b | oracle | 0.124 | 0.472 | 0.197 | 25 | 176 | 28 | 241 | 201 |
| ollama_decide_qwen3_5_2b | end to end | 0.116 | 0.528 | 0.191 | 28 | 213 | 25 | 270 | 241 |
