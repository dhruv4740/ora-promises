# Ora: finding promises and noticing when they are kept

## 1. Approach

**Data.** 294 messages from four sources: a WhatsApp group (114), WhatsApp one to one chats (78), emails (42) and a standup call transcript (60 turns, 10:00:00 to 10:07:35). Gold labels: 94 promises (65 firm, 17 delegated, 12 tentative) and 53 closures (33 kept, none using the word "done"; 10 cancelled; 10 moved; 22 closed in a different source from the promise). Hard cases: 17 promises with no due date (3 mention a time that is not a deadline) and 40 labelled non promises (13 sarcasm, 13 requests or questions, 10 "someone should", 2 refusals, 1 past update, 1 hedge on an assigned task). Gemini wrote the messages from a research based spec for messy Hinglish ([hinglish_chat_research.md](docs/research/hinglish_chat_research.md)) and drafted the labels; Claude reviewed them and `scripts/validate_data.py` checks them with 0 problems. The rules are in the one page [labelling guide](docs/LABELLING_GUIDE.md).

**Pipeline.** Every backend sits behind one `Extractor` interface ([base.py](src/extractors/base.py)). The LLM extractor ([llm.py](src/extractors/llm.py)) sends each message with up to 6 earlier messages from its thread and gets JSON back. The model returns only the time phrase; [dates.py](src/dates.py) resolves it in IST from the message time, so dates are deterministic and unit tested. The closer ([closer.py](src/closer.py)) walks all sources in time order, shortlists up to 5 open promises, and asks the model for kept, cancelled, moved or nothing. Closing is scored on gold promises (oracle, which isolates the closer) and on predicted promises (end to end).

## 2. Results

| Backend | Ext P | Ext R | Ext F1 [95%] | Median latency (s) | Pipeline (s/msg) | Cost per 1k ($) |
| --- | --- | --- | --- | --- | --- | --- |
| ollama (qwen2.5:3b, zero shot) | 0.962 | 0.266 | 0.417 [0.30, 0.52] | 6.77 | 8.2433 | 0.0000 |
| ollama_fewshot (qwen2.5:3b, worked examples) | 0.927 | 0.543 | 0.685 [0.59, 0.77] | 7.13 | 10.2292 | 0.0000 |
| gemini (gemini-3.5-flash-lite, masked) | 0.807 | 0.979 | 0.885 [0.84, 0.93] | 0.72 | 1.6102 | 0.4883 |
| gemini_noredact (no masking) | 0.802 | 0.989 | 0.886 [0.84, 0.93] | 0.88 | TODO_NOREDACT | TODO_NOREDACT |

| Closing | Oracle P | Oracle R | Oracle F1 [95%] | E2E P | E2E R | E2E F1 |
| --- | --- | --- | --- | --- | --- | --- |
| ollama | 0.038 | 0.094 | 0.054 [0.01, 0.10] | 0.024 | 0.019 | 0.021 |
| ollama_fewshot | 0.079 | 0.207 | 0.114 [0.05, 0.18] | 0.048 | 0.075 | 0.059 |
| gemini | 0.759 | 0.774 | 0.766 [0.66, 0.85] | 0.765 | 0.736 | 0.750 |
| gemini_noredact | TODO_NOREDACT | TODO_NOREDACT | TODO_NOREDACT | TODO_NOREDACT | TODO_NOREDACT | TODO_NOREDACT |

Median latency is per extraction call; pipeline time adds closing. Local runs are on a laptop CPU (16 GB RAM, no GPU). Cost uses the paid list price; the actual runs were free. Field accuracy, per source scores, hard negatives and latency detail: [results.md](results/results.md).

Paired bootstrap differences: `gemini` minus `ollama_fewshot` is +0.200 [+0.11, +0.30] on extraction F1 and +0.652 [+0.54, +0.75] on oracle closing F1; `ollama` minus `ollama_fewshot` is -0.269 [-0.38, -0.17] and -0.059 [-0.12, -0.01]. No interval crosses zero. The local model fails at closing by over closing: in oracle mode the zero shot model closed a promise on 131 of the 133 messages it checked, and every wrong closure removes a promise from the open list, while Gemini closed on 54 of 280. A 0.5 confidence cut gives Gemini F1 0.911, but it was picked on the test set, so the headline stays 0.885.

## 3. Privacy step and its cost

Before text goes to Gemini, [redact.py](src/redact.py) masks emails, phone numbers and amounts and restores them locally. This changed the prompt for 43 of 294 messages. Extraction F1 is 0.885 masked and 0.886 unmasked, a paired difference of -0.002 [-0.04, +0.03]: no measurable cost. The same model at temperature 0 is not repeatable, so the comparison carries rerun noise: on the 251 prompts that masking left identical, 12 messages still scored differently between the two runs, against 2 of the 43 changed prompts ([masking_noise.md](results/masking_noise.md)). Closing with and without masking: TODO_NOREDACT. Masking names (`gemini_pseudo`) is built but was not run.

A local keyword gate ([gate.py](src/gate.py)) flags 131 / 294 messages for cloud extraction and keeps all 91 messages that hold a gold promise. With the gate, extraction scores P 0.885, R 0.979, F1 0.929 at $0.1766 per 1,000 messages. Two limits: each flagged message travels with its 6 earlier messages, so 292 / 294 still leave the device, and the end to end closer still sends every message it checks (280 calls), so $0.1766 is not the cost of the whole pipeline.

Google's free tier may use prompts to improve its products and show them to human reviewers; the paid tier does not ([licensing_and_data_terms.md](docs/research/licensing_and_data_terms.md)). Ora should run the gate and a local model on the device, send only flagged messages, masked, with less history, and use the paid tier only.

## 4. Errors

[ERROR_ANALYSIS.md](docs/ERROR_ANALYSIS.md) has 3 real examples per type (counts from `scripts/error_details.py`).
1. Over closing: 115 oracle (65 end to end) false closures for `ollama_fewshot`, 12 (11) for `gemini`.
2. Missed promises: 43 for `ollama_fewshot` (33 firm, 7 tentative, 3 delegated), 2 for `gemini` (both firm).
3. Promises found where there are none: 20 for `gemini`, mostly deadline moves and closures read as new promises, plus 1 sarcasm and 1 hedge. `ollama_fewshot` also closed the wrong promise 14 times in oracle mode.

## 5. Limitations

Synthetic data, one annotator, no agreement score. Gemini drafted the data and labels and is also the hosted model under test, so its recall (0.979) is likely inflated; the next check is a non Gemini hosted model. Hard case subsets are small. The closer returns at most one closure per message, so it cannot get both closures in `wa_g_107` and `wa_dm_072`. Latency comes from one laptop. `qwen2.5:3b` is under the Qwen Research License (research and evaluation only), so it cannot ship as is.

## 6. With 4 more weeks

1. Week 1: run `gemini_pseudo`, a non Gemini hosted model to measure the circularity, and an Apache 2.0 local model with Hindi support (`qwen3.5:2b`, see [local_model_choice.md](docs/research/local_model_choice.md)).
2. Week 2: check for closures before extracting, so deadline moves stop becoming new promises; mark a promise delegated when its owner is not the sender; allow several closures per message; handle trailing words in time phrases ("se pehle", "right after this call").
3. Week 3: replace keyword shortlisting (49 / 53 recall) with local embeddings, and add a small on device "closes nothing" filter to cut over closing.
4. Week 4: collect consented real messages, label them with two people (Cohen's kappa), and test the on device gate plus masked paid tier pipeline.
