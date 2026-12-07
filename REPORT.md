# Ora: finding promises and noticing when they are kept

## 1. Approach

**Data.** 294 messages from four sources: a WhatsApp group (114), WhatsApp one to one chats (78), emails (42) and a standup call transcript (60 turns, 10:00:00 to 10:07:35). Gold labels: 94 promises (65 firm, 17 delegated, 12 tentative) and 53 closures (33 kept, none using the word "done"; 10 cancelled; 10 moved; 22 closed in a different source from the promise). Hard cases: 17 promises with no due date and 40 labelled non promises (13 sarcasm, 13 requests or questions, 10 "someone should", 2 refusals, 1 past update, 1 hedge). Gemini wrote the messages from a research based spec for messy Hinglish ([hinglish_chat_research.md](docs/research/hinglish_chat_research.md)) and drafted the labels under the one page [labelling guide](docs/LABELLING_GUIDE.md); Claude reviewed them and `scripts/validate_data.py` finds 0 problems.

**Pipeline.** Every backend sits behind one `Extractor` interface ([base.py](src/extractors/base.py)); the LLM extractor ([llm.py](src/extractors/llm.py)) sends each message with up to 6 earlier thread messages and gets JSON back. The model returns only the time phrase; [dates.py](src/dates.py) resolves it in IST from the message time, so dates are deterministic and unit tested. The closer ([closer.py](src/closer.py)) walks all sources in time order, shortlists up to 5 open promises, and asks the model for kept, cancelled, moved or nothing. Closing is scored on gold promises (oracle, isolating the closer) and on predicted ones (end to end).

## 2. Results

| Extraction | P | R | F1 [95%] | Median latency (s) | Pipeline (s/msg) | Cost per 1k ($) |
| --- | --- | --- | --- | --- | --- | --- |
| ollama (zero shot) | 0.962 | 0.266 | 0.417 [0.30, 0.52] | 6.77 | 8.2433 | 0.0000 |
| ollama_fewshot (8 examples) | 0.946 | 0.553 | 0.698 [0.61, 0.78] | 7.13 | 10.2292 | 0.0000 |
| ollama_decide (category first, tuned here) | 0.872 | 0.798 | 0.833 [0.77, 0.89] | 9.66 | 14.9764 | 0.0000 |
| gemini (masked) | 0.807 | 0.979 | 0.885 [0.84, 0.93] | 0.72 | 1.6102 | 0.4883 |
| gemini_noredact (no masking) | 0.802 | 0.989 | 0.886 [0.84, 0.93] | 0.88 | 1.6821 | 0.4943 |

| Closing | Oracle P | Oracle R | Oracle F1 [95%] | E2E P | E2E R | E2E F1 |
| --- | --- | --- | --- | --- | --- | --- |
| ollama | 0.038 | 0.094 | 0.054 [0.01, 0.10] | 0.024 | 0.019 | 0.021 |
| ollama_fewshot | 0.079 | 0.207 | 0.114 [0.05, 0.18] | 0.060 | 0.094 | 0.073 |
| ollama_decide | 0.079 | 0.207 | 0.114 [0.05, 0.18] | 0.066 | 0.151 | 0.091 |
| gemini | 0.759 | 0.774 | 0.766 [0.66, 0.85] | 0.765 | 0.736 | 0.750 |
| gemini_noredact | 0.778 | 0.792 | 0.785 [0.67, 0.87] | 0.750 | 0.736 | 0.743 |

Local rows run `qwen2.5:3b` (3.09B parameters, Q4_K_M) on a laptop CPU (16 GB RAM, no GPU); `gemini` rows run `gemini-3.5-flash-lite`. Median latency is per extraction call; pipeline time adds closing. Cost uses the paid list price; the actual runs were free. More detail: [results.md](results/results.md).

Paired bootstrap differences: `gemini` minus `ollama_fewshot` is +0.187 [+0.09, +0.28] on extraction F1 and +0.652 [+0.54, +0.75] on oracle closing F1. The local model fails at closing by over closing: in oracle mode the zero shot model closed a promise on 131 of the 133 messages it checked, so 44 of the 53 real closures found their promise already closed; Gemini closed on 54 of 280 and lost 3 that way ([early_closures.md](results/early_closures.md)). A category first closer (`ollama_decide_close`, tuned here) raised local oracle closing F1 from 0.114 to 0.186 (paired +0.073 [+0.01, +0.15], [closer_experiment.md](results/closer_experiment.md)). In oracle mode Gemini found 17 of the 20 closures made in a different app from the promise and 23 of the 31 in the same source; moves are its weakest type (6 of 10), and all 6 found moves got the right new deadline ([closing_breakdown.md](results/closing_breakdown.md)).

**Relative dates.** A matched promise got the right due 90 of 92 times for `gemini`, 51 of 52 for `ollama_fewshot` and 68 of 75 for `ollama_decide`, across kal, parso, EOD, next Monday and in 2 hrs ([due_breakdown.md](results/due_breakdown.md)).

**Category first.** All 42 promises `ollama_fewshot` missed were empty answers. `ollama_decide` keeps the model, examples and closer but first asks for the message's category: extraction F1 0.833, +0.136 [+0.06, +0.22] over `ollama_fewshot`, and `gemini` minus `ollama_decide` is +0.051 [-0.02, +0.12]. It was designed after reading errors on this set, so the gain is optimistic; it adds 3 sarcasm false alarms.

## 3. Privacy step and its cost

Before text goes to Gemini, [redact.py](src/redact.py) masks emails, phone numbers and amounts and restores them locally; this changed 43 of 294 prompts. Extraction F1 is 0.885 masked and 0.886 unmasked, a paired difference of -0.002 [-0.04, +0.03]: no measurable cost. Changed prompts scored differently between runs no more often than unchanged ones at temperature 0 (2 of 43 against 12 of 251, [masking_noise.md](results/masking_noise.md)). Oracle closing F1 is 0.766 masked and 0.785 unmasked, a paired difference of -0.019 [-0.06, +0.01]: no measurable cost either. Masking participant names too (`gemini_pseudo`) gives extraction F1 0.894 and oracle closing F1 0.762; `gemini` minus `gemini_pseudo` is -0.010 [-0.05, +0.03] and +0.004 [-0.03, +0.05] ([pseudo_results.md](results/pseudo_results.md)).

Simulated on the cached `gemini` answers, a local keyword gate ([gate.py](src/gate.py)) would send 131 / 294 messages for cloud extraction and keep all 91 that hold a gold promise: F1 0.929 (P 0.885, R 0.979) at $0.1766 per 1,000 messages, not counting the 6 earlier messages sent as context (292 / 294 still leave the device) or the closer (280 calls). Google's free tier may use prompts for product improvement and human review and the paid tier does not ([licensing_and_data_terms.md](docs/research/licensing_and_data_terms.md)), so Ora should gate on the device and send only flagged messages, masked, with less history, on the paid tier.

## 4. Errors

[ERROR_ANALYSIS.md](docs/ERROR_ANALYSIS.md) has up to 3 real examples per type. **Over closing:** 115 oracle (65 end to end) false closures for `ollama_fewshot`, 12 (11) for `gemini`. **Missed promises:** 42 for `ollama_fewshot` (32 firm, 7 tentative, 3 delegated), 2 for `gemini` (both firm). **Promises found where there are none:** 20 for `gemini`, mostly deadline moves and closures read as new promises, plus 1 sarcasm and 1 hedge.
## 5. Limitations

Synthetic data, one annotator, no agreement score. Gemini drafted the data and labels and is also the hosted model under test, so its recall (0.979) is likely inflated. Hard case subsets are small. The closer parser expects one closure, so it rejected Gemini's lists of two on `wa_g_107` and `wa_dm_072`. `qwen2.5:3b` is under the Qwen Research License (research and evaluation only), so it cannot ship as is; the Apache 2.0 `qwen3.5:2b` reaches extraction F1 0.783 ([local_sweep.md](results/local_sweep.md)).

## 6. With 4 more weeks

1. Week 1: test the category first prompt on fresh held out messages; run a non Gemini hosted model to measure the circularity.
2. Week 2: look for closures before extracting, so deadline moves stop becoming new promises; mark promises delegated when the owner is not the sender; allow several closures per message; parse trailing words in time phrases ("kal 3pm se pehle").
3. Week 3: replace keyword shortlisting (49 / 53 recall) with local embeddings, plus a small on device "closes nothing" filter against over closing.
4. Week 4: label consented real messages with two people (Cohen's kappa) and test the on device gate plus masked paid tier pipeline.
