# Error Analysis

This document groups the mistakes made by the best local backend (`ollama_fewshot`, `qwen2.5:3b` with worked examples) and the hosted backend (`gemini`, `gemini-3.5-flash-lite` with emails, phones, and amounts masked) on the 294 message, 94 promise, 53 closure dataset. All counts come from [error_details.md](../results/error_details.md), [metrics.json](../results/metrics.json), and [results.md](../results/results.md). Examples use exact message text from [messages.jsonl](../data/messages.jsonl) and [error_details.md](../results/error_details.md).

## 1. Over closing (closing when the message closes nothing)

One line definition: The closer predicts `kept`, `cancelled`, or `moved` on a message that has no gold closure.

Counts:
* `ollama_fewshot`: 115 of 129 oracle false positives; 65 of 78 end to end false positives.
* `gemini`: 12 of 13 oracle false positives; 11 of 12 end to end false positives.

Examples:
1. `call_002` (call, Priya, `ollama_fewshot` oracle): `"Haan, loud and clear."`
   Model said: cancelled P34 (Priya: `"update the salary slip template"`).
   Label says: no closure.
2. `call_005` (call, Yash, `ollama_fewshot` oracle): `"Awesome, thanks Priya. Toh uh, let's do quick round-table for Friday launch."`
   Model said: moved P12 (Priya: `"review the investor numbers"`), new due `2026-12-04T23:59:00+05:30`.
   Label says: no closure.
3. `call_021` (call, Priya, `gemini` oracle): `"Please don't 😂 Anyway, API egress IP list email ke liye ready hai."`
   Model said: kept P51 (Priya: `"send static egress IP list for allowlisting"`).
   Label says: no closure.

What to try next: Add a calibrated no-closure gate before selecting a candidate so routine acknowledgments and "ready" status notes return `null` instead of closing a promise.

## 2. Missed promises (extraction false negatives)

One line definition: The extractor returns nothing (or an unmatched span) for a message that contains a gold promise in English, Hinglish, or Devanagari.

Counts:
* `ollama_fewshot`: 42 missed promises (32 firm, 7 tentative, 3 delegated; by source: 17 `whatsapp_group`, 12 `whatsapp_dm`, 9 `email`, 4 `call`).
* `gemini`: 2 missed promises (2 firm; by source: 1 `email`, 1 `whatsapp_group`).

Examples:
1. `em_004` (email, Priya, `ollama_fewshot`): `"Subject: Re: FinBridge Pilot Kickoff & Week Plan / Hi Meera, / I will share the webhook payload schema by end of day tomorrow. / Best, / Priya"`
   Model said: nothing.
   Label says: Priya to Meera: `"share webhook payload schema"` (firm, due `"by end of day tomorrow"`).
2. `wa_dm_023` (whatsapp_dm, Priya, `ollama_fewshot`): `"Yaar thak gayi hu, shayad kal subah try karungi 😅"`
   Model said: nothing.
   Label says: Priya to Yash: `"update the salary slip template"` (tentative, due `"kal subah"`).
3. `em_037` (email, Meera, `gemini` and `ollama_fewshot`): `"Subject: FinBridge Pilot Addendum / Hi Yash, / Thanks for the weekend support details. I will share the signed pilot addendum from our legal team. / Best, / Meera"`
   Model said: nothing.
   Label says: Meera to Yash: `"share signed pilot addendum"` (firm, no due date).

What to try next: Switch the local model to an Apache 2.0 model with official Hindi support such as `qwen3.5:2b`, and include an explicit zero-deadline commitment example in the prompt.

## 3. Promises extracted from non-promise messages (moves, closures, requests, and sarcasm)

One line definition: The extractor predicts a new promise on a message with no gold promise, most often turning a deadline move, completion update, client request, or sarcasm into a promise.

Counts:
* `ollama_fewshot`: 3 extraction false positives on messages without a gold promise (2 on unlabelled/closure messages, 1 hard negative `request_or_question` on `em_005`; 0 with confidence below 0.5).
* `gemini`: 20 extraction false positives on messages without a gold promise (18 on unlabelled/closure messages, 6 with confidence below 0.5; 1 hard negative `hedge_on_assigned_task` on `wa_g_039`; 1 hard negative `sarcasm` on `wa_g_110`).

Examples:
1. `call_053` (call, Arjun, `gemini`): `"backup cron check aaj EOD nhi ho payega, make that Friday EOW instead, terraform run pending h."`
   Model said: Arjun to group: `"verify the database backup cron"` (firm, due `"Friday EOW"`), confidence 0.95.
   Label says: no new promise (this message is a `moved` closure for P70).
2. `wa_g_110` (whatsapp_group, Arjun, `gemini`): `"zaroor, sunday raat ko poora billing engine scratch se likh dunga"`
   Model said: Arjun to group: `"poora billing engine scratch se likh dunga"` (firm, due `"sunday raat ko"`), confidence 0.95.
   Label says: not a promise (sarcasm, deadpan exaggerated claim).
3. `em_005` (email, Meera, `ollama_fewshot`): `"Subject: Onboarding Checklist & Test Account / Hi Yash and Rohan, / Kindly send the onboarding checklist and a sample invoice for Rs 45,000 so finance can whitelist the payout. Please do the needful. / Thanks, / Meera"`
   Model said: Meera to group: `"send the onboarding checklist and a sample invoice"` (tentative), confidence 0.9.
   Label says: not a promise (client request, no commitment).

What to try next: Pass currently open promises (or run closure detection first) so deadline shifts are treated as updates rather than new promises, and calibrate a confidence cutoff on a separate dev split.

## 4. Delegated promises mislabelled as firm or given the wrong owner

One line definition: A speaker commits another named person to a task, and the extractor marks `kind` as `firm` or `tentative`, assigns the speaker as `owner`, or misses the promise.

Counts:
* `ollama_fewshot`: `delegated` F1 0.435 (precision 0.8333, recall 0.2941); 3 delegated promises missed completely.
* `gemini`: `delegated` F1 0.381 (precision 1.0000, recall 0.2353); 0 delegated promises missed in extraction, with the recall loss coming from predicting `firm` instead of `delegated`.

Examples:
1. `wa_g_013` (whatsapp_group, Yash, `gemini`): `"rohan kl onboarding checklist meera ko bhej dega"`
   Model said: Rohan to Meera: `"send onboarding checklist"` (`firm`, due `"kl"`), confidence 0.95.
   Label says: Rohan to Meera: `"send the onboarding checklist to Meera"` (`delegated`, due `"kl"`).
2. `wa_g_017` (whatsapp_group, Rohan, `ollama_fewshot`): `"bhai main neha se bolta hu pricing slide update kr degi aj 5pm tak"`
   Model said: Rohan to Neha: `"update the pricing slide"` (`delegated`, due `"aj 5pm tak"`), confidence 0.95.
   Label says: Neha to Rohan: `"update the pricing slide"` (`delegated`, due `"aj 5pm tak"`).
3. `call_051` (call, Yash, `ollama_fewshot`): `"Arjun aaj 5pm tak staging latency numbers Priya ko de dega."`
   Model said: nothing.
   Label says: Arjun to Priya: `"share staging latency numbers with Priya"` (`delegated`, due `"aaj 5pm tak"`).

What to try next: Enforce `kind = "delegated"` whenever predicted `owner` differs from `msg.sender` (since Gemini owner accuracy is 1.000) and state in the prompt that `owner` is the assignee, not the speaker.

## 5. Extra or split promises on a message that has a gold promise

One line definition: The extractor emits a second promise or a non-matching Hinglish/English span on a message that already contains a gold promise.

Counts:
* `ollama_fewshot`: 0.
* `gemini`: 2 (`wa_dm_049`, `wa_g_097`).

Examples:
1. `wa_dm_049` (whatsapp_dm, Priya, `gemini`): `"Haan, main usse launch checklist le lungi. I'll send the QA signoff by Friday 2pm."`
   Model said: extracted both P41 and an extra promise, Priya to Yash: `"usse launch checklist le lungi"` (`firm`), confidence 0.95.
   Label says: only Priya to Yash: `"send the QA signoff"` (`firm`, due `"by Friday 2pm"`).
2. `wa_g_097` (whatsapp_group, Rohan, `gemini`): `"kal meera ke saath jo call hui thi, main rollout notes bhej dunga"`
   Model said: Rohan to group: `"bhej dunga rollout notes"` (`firm`, due `"kal"`), confidence 0.95.
   Label says: Rohan to group: `"send rollout notes"` (`firm`, no due date).

Only these 2 cases occurred. Until 7 Dec a third was listed here, `wa_g_046` for `ollama_fewshot` (`"हाँ भाई, कल सुबह तक सारा डेक डेटा चेक कर लूँगा"`): the scorer's tokenizer kept only Latin letters, so a Devanagari span could not match. With the tokenizer fixed it matches the gold promise (its kind is still wrong, `tentative` for `firm`), which moved `ollama_fewshot` extraction F1 from 0.685 to 0.698; no other backend changed.

What to try next: Normalize extracted `action` verbs to base English in the prompt.

## 6. Due date errors on matched promises

One line definition: On a matched promise, the extractor invents a deadline from background text or outputs a phrase with trailing words that `src/dates.py` returns as `None`.

Counts:
* `ollama_fewshot`: 1 wrong date on matched promises (`deadline invented where the label has none`).
* `gemini`: 2 wrong dates on matched promises (`time phrase not resolved by the date code`).

Examples:
1. `wa_g_097` (whatsapp_group, Rohan, `ollama_fewshot`): `"kal meera ke saath jo call hui thi, main rollout notes bhej dunga"`
   Model said: `"kal"` = `2026-12-06T23:59:00+05:30`.
   Label says: `"None"` = `None`.
2. `call_017` (call, Arjun, `gemini`): `"I'll update the Sentry alert threshold in 1 hour right after this call."`
   Model said: `"in 1 hour right after this call"` = `None`.
   Label says: `"in 1 hour"` = `2026-12-02T11:01:58+05:30`.
3. `wa_dm_008` (whatsapp_dm, Priya, `gemini`): `"Sure, main billing flow kal 3pm se pehle test kar lungi."`
   Model said: `"kal 3pm se pehle"` = `None`.
   Label says: `"kal 3pm"` = `2026-12-01T15:00:00+05:30`.

What to try next: Strip trailing Hinglish and English modifiers such as `se pehle` and `right after this call` in `src/dates.py`, and instruct the extractor to ignore time words in past-tense clauses.

## 7. Closing the wrong promise

One line definition: On a message that has a gold closure, the closer picks a different open `pid` from the candidate shortlist.

Counts:
* `ollama_fewshot`: 14 oracle false positives (`closed the wrong promise`); 13 end to end false positives (`closure on a message that has a gold closure (predicted promise did not match)`).
* `gemini`: 0 oracle false positives; 1 end to end false positive (`closure on a message that has a gold closure (predicted promise did not match)`).

Examples:
1. `em_002` (email, Yash, `ollama_fewshot` oracle): `"Subject: Re: FinBridge Pilot Kickoff & Week Plan / Hi Meera, / PFA the updated pitch deck. / Regards, / Yash"`
   Model said: cancelled P32 (Yash: `"check vendor payout sheet"`).
   Label says: kept P01 (Yash: `"send updated pitch deck for review"`).
2. `em_010` (email, Rohan, `ollama_fewshot` oracle): `"Subject: Re: Onboarding Checklist & Test Account / Please find attached the sample invoice for Rs 45,000."`
   Model said: cancelled P11 (Rohan: `"draft the investor metrics sheet"`).
   Label says: kept P09 (Rohan: `"send sample invoice"`).
3. `wa_g_084` (whatsapp_group, Yash, `gemini` end to end): `"works priya, retry worker optimization monday ko krte h"`
   Model said: moved `PRED_028` (a question extracted from `wa_g_081`), new due `2026-12-07T23:59:00+05:30`.
   Label says: moved P15 (Priya: `"optimize webhook retry worker"`), new due `2026-12-07T23:59:00+05:30`.

What to try next: Rank shortlist candidates by embedding similarity over `action` and attachment names, and prevent questions like `wa_g_081` from entering the predicted open-promise store.

## 8. Missed closures (including cross source closures and shortlist misses)

One line definition: The closer fails to detect a gold `kept`, `cancelled`, or `moved` closure, either because the shortlist misses it (4 of 53 gold closures) or the model returns nothing or the wrong closure.

Counts:
* `ollama_fewshot`: 42 oracle false negatives (28 `kept`, 7 `cancelled`, 7 `moved`; 20 cross source, 14 with another closure predicted on that message); 48 end to end false negatives (31 `kept`, 9 `moved`, 8 `cancelled`; 22 cross source).
* `gemini`: 12 oracle false negatives (6 `kept`, 4 `moved`, 2 `cancelled`; 4 cross source, 1 with another closure predicted on that message); 14 end to end false negatives (8 `kept`, 4 `moved`, 2 `cancelled`; 4 cross source).

Examples:
1. `call_041` (call, Yash, missed by shortlist in both backends): `"Haan chalega, Thursday ko bhej dena."`
   Model said: nothing (P68 was not in the 5-candidate shortlist).
   Label says: moved P68 (Rohan: `"send updated NDA PDF to Meera"`), new due `2026-12-03T23:59:00+05:30`.
2. `wa_dm_039` (whatsapp_dm, Yash, `ollama_fewshot` and `gemini` oracle): `"demo video abhi busy hu, kal tak shift krte h"`
   Model said: nothing.
   Label says: moved P67 (Yash: `"record a walkthrough video"`), new due `2026-12-03T23:59:00+05:30` (cross source).
3. `wa_g_021` (whatsapp_group, Yash, `gemini` oracle): `"rehne de bhai pricing slide, meera ne old rates approve kr diye"`
   Model said: nothing.
   Label says: cancelled P05 (Neha: `"update the pricing slide"`).

What to try next: Pass the previous 2 to 3 thread messages to the closer so short agreement replies like `call_041` carry the target topic, and add synonym matching (`"demo video"` to `"walkthrough video"`) to `shortlist_promises`.

## Known closer limits (two closures in one message and move vs cancel confusion)

Two remaining closure failure patterns occur on fewer than 3 messages in the dataset:
* Two closures in one message: `Closer._check_message` returns at most one closure per message, while 2 messages in the dataset close two promises each (`wa_g_107` closes P19 and P63; `wa_dm_072` closes P38 and P26). Both `gemini` and `ollama_fewshot` missed all 4 of those closures in oracle and end to end evaluation (4 of Gemini's 12 oracle false negatives). Changing the closer output from a single object to a list of closures removes this limit.
* Right promise, wrong type: On `wa_g_085` (`"aur staging api key rotation rehne de aaj, monday tak purani keys chalengi"`), `gemini` oracle picked the right promise P65 (`"rotate the staging API keys"`) but labelled it `moved` (`2026-12-07T23:59:00+05:30`) instead of `cancelled` (1 oracle false positive for `gemini`; 0 for `ollama_fewshot`). Clearer prompt contrast between dropping today's task (`rehne de aaj`) and moving a deadline would address this.

## The local model run history

The first local run used Ollama's plain JSON mode on the first 258 messages only ([jsonmode_258msgs_results.md](../results/archive/jsonmode_258msgs_results.md) and [format_probe.md](../results/archive/format_probe.md)). Extraction recall was `0.284` because most extraction answers were `{}`, and the closer, which could not answer `null` in plain JSON mode, closed something on `111` of `113` calls.

We replaced plain JSON mode with a JSON schema (`EXTRACTION_SCHEMA` and `CLOSURE_SCHEMA`) that allows an empty `"promises": []` list and `null` for `"pid"` and `"type"`. A probe (`scripts/probe_formats.py`, `qwen2.5:3b`, temperature 0) on 9 messages showed `5 of 9` correct promise/no-promise calls across free text (`[]`), plain JSON mode (`{}`), and JSON schema (`{"promises": []}`), returning empty on clear promises like `wa_g_010` (`"I will share the Figma link by tonight."`). Follow-up probes with the schema on a span with 6 gold closures still produced 17 closures in 19 calls zero shot and 13 closures in 15 calls few shot. Low recall and over closing come from the small model and prompt, not the output format.

Comparing the final zero shot local run (`ollama`) against the worked-example run (`ollama_fewshot`) across all 294 messages shows large extraction gains but persistent over closing:
* Extraction F1 rose from `0.417 [0.30, 0.52]` (`P 0.962`, `R 0.266`) to `0.698 [0.61, 0.78]` (`P 0.946`, `R 0.553`). The paired bootstrap difference `ollama` minus `ollama_fewshot` is `-0.282 [-0.39, -0.18]` for extraction F1 and `-0.059 [-0.12, -0.01]` for oracle closing F1.
* Delegated F1 rose from `0.000` to `0.435`, tentative F1 from `0.105` to `0.231`, and oracle closing F1 from `0.054 [0.01, 0.10]` to `0.114 [0.05, 0.18]` (end to end closing F1 from `0.021` to `0.073`).
* Over closing stayed high: `closed something when the message closes nothing` in oracle mode went from `106` (`ollama`) to `115` (`ollama_fewshot`), while median extraction latency changed from `6.77` s to `7.13` s (`8.2433` s/msg to `10.2292` s/msg end to end).
