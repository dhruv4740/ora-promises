# Write-up brief (for the agy agent)

Do NOT run shell commands. Only read and edit files. Never invent a number: every figure you write must be copied from results/results.md, results/errors_*.json, results/predictions_*.json or scripts output already in the repo. If a number is not there, write TODO instead.

Inputs to read first: TASK brief below, results/results.md, results/errors_ollama.json, results/errors_gemini.json, results/errors_gemini_noredact.json, docs/LABELLING_GUIDE.md, docs/DATASET_V2_NOTES.md, docs/research/hinglish_chat_research.md, src/ (to describe the pipeline correctly).

## 1. docs/ERROR_ANALYSIS.md
Group the mistakes of ollama and gemini into types (for example: missed Hinglish promise, tentative or "I'll try" counted as firm, delegated promise wrong owner, sarcasm or "someone should" counted as a promise, wrong due date, over closing, missed cross source closure, cancelled or moved misread). For each type: one line definition, count per backend, exactly 3 real examples copied from the errors files (message id, text, what the model said, what the label says), and one line on what to try next. Only use types that actually occur.

## 2. REPORT.md (2 pages or less, about 900 words max)
Sections: Approach (dataset, labelling guide, pipeline: extractor interface, code resolves dates, closer shortlist, oracle vs end to end closing, redaction), Results table (copy from results/results.md), Privacy step and its cost (gemini vs gemini_noredact F1 difference), Error analysis summary (link docs/ERROR_ANALYSIS.md), Limitations, What I would build next with 4 more weeks. Plain words, short paragraphs.

## 3. README.md (rewrite)
How to run (pip install -r requirements.txt, ollama pull qwen2.5:3b, set GEMINI_API_KEY, `python run_eval.py`; cached outputs make a re-run instant; `--no-cache` for a fresh run), repo layout, results table, links to REPORT.md, docs/LABELLING_GUIDE.md, docs/ERROR_ANALYSIS.md.
Known gaps section, honest:
- Data is synthetic, written with Gemini (agy) from a research based spec; labels drafted with Gemini, reviewed by Claude, checked by scripts/validate_data.py. Single annotator, no inter annotator agreement.
- Hard case subsets are small (state the counts), so their F1 is noisy.
- Percentages in the research notes are design targets, not measurements.
- Cost per 1,000 messages uses Google's paid list price ($0.30 in, $2.50 out per million tokens for gemini-3.5-flash-lite, checked 6 Dec 2026); the actual run was on the free tier and cost $0. Local model cost is $0 API cost, CPU only.
- Latency for the local model is a 16 GB RAM laptop CPU, no GPU.
- Anything else you notice that does not work.
Credits: Ollama, qwen2.5:3b (Alibaba Qwen), Google Gemini API and google-genai, dateparser, pytest, plus the datasets and papers cited in docs/research/hinglish_chat_research.md.

Style for all three: no dashes used as punctuation, no flattery, no marketing words.
