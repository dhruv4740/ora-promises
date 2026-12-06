# Due breakdown by phrase family

Gold due values were checked against `src/dates.py` by `scripts/validate_data.py`, so a wrong due on a matched promise means the model returned a different time phrase (or none).

| Family | Gold promises | Example phrases (up to 3) | ollama_fewshot due correct / matched | ollama_decide due correct / matched | gemini due correct / matched |
| --- | --- | --- | --- | --- | --- |
| no due date | 17 | (none) | 5 / 6 | 6 / 8 | 15 / 15 |
| in N minutes or hours | 5 | in 2 hrs, in 2 hours, in 30 mins | 4 / 4 | 5 / 5 | 4 / 5 |
| day after tomorrow (parso) | 2 | parso tak, parso | 0 / 0 | 0 / 1 | 2 / 2 |
| next week or next weekday | 6 | next week, by next Wednesday, next Monday tak | 3 / 3 | 5 / 5 | 6 / 6 |
| end of week, weekend or month | 3 | EOW tak, this weekend, by end of month | 1 / 1 | 1 / 1 | 3 / 3 |
| weekday | 14 | friday tk, thursday 4pm tak, monday ko | 11 / 11 | 11 / 12 | 14 / 14 |
| tomorrow (kal, kl, tmrw) | 23 | kl, kl 11am tk, kal tak | 11 / 11 | 19 / 21 | 22 / 23 |
| today or tonight (aaj, EOD) | 23 | tonite, by EOD, tonight | 16 / 16 | 20 / 21 | 23 / 23 |
| time of day only | 1 | subah tak | 0 / 0 | 1 / 1 | 1 / 1 |
| Total | 94 |  | 51 / 52 | 68 / 75 | 90 / 92 |

## Matched promises with wrong due

- `wa_g_097` | gold due_text: `(none)` | gold due: `(none)` | predicted due: `2026-12-06T23:59:00+05:30` | backend: `ollama_fewshot`
- `wa_g_013` | gold due_text: `kl` | gold due: `2026-12-01T23:59:00+05:30` | predicted due: `(none)` | backend: `ollama_decide`
- `wa_dm_035` | gold due_text: `parso` | gold due: `2026-12-04T23:59:00+05:30` | predicted due: `(none)` | backend: `ollama_decide`
- `call_033` | gold due_text: `aaj` | gold due: `2026-12-02T23:59:00+05:30` | predicted due: `(none)` | backend: `ollama_decide`
- `wa_g_098` | gold due_text: `(none)` | gold due: `(none)` | predicted due: `2026-12-11T16:00:00+05:30` | backend: `ollama_decide`
- `em_036` | gold due_text: `by Tuesday EOD` | gold due: `2026-12-08T18:00:00+05:30` | predicted due: `2026-12-05T18:00:00+05:30` | backend: `ollama_decide`
- `wa_g_097` | gold due_text: `(none)` | gold due: `(none)` | predicted due: `2026-12-06T23:59:00+05:30` | backend: `ollama_decide`
- `wa_g_035` | gold due_text: `kal tak` | gold due: `2026-12-02T23:59:00+05:30` | predicted due: `(none)` | backend: `ollama_decide`
- `call_017` | gold due_text: `in 1 hour` | gold due: `2026-12-02T11:01:58+05:30` | predicted due: `(none)` | backend: `gemini`
- `wa_dm_008` | gold due_text: `kal 3pm` | gold due: `2026-12-01T15:00:00+05:30` | predicted due: `(none)` | backend: `gemini`
