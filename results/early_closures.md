# Early closures (oracle closing run)

A gold closure is removed early when a predicted kept or cancelled closure for the same promise came at a strictly earlier message than the real closing message.

| Backend | Oracle closer calls | Predicted closures | Matching gold | Removed early |
|---|---|---|---|---|
| ollama | 133 | 131 | 5 | 44 / 53 |
| ollama_fewshot | 168 | 140 | 11 | 42 / 53 |
| gemini | 280 | 54 | 41 | 3 / 53 |

## Examples

- ollama: gold P02, early wa_dm_005 (kept) "Haan, main security section aaj EOD tak bhar dungi.", real closing wa_g_020
- ollama: gold P29, early wa_dm_008 (kept) "Sure, main billing flow kal 3pm se pehle test kar lungi.", real closing wa_dm_012
- ollama: gold P01, early wa_g_012 (cancelled) "rohan", real closing em_002
- ollama_fewshot: gold P02, early wa_dm_005 (kept) "Haan, main security section aaj EOD tak bhar dungi.", real closing wa_g_020
- ollama_fewshot: gold P29, early wa_g_015 (cancelled) "Prolly the cron job yaar. Someone should restart that worker.", real closing wa_dm_012
- ollama_fewshot: gold P01, early wa_g_013 (cancelled) "rohan kl onboarding checklist meera ko bhej dega", real closing em_002
- gemini: gold P51, early call_021 (kept) "Please don't 😂 Anyway, API egress IP list email ke liye ready hai.", real closing em_015
- gemini: gold P67, early call_060 (cancelled) "Nahi abhi nahi, launch ke baad. Chalo back to work!", real closing wa_dm_039
- gemini: gold P39, early wa_dm_046 (kept) "Saved! Alert notifications on hain.", real closing wa_dm_052
