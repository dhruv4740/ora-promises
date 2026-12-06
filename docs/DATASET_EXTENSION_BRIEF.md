# Dataset extension v2.1 (for the agy agent)

Do NOT run shell commands. Only read and edit files. Do not change, reorder or reformat any existing line in data/messages.jsonl, and do not change any existing promise, closure or not_promise in data/labels.json, except: adding the `category` field (step 4) and updating `final_status` of promises you close (step 1).

Why: the data has three generation artifacts a reviewer will notice. (1) 73 of 74 promises carry a time phrase, so we cannot test whether a model invents a due date. (2) Most sarcasm follows one template ("haan haan ... 🙄"). (3) Only one message has two promises and no message closes two promises.

1. Append about 36 new messages to the END of data/messages.jsonl, same JSON keys and style as the existing lines. Every new timestamp must be later than 2026-12-05T12:15:00+05:30 (the latest message in the file). Use only the existing threads: launch_group (whatsapp_group, ids wa_g_097 onward), yash_priya_dm (whatsapp_dm, ids wa_dm_067 onward), meera_pilot_email (email, ids em_037 onward). No new call messages. Same six people, each keeping the texting style described in docs/research/hinglish_chat_research.md and docs/DATASET_V2_NOTES.md. Story: Friday 5 Dec afternoon to Monday 7 Dec, launch wrap up. Roughly group 18, dm 12, email 6. Include:
   - 16 promises with NO time phrase (due_text null, due null), firm and delegated, mostly Hinglish ("haan main bhej dunga", "Rohan dekh lega", "will share the deck", "main handle kr lungi"). In 3 of them the message mentions a time that is NOT the deadline ("kal meeting mein baat hui thi, main notes bhej dunga"), so a model that grabs any time phrase is wrong.
   - 4 sarcasm cases that do NOT use "haan haan", "yeah sure", "totally", 🙄 or 😂. Dry or deadpan, Hinglish and English.
   - 2 refusals or declines ("is week main nahi kar paunga", "I can't take this one"), not promises.
   - 2 conditional promises ("agar Meera approve kare toh main kal push kr dunga"), kind tentative, due resolved from the phrase.
   - 2 messages that each contain two promises (two entries, different source_span).
   - 2 messages that each close two earlier promises at once (two closure entries with the same msg_id), at least one cross source.
   - 4 more closures (kept, cancelled, moved) of promises whose final_status is "open" in data/labels.json, 2 of them cross source. Update final_status of every promise you close.
   - About 6 noise messages (ok, 👍, lol, <Media omitted>, chit chat).

2. Label every new promise and closure in data/labels.json following docs/LABELLING_GUIDE.md: pid continuing after the highest existing pid, source_span an exact substring of the message text, due resolved with the guide's rules (IST, from that message's own timestamp). Add every new non promise hard case to not_promises.

3. Update docs/LABELLING_GUIDE.md (keep it about one page): rules for no time phrase (due null, never guess), a time mentioned that is not the deadline, conditional promises (tentative), refusals (not a promise), one message closing two promises (one closure entry each).

4. Add a `category` field to EVERY not_promise (existing and new), one of: someone_should, sarcasm, request_or_question, past_update, refusal, hedge_on_assigned_task, other. Base it on the existing `why` text.

5. Update docs/DATASET_V2_NOTES.md: new counts, and a short "v2.1 extension" section saying what was added and why (the three artifacts above).

Before finishing, re-read your additions and check: every source_span is an exact substring of its message; every new timestamp is after 2026-12-05T12:15:00+05:30; all ids and pids are unique; every closure comes after its promise.
