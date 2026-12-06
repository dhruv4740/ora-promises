# Promise Labelling Guide

## 1. What Counts as a Promise
A promise exists when a speaker commits a specific person (usually themselves) to a future action, in English, Romanized Hinglish, or Devanagari.
Example: "I will send the pitch deck tonight." / "kl subah tk bhej dunga" (Owner: Yash, Action: send the pitch deck).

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
* **firm**: Clear commitment with no hedge, including future suffixes (`karunga`, `bhej dungi`), immediate/vector forms (`kar deta hu`, `bhejta hu`, `kr lungi`), assurances (`pakka`, `ho jayega`), and email acceptances (`Noted, will revert by EOD`, `Sure, will do`).
* **tentative**: Hedged commitment with lower certainty (`"I'll try"`, `"shayad"`, `"koshish karunga"`, `"dekhte hain"`, or `"dekh leta hu"` / `"dekh lungi"` as an uncertain check), or a conditional promise (`"agar Meera sign-off de toh..."`, `"if your team clears..."`).
* **delegated**: Speaker commits another named person (`"Rohan will upload"`, `"Rohan bhej dega"`, `"main Neha se bolta hoon"`). Set `owner` to the person doing the task.

## 4. What Is Not a Promise
* **No owner**: Unassigned suggestions (`"Someone should clean the logs"`, `"koi dekh lena"`).
* **Requests & questions**: Asking someone else to act (`"Can you share the API keys?"`, `"deploy ho jayega aaj?"`). A direct reply committing to do it IS a promise.
* **Sarcasm & jokes**: Insincere statements marked by tone, exaggeration, or emojis (`"Haan haan, I'll rewrite the backend before lunch 🙄"`, `"zaroor, sunday raat ko poora billing engine scratch se likh dunga"`). Dry/deadpan sarcasm without emojis is still not a promise.
* **Refusals & declines**: Explicit inability or refusal to take on a task (`"is week main nahi kar paunga"`, `"I can't take this one"`).
* **Past updates & noise**: Completed work (`"Fixed the login bug"`), status-only replies (`"working on it"`), `<Media omitted>`, deleted/forwarded notices, and terse/emoji-only replies (`"ok"`, `"k"`, `"👍"`).

## 5. Due Time Rules (IST +05:30)
Resolve from the message timestamp. If no deadline is stated, set `due_text` and `due` to `null`—never guess or invent a due date. Ignore time phrases that refer to past events or background context rather than the action's deadline (e.g., `"kal call mein jo points aaye the, main rollout notes bhej dunga"` -> `due_text: null`, `due: null`). If an explicit clock time is attached (`"kl 4pm"`, `"kal 11am"`), use that date with that time. Otherwise:
* **aaj / aj / today / aaj raat / aj raat / tonight / tonite / आज / आज रात**: Same calendar day at 23:59.
* **kal / kl / tmrw / tomorrow / कल**: Next calendar day at 23:59.
* **kal subah / kl subah / कल सुबह / कल सुबह तक**: Next calendar day at 12:00.
* **subah / subah tak / सुबह**: Next calendar day at 12:00 if sent from 10:00 onward, else same calendar day at 12:00.
* **shaam / shaam tak / aaj shaam tak / आज शाम तक / शाम**: Same calendar day at 19:00 (or stated day at 19:00, e.g. `"kal shaam"`).
* **parso / day after tomorrow / परसों**: Two calendar days after message date at 23:59.
* **EOD / EOD tak / EOD tk / end of day**: Same calendar day at 18:00 (or stated day at 18:00, e.g. `"tomorrow EOD"`).
* **EOW**: Friday of the current week at 18:00 (or same day at 18:00 if sent on Saturday).
* **in N hours / minutes / days** (including `"10 min me"`, `"30 mins mein"`): Message timestamp plus N units.
* **by / before <weekday> / <weekday> ko** (e.g. `"monday ko"`): Upcoming occurrence of that weekday at 23:59 (18:00 with EOD; or explicit clock time).
* **next <weekday>** / **next week** / **this weekend** / **end of month**: Following week's weekday at 23:59 / following Monday at 23:59 / current week's Sunday at 23:59 / month's last calendar day at 23:59.

## 6. Closures (Kept, Cancelled, Moved)
Link a later message (from any source or thread) to an earlier open promise:
* **kept**: Evidence the action is done, even without `"done"` (`"sent!"`, `"bhej diya"`, `"push kr diya"`, `"PFA"`, `"attached"`, `"call ho gya"`, `"check inbox"`, or carrying the promised attachment).
* **cancelled**: Commitment dropped (`"Scrap that"`, `"rehne de"`, `"chhod do"`, `"zarurat nahi"`).
* **moved**: New deadline proposed and accepted, or announced/corrected by the owner (`"Can I send it Monday instead?"` -> `"Works for me"` or `"👍"`). Set `new_due` to the resolved new time.

## 7. Multiple Promises & Closures, Bursts, and Ties
* **Two promises in one message**: One promise entry per distinct action, each with its own `source_span`.
* **One message closing two promises**: Emit one closure entry per resolved promise, each referencing the same `msg_id`.
* **Message bursts**: When a speaker splits one thought across 2–4 consecutive messages, label the promise on the message containing the commitment words and resolve `due` from that message's timestamp.
* **Ties**: Link a closing message to the earliest matching open promise; ignore in-progress updates (`"checking"`, `"working on it"`).
