# Evaluation Results

Evaluated on 294 messages and 94 gold promises.

| Backend | Ext P | Ext R | Ext F1 | Strict F1 | Owner Acc | Counterparty Acc | Due Acc | Kind Acc | Tent F1 | Deleg F1 | Cancel F1 | Close Oracle F1 | Close E2E F1 | Med Lat (s) | p90 Lat (s) | Cost/1k ($) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ollama | 0.962 | 0.266 | 0.417 [0.30, 0.52] | 0.400 | 0.960 | 0.720 | 0.880 | 0.560 | 0.105 | 0.000 | 0.062 | 0.054 [0.01, 0.10] | 0.021 | 6.77 | 8.69 | $0.0000 |
| ollama_fewshot | 0.927 | 0.543 | 0.685 [0.59, 0.77] | 0.631 | 0.922 | 0.529 | 0.980 | 0.686 | 0.231 | 0.435 | 0.080 | 0.114 [0.05, 0.18] | 0.059 | 7.13 | 12.63 | $0.0000 |
| gemini | 0.807 | 0.979 | 0.885 [0.84, 0.93] | 0.885 | 1.000 | 0.848 | 0.978 | 0.826 | 0.750 | 0.381 | 0.800 | 0.766 [0.66, 0.85] | 0.750 | 0.72 | 1.56 | $0.4883 |

## Closing

| Backend | Mode | P | R | F1 | TP | FP | FN | Checked | Closed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ollama | oracle | 0.038 | 0.094 | 0.054 | 5 | 126 | 48 | 133 | 131 |
| ollama | end to end | 0.024 | 0.019 | 0.021 | 1 | 41 | 52 | 45 | 42 |
| ollama_fewshot | oracle | 0.079 | 0.207 | 0.114 | 11 | 129 | 42 | 168 | 140 |
| ollama_fewshot | end to end | 0.048 | 0.075 | 0.059 | 4 | 79 | 49 | 95 | 83 |
| gemini | oracle | 0.759 | 0.774 | 0.766 | 41 | 13 | 12 | 280 | 54 |
| gemini | end to end | 0.765 | 0.736 | 0.750 | 39 | 12 | 14 | 280 | 51 |

## Paired differences

| Pair | Ext F1 Diff (95% CI) | Close Oracle F1 Diff (95% CI) |
| --- | --- | --- |
| gemini - ollama | +0.469 [+0.35, +0.60] | +0.711 [+0.60, +0.81] |
| gemini - ollama_fewshot | +0.200 [+0.11, +0.30] | +0.652 [+0.54, +0.75] |
| ollama - ollama_fewshot | -0.269 [-0.38, -0.17] | -0.059 [-0.12, -0.01] |

## Per source

| Backend | Source | P | R | F1 | TP | FP | FN |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ollama | whatsapp_group | 0.889 | 0.216 | 0.348 | 8 | 1 | 29 |
| ollama | whatsapp_dm | 1.000 | 0.240 | 0.387 | 6 | 0 | 19 |
| ollama | email | 1.000 | 0.368 | 0.538 | 7 | 0 | 12 |
| ollama | call | 1.000 | 0.308 | 0.471 | 4 | 0 | 9 |
| ollama_fewshot | whatsapp_group | 0.905 | 0.513 | 0.655 | 19 | 2 | 18 |
| ollama_fewshot | whatsapp_dm | 1.000 | 0.520 | 0.684 | 13 | 0 | 12 |
| ollama_fewshot | email | 0.909 | 0.526 | 0.667 | 10 | 1 | 9 |
| ollama_fewshot | call | 0.900 | 0.692 | 0.783 | 9 | 1 | 4 |
| gemini | whatsapp_group | 0.766 | 0.973 | 0.857 | 36 | 11 | 1 |
| gemini | whatsapp_dm | 0.758 | 1.000 | 0.862 | 25 | 8 | 0 |
| gemini | email | 0.947 | 0.947 | 0.947 | 18 | 1 | 1 |
| gemini | call | 0.867 | 1.000 | 0.929 | 13 | 2 | 0 |

## Hard negatives

| Category | Messages | ollama False Alarms | ollama_fewshot False Alarms | gemini False Alarms |
| --- | --- | --- | --- | --- |
| hedge_on_assigned_task | 1 | 0 | 0 | 1 |
| past_update | 1 | 0 | 0 | 0 |
| refusal | 2 | 0 | 0 | 0 |
| request_or_question | 13 | 0 | 1 | 0 |
| sarcasm | 13 | 0 | 0 | 1 |
| someone_should | 10 | 0 | 0 | 0 |

## Closing shortlist recall

Gold closures in shortlist: 49 / 53 (0.924).

Missed by shortlist: call_041 (P68, moved), wa_dm_051 (P42, cancelled), wa_g_073 (P20, cancelled), wa_g_084 (P15, moved)

## Confidence thresholds

| Backend | Threshold | Predicted | P | R | F1 |
| --- | --- | --- | --- | --- | --- |
| ollama | >= 0.5 | 26 | 0.962 | 0.266 | 0.417 |
| ollama | >= 0.7 | 26 | 0.962 | 0.266 | 0.417 |
| ollama | >= 0.9 | 26 | 0.962 | 0.266 | 0.417 |
| ollama_fewshot | >= 0.5 | 55 | 0.927 | 0.543 | 0.685 |
| ollama_fewshot | >= 0.7 | 55 | 0.927 | 0.543 | 0.685 |
| ollama_fewshot | >= 0.9 | 47 | 0.936 | 0.468 | 0.624 |
| gemini | >= 0.5 | 108 | 0.852 | 0.979 | 0.911 |
| gemini | >= 0.7 | 108 | 0.852 | 0.979 | 0.911 |
| gemini | >= 0.9 | 108 | 0.852 | 0.979 | 0.911 |

## Privacy cascade

| Gate Recall (Gold Msgs) | Flagged (sent for extraction) | Exposed (incl. 6 msg context) | Cascade P | Cascade R | Cascade F1 | Cost/1k ($) |
| --- | --- | --- | --- | --- | --- | --- |
| 91 / 91 (1.000) | 131 / 294 (0.446) | 292 / 294 (0.993) | 0.885 | 0.979 | 0.929 | $0.1766 |

## Latency

| Backend | Ext Med (s) | Ext p90 (s) | Ext Total (s) | Closer E2E Med (s) | Closer E2E Total (s) | Pipeline (s/msg) |
| --- | --- | --- | --- | --- | --- | --- |
| ollama | 6.7745 | 8.6923 | 2111.01 | 6.8614 | 312.51 | 8.2433 |
| ollama_fewshot | 7.1258 | 12.6268 | 2366.64 | 6.6576 | 640.75 | 10.2292 |
| gemini | 0.7190 | 1.5620 | 271.76 | 0.6955 | 201.65 | 1.6102 |
