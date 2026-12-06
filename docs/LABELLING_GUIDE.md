# Promise Labelling Guide

## 1. What Counts as a Promise
A promise exists when a speaker commits a specific person (usually themselves) to a future action.
Example: "I will send the pitch deck tonight." (Owner: Yash, Action: send the pitch deck).

## 2. Fields to Label
* **owner**: Canonical name of the person who will do the action (Yash, Priya, Arjun, Neha, Rohan, or Meera).
* **counterparty**: Who benefits or asked for the action. Use "group" when the commitment is to the whole team.
* **action**: Short verb phrase starting with a base verb, such as "send the pitch deck".
* **source_span**: Exact substring from the message text that states the commitment.
* **due_text**: Exact time phrase from the message, or null if none is stated.
* **due**: Resolved ISO 8601 timestamp in IST (+05:30), or null if no time is stated.
* **kind**: One of `firm`, `tentative`, or `delegated`.
* **final_status**: One of `done`, `open`, `cancelled`, or `moved`.

## 3. Promise Kinds
* **firm**: Clear commitment with no hedge. Example: "Kal subah tak bhej dunga."
* **tentative**: Hedged commitment with lower certainty. Example: "I'll try to wrap it up tonight" or "shayad kal kar paunga". These count as promises with `kind` set to `tentative`.
* **delegated**: The speaker commits another named person. Example: "Rohan will upload the build" or "main Neha se bolta hoon to check it". Set `owner` to the person doing the task (Rohan or Neha).

## 4. What Is Not a Promise
* **No owner**: Unassigned suggestions. Example: "Someone should update the landing page."
* **Requests and questions**: Asking someone else to act. Example: "Can you share the API keys?" (Not a promise. A reply like "Sure, will send in 10 mins" IS a promise by the replier.)
* **Sarcasm and jokes**: Insincere statements marked by tone or emojis. Example: "Haan haan, I'll definitely rewrite the whole backend by tomorrow 🙄."
* **Past updates**: Reporting completed work with no new commitment. Example: "Fixed the login bug yesterday."

## 5. Due Time Rules (IST +05:30)
All timestamps resolve from the message timestamp. If an explicit clock time is attached (such as "kal 4pm"), use that date with that time. Otherwise use these defaults:
* **kal / tomorrow**: Next calendar day at 23:59.
* **parso**: Two calendar days after message date at 23:59.
* **aaj / today**: Same calendar day at 23:59.
* **tonight / aaj raat**: Same calendar day at 23:59.
* **EOD**: Same calendar day at 18:00 for work chats.
* **EOW**: Friday of the current week at 18:00 (or same day at 18:00 if sent on Saturday).
* **in N hours / minutes / days**: Message timestamp plus N hours, minutes, or days.
* **by / before <weekday>**: Upcoming occurrence of that weekday in the current week at 23:59 (if paired with EOD, use 18:00; if paired with a clock time, use that time).
* **next <weekday>**: That weekday in the following week (the Monday to Sunday after this week) at 23:59.
* **next week**: Monday of the following week at 23:59.
* **this weekend**: Sunday of the current week at 23:59.
* **end of month**: Last calendar day of the message month at 23:59.

## 6. Closures (Kept, Cancelled, Moved)
Link a later message (from any source or thread) to an earlier open promise:
* **kept**: Evidence the action is done, even without the word "done". Examples: "sent!", "attached", "call ho gaya", "check your inbox", or a message carrying the promised attachment.
* **cancelled**: The commitment is dropped. Example: "Scrap that, no need to send the deck."
* **moved**: A new deadline is proposed and accepted, or announced by the owner. Example: "Can I send it Monday instead?" followed by "Works for me." Set `new_due` to the new resolved time.

## 7. Multiple Promises and Ties
* **Two promises in one message**: Create one promise entry per distinct action, each with its own `source_span`. Example: "I will fix the copy and Rohan will send the invoice" yields two promises.
* **Ties**: If a closing message could match two open promises by the same owner, link it to the earliest open promise that matches the topic or attachment. If a message only updates status without finishing (such as "working on it"), do not mark it closed.
