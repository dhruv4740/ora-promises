# Hinglish Startup Chat and Commitment Research

This report gathers verified findings on Hinglish texting, commitment phrasing, Indian startup English, and relevant NLP datasets. Items that could not be confirmed from primary sources are marked explicitly.

## 1. Real Hinglish Texting Patterns

Romanized Hindi lacks a single standard spelling, so mobile chat writers spell words by sound and speed ([hinglishNorm, ACL Anthology](https://aclanthology.org/2020.coling-industry.13/)).

* **Dropped vowels and short forms:** Writers drop medial and short vowels that fluent readers infer from context. Common examples in chat normalization data include `yr` for `yaar`, `mjhe` for `mujhe`, `kl` for `kal`, `kr` for `kar`, `nhi` or `ni` for `nahi`, `h` or `he` for `hai`, and `thik` for `theek` ([ACL Anthology code switching study](https://aclanthology.org/2020.coling-industry.13/)). Long vowels and double consonants also vary, such as `kam` for `kaam` and `izat` for `izzat` (observed in ACL code switching literature; exact primary paper URL beyond `hinglishNorm` not verified).
* **Lowercase and missing punctuation:** Rapid mobile typing on WhatsApp favors all lowercase text without periods or commas ([hinglishNorm, ACL Anthology](https://aclanthology.org/2020.coling-industry.13/)).
* **English verbs with Hindi auxiliaries:** Hinglish uses light verb constructions that pair an English verb stem with a Hindi helper verb, most often `karna` ([Choudhary et al., EACL 2026 Findings](https://aclanthology.org/2026.findings-eacl.291/)). Examples include `send kar dunga`, `push kar diya`, and `review karke batata hu`.
* **Common fillers and Bengaluru startup slang:** Casual team chats rely on Hindi discourse fillers like `yaar`, `bhai`, `bro`, `acha`, `haan`, `arre`, `matlab`, and `chal`. Bengaluru startup teams mix these with local workplace slang: `scene` (situation or blocker), `sorted` (resolved), `ping` (message on Slack or WhatsApp), and `pakka` (confirmed). Direct academic URL for Bengaluru startup slang frequencies could not be verified.
* **Message bursts:** Instead of single multi sentence paragraphs, Indian WhatsApp users often split one thought across several consecutive short messages. Exact quantitative burst rates in Bengaluru startup chats could not be verified from public corpora.
* **Emojis and short closes:** Emojis soften blunt text and mark sarcasm or warmth in Indian WhatsApp chats. Short closes such as `ok`, `k`, and `👍` end threads quickly. Exact emoji frequency statistics for startup teams could not be verified.
* **Voice notes, edited tags, and forwarded markers:** WhatsApp lets users edit a text message within 15 minutes, which adds an `edited` tag next to the timestamp without showing edit history ([WhatsApp Help Center](https://faq.whatsapp.com/1118671816155998)). Messages passed along show `Forwarded`, and messages forwarded through five or more chats show `Forwarded many times` ([WhatsApp Help Center](https://faq.whatsapp.com/1118671816155998)). Voice notes are heavily used in India to skip typing friction and are often played at 1.5x or 2x speed (direct primary report URL could not be verified).

## 2. Commitment Expressions in Hindi and Hinglish

* **Future tense forms:** First person singular (`unga`, `ungi`) and plural (`enge`) suffixes mark direct promises, as in `karunga`, `bhejungi`, and `dekhenge` ([Hindustani verbs, Wikipedia](https://en.wikipedia.org/wiki/Hindustani_verbs)).
* **Present tense used for immediate future:** Speakers routinely use the simple present (`ta hu`, `ti hu`) with `abhi` or `bas` for immediate commitments, such as `kar deta hu` or `bhejta hu` ([Hindustani verbs, Wikipedia](https://en.wikipedia.org/wiki/Hindustani_verbs)).
* **Vector verbs `dena` and `lena`:** Hindi compound verbs pair a root with a vector verb ([Hindustani verbs, Wikipedia](https://en.wikipedia.org/wiki/Hindustani_verbs)). `dena` (outward or other directed) signals completion for someone else, as in `kar deta hu` or `bhej dunga`. `lena` (inward or self directed) signals taking charge or checking for oneself, as in `dekh leta hu`.
* **Assurances and time anchors:** Speakers reinforce promises with `pakka` or `ho jayega` and attach concrete deadlines like `kal tak`, `aaj raat`, `parso`, `subah`, `shaam tak`, or `EOD tak`. Quantitative corpus frequencies for these Hinglish time phrases could not be verified.
* **Hedges and weak commitments:** Phrases like `shayad`, `dekhte hain`, `try karta hu`, and `koshish karunga` weaken commitment certainty and act as hard negative or uncertain cases for extractors (grounded in email commitment framing from [Smart To Do, ACL 2020](https://aclanthology.org/2020.acl-main.767/); Hinglish hedge statistics not verified).
* **Refusals and sarcasm:** Apparent agreement can invert meaning via repetition and emojis, such as `haan haan bilkul 🙄` or `ho gaya bas` (specific Hinglish workplace sarcasm dataset could not be verified).
* **Delegation and cancellation:** Delegation shifts ownership (`Rohan bhej dega`, `main bol deta hu usko`), while cancellation revokes an earlier task (`rehne de`, `chhod do`, `zarurat nahi`). Formal taxonomy of Hinglish refusal, delegation, and cancellation phrases could not be verified in a single published paper.

## 3. Existing Datasets and Papers

### Code Mixed Hinglish Corpora

* **LinCE** ([ACL Anthology](https://aclanthology.org/2020.lrec-1.223/), [arXiv](https://arxiv.org/abs/2005.04322), [Portal](http://ritual.uh.edu/lince)): Centralized code switching benchmark across four language pairs including Hindi English. The Hindi English POS and LID split includes roughly 7,421 posts and 146,722 tokens. No single blanket licence exists; component corpora keep their original licences (exact per split licences not verified here). Borrow: standardized train/dev/test splits and token level language ID evaluation.
* **GLUECoS** ([ACL Anthology](https://aclanthology.org/2020.acl-main.329/), [GitHub](https://github.com/microsoft/GLUECoS)): Multi task benchmark covering English Hindi LID (3,537 sentences), POS (1,814 and 2,631), NER (3,084), Sentiment (12,601), QA (313), and NLI (1,300 pairs). Code uses the MIT licence; underlying datasets retain original research licences. Borrow: multi task evaluation and code mixed NLI hard negatives.
* **PHINC** ([ACL Anthology](https://aclanthology.org/2020.wnut-1.7/)): Parallel corpus of 13,738 Hinglish social media sentences with human English translations, licensed under CC BY 4.0. Borrow: authentic noisy Hinglish syntax paired with clean English targets.
* **HinGE** ([ACL Anthology](https://aclanthology.org/2021.eval4nlp-1.20/)): Hinglish generation and evaluation dataset built from 1,976 IITB English Hindi parallel sentences with human and rule generated Hinglish variants, licensed under CC BY 4.0. Borrow: human quality ratings (1 to 10) to spot stiff textbook Hinglish versus natural phrasing.
* **hinglishNorm** ([ACL Anthology](https://aclanthology.org/2020.coling-industry.13/), [GitHub](https://github.com/piyushmakhija5/hinglishNorm)): Normalization corpus of 13,494 human annotated segments from WhatsApp, Facebook, and Twitter. Licence could not be verified from search summary. Borrow: real WhatsApp spelling variants, typos, and vowel dropping mappings.
* **Hinglish TOP** ([ACL Anthology](https://aclanthology.org/2023.tllm-1.1/), [arXiv](https://arxiv.org/abs/2211.07514), [GitHub](https://github.com/google-research-datasets/Hinglish-TOP-Dataset)): Task oriented semantic parsing corpus with roughly 10,000 human annotated utterances and 170,000 synthetic utterances, licensed under Apache 2.0. Borrow: intent and slot schema for command and task parsing.
* **L3Cube HingCorpus** ([ACL Anthology](https://aclanthology.org/2022.wildre-1.2/), [GitHub](https://github.com/l3cube-pune/code-mixed-nlp)): Large Romanized Hinglish corpus of 52.93 million Twitter sentences (1.04 billion tokens), licensed under CC BY NC SA 4.0. Borrow: unedited Romanized vocabulary distribution.
* **CMU Hinglish DoG** ([ACL Anthology](https://aclanthology.org/2021.nlp4convai-1.26/), [RANLP](https://aclanthology.org/2021.ranlp-srw.2/)): Hinglish dialogue generation extension of CMU DoG ([ACL Anthology](https://aclanthology.org/D18-1076/), 4,112 English conversations). Exact Hinglish subset count and licence could not be verified. Borrow: multi turn dialogue grounding patterns.

### Commitment and Action Item Datasets and Papers

* **Email Speech Acts on Enron and Organizational Email** ([ACL Anthology](https://aclanthology.org/W04-3240/), [Enron CMU](https://www.cs.cmu.edu/~enron)): Cohen, Carvalho, and Mitchell (2004) annotated 1,357 email messages across four sub corpora (Enron itself holds ~0.5 million messages). Annotation licence could not be verified. Borrow: speech act taxonomy distinguishing `Commit`, `Deliver`, `Request`, `Propose`, and `Amend`; `Commit` proved sparse and hard (F1 ~0.47 vs ~0.85 for aggregated `Commissive`).
* **SmartMail and Action Item Detection** ([Corston Oliver et al., ACL Anthology](https://aclanthology.org/W04-1008/), [Bennett and Carbonell, Microsoft Research](https://www.microsoft.com/en-us/research/publication/feature-representation-for-effective-action-item-detection/)): Foundational Microsoft Research and CMU work on isolating task sentences in corporate email. Dataset sizes and licences for these early annotations could not be verified. Borrow: sentence level versus message level action detection framing.
* **Smart To Do** ([ACL Anthology](https://aclanthology.org/2020.acl-main.767/)): Microsoft Research ACL 2020 corpus built on the Avocado collection ([LDC2015T03](https://doi.org/10.35111/wqt6-jg60), ~1.3 million emails under LDC agreement). Contains 9,076 commitment classification instances (2,586 positive, Cohen's kappa 0.694) and 9,349 email to To Do generation pairs (BLEU ~0.23, ROUGE up to 0.63). Derived label redistribution terms could not be verified. Borrow: definition of commitment (sender promises an action) and concise To Do normalization.
* **AMI Meeting Corpus Action Items** ([AMI Corpus](https://groups.inf.ed.ac.uk/ami/corpus/), [Purver et al., ACL Anthology](https://aclanthology.org/W06-3405/), [Murray and Renals, Springer](https://doi.org/10.1007/978-3-540-85853-9_19)): AMI contains 171 meetings under CC BY 4.0; standard action item subsets use 101 meetings (~381 action items) derived from summaries and dialogue acts. Purver et al. showed flat binary baselines score low (F1 0.30 to 0.38) and proposed a hierarchical role scheme tracking proposal, acceptance, allocation, and commitment. Borrow: separating proposal from actual commitment and tracking owner assignment across turns.

## 4. How Indian Startup Email and Standup Calls Read

Indian workplace emails blend legacy British administrative formulas with fast startup abbreviations ([Indian English, Wikipedia](https://en.wikipedia.org/wiki/Indian_English)).

* **Revert:** Used to mean "reply" or "get back to someone", often reinforced as `revert back`, e.g., `Please revert by EOD` ([Indian English, Wikipedia](https://en.wikipedia.org/wiki/Indian_English)).
* **Do the needful:** Catch all polite request to complete an understood task without spelling out steps ([Indian English, Wikipedia](https://en.wikipedia.org/wiki/Indian_English)).
* **Kindly:** Placed before imperatives to soften directives, e.g., `Kindly share the updated deck` ([Indian English, Wikipedia](https://en.wikipedia.org/wiki/Indian_English)).
* **PFA, EOD, noted, and sure will do:** `PFA` (Please Find Attached) opens attachment emails; `will update by EOD` anchors end of day delivery; standalone `noted` or `sure, will do` confirms receipt and acceptance. Direct academic citation for `PFA` and `noted` frequency in startups could not be verified.
* **Standup calls:** Bengaluru standups alternate rapidly between English technical nouns (`PR`, `prod`, `staging`, `build`) and Hinglish framing (`scene kya hai`, `sorted hai`, `kal subah tak push kar deta hu`), with frequent delegation and verbal hedges. Public Bengaluru standup transcript corpora could not be verified.

## 5. Forty Realistic Synthetic Example Lines

All lines below are invented for dataset design. Each line shows its target pattern.

1. `bro api key bhej de` [Pattern: lowercase, missing punctuation, filler `bro`]
2. `kl subah tk kr dunga pakka` [Pattern: dropped vowels `kl`, `tk`, `kr`, future commitment + `pakka`]
3. `yaar prod pe issue aa rha h` [Pattern: dropped vowel `rha`, `h` for `hai`, filler `yaar`]
4. `abhi check krke batata hu` [Pattern: present tense as near future, English verb + Hindi auxiliary]
5. `Rohan ko ping kiya h, woh dekh lega` [Pattern: delegation, `h` for `hai`, startup slang `ping`]
6. `aaj raat 10 baje tak push kar dunga` [Pattern: English verb + `kar dunga`, time anchor `aaj raat`]
7. `arre matlab staging down hai kya?` [Pattern: fillers `arre`, `matlab`, Bengaluru tech context]
8. `haan bhai` [Pattern: burst message 1 of 3]
9. `build toot gaya` [Pattern: burst message 2 of 3]
10. `10 min me fix kr deta hu` [Pattern: burst message 3 of 3, present vector verb `deta hu`]
11. `parso tak design lock ho jayega` [Pattern: passive assurance `ho jayega`, time anchor `parso`]
12. `PFA the Q3 pitch deck. Kindly revert by EOD.` [Pattern: Indian startup email `PFA`, `kindly`, `revert`, `EOD`]
13. `Noted, will update the sheet by 6 PM.` [Pattern: email acknowledgment `noted` + commitment]
14. `Kindly do the needful before client call.` [Pattern: Indian English email `kindly` + `do the needful`]
15. `Sure, will do.` [Pattern: terse startup email commitment close]
16. `voice note sun le 2x pe, sab explain kiya h` [Pattern: voice note mention, `h` for `hai`]
17. `shaam tak mail drop kr dungi` [Pattern: female future suffix `ungi`, time anchor `shaam tak`]
18. `dekhte hain yaar, bandwidth tight h` [Pattern: hedge `dekhte hain`, soft non commitment]
19. `koshish karunga aaj hi khatam karne ki` [Pattern: hedge `koshish karunga`]
20. `shayad kal subah deploy karein` [Pattern: hedge `shayad`, plural future `karein`]
21. `haan haan bilkul, abhi 5 min me krta hu 🙄` [Pattern: sarcasm, emoji inversion, false commitment]
22. `ho gaya bas, ab aur nahi ho payega` [Pattern: refusal / exhaustion `ho gaya bas`]
23. `rehne de bhai, main khud kr leta hu` [Pattern: cancellation `rehne de` + self takeover `kar leta hu`]
24. `chhod do woh ticket, scope change ho gya` [Pattern: cancellation `chhod do`, spelling `gya`]
25. `ab uski zarurat nahi h, client ne drop kr diya` [Pattern: cancellation `zarurat nahi`, `h` for `hai`]
26. `deploy ho jayega aaj?` [Pattern: question asking for commitment]
27. `thik h, try karta hu lunch ke baad` [Pattern: `thik` + `h`, weak commitment `try karta hu`]
28. `main bol deta hu Ananya ko, woh bhej degi` [Pattern: explicit delegation, `bol deta hu` + `bhej degi`]
29. `scene sorted hai bro, tension mat le` [Pattern: Bengaluru slang `scene`, `sorted`, filler `bro`]
30. `PR review karke merge kar diya [edited]` [Pattern: WhatsApp `edited` marker, completed past action]
31. `[Forwarded] Server restart at 2 AM, please save work.` [Pattern: WhatsApp `Forwarded` marker, non commitment notice]
32. `ok` [Pattern: short close]
33. `k` [Pattern: ultra short close]
34. `👍` [Pattern: single emoji close / acknowledgment]
35. `acha listen, kal standup 11 pe rakhte h` [Pattern: filler `acha`, `h` for `hai`, proposal]
36. `kal ka demo main handle kr lungi` [Pattern: female future `lungi`, direct commitment]
37. `client se call pe confirm krke batata hu` [Pattern: conditional near future `batata hu`]
38. `bhai log kal EOD tak sabke PRs aa jane chahiye` [Pattern: group chat directive, deadline `EOD tak`]
39. `Standup: "Aaj payment webhook fix kar deta hu, shaam tak QA ko de dunga."` [Pattern: standup transcript, near future + future commitment]
40. `Standup: "Main try karta hu aaj, nahi toh kal subah pakka kar lenge."` [Pattern: standup transcript, hedge then firm fallback `pakka`]

## 6. Rules for the Generator

Note: Quantitative percentages below are synthetic design targets informed by the qualitative research above, because public empirical benchmarks for Bengaluru startup WhatsApp ratios could not be verified.

1. Make 30 to 40 percent of WhatsApp messages all lowercase with no ending period.
2. Split 20 to 30 percent of WhatsApp turns into 2 to 4 message bursts where one commitment spans consecutive messages.
3. Apply Romanized spelling variation across at least 40 percent of Hindi function words (`hai` or `h` or `he`, `nahi` or `nhi` or `ni`, `kal` or `kl`, `kar` or `kr`, `theek` or `thik`, `ho jayega` or `ho jaega`).
4. Drop vowels selectively in casual 1 to 1 and group chats (`yr`, `mjhe`, `tk`, `rha`, `krunga`) while keeping emails free of vowel dropping.
5. Express at least half of technical actions using English verbs plus Hindi auxiliaries (`push kar diya`, `review karke batata hu`, `deploy kar dunga`).
6. Use simple present vector verbs (`kar deta hu`, `dekh leta hu`, `bhejta hu`) as often as standard future suffixes (`unga`, `ungi`, `enge`) for real commitments.
7. Pair `dena` with outward deliverables (`bhej deta hu`) and `lena` with self directed checks (`dekh leta hu`).
8. Include explicit hard negative hedges (`shayad`, `dekhte hain`, `try karta hu`, `koshish karunga`) in 15 to 20 percent of promise like turns so models do not over trigger.
9. Include 5 to 10 percent sarcastic refusals (`haan haan bilkul 🙄`, `ho gaya bas`), cancellations (`rehne de`, `chhod do`, `zarurat nahi`), and third party delegations (`Rohan bhej dega`).
10. Keep startup emails in formal Indian Business English (`PFA`, `kindly`, `revert`, `do the needful`, `noted`, `by EOD`, `sure, will do`) with standard capitalization.
11. Mix Bengaluru startup vocabulary (`scene`, `sorted`, `ping`, `pakka`) naturally into WhatsApp and standup call turns, avoiding stiff textbook Hindi words.
12. Add realistic WhatsApp metadata markers on a small slice of messages: `edited` on corrected deadlines, `Forwarded` on ops notices, voice note references, and `ok` / `k` / `👍` closes.
13. In standup transcripts, track multi turn ownership (proposal in turn A, acceptance or delegation in turn B) following the AMI dialogue role lesson.
