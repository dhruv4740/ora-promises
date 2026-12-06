# Local model output format probe (6 Dec 2026, qwen2.5:3b, temperature 0)

Why: the first local run (jsonmode_258msgs_results.md) used Ollama's plain JSON mode and got extraction recall 0.284. Most answers were "{}". Was the format to blame?

Script: scripts/probe_formats.py. Same zero shot extraction prompts, nine messages: four with a gold promise (wa_g_010, wa_g_017, wa_g_018, wa_g_019) and five without (wa_g_003, wa_g_004, wa_g_008, wa_dm_020, em_010).

| Output constraint | Correct promise / no promise call | Answer on the four promise messages |
| --- | --- | --- |
| none (free text) | 5 of 9 | `[]` on all four |
| JSON mode | 5 of 9 | `{}` on all four |
| JSON schema | 5 of 9 | `{"promises": []}` on all four |

Result: the format was not the cause. The model says there is no promise even with no constraint, for example on wa_g_010 ("I will share the Figma link by tonight.").

Follow-up probes with the schema (scratch script, gold promises as the open list, messages up to the sixth gold closure, 6 gold closures in that span):
- Zero shot closer: 19 calls, 17 closures predicted.
- Few shot closer: 15 calls, 13 closures predicted.
- Few shot extractor on the same nine messages: 7 of 9 correct (found wa_g_010 and wa_g_017, still missed wa_g_018 and wa_g_019).

Over closing is a model behaviour, not only a JSON mode artifact: in JSON mode the closer cannot answer null, but with a schema that allows null it still closed something on most calls.
