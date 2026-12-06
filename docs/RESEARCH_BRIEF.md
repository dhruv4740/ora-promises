# Research task (for the agy agent)

Do NOT run shell commands. Use only web search / web reading and your file tools.
Write your findings to docs/research/hinglish_chat_research.md (create the folder). Plain English, short sentences, no dashes as punctuation. Cite a URL for every claim. Mark anything you could not verify.

Goal: we are making a synthetic but realistic dataset of Indian startup team chats (WhatsApp group, WhatsApp one to one, email, a call transcript) in Hinglish, to test promise (commitment) extraction. The current version reads like textbook Hinglish. We need it to read like real chats between Bengaluru startup people in their 20s.

Research and report:
1. Real Hinglish texting patterns: romanized spelling variants (kal / kl, kar / kr, hai / h / he, nahi / nhi / ni, bhej dunga / bhejta hu / bhej dunga bhai, theek / thik, karunga / krunga, ho jayega / ho jaega / hojayega), dropped vowels, lowercase, missing punctuation, English verbs with Hindi auxiliaries ("send kar dunga", "push kar diya", "review karke batata hu"), common fillers (yaar, bhai, bro, acha, haan, arre, matlab, chal, scene, pakka, done hai), emoji habits, message bursts (one thought split across 3 short messages), voice note mentions, forwarded and edited markers, "ok", "k", "👍" style closes.
2. Commitment expressions in Hindi and Hinglish: future tense forms (-unga / -ungi / -enge), "kar deta hu" (present used as near future), "dekh leta hu", "try karta hu", "pakka", "ho jayega", "kal tak", "aaj raat", "parso", "subah", "shaam tak", "EOD tak", hedges ("shayad", "dekhte hain", "koshish karunga"), refusals and sarcasm ("haan haan bilkul 🙄", "ho gaya bas"), delegation ("Rohan bhej dega", "main bol deta hu usko"), cancellation ("rehne de", "chhod do", "zarurat nahi").
3. Existing code mixed or commitment datasets and papers we can cite or learn from: for example LinCE, GLUECoS, PHINC, HinGE, any Hinglish dialogue corpora, and commitment / action item / promise detection work in email and meetings (for example Enron commitment work, Microsoft "commitments" in email, meeting action item detection, AMI corpus action items). For each: what it is, size, licence, URL, and what we can borrow (label scheme, hard cases, metrics).
4. How Indian startup email and standup calls actually read (Indian English phrasing like "will revert", "do the needful", "PFA", "kindly", "will update by EOD", "noted", "sure, will do").
5. A list of 40 short realistic example lines (invented, not copied from real people) covering the patterns above, each tagged with the pattern it shows.

Keep the file under about 4 pages. End with a section "Rules for the generator": 12 to 15 concrete rules a dataset writer must follow (for example "30 to 40 percent of WhatsApp messages are lowercase with no final punctuation").
