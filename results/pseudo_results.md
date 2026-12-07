# Evaluation Results

Evaluated on 294 messages and 94 gold promises.

| Backend | Ext P | Ext R | Ext F1 | Strict F1 | Owner Acc | Counterparty Acc | Due Acc | Kind Acc | Tent F1 | Deleg F1 | Cancel F1 | Close Oracle F1 | Close E2E F1 | Med Lat (s) | p90 Lat (s) | Cost/1k ($) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gemini | 0.807 | 0.979 | 0.885 [0.84, 0.93] | 0.885 | 1.000 | 0.848 | 0.978 | 0.826 | 0.750 | 0.381 | 0.800 | 0.766 [0.66, 0.85] | 0.750 | 0.72 | 1.56 | $0.4883 |
| gemini_pseudo | 0.816 | 0.989 | 0.894 [0.85, 0.94] | 0.894 | 1.000 | 0.882 | 0.968 | 0.903 | 0.741 | 0.741 | 0.737 | 0.762 [0.65, 0.85] | 0.748 | 0.55 | 0.73 | $0.5072 |

## Closing

| Backend | Mode | P | R | F1 | TP | FP | FN | Checked | Closed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gemini | oracle | 0.759 | 0.774 | 0.766 | 41 | 13 | 12 | 280 | 54 |
| gemini | end to end | 0.765 | 0.736 | 0.750 | 39 | 12 | 14 | 280 | 51 |
| gemini_pseudo | oracle | 0.769 | 0.755 | 0.762 | 40 | 12 | 13 | 280 | 52 |
| gemini_pseudo | end to end | 0.741 | 0.755 | 0.748 | 40 | 14 | 13 | 285 | 54 |

## Paired differences

| Pair | Ext F1 Diff (95% CI) | Close Oracle F1 Diff (95% CI) |
| --- | --- | --- |
| gemini - gemini_pseudo | -0.010 [-0.05, +0.03] | +0.004 [-0.03, +0.05] |

## Per source

| Backend | Source | P | R | F1 | TP | FP | FN |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gemini | whatsapp_group | 0.766 | 0.973 | 0.857 | 36 | 11 | 1 |
| gemini | whatsapp_dm | 0.758 | 1.000 | 0.862 | 25 | 8 | 0 |
| gemini | email | 0.947 | 0.947 | 0.947 | 18 | 1 | 1 |
| gemini | call | 0.867 | 1.000 | 0.929 | 13 | 2 | 0 |
| gemini_pseudo | whatsapp_group | 0.800 | 0.973 | 0.878 | 36 | 9 | 1 |
| gemini_pseudo | whatsapp_dm | 0.758 | 1.000 | 0.862 | 25 | 8 | 0 |
| gemini_pseudo | email | 0.905 | 1.000 | 0.950 | 19 | 2 | 0 |
| gemini_pseudo | call | 0.867 | 1.000 | 0.929 | 13 | 2 | 0 |

## Hard negatives

| Category | Messages | gemini False Alarms | gemini_pseudo False Alarms |
| --- | --- | --- | --- |
| hedge_on_assigned_task | 1 | 1 | 1 |
| past_update | 1 | 0 | 0 |
| refusal | 2 | 0 | 0 |
| request_or_question | 13 | 0 | 2 |
| sarcasm | 13 | 1 | 3 |
| someone_should | 10 | 0 | 0 |

## Closing shortlist recall

Gold closures in shortlist: 49 / 53 (0.924).

Missed by shortlist: call_041 (P68, moved), wa_dm_051 (P42, cancelled), wa_g_073 (P20, cancelled), wa_g_084 (P15, moved)

## Confidence thresholds

| Backend | Threshold | Predicted | P | R | F1 |
| --- | --- | --- | --- | --- | --- |
| gemini | >= 0.5 | 108 | 0.852 | 0.979 | 0.911 |
| gemini | >= 0.7 | 108 | 0.852 | 0.979 | 0.911 |
| gemini | >= 0.9 | 108 | 0.852 | 0.979 | 0.911 |
| gemini_pseudo | >= 0.5 | 112 | 0.830 | 0.989 | 0.903 |
| gemini_pseudo | >= 0.7 | 109 | 0.853 | 0.989 | 0.916 |
| gemini_pseudo | >= 0.9 | 108 | 0.852 | 0.979 | 0.911 |

## Privacy cascade

| Gate Recall (Gold Msgs) | Flagged (sent for extraction) | Exposed (incl. 6 msg context) | Cascade P | Cascade R | Cascade F1 | Cost/1k ($) |
| --- | --- | --- | --- | --- | --- | --- |
| 91 / 91 (1.000) | 131 / 294 (0.446) | 292 / 294 (0.993) | 0.885 | 0.979 | 0.929 | $0.1766 |

## Latency

| Backend | Ext Med (s) | Ext p90 (s) | Ext Total (s) | Closer E2E Med (s) | Closer E2E Total (s) | Pipeline (s/msg) |
| --- | --- | --- | --- | --- | --- | --- |
| gemini | 0.7190 | 1.5620 | 271.76 | 0.6955 | 201.65 | 1.6102 |
| gemini_pseudo | 0.5470 | 0.7350 | 165.73 | 0.4840 | 157.39 | 1.0990 |
