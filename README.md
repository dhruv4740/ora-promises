# Ora Promises: Promise Extraction and Cross-Source Closure

## What It Does
This repository extracts commitments from workplace conversations across WhatsApp group chats, WhatsApp direct messages, emails, and call transcripts. It resolves relative deadlines in IST (+05:30), tracks open promises across all sources, and detects when a later message keeps, cancels, or moves a promise.

## Quick Start
1. Install Python dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
2. For local inference with Ollama:
   ```powershell
   ollama pull qwen2.5:3b
   ```
3. For hosted inference with Gemini:
   ```powershell
   set GEMINI_API_KEY=your_api_key_here
   ```
4. Run the full evaluation:
   ```powershell
   python run_eval.py
   ```
   Optional flags: `--backends ollama,gemini`, `--limit N`, `--no-cache`.
5. Run unit tests:
   ```powershell
   pytest
   ```

## Pipeline
```text
messages.jsonl (WhatsApp, Email, Call)
   |
   +--> [redact.py] (if hosted backend)
   |
   +--> [LLMExtractor] (shared prompt + up to 6 prior thread turns)
   |       |
   |       +--> [dates.py] resolve_due(due_text, msg.ts) -> IST ISO time
   |
   +--> [Closer] (time-ordered across all sources)
   |       |
   |       +--> shortlist <= 5 open promises (owner, attachment, keywords)
   |       +--> ask backend: kept | cancelled | moved | null
   |
   +--> [evaluate.py] -> console table, results/results.md, results/errors_<backend>.json
```

## Design Choices
* **Deterministic date resolution in code**: Models output the raw `due_text` phrase and `src/dates.py` converts it using the message timestamp. This keeps relative phrases such as `kal`, `parso`, `by EOD`, and `next Monday` consistent and unit testable.
* **Single extractor interface**: Both backends sit behind `Extractor` in `src/extractors/base.py` and `Backend` in `src/backends.py`. Comparing a local 3B model and a hosted model uses the exact same prompt and parser.
* **Shortlisting in the closer**: Sending all open promises on every message wastes tokens and confuses small models. Filtering to at most 5 candidates by sender, attachment tokens, and keyword overlap keeps prompt length bounded and lets us skip calls when no candidate matches.
* **Oracle and end-to-end closing**: Evaluating the closer on gold promises separately from predicted promises isolates closing errors from upstream extraction errors.

## Privacy Step and Its Cost
Before sending text to a hosted backend (`GeminiBackend`), `src/redact.py` replaces email addresses, phone numbers, and monetary amounts with reversible placeholders such as `[EMAIL_1]`, `[PHONE_1]`, and `[AMOUNT_1]`. After parsing the model JSON output, placeholders are restored locally before evaluation. The step adds negligible local regex latency and zero extra API tokens, while preventing raw client contact details and invoice figures from leaving the device.

## Results
Run `python run_eval.py` to populate `results/results.md`. Placeholder table below:

| Backend | Ext P | Ext R | Ext F1 | Owner Acc | Due Acc | Tent F1 | Deleg F1 | Cancel F1 | Close Oracle F1 | Close E2E F1 | Med Lat (s) | p90 Lat (s) | Cost/1k ($) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ollama (qwen2.5:3b) | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | $0.0000 |
| gemini (gemini-2.5-flash) | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending |

## Known Gaps
* The dataset is synthetic, written with AI assistance, and then reviewed manually rather than collected from real chats.
* All annotations come from a single annotator without an inter-annotator agreement pass.
* Dataset size is small (172 messages, 48 gold promises, 31 closures), so subset scores like `moved` and `cancelled` reflect only a handful of examples.
* Shortlisting relies on lexical keyword and sender overlap, so a closure phrased with zero overlapping words and a different sender could miss the shortlist.
* `dates.py` covers the documented English and Hinglish rules and returns `None` for vague deadlines such as "sometime next month".
* Placeholder metrics remain in `results/results.md` until `run_eval.py` is executed in an environment with Ollama or a Gemini API key.

## Credits
* `google-genai` for the Gemini API client
* `requests` for the local Ollama HTTP client
* `pytest` for unit and dataset integrity testing
