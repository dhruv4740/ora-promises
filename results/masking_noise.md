# Masking cost versus rerun noise (extraction)

`gemini` masks emails, phones and amounts; `gemini_noredact` does not. Both ran `gemini-3.5-flash-lite` at temperature 0. A prompt counts as changed when masking altered the message or any of its 6 context messages. A scored outcome is the message's (TP, FP, FN) counts.

Extraction F1: `gemini` 0.885, `gemini_noredact` 0.886. Paired bootstrap difference (`gemini` minus `gemini_noredact`, 1000 rounds, seed 7): -0.002 [-0.04, +0.03].

| Prompts | Messages | Raw output differs | Scored outcome differs |
| --- | --- | --- | --- |
| identical in both runs | 251 | 75 | 12 |
| changed by masking | 43 | 14 | 2 |

## Messages whose scored outcome differs

| Message | Prompts | gemini (TP, FP, FN) | gemini_noredact (TP, FP, FN) |
| --- | --- | --- | --- |
| wa_g_011 | identical in both runs | (0, 1, 0) | (0, 0, 0) |
| wa_g_024 | identical in both runs | (0, 1, 0) | (0, 0, 0) |
| wa_g_036 | identical in both runs | (0, 0, 0) | (0, 1, 0) |
| wa_g_071 | identical in both runs | (0, 0, 0) | (0, 1, 0) |
| wa_g_081 | identical in both runs | (0, 1, 0) | (0, 0, 0) |
| wa_dm_016 | identical in both runs | (0, 1, 0) | (0, 0, 0) |
| wa_dm_030 | identical in both runs | (0, 0, 0) | (0, 1, 0) |
| wa_dm_031 | identical in both runs | (0, 0, 0) | (0, 1, 0) |
| wa_dm_064 | identical in both runs | (0, 1, 0) | (0, 0, 0) |
| call_021 | identical in both runs | (0, 0, 0) | (0, 1, 0) |
| call_032 | identical in both runs | (0, 0, 0) | (0, 1, 0) |
| wa_g_099 | identical in both runs | (0, 0, 0) | (0, 1, 0) |
| em_006 | changed by masking | (0, 1, 0) | (0, 0, 0) |
| em_037 | changed by masking | (0, 0, 1) | (1, 0, 0) |
