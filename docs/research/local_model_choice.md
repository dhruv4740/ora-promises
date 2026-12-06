# Local Model Choice (<=3B, CPU / 16 GB RAM, Hinglish + JSON)

**Task:** Instruction-tuned Ollama models (<=3B raw params) for Hinglish (romanized Hindi-English code-mixing) + some Devanagari, structured extraction, and JSON output on a laptop CPU (16 GB RAM, no GPU).
**Source labels:** `[Official]` = vendor model card, technical report, or `ollama.com/library`; `[3rd-party]` = independent papers/trackers.

## Candidates Evaluated

| Ollama Tag | Raw Params | Default Download | Official Hindi | License | Release Date | Multilingual / Indic Benchmarks |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `qwen2.5:3b` *(baseline)* | 3.09B (2.77B non-emb) `[Official]` | 1.9 GB (`Q4_K_M`) `[Official]` | Indirect (29+ langs; Hindi not named in short list) `[Official]` | Qwen Research (non-commercial) `[Official]` | Sep 19, 2024 `[Official]` | MMLU 64.4%, IFEval 58.2%, MGSM 46.11% `[Official]`; ~30.1% Indic avg `[3rd-party]` |
| `llama3.2:3b` *(req. cmp)* | 3.21B *(>3.0B)* `[Official]` | 2.0 GB (`Q4_K_M`) `[Official]` | **Yes** (8 official langs) `[Official]` | Llama 3.2 Community `[Official]` | Sep 25, 2024 `[Official]` | Hindi MMLU 43.31%, MGSM 58.2%, IFEval 77.4% `[Official]`; ~27–30% Indic `[3rd-party]` |
| `qwen3.5:2b` | ~2.27B (incl. vision) `[Official]` | 2.7 GB (`~2.7–3.1 GB` default) `[Official]` | **Yes** (201 langs/dialects) `[Official]` | Apache 2.0 `[Official]` | Mar 2, 2026 `[Official]` | MMMLU/Global-MMLU ~56.9–63.1%, IFEval 61.2% / 78.6% (think) `[Official/3rd-party]` |
| `qwen3:1.7b` | 2.03B (1.4B non-emb) `[Official]` | 1.4 GB (`Q4_K_M`) `[Official]` | **Yes** (119 langs/dialects) `[Official]` | Apache 2.0 `[Official]` | Apr 29, 2025 `[Official]` | MMMLU 71.42%, MGSM 67.74% (base) `[Official]` |
| `gemma3:1b` | 1.0B (text-only) `[Official]` | ~806 MB (`Q4_K_M`) `[Official]` | **Yes** (140+ lang tokenizer; 1B caveat) `[Official]` | Gemma Terms of Use `[Official]` | Mar 12, 2025 `[Official]` | `1b-it` IFEval 80.2% `[Official]`; 1B PT Global-MMLU-Lite 34.2%, MGSM 2.04% `[Official]` |
| `lfm2.5-thinking:1.2b` | 1.17B `[Official]` | 731 MB (`Q4_K_M`) `[Official]` | No / subset `[Official]` | LFM Open v1.0 (<$10M rev) `[Official]` | Jan 2026 `[3rd-party]` | MMLU 55.23%, MMMLU 46.73%, MGSM 55.04%, IFEval 74.89% `[Official]` |
| `LiquidAI/lfm2.5-2.6b` *(ns)* | 2.69B `[Official]` | ~1.7 GB (`Q4_K_M`) `[Official]` | **Yes** (16 langs incl. Hindi) `[Official]` | LFM Open v1.0 (<$10M rev) `[Official]` | Aug 2026 `[Official]` | MMMLU 55.39%, MGSM 74.32%, IFEval 79.56% (evals omit Hindi) `[Official]` |

*Note: No published Hinglish code-mixing JSON-extraction benchmark exists for these <=3B models; Indic/multilingual scores above are standard academic suites.*

## 2025–2026 Families Checked & Excluded

- **Gemma 3n E2B / Gemma 4 E2B** (`gemma3n:e2b`, `gemma4:e2b`): Excluded — "effective 2B" models holding ~5.1B–6B raw parameters (~7.2 GB for `gemma4:e2b`). `[Official]`
- **Ministral 3 3B** (`ministral-3:3b`): Excluded — ~3.4B raw parameters (~3.0 GB). `[Official]`
- **Granite 4.0 Micro** (`granite4:3b`, Oct 2025, Apache 2.0): Excluded — ~3.2B–3.4B raw parameters (Granite 4.2 3B ~3.7B), and Granite 4's 12 official languages omit Hindi (`granite4:1b` also omits Hindi). `[Official]`
- **SmolLM3** (`alibayram/smollm3`, Jul 2025, Apache 2.0): Excluded — ~3.08B params, community-only Ollama upload, supports 6 European languages (no Hindi). `[3rd-party]`
- **Phi**: No <=3B instruction model in Ollama (`phi3:mini` / `phi4-mini` are 3.8B). `[Official]`
- **Sarvam / Indic**: `sarvam-1` (2B, Oct 2024, Non-Commercial) is a **base** completion model (not instruction-tuned) in community Ollama namespaces (`mashriram/sarvam-1`); `sarvam-m` (24B) exceeds 3B. `[Official]`

## Recommendation: Compare `qwen3.5:2b` Against `qwen2.5:3b`

Test **`qwen3.5:2b`** as the second local model against `qwen2.5:3b`:
1. **Hinglish & Devanagari coverage:** Expands linguistic coverage to 201 languages/dialects with a 248K vocabulary `[Official]`, improving subword handling of mixed Latin/Devanagari tokens over Qwen2.5's 29-language mix.
2. **CPU + JSON fit:** Its hybrid Gated DeltaNet architecture scales linearly across context `[Official]`, fits comfortably in 16 GB RAM at its ~2.7 GB default download, and pairs with Ollama's JSON schema constraint + thinking disabled (`think: false` / `/no_think`) for fast CPU extraction.
3. **Licensing & fallback:** Fixes `qwen2.5:3b`'s non-commercial Qwen Research License with **Apache 2.0** `[Official]`. *(If `qwen3.5:2b` at ~2.7 GB / vision overhead proves too slow on CPU, test `qwen3:1.7b` at 1.4 GB `Q4_K_M` as the pure-text runner-up.)*

## Sources

- `[Official]` Ollama Library: [qwen2.5](https://ollama.com/library/qwen2.5) · [llama3.2](https://ollama.com/library/llama3.2) · [qwen3.5](https://ollama.com/library/qwen3.5) · [qwen3](https://ollama.com/library/qwen3) · [gemma3](https://ollama.com/library/gemma3) · [lfm2.5-thinking](https://ollama.com/library/lfm2.5-thinking) · [LiquidAI/lfm2.5-2.6b](https://ollama.com/LiquidAI/lfm2.5-2.6b) · [granite4](https://ollama.com/library/granite4) · [ministral-3](https://ollama.com/library/ministral-3)
- `[Official]` Cards & Reports: [Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) · [Llama-3.2-3B-Instruct](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct) · [Qwen3 Tech Report](https://arxiv.org/abs/2505.09388) · [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) · [Gemma 3 Tech Report](https://arxiv.org/abs/2503.19786) · [Granite-4.0-Micro](https://huggingface.co/ibm-granite/granite-4.0-micro)
- `[3rd-party]` Independent summaries & trackers: Indic evals & ModelScope/aggregator scores, release-date trackers (`llm-releases.com`, `atomic.chat`, `llm-stats.com`), and community Ollama tags (`alibayram/smollm3`, `mashriram/sarvam-1`) noted in search results.
