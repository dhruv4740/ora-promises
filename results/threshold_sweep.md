# Extraction F1 across promise match thresholds

Command: `python scripts/threshold_sweep.py`

| Backend | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 |
| --- | --- | --- | --- | --- | --- | --- |
| ollama | 0.417 | 0.417 | 0.417 | 0.400 | 0.383 | 0.367 |
| ollama_fewshot | 0.698 | 0.698 | 0.698 | 0.685 | 0.658 | 0.604 |
| ollama_decide | 0.844 | 0.844 | 0.833 | 0.800 | 0.756 | 0.733 |
| gemini | 0.894 | 0.894 | 0.885 | 0.875 | 0.846 | 0.837 |
| gemini_noredact | 0.895 | 0.895 | 0.886 | 0.867 | 0.829 | 0.829 |

The published results use threshold 0.5.
