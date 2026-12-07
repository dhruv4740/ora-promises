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

Tried on 7 Dec: a category first closer (`ollama_decide_close`, [closer.py](../src/closer.py)) first asks what the new message does (kept, cancelled, moved, in progress, question, new promise or other) and names a promise only for the first three. On the same extraction answers as `ollama_decide`, in oracle mode `closed something when the message closes nothing` fell from 115 to 76 and missed `kept` closures from 28 to 24 (missed `cancelled` and `moved` stayed at 7 each), so oracle closing F1 went from 0.114 to 0.186 (paired +0.073 [+0.01, +0.15]). Gemini reaches 0.766, so the local closer still over closes. The prompt was written after reading these errors, so the gain is optimistic ([closer_experiment.md](../results/closer_experiment.md)).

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

What to try next: The category first prompt (`ollama_decide`, written after reading these errors) was tried and moved extraction F1 from `0.698` (`ollama_fewshot`) to `0.833` ([results.md](../results/results.md)); 17 of its 19 misses are still empty answers. The same prompt on the Apache 2.0 model `qwen3.5:2b` reached `0.783`, against `0.390` with the 8 examples alone ([local_sweep.md](../results/local_sweep.md)), so the category first step helped that model even more, and switching models alone does not close the gap. Still to try: a worked example of a promise with no deadline.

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
   Model said: Arjun to group: `"poora billing engine scratch se likh dunga"` (kind `sarcastic`, which the parser reads as `firm`; due `"sunday raat ko"`), confidence 0.95.
   Label says: not a promise (sarcasm, deadpan exaggerated claim).
3. `em_005` (email, Meera, `ollama_fewshot`): `"Subject: Onboarding Checklist & Test Account / Hi Yash and Rohan, / Kindly send the onboarding checklist and a sample invoice for Rs 45,000 so finance can whitelist the payout. Please do the needful. / Thanks, / Meera"`
   Model said: Meera to group: `"send the onboarding checklist and a sample invoice"` (tentative), confidence 0.9.
   Label says: not a promise (client request, no commitment).

What to try next: Pass currently open promises (or run closure detection first) so deadline shifts are treated as updates rather than new promises, and calibrate a confidence cutoff on a separate dev split. Gemini itself marked `wa_g_110` as `sarcastic`, so dropping items whose kind is outside the schema would remove that false alarm; it is the only such answer in the `gemini` caches.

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

Only these 2 cases occurred. Until 7 Dec a third was listed here, `wa_g_046` for `ollama_fewshot` (`"हाँ भाई, कल सुबह तक सारा डेक डेटा चेक कर लूँगा"`): the scorer's tokenizer kept only Latin letters, so a Devanagari span could not match. With the tokenizer fixed it matches the gold promise (its kind is still wrong, `tentative` for `firm`), which added one extraction match to `ollama_fewshot` (F1 0.685 to 0.698) and one to `ollama_decide` (0.822 to 0.833; `ollama_decide` was built after the fix, so 0.822 is its score under the old tokenizer), plus one end to end closing match to each; no other backend changed.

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
1. `call_041` (call, Yash, `gemini`, missed by the shortlist): `"Haan chalega, Thursday ko bhej dena."`
   Model said: nothing (P68 was not among the 5 candidates Gemini was shown; `ollama_fewshot` was shown only P68 and closed it correctly).
   Label says: moved P68 (Rohan: `"send updated NDA PDF to Meera"`), new due `2026-12-03T23:59:00+05:30`.
2. `wa_dm_039` (whatsapp_dm, Yash, `ollama_fewshot` and `gemini` oracle): `"demo video abhi busy hu, kal tak shift krte h"`
   Model said: `gemini` nothing; `ollama_fewshot` moved the wrong promise, P74 (Neha: `"finalize onboarding tooltips"`). P67 was not among the candidates either model was shown.
   Label says: moved P67 (Yash: `"record a walkthrough video"`), new due `2026-12-03T23:59:00+05:30` (cross source).
3. `wa_g_021` (whatsapp_group, Yash, `gemini` oracle): `"rehne de bhai pricing slide, meera ne old rates approve kr diye"`
   Model said: nothing.
   Label says: cancelled P05 (Neha: `"update the pricing slide"`).

What to try next: Pass the previous 2 to 3 thread messages to the closer so short agreement replies like `call_041` carry the target topic, and add synonym matching (`"demo video"` to `"walkthrough video"`) to `shortlist_promises`.

## Known closer limits (two closures in one message and move vs cancel confusion)

Two remaining closure failure patterns occur on fewer than 3 messages in the dataset:
* Two closures in one message: `Closer._check_message` returns at most one closure per message, while 2 messages in the dataset close two promises each (`wa_g_107` closes P19 and P63; `wa_dm_072` closes P38 and P26). Both `gemini` and `ollama_fewshot` missed all 4 of those closures in oracle and end to end evaluation (4 of Gemini's 12 oracle false negatives). In oracle mode Gemini in fact answered each of the two with a list of both right closures (`wa_g_107`: P19 and P63 kept; `wa_dm_072`: P38 and P26 kept), which `_parse_closure_json` in `src/closer.py` rejects because it expects one object. Changing the closer output from a single object to a list of closures removes this limit.
* Right promise, wrong type: On `wa_g_085` (`"aur staging api key rotation rehne de aaj, monday tak purani keys chalengi"`), `gemini` oracle picked the right promise P65 (`"rotate the staging API keys"`) but labelled it `moved` (`2026-12-07T23:59:00+05:30`) instead of `cancelled` (1 oracle false positive for `gemini`; 0 for `ollama_fewshot`). Clearer prompt contrast between dropping today's task (`rehne de aaj`) and moving a deadline would address this.

## The local model run history

The first local run used Ollama's plain JSON mode on the first 258 messages only ([jsonmode_258msgs_results.md](../results/archive/jsonmode_258msgs_results.md) and [format_probe.md](../results/archive/format_probe.md)). Extraction recall was `0.284` because most extraction answers were `{}`, and the closer, which could not answer `null` in plain JSON mode, closed something on `111` of `113` calls.

We replaced plain JSON mode with a JSON schema (`EXTRACTION_SCHEMA` and `CLOSURE_SCHEMA`) that allows an empty `"promises": []` list and `null` for `"pid"` and `"type"`. A probe (`scripts/probe_formats.py`, `qwen2.5:3b`, temperature 0) on 9 messages showed `5 of 9` correct promise/no-promise calls across free text (`[]`), plain JSON mode (`{}`), and JSON schema (`{"promises": []}`), returning empty on clear promises like `wa_g_010` (`"... I will share the Figma link by tonight."`). Follow-up probes with the schema on a span with 6 gold closures still produced 17 closures in 19 calls zero shot and 13 closures in 15 calls few shot. In the full `ollama_fewshot` run, all 42 missed promises were empty `{"promises": []}` answers.

Comparing the final zero shot local run (`ollama`) against the worked-example run (`ollama_fewshot`) across all 294 messages shows large extraction gains but persistent over closing:
* Extraction F1 rose from `0.417 [0.30, 0.52]` (`P 0.962`, `R 0.266`) to `0.698 [0.61, 0.78]` (`P 0.946`, `R 0.553`). The paired bootstrap difference `ollama` minus `ollama_fewshot` is `-0.282 [-0.39, -0.18]` for extraction F1 and `-0.059 [-0.12, -0.01]` for oracle closing F1.
* Delegated F1 rose from `0.000` to `0.435`, tentative F1 from `0.105` to `0.231`, and oracle closing F1 from `0.054 [0.01, 0.10]` to `0.114 [0.05, 0.18]` (end to end closing F1 from `0.021` to `0.073`).
* Over closing stayed high: `closed something when the message closes nothing` in oracle mode went from `106` (`ollama`) to `115` (`ollama_fewshot`), while median extraction latency changed from `6.77` s to `7.13` s (`8.2433` s/msg to `10.2292` s/msg end to end).

## Category first (ollama_decide, tuned on this set)

One line definition: The extractor uses `qwen2.5:3b` with worked examples and selects a message `category` before generating the promise list (`ollama_decide`); this prompt was written after reading errors on this evaluation set.

Counts:
* Extraction F1 `0.833 [0.77, 0.89]` (`P 0.872`, `R 0.798`, `strict F1 0.711`; `75` true positives, `11` false positives, `19` false negatives), `delegated` F1 `0.743`, `tentative` F1 `0.579`.
* False positives (`11`): `6` on messages with no promise, `3` `sarcasm`, `1` `hedge_on_assigned_task`, `1` extra or unmatched span on a gold promise message.
* False negatives (`19`): `16` firm, `2` delegated, `1` tentative (`10` `whatsapp_group`, `5` `email`, `4` `whatsapp_dm`, `0` `call`).
* Wrong due dates on matched promises (`7`): `3` dropped by the model, `2` invented where the label has none, `1` resolved to a different time, `1` not resolved by `src/dates.py`.

Recovered versus few shot:
1. `em_004` (email, Priya): `"Subject: Re: FinBridge Pilot Kickoff & Week Plan / Hi Meera, / I will share the webhook payload schema by end of day tomorrow. / Best, / Priya"`
   Model said: category `firm`, Priya to Meera: `"share the webhook payload schema"` (`firm`, due `"end of day tomorrow"` = `2026-12-01T18:00:00+05:30`), confidence `0.95` (`ollama_fewshot` said nothing).
   Label says: Priya to Meera: `"share webhook payload schema"` (`firm`, due `"by end of day tomorrow"` = `2026-12-01T18:00:00+05:30`).
2. `call_051` (call, Yash): `"Arjun aaj 5pm tak staging latency numbers Priya ko de dega."`
   Model said: category `delegated`, Arjun to Priya: `"delegated the staging latency numbers"` (`delegated`, due `"aaj 5pm"` = `2026-12-02T17:00:00+05:30`), confidence `0.9` (`ollama_fewshot` said nothing).
   Label says: Arjun to Priya: `"share staging latency numbers with Priya"` (`delegated`, due `"aaj 5pm tak"` = `2026-12-02T17:00:00+05:30`).
3. `call_058` (call, Neha): `"Yes, and I can try to refresh the error page illustrations by tomorrow if needed."`
   Model said: category `tentative`, Neha to group: `"refresh the error page illustrations"` (`tentative`, due `"tomorrow"` = `2026-12-03T23:59:00+05:30`), confidence `0.8` (`ollama_fewshot` said nothing).
   Label says: Neha to group: `"refresh error page illustrations"` (`tentative`, due `"by tomorrow"` = `2026-12-03T23:59:00+05:30`).

Note: `call_033` (`"Main aaj dekh leta hu if I can record a walkthrough video."`) was also recovered versus `ollama_fewshot`, as `tentative` (`"record a walkthrough video"`, confidence `0.8`), but with a wrong due (`"None"` instead of `"aaj"` = `2026-12-02T23:59:00+05:30`).

New false positives, sarcasm:
1. `wa_g_071` (whatsapp_group, Arjun): `"haan haan main hi linkedin bio, SEO aur press release sb aj raat likh dunga 😎"`
   Model said: category `tentative`, Arjun to group: `"write the LinkedIn bio, SEO, and press release"` (`tentative`, due `"aj raat"` = `2026-12-03T23:59:00+05:30`), confidence `0.8`.
   Label says: not a promise (`sarcasm`).
2. `call_020` (call, Arjun): `"Yeah sure, I'll totally rewrite the whole logging pipeline in Rust tonite 😂"`
   Model said: category `tentative`, Arjun to group: `"rewrite the whole logging pipeline"` (`tentative`, due `"tonite"` = `2026-12-02T23:59:00+05:30`), confidence `0.9`.
   Label says: not a promise (`sarcasm`).
3. `wa_g_110` (whatsapp_group, Arjun): `"zaroor, sunday raat ko poora billing engine scratch se likh dunga"`
   Model said: category `firm`, Arjun to group: `"write the billing engine"` (`firm`, due `"sunday raat ko"` = `None`), confidence `0.95`.
   Label says: not a promise (`sarcasm`, deadpan exaggerated claim).

Hedge read as a promise:
1. `wa_g_039` (whatsapp_group, Priya): `"Wait Rohan, my bandwidth is tight, main shaam tak dekh leti hu if I can take that."`
   Model said: category `tentative`, Priya to Rohan: `"take that"` (`tentative`, due `"shaam tak"` = `2026-12-01T19:00:00+05:30`), confidence `0.8`.
   Label says: not a promise (hedge on a task assigned to her in `wa_g_038`, already labelled as P12; label ambiguity with [LABELLING_GUIDE.md](LABELLING_GUIDE.md), which treats an uncertain `"dekh leta hu"` as `tentative`).

Closures or moves read as new promises:
1. `wa_g_027` (whatsapp_group, Priya): `"docker images cleanup chhod de arjun, new node provisioned h"`
   Model said: category `delegated`, Priya to Arjun: `"cleanup docker images"` (`delegated`), confidence `0.9`.
   Label says: no new promise (this message is a `cancelled` closure for P06).
2. `wa_g_078` (whatsapp_group, Rohan): `"investor metrics sheet drive pe daal di h, link pinned"`
   Model said: category `firm`, Rohan to Yash: `"send the investor metrics sheet"` (`firm`), confidence `0.95`.
   Label says: no new promise (this message is a `kept` closure for P11).
3. `call_041` (call, Yash): `"Haan chalega, Thursday ko bhej dena."`
   Model said: category `firm`, Yash to group: `"send"` (`firm`, due `"Thursday ko"` = `2026-12-03T23:59:00+05:30`), confidence `0.95`.
   Label says: no new promise (this message is a `moved` closure for P68, new due `2026-12-03T23:59:00+05:30`).

Span error:
1. `wa_g_051` (whatsapp_group, Priya): `"Main webhook retry worker parso tak optimize kar dungi."`
   Model said: category `tentative`, Priya to group: `"optimize the worker"` (`tentative`, `source_span` `"optimize kar dungi"`, no due), confidence `0.7`.
   Label says: Priya to group: `"optimize webhook retry worker"` (`firm`, `source_span` `"Main webhook retry worker parso tak optimize kar dungi"`, due `"parso tak"` = `2026-12-04T23:59:00+05:30`).

Lost versus few shot:
1. `em_033` (email, Arjun): `"Subject: Weekend Monitoring Coverage / Hi Meera, / I will monitor the weekend webhook queue and share a summary on Monday. / Regards, / Arjun"`
   Model said: category `no_commitment`, nothing.
   Label says: Arjun to Meera: `"monitor weekend webhook queue and share summary"` (`firm`, due `"on Monday"` = `2026-12-07T23:59:00+05:30`).
2. `wa_dm_054` (whatsapp_dm, Priya): `"Great, main bhi dekh leti hu if backup cron needs eyes."`
   Model said: category `request`, nothing.
   Label says: Priya to Yash: `"check if backup cron needs attention"` (`tentative`, no due date).
3. `wa_g_114` (whatsapp_group, Priya): `"Main post-mortem doc draft kar dungi aur Rohan client billing summary bhej dega."`
   Model said: category `delegated`, one combined promise, Priya to group: `"draft the post-mortem doc and send the client billing summary"` (`delegated`), confidence `0.9` (missed P85).
   Label says: two promises, Priya to group: `"draft post-mortem doc"` (`firm`) and Rohan to group: `"send client billing summary"` (`delegated`).

Wrong due dates:
1. `wa_g_013` (whatsapp_group, Yash): `"rohan kl onboarding checklist meera ko bhej dega"`
   Model said: `"None"` = `None`.
   Label says: `"kl"` = `2026-12-01T23:59:00+05:30`.
2. `wa_g_098` (whatsapp_group, Yash): `"friday 4pm ko jo spike aaya tha, arjun uska RCA doc share kar dega"`
   Model said: `"friday 4pm"` = `2026-12-11T16:00:00+05:30`.
   Label says: `"None"` = `None`.
3. `em_036` (email, Yash): `"Subject: Re: Weekend Support Contact / Sure, will do by Tuesday EOD."`
   Model said: `"EOD"` = `2026-12-05T18:00:00+05:30`.
   Label says: `"by Tuesday EOD"` = `2026-12-08T18:00:00+05:30`.

What to try next: measure this prompt on held out messages before tuning it further; run the closer before the extractor so closing and moved messages stop becoming new promises (5 of the 11 false positives); add worked examples of sarcasm with exaggerated scope (3 of 11); and split a sentence with two owners into two promises (`wa_g_114`).
