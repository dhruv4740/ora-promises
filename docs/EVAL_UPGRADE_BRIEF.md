# Evaluation upgrade (for the agy agent)

Do NOT run shell commands and never call a model. Only read and edit files. Everything must work from the cached model outputs in results/cache_<backend>.json. Keep the code simple and commented: the author must explain every line in a live call. Keep existing function names working.

1. Matching fix (src/evaluate.py). match_promises currently requires the owner to match, which makes owner accuracy always 1.0. Change it: a predicted promise matches a gold promise when they share msg_id and max(span Jaccard, action Jaccard) >= 0.5; owner NOT required. Among matched pairs report owner_accuracy, counterparty_accuracy (case insensitive; "group", "team", "all", "everyone", "guys" count as the same), due_accuracy (existing dues_match), kind_accuracy. Also report strict_f1, where a pair only counts as a true positive if the owner also matches.

2. Bootstrap intervals (new src/stats.py). Resample messages with replacement, 1000 rounds, random.Random(7). Recompute extraction F1 and oracle closing F1 from per message TP, FP, FN counts; report the 2.5 and 97.5 percentiles. Paired bootstrap for differences between backends on the same resampled messages (every pair present, at least gemini minus ollama and gemini minus gemini_noredact): mean difference and 95% interval.

3. Per source: extraction P, R, F1 for whatsapp_group, whatsapp_dm, email, call.

4. Hard negatives: for each not_promise `category` in data/labels.json (use "other" if the field is missing), the number of those messages and how many got at least one predicted promise (false alarms).

5. Shortlist recall: using gold promises only and the existing shortlist_promises and find_closures order logic, the share of gold closures whose promise appears in the shortlist for that closing message. Shows how many closures the model never had a chance to find. No model calls.

6. Confidence thresholds: extraction P, R, F1 keeping only predictions with confidence >= 0.5, 0.7, 0.9.

7. Privacy cascade (new src/gate.py): a recall oriented keyword gate `might_contain_promise(text) -> bool` for English, romanized Hinglish and Devanagari commitment cues (will, 'll, shall, going to, on it, noted, sure, endings unga/ungi/enge/ega/egi, dunga/dungi/lunga/lungi, deta hu/deti hu/karta hu/karti hu, bhejta, ho jayega, pakka, try, koshish, dekh, tak/tk, by, EOD, kal/kl, parso, tomorrow, tonight, aaj/aj, दूंगा, दूंगी, करूंगा, करूंगी, तक, कल). Simulate: flagged messages use the gemini backend's cached predictions; other messages get no promises and never leave the device. Report gate recall on gold promise messages, share of messages sent to the cloud, cascade P, R, F1, and cascade cost per 1,000 messages (only flagged messages billed).

8. Per message output: write results/extractions_<backend>.jsonl, one line per message: {"msg_id", "promises": [{"owner", "counterparty", "action", "due", "due_text", "source_span", "kind", "confidence"}]}.

9. Latency: also report median seconds per e2e closer call, and pipeline seconds per message = (sum of extraction seconds + sum of e2e closer seconds) / number of messages.

10. Backends (run_eval.py, src/backends.py). Default --backends becomes ollama,gemini,gemini_noredact. Support "ollama:<model>" (for example ollama:llama3.2:3b) with backend name "ollama_" plus the model with non alphanumeric characters turned into "_", its own cache file, price 0. Add "gemini_pseudo": same as gemini plus participant names replaced by PERSON_1, PERSON_2 ... before sending and restored in the output (add pseudonymize_names in src/redact.py; names = all senders and recipients in data/messages.jsonl; whole word, case insensitive; restore in all returned fields). Same price as gemini. Keep the [SKIP] behaviour when a needed backend is unavailable.

11. Output: results/results.md gets the main table (add Strict F1, Owner, Counterparty, Due and Kind accuracy, and F1 with its 95% interval written like 0.812 [0.73, 0.88]) followed by sections: Paired differences, Per source, Hard negatives, Closing shortlist recall, Confidence thresholds, Privacy cascade, Latency. Print the main table to the console as today. Save all metrics to results/metrics.json.

12. Tests in tests/: matching without owner and strict F1, bootstrap deterministic with the seed, gate flags "kal bhej dunga" and "will send by EOD" but not "ok 👍", pseudonymize_names round trip, ollama:<model> name sanitising.
