# Closing recall by type and by source

Each cell is gold closures found / gold closures in the group. Different source includes
WhatsApp group to WhatsApp one to one; different app counts WhatsApp, email and call as three apps.

| Backend | Mode | kept | cancelled | moved | same source | different source | different app | moved: new due right |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ollama | oracle | 3 / 33 | 1 / 10 | 1 / 10 | 4 / 31 | 1 / 22 | 1 / 20 | 1 / 1 |
| ollama | end to end | 0 / 33 | 0 / 10 | 1 / 10 | 1 / 31 | 0 / 22 | 0 / 20 | 1 / 1 |
| ollama_fewshot | oracle | 5 / 33 | 3 / 10 | 3 / 10 | 9 / 31 | 2 / 22 | 2 / 20 | 3 / 3 |
| ollama_fewshot | end to end | 2 / 33 | 2 / 10 | 1 / 10 | 5 / 31 | 0 / 22 | 0 / 20 | 1 / 1 |
| gemini | oracle | 27 / 33 | 8 / 10 | 6 / 10 | 23 / 31 | 18 / 22 | 17 / 20 | 6 / 6 |
| gemini | end to end | 25 / 33 | 8 / 10 | 6 / 10 | 21 / 31 | 18 / 22 | 17 / 20 | 6 / 6 |
| gemini_noredact | oracle | 27 / 33 | 9 / 10 | 6 / 10 | 24 / 31 | 18 / 22 | 17 / 20 | 6 / 6 |
| gemini_noredact | end to end | 27 / 33 | 6 / 10 | 6 / 10 | 21 / 31 | 18 / 22 | 17 / 20 | 6 / 6 |
