# Review fixes for dataset v2 (for the agy agent)

Do NOT run shell commands. Only read and edit files. Keep every other message, label and id unchanged.

A full read of all 258 messages found these problems. Apply exactly these fixes.

1. wa_g_010 (Neha writes formal English, "by aj raat" breaks her style). Change the text to: "Onboarding UI mockups are almost ready. I will share the Figma link by tonight." Update P03: source_span "I will share the Figma link by tonight", due_text "tonight" (due stays 2026-11-30T23:59:00+05:30).

2. call_041 ("tomorrow ko push kr de Thursday pe" is not how anyone talks). Change the text to: "Haan chalega, Thursday ko bhej dena." The MOVED closure for P68 stays; new_due stays 2026-12-03T23:59:00+05:30.

3. Morning and evening deadlines. "subah" means by late morning, "shaam" means by evening, not midnight. Change the rule in docs/LABELLING_GUIDE.md: kal subah / subah / subah tak = 12:00 on that day; shaam / shaam tak / aaj shaam tak / आज शाम तक = 19:00 on that day; कल सुबह तक = next day 12:00. Then:
   - In src/dates.py make resolve_due follow this rule (do not change its signature). Keep all other rules.
   - In tests/test_dates.py update or add tests for: "kal subah", "kl subah", "subah tak", "shaam tak", "aaj shaam tak", "कल सुबह तक", "आज शाम तक".
   - In data/labels.json update `due` of every promise whose due_text contains subah, shaam, सुबह or शाम (for example P14, P17, P18, P13, P20, P24, P32, P34, P40, P42, P43) to match the new rule, and new_due of any moved closure whose phrase uses them.

4. wa_g_039 / P13. Priya's "main shaam tak dekh leti hu if I can take that" is her hedging on the task Rohan assigned her in wa_g_038 (P12), not a separate promise. Remove P13 from promises. Change P12 kind from "delegated" to "tentative" is NOT wanted; instead keep P12 as delegated and add wa_g_039 to not_promises with why "hedge on a task assigned to her in wa_g_038, already labelled as P12". Update docs/DATASET_V2_NOTES.md counts.

When done, append a short "Review log" section to docs/DATASET_V2_NOTES.md listing these four fixes in one line each.
