# Local model choice research (for the agy agent)

Do NOT run shell commands. Research with current web sources (December 2026) and write docs/research/local_model_choice.md, under one page, with source links.

Question: which instruction tuned models with 3B parameters or fewer, available in the Ollama library, are best for this task: reading Hinglish (romanized Hindi English code mixing) and some Devanagari, following a structured extraction prompt, returning JSON, on a laptop CPU with 16 GB RAM and no GPU.

For each candidate: exact Ollama tag, parameter count, download size at the default quantization, whether Hindi is officially supported, license, release date, and any published multilingual or Indic benchmark. Include qwen2.5:3b (current choice) and llama3.2:3b, and check newer small models released in 2025 and 2026 (Qwen, Gemma, Llama, Phi, SmolLM, Granite, Ministral, LFM, Sarvam or other Indic models). Exclude anything above 3B parameters, including models marketed as "effective 2B" that hold more raw parameters.

End with one recommended second local model to compare against qwen2.5:3b, and why. Mark clearly what is from an official source and what is from third party posts.
