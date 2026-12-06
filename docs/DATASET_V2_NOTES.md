# Dataset v2 Notes (updated for v2.1)

## Message Counts (Total: 294)
- `whatsapp_group`: 114 (`wa_g_001`–`wa_g_114`)
- `whatsapp_dm`: 78 (`wa_dm_001`–`wa_dm_078`)
- `email`: 42 (`em_001`–`em_042`)
- `call`: 60 (`call_001`–`call_060`, `10:00:00` to `10:07:35`, 455 seconds / 7m35s)
- Plain chatter / noise (no promise, no closure, not in `not_promises`): 112 messages (38.1%); messages with neither promise nor closure: 152 (51.7%).
- Realism features: 7 Devanagari lines (`wa_g_046`, `wa_g_049`, `wa_g_057`, `wa_g_062`, `wa_g_096`, `wa_dm_026`, `wa_dm_057`), 9 emoji/terse-only replies, 4 `<Media omitted>`, 2 `This message was deleted`, 1 `[Forwarded]` notice, 1 `[edited]` tag, multi-message bursts, voice note mentions, and call interruptions + self-corrections.

## Promise Counts (Total: 94)
- By source: `whatsapp_group`: 37, `whatsapp_dm`: 25, `email`: 19, `call`: 13
- By kind: `firm`: 65, `tentative`: 12, `delegated`: 17
- By `final_status`: `done`: 33, `open`: 41, `cancelled`: 10, `moved`: 10

## Hard Cases (`>= 8` each, plus v2.1 additions)
- `no due date` (`due: null`): 17 (`P44`, `P76`–`P79`, `P81`–`P91`, `P93`, including 3 with non-deadline time mentions in `wa_g_097`, `wa_g_098`, `wa_dm_067`)
- `tentative`: 12 (`P08`, `P10`, `P24`, `P34`, `P42`, `P44`, `P47`, `P59`, `P67`, `P75`, `P80`, `P92`, including 2 conditional promises)
- `delegated`: 17 (`P04`, `P05`, `P12`, `P16`, `P20`, `P31`, `P48`, `P54`, `P66`, `P71`, `P74`, `P77`, `P82`, `P85`, `P87`, `P90`, `P95`)
- `someone_should` (`not_promises`): 10 (`wa_g_003`, `wa_g_015`, `wa_g_037`, `wa_g_058`, `wa_g_070`, `wa_g_087`, `wa_dm_040`, `em_012`, `call_009`, `call_036`)
- `sarcasm` (`not_promises`): 13 (`wa_g_016`, `wa_g_071`, `wa_g_074`, `wa_g_088`, `wa_g_104`, `wa_g_110`, `wa_dm_041`, `wa_dm_047`, `wa_dm_056`, `wa_dm_070`, `wa_dm_075`, `call_020`, `call_046`)
- `request_or_question` (`not_promises`): 13 (`wa_g_004`, `wa_g_008`, `wa_g_034`, `wa_g_052`, `wa_g_065`, `wa_dm_004`, `wa_dm_007`, `wa_dm_019`, `wa_dm_031`, `em_001`, `em_005`, `em_009`, `em_030`)
- `refusal` (`not_promises`): 2 (`wa_g_109`, `wa_dm_076`)
- `cancelled`: 10 (`P05`, `P06`, `P10`, `P20`, `P34`, `P36`, `P42`, `P56`, `P65`, `P75`)
- `moved`: 10 (`P07`, `P15`, `P32`, `P39`, `P47`, `P50`, `P67`, `P68`, `P70`, `P73`)
- `closing without the word done`: 33 (all 33 `kept` closures avoid `"done"`)
- Total `not_promises`: 40 (10 `someone_should`, 13 `sarcasm`, 13 `request_or_question`, 2 `refusal`, 1 `past_update`, 1 `hedge_on_assigned_task`)

## Closure Counts (Total: 53)
- `kept`: 33
- `cancelled`: 10
- `moved`: 10
- **Cross-source closures (22)**:
  - `whatsapp_group -> email`: `P01` (`em_002`), `P04` (`em_006`), `P09` (`em_010`), `P16` (`em_021`), `P22` (`em_027`)
  - `whatsapp_group -> whatsapp_dm`: `P26` (`wa_dm_072`)
  - `whatsapp_group -> call`: `P08` (`call_014`), `P10` (`call_030`, cancelled)
  - `whatsapp_dm -> whatsapp_group`: `P48` (`wa_g_099`)
  - `whatsapp_dm -> email`: `P33` (`em_011`), `P36` (`em_014`, cancelled)
  - `whatsapp_dm -> call`: `P37` (`call_004`)
  - `email -> whatsapp_group`: `P50` (`wa_g_040`, moved), `P57` (`wa_g_089`)
  - `call -> whatsapp_group`: `P63` (`wa_g_107`), `P64` (`wa_g_063`), `P65` (`wa_g_085`, cancelled), `P66` (`wa_g_068`), `P73` (`wa_g_086`, moved), `P74` (`wa_g_069`), `P75` (`wa_g_101`, cancelled)
  - `call -> whatsapp_dm`: `P67` (`wa_dm_039`, moved)

## `due_text` Phrases Used
`aaj`, `aaj 5pm tak`, `aaj EOD tak`, `aaj raat`, `aaj raat 10pm`, `aaj shaam tak`, `aj`, `aj 5pm tak`, `before Friday`, `by end of day tomorrow`, `by end of month`, `by EOD`, `by Friday`, `by Friday 2pm`, `by next Wednesday`, `by Thursday 3pm`, `by Thursday 6pm`, `by today EOD`, `by tomorrow`, `by tomorrow EOD`, `by Tuesday EOD`, `by Wednesday`, `end of day tak`, `EOD tak`, `EOW tak`, `Friday EOD tak`, `friday tk`, `in 1 hour`, `in 2 hours`, `in 2 hrs`, `in 30 mins`, `kal 3pm`, `kal 4pm tak`, `kal shaam tak`, `kal subah`, `kal tak`, `kl`, `kl 11am tk`, `kl subah`, `10 min me`, `monday ko`, `next Monday`, `next Monday tak`, `next week`, `on Monday`, `parso`, `parso tak`, `subah tak`, `this weekend`, `Thursday EOD tak`, `thursday 4pm tak`, `tmrw`, `tonight`, `tonite`, `tomorrow at 3:30pm`, `आज शाम तक`, `कल सुबह तक` (plus `null` on `P44`, `P76`–`P79`, `P81`–`P91`, `P93`).

## Review log
- Fixed `wa_g_010` style to `"I will share the Figma link by tonight."` and updated `P03` `source_span` and `due_text`.
- Fixed `call_041` phrasing to `"Haan chalega, Thursday ko bhej dena."` (keeping the `P68` `moved` closure).
- Updated `subah` (12:00) and `shaam` (19:00) deadline rules in `docs/LABELLING_GUIDE.md`, `src/dates.py`, `tests/test_dates.py`, and `data/labels.json`.
- Removed `P13` (`wa_g_039`) from promises, added `wa_g_039` to `not_promises` as a hedge on `P12` (`wa_g_038`), and updated dataset counts.

## v2.1 extension
Appended 36 post-launch wrap-up messages (`wa_g_097`–`wa_g_114`, `wa_dm_067`–`wa_dm_078`, `em_037`–`em_042`) spanning 5–7 Dec 2026, adding 20 promises (`P76`–`P95`), 8 closures (including 4 cross-source), and 6 `not_promises` (plus `category` labels across all 40 `not_promises`). This addresses three v2 generation artifacts:
1. **Missing no-deadline coverage**: 73 of 74 v2 promises carried a time phrase, making it impossible to test whether a model hallucinates due dates; v2.1 adds 16 promises with `due: null` / `due_text: null` (including 3 that mention a non-deadline past/context time).
2. **Templated sarcasm**: v2 sarcasm relied heavily on `"haan haan ... 🙄"`; v2.1 adds 4 dry/deadpan Hinglish and English sarcasm cases without `"haan haan"`, `"yeah sure"`, `"totally"`, `🙄`, or `😂`, plus 2 explicit refusals and 2 conditional (`tentative`) promises.
3. **Single-item messages**: v2 had only one 2-promise message and zero 2-closure messages; v2.1 adds 2 messages containing two promises each (`wa_g_114`, `em_042`) and 2 messages closing two earlier promises at once (`wa_g_107`, `wa_dm_072`).
