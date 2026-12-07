# Local model sweep (extraction only)

Same extraction prompt and pipeline as run_eval.py, from caches; closing not run here.

| Backend | Model | Params | Quant | License | Ext P | Ext R | Ext F1 [95% CI] | Median (s) | p90 (s) |
|---|---|---|---|---|---|---|---|---|---|
| ollama | qwen2.5:3b | 3.1B | Q4_K_M | Qwen RESEARCH LICENSE AGREEMENT | 0.962 | 0.266 | 0.417 [0.30, 0.52] | 6.77 | 8.69 |
| ollama_fewshot | qwen2.5:3b | 3.1B | Q4_K_M | Qwen RESEARCH LICENSE AGREEMENT | 0.946 | 0.553 | 0.698 [0.61, 0.78] | 7.13 | 12.63 |
| ollama_decide | qwen2.5:3b | 3.1B | Q4_K_M | Qwen RESEARCH LICENSE AGREEMENT | 0.872 | 0.798 | 0.833 [0.77, 0.89] | 9.66 | 16.11 |
| ollama_decide_qwen3_5_2b | qwen3.5:2b | 1.9B | Q8_0 | Apache License | 0.703 | 0.883 | 0.783 [0.71, 0.84] | 11.54 | 17.73 |
| ollama_fewshot_qwen3_5_2b | qwen3.5:2b | 1.9B | Q8_0 | Apache License | 0.958 | 0.245 | 0.390 [0.27, 0.49] | 8.14 | 10.21 |
