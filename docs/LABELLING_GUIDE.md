# Promise labelling guide

**Promise.** A message that commits a specific person, usually the speaker, to a future action, in English, Romanized Hinglish or Devanagari. Example: "kl subah tk bhej dunga" (owner Yash, action "send the pitch deck"). Spelling variants count the same (aj, kl, tk, tonite, me or mein).

**Fields.** `owner` is the person who will act. `counterparty` is who asked or benefits ("group" for the team). `action` is a short phrase starting with a base verb. `source_span` is the exact substring that states the commitment. `due_text` is the exact time phrase and `due` its ISO 8601 time in IST, both null when absent. `kind` is firm, tentative or delegated. `final_status` is done, open, cancelled or moved.

**Kinds.** Firm: no hedge, including future and immediate forms (karunga, bhej dungi, kar deta hu, bhejta hu), assurances (pakka, ho jayega) and email acceptances ("Noted, will revert by EOD"). Tentative: hedged ("I'll try", shayad, koshish karunga, dekhte hain, an uncertain "dekh leta hu") or conditional ("agar Meera sign-off de toh"). Delegated: the speaker commits another named person ("Rohan will upload", "main Neha se bolta hoon"); the owner is the person doing the task.

**Not a promise.** No owner ("Someone should clean the logs", "koi dekh lena"). Requests and questions ("deploy ho jayega aaj?"); a reply that commits to doing it is a promise. Sarcasm and jokes ("Haan haan, I'll rewrite the backend before lunch 🙄"). Refusals ("is week main nahi kar paunga"). Past updates and noise ("Fixed the login bug", "working on it", `<Media omitted>`, "ok", "👍").

**Due time.** Resolve from the message timestamp in IST. With no stated deadline, `due_text` and `due` are null; never guess one. Ignore time phrases about past events ("kal call mein jo points aaye the" sets no due). A clock time ("kl 4pm") sets that time on that day. Otherwise:

| Phrase | Resolves to |
| --- | --- |
| aaj, today, aaj raat, tonight, आज, आज रात | same day 23:59 |
| kal, tmrw, tomorrow, कल | next day 23:59 |
| subah, subah tak, सुबह | same day 12:00 if sent before 10:00, else next day 12:00; kal subah is next day 12:00 |
| shaam, shaam tak, शाम | same day 19:00, or the stated day ("kal shaam") |
| parso, day after tomorrow, परसों | two days later 23:59 |
| EOD, EOD tak, end of day | same day 18:00, or the stated day ("tomorrow EOD") |
| EOW | Friday of this week 18:00 (same day 18:00 if sent on Saturday) |
| in N minutes, hours or days ("10 min me") | timestamp plus N units |
| by or before a weekday, "monday ko" | the coming weekday 23:59 (18:00 with EOD, or the clock time) |
| next weekday; next week; this weekend; end of month | that weekday next week; next Monday; this Sunday; last day of the month; all 23:59 |

**Closures.** Link a later message, from any source or thread, to an earlier open promise. Kept: evidence it is done ("sent!", "bhej diya", "PFA", "call ho gya", "check inbox", or the promised attachment). Cancelled: the commitment is dropped ("Scrap that", "rehne de", "zarurat nahi"). Moved: a new deadline proposed and accepted ("Can I send it Monday instead?" then "👍"), or announced by the owner; set `new_due` to the resolved new time.

**Edge cases.** Two actions in one message: one promise each, with its own `source_span`. One message closing two promises: one closure each. A thought split over several messages: label the one with the commitment words. Ties go to the earliest matching open promise. Progress updates ("checking", "working on it") close nothing.
