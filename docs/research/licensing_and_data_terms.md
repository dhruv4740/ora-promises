# Licence and data terms that affect a shipping version

Checked 6 Dec 2026 with web search. The licence point comes from the model card; the data terms come from Google's archived terms pages, so check the live page before relying on them.

## qwen2.5:3b licence
The Hugging Face card for Qwen/Qwen2.5-3B-Instruct lists `license: other`, `license_name: qwen-research`. The Qwen Research License allows research and evaluation use only, so Ora could not ship this model in a paid product without a separate licence from the Qwen team. It is fine for this evaluation. A shipping version needs a small model under Apache 2.0 or a similar licence.
Source: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/raw/main/README.md

## Gemini API: free tier versus paid tier
- Free tier (unpaid quota, which this evaluation used): Google's April 2025 terms say content sent to unpaid services and the responses are used to provide, improve and develop Google products, and human reviewers may read and annotate them.
- Paid tier (a Cloud project with active billing): Google does not use prompts or responses to improve products; it logs them for a limited time only for abuse detection and legal reasons.
- Users in the EEA, Switzerland and the UK get the paid tier data terms on all services. India is not covered by that rule.

What this means here: the dataset is synthetic, so running it on the free tier is fine. A real Ora user's chats must never go to the free tier. A shipping version needs the paid tier at least, and the cost per 1,000 messages in the results uses the paid list price for that reason.
Sources: https://ai.google.dev/gemini-api/terms-archive/terms_04_03_25 , https://ai.google.dev/gemini-api/terms-archive/terms_09_25_25 , https://simonwillison.net/2024/Oct/17/gemini-terms-of-service
