# Blind label check

The gold labels were drafted with Gemini and reviewed by Claude. To test them, I labelled 30 hard items myself without seeing the gold labels, using only [LABELLING_GUIDE.md](LABELLING_GUIDE.md) and what each item showed: the earlier messages and the target message, plus the open promise for closure checks. No gold label was changed after this check.

Items were drawn at random (seed 20261207) from these strata: tentative promise (I'll try) 3; promise made for someone else 3; firm promise with no due 2; firm promise with a due 2; sarcasm, not a promise 3; request or question, not a promise 3; someone should, not a promise 2; refusal, not a promise 1; hedge or past update, not a promise 1; kept in a different source 1; kept in the same source 2; cancelled 2; moved to a new time 2; looks like a closure but is not 3.

**Result:** I answered 30 of 30 and agreed with the gold category on 30 of 30. Cohen's kappa 1.00 overall, 1.00 on the 10 closure items, 1.00 on the 20 promise items. These items were chosen because they are hard, so this is a check of the hardest labels, not an agreement rate for the whole dataset.

| Item | Check | Message | Stratum | Target message (start) | Gold | Mine | Same |
|---|---|---|---|---|---|---|---|
| 1 | closure | wa_dm_012 | kept in the same source | Priya (2026-11-30 17:55): SOC2 ka security section bhar diya, Drive... | kept | kept | yes |
| 2 | closure | em_041 | kept in the same source | Yash (2026-12-07 13:15): Subject: FinBridge Weekly Uptime Report Hi... | kept | kept | yes |
| 3 | promise | em_038 | tentative promise (I'll try) | Yash (2026-12-06 16:00): Subject: Re: FinBridge Pilot Addendum Hi M... | tentative | tentative | yes |
| 4 | promise | em_040 | firm promise with no due | Yash (2026-12-07 10:00): Subject: Rate Limit Sheet Hi Meera, I will... | firm | firm | yes |
| 5 | promise | em_005 | request or question, not a promise | Meera (2026-12-01 09:45): Subject: Onboarding Checklist & Test Acco... | none | none | yes |
| 6 | promise | wa_g_113 | firm promise with no due | Arjun (2026-12-07 11:45): ill clean up the debug logging flags | firm | firm | yes |
| 7 | closure | wa_dm_073 | moved to a new time | Priya (2026-12-06 15:40): Feedback form Wednesday tak move kar rahi... | moved | moved (new due: Wednesday tak) | yes |
| 8 | promise | wa_g_009 | firm promise with a due | Arjun (2026-11-30 09:27): sure, ill fix the oauth redirect bug by EOD | firm | firm | yes |
| 9 | closure | wa_dm_058 | looks like a closure but is not | Priya (2026-12-04 10:00): Dry-run hua? | no | no | yes |
| 10 | closure | wa_g_073 | cancelled | Yash (2026-12-03 17:20): chhod do analytics dashboard abhi, launch... | cancelled | cancelled | yes |
| 11 | closure | wa_g_086 | moved to a new time | Rohan (2026-12-04 11:30): welcome kit monday ko bhejenge, meera ne... | moved | moved (new due: monday ko) | yes |
| 12 | promise | wa_g_053 | promise made for someone else | Yash (2026-12-02 14:22): haan, rohan thursday 4pm tak brand kit bhe... | delegated | delegated | yes |
| 13 | promise | call_009 | someone should, not a promise | Neha (2026-12-02 10:01): Someone should probably write crisp releas... | none | none | yes |
| 14 | promise | wa_g_037 | someone should, not a promise | Yash (2026-12-01 16:20): guys friday tak kisi ko investor update ma... | none | none | yes |
| 15 | promise | wa_g_091 | tentative promise (I'll try) | Yash (2026-12-04 18:45): koshish karunga kl subah metrics deck star... | tentative | tentative | yes |
| 16 | promise | wa_dm_065 | promise made for someone else | Yash (2026-12-05 11:11): arjun ko bol dunga monday ko billing alert... | delegated | delegated | yes |
| 17 | promise | wa_g_071 | sarcasm, not a promise | Arjun (2026-12-03 16:35): haan haan main hi linkedin bio, SEO aur p... | none | none | yes |
| 18 | closure | wa_g_028 | looks like a closure but is not | Arjun (2026-12-01 09:33): staging looks shaky rn | no | no | yes |
| 19 | promise | wa_g_035 | tentative promise (I'll try) | Neha (2026-12-01 12:15): I am not sure, shayad kal tak dekh paungi... | tentative | tentative | yes |
| 20 | promise | wa_g_109 | refusal, not a promise | Arjun (2026-12-06 18:00): bhai analytics dashboard revamp is week m... | none | none | yes |
| 21 | promise | wa_dm_004 | request or question, not a promise | Yash (2026-11-30 10:34): tu security section bhar payegi? | none | none | yes |
| 22 | promise | wa_dm_070 | sarcasm, not a promise | Priya (2026-12-05 19:45): Oh definitely, I'll just clone myself bef... | none | none | yes |
| 23 | closure | call_004 | kept in a different source | Priya (2026-12-02 10:00): Oh and Yash, pitch deck review kar liya m... | kept | kept | yes |
| 24 | promise | wa_g_098 | promise made for someone else | Yash (2026-12-05 15:20): friday 4pm ko jo spike aaya tha, arjun usk... | delegated | delegated | yes |
| 25 | closure | wa_g_105 | looks like a closure but is not | Priya (2026-12-05 19:08): lol | no | no | yes |
| 26 | promise | em_030 | request or question, not a promise | Meera (2026-12-04 14:15): Subject: Custom CSV Export Request Hi tea... | none | none | yes |
| 27 | promise | wa_g_104 | sarcasm, not a promise | Rohan (2026-12-05 19:05): ek kaam karta hu, weekend pe client ka pu... | none | none | yes |
| 28 | closure | em_014 | cancelled | Meera (2026-12-02 12:15): Subject: Re: FinBridge Pilot Kickoff & We... | cancelled | cancelled | yes |
| 29 | promise | wa_g_032 | firm promise with a due | Rohan (2026-12-01 10:18): kl 11am tk sample invoice bhej deta hu pakka | firm | firm | yes |
| 30 | promise | wa_g_036 | hedge or past update, not a promise | Arjun (2026-12-01 15:00): staging db backup script was broken, fixd... | none | none | yes |

Owner and due on promise items (not scored, because the same time can be written in different ways):

| Item | Message | Gold owner | My owner | Gold due | My due |
|---|---|---|---|---|---|
| 3 | em_038 | Yash | Yash | by tomorrow EOD | by tomorrow EOD |
| 4 | em_040 | Yash | Yash | none | none |
| 6 | wa_g_113 | Arjun | Arjun | none | none |
| 8 | wa_g_009 | Arjun | Arjun | by EOD | by EOD |
| 12 | wa_g_053 | Rohan | Rohan | thursday 4pm tak | thursday 4pm tak |
| 15 | wa_g_091 | Yash | Yash | kl subah | kl subah |
| 16 | wa_dm_065 | Arjun | Arjun | monday ko | monday ko |
| 19 | wa_g_035 | Neha | Neha | kal tak | kal tak |
| 24 | wa_g_098 | Arjun | Arjun | none | none |
| 29 | wa_g_032 | Rohan | Rohan | kl 11am tk | kl 11am tk |

## Disagreements

None.
