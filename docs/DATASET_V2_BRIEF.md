# Dataset v2 brief (for the agy agent)

Do NOT run shell commands. Only read and write files. Python 3.11 project; keep code plain.

Read first: TASK.md, docs/LABELLING_GUIDE.md, docs/research/hinglish_chat_research.md (follow its "Rules for the generator"), data/messages.jsonl and data/labels.json (v1), src/dates.py, tests/test_dates.py, tests/test_evaluate.py.

## Why
v1 reads like textbook Hinglish: correct spelling, full sentences, one tidy promise per message. Real Indian startup chats are messier. v2 must be realistic enough that a native Hinglish speaker would believe it, and harder for the models.

## What to produce
Rewrite data/messages.jsonl and data/labels.json in place (same JSON formats as v1; same story, people and week Mon 30 Nov to Sat 5 Dec 2026, IST +05:30). Fictional people only.

Targets:
- About 250 messages: whatsapp_group about 95, whatsapp_dm about 65, email about 35, call about 60 turns covering at least 6 minutes.
- About 70 to 80 gold promises, about 45 closures (at least 12 cross source, at least 6 cancelled, at least 5 moved), about 30 not_promises.
- At least 8 examples of each hard case: tentative, someone should, delegated, sarcasm, cancelled, moved, question or request that is not a promise, closing without the word done.

Realism rules (in addition to the research file's rules):
- WhatsApp: many messages lowercase, no final punctuation, short forms (kl, kr, krunga, nhi, h, hu, pls, tmrw, eod), spelling of the same word varies between people and even for one person. Each person has a consistent style: Yash short and lowercase with "bhai"; Priya fuller sentences, Hinglish, emojis; Arjun mostly English with typos; Neha formal English even on WhatsApp; Rohan heavy Hindi, voice note mentions.
- Bursts: one thought split across 2 or 3 consecutive messages, sometimes the promise is only clear across them (label the promise on the message that contains the commitment words; put the context in the guide).
- Mix: "send kar dunga", "push kr diya", "review karke batata hu", "dekh leta hu", "ho jayega pakka", "kal subah tak", "shaam tak", "EOD tak", "aj raat", "parso", "monday ko".
- A few lines in Devanagari (at least 5), a few with only an emoji or "k" or "👍" as replies, a few "<Media omitted>" or "This message was deleted" lines, one forwarded message.
- Email: Indian business English ("PFA", "will revert by EOD", "kindly", "noted", "sure, will do", "do the needful"), replies quote little, some closing emails only have an attachment and one line.
- Call: real speech with fillers ("haan", "acha", "matlab", "uh", "you know"), interruptions, people talking over, a promise said then corrected a few turns later.
- Do not make every message a labelled case. At least 40 percent of messages are plain chatter with no promise and no closure.

Labelling: follow docs/LABELLING_GUIDE.md. Update the guide (keep it one page) with any new rule you need, for example: promise split across a burst, emoji only replies, Devanagari, "dekh leta hu" counts as tentative, "kar deta hu" counts as firm. source_span must be an exact substring of that message's text. due must follow the guide's resolution rules exactly; due_text is the exact time phrase used.

## Code changes
Extend src/dates.py so resolve_due handles every due_text you used (for example kl, aj, aaj, aj raat, kal subah, subah, shaam tak, EOD tak, monday ko, tmrw, tonite, parso, end of day). Add a unit test in tests/test_dates.py for each new phrase. Do not change function signatures anywhere.

## When finished
Write docs/DATASET_V2_NOTES.md: final counts per source, per kind, per hard case, per closure type, cross source closures, and the list of due_text phrases used. Keep it short.
