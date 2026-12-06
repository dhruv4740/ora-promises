# Dataset v2 Notes

## Message Counts (Total: 258)
- `whatsapp_group`: 96 (`wa_g_001`–`wa_g_096`)
- `whatsapp_dm`: 66 (`wa_dm_001`–`wa_dm_066`)
- `email`: 36 (`em_001`–`em_036`)
- `call`: 60 (`call_001`–`call_060`, `10:00:00` to `10:07:35`, 455 seconds / 7m35s)
- Plain chatter / noise (no promise, no closure, not in `not_promises`): 106 messages (41.1%); messages with neither promise nor closure: 140 (54.3%).
- Realism features: 7 Devanagari lines (`wa_g_046`, `wa_g_049`, `wa_g_057`, `wa_g_062`, `wa_g_096`, `wa_dm_026`, `wa_dm_057`), 6 emoji/terse-only replies, 3 `<Media omitted>`, 2 `This message was deleted`, 1 `[Forwarded]` notice, 1 `[edited]` tag, multi-message bursts, voice note mentions, and call interruptions + self-corrections.

## Promise Counts (Total: 74)
- By source: `whatsapp_group`: 27, `whatsapp_dm`: 20, `email`: 14, `call`: 13
- By kind: `firm`: 53, `tentative`: 10, `delegated`: 11
- By `final_status`: `done`: 27, `open`: 29, `cancelled`: 9, `moved`: 9

## Hard Cases (`>= 8` each)
- `tentative`: 10 (`P08`, `P10`, `P24`, `P34`, `P42`, `P44`, `P47`, `P59`, `P67`, `P75`)
- `delegated`: 11 (`P04`, `P05`, `P12`, `P16`, `P20`, `P31`, `P48`, `P54`, `P66`, `P71`, `P74`)
- `someone should` (`not_promises`): 10 (`wa_g_003`, `wa_g_015`, `wa_g_037`, `wa_g_058`, `wa_g_070`, `wa_g_087`, `wa_dm_040`, `em_012`, `call_009`, `call_036`)
- `sarcasm` (`not_promises`): 9 (`wa_g_016`, `wa_g_071`, `wa_g_074`, `wa_g_088`, `wa_dm_041`, `wa_dm_047`, `wa_dm_056`, `call_020`, `call_046`)
- `question or request` (`not_promises`): 13 (`wa_g_004`, `wa_g_008`, `wa_g_034`, `wa_g_052`, `wa_g_065`, `wa_dm_004`, `wa_dm_007`, `wa_dm_019`, `wa_dm_031`, `em_001`, `em_005`, `em_009`, `em_030`)
- `cancelled`: 9 (`P05`, `P06`, `P10`, `P20`, `P34`, `P36`, `P42`, `P56`, `P65`)
- `moved`: 9 (`P07`, `P15`, `P32`, `P39`, `P50`, `P67`, `P68`, `P70`, `P73`)
- `closing without the word done`: 27 (all 27 `kept` closures avoid `"done"`)
- Total `not_promises`: 34 (10 someone should, 9 sarcasm, 13 question/request, 1 past update, 1 hedge on delegated task)

## Closure Counts (Total: 45)
- `kept`: 27
- `cancelled`: 9
- `moved`: 9
- **Cross-source closures (18)**:
  - `whatsapp_group -> email`: `P01` (`em_002`), `P04` (`em_006`), `P09` (`em_010`), `P16` (`em_021`), `P22` (`em_027`)
  - `whatsapp_group -> call`: `P08` (`call_014`), `P10` (`call_030`, cancelled)
  - `whatsapp_dm -> email`: `P33` (`em_011`), `P36` (`em_014`, cancelled)
  - `whatsapp_dm -> call`: `P37` (`call_004`)
  - `email -> whatsapp_group`: `P50` (`wa_g_040`, moved), `P57` (`wa_g_089`)
  - `call -> whatsapp_group`: `P64` (`wa_g_063`), `P65` (`wa_g_085`, cancelled), `P66` (`wa_g_068`), `P73` (`wa_g_086`, moved), `P74` (`wa_g_069`)
  - `call -> whatsapp_dm`: `P67` (`wa_dm_039`, moved)

## `due_text` Phrases Used
`aaj`, `aaj 5pm tak`, `aaj EOD tak`, `aaj raat`, `aaj raat 10pm`, `aaj shaam tak`, `aj`, `aj 5pm tak`, `before Friday`, `by end of day tomorrow`, `by end of month`, `by EOD`, `by Friday`, `by Friday 2pm`, `by next Wednesday`, `by Thursday 3pm`, `by Thursday 6pm`, `by today EOD`, `by tomorrow`, `by tomorrow EOD`, `by Tuesday EOD`, `end of day tak`, `EOD tak`, `EOW tak`, `Friday EOD tak`, `friday tk`, `in 1 hour`, `in 2 hours`, `in 2 hrs`, `in 30 mins`, `kal 3pm`, `kal 4pm tak`, `kal subah`, `kal tak`, `kl`, `kl 11am tk`, `kl subah`, `10 min me`, `monday ko`, `next Monday`, `next Monday tak`, `next week`, `on Monday`, `parso`, `parso tak`, `subah tak`, `this weekend`, `Thursday EOD tak`, `thursday 4pm tak`, `tmrw`, `tonight`, `tonite`, `tomorrow at 3:30pm`, `आज शाम तक`, `कल सुबह तक` (plus `null` on `P44`).

## Review log
- Fixed `wa_g_010` style to `"I will share the Figma link by tonight."` and updated `P03` `source_span` and `due_text`.
- Fixed `call_041` phrasing to `"Haan chalega, Thursday ko bhej dena."` (keeping the `P68` `moved` closure).
- Updated `subah` (12:00) and `shaam` (19:00) deadline rules in `docs/LABELLING_GUIDE.md`, `src/dates.py`, `tests/test_dates.py`, and `data/labels.json`.
- Removed `P13` (`wa_g_039`) from promises, added `wa_g_039` to `not_promises` as a hedge on `P12` (`wa_g_038`), and updated dataset counts.
