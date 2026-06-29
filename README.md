# albert-skills

Kit de test et de prompt engineering pour les APIs d'inférence souveraines (ILaaS & Albert API). Évalue le tool calling, le respect des skills (ponytail-fr) et la conformité aux règles de développement paresseux sur 10 modèles de langage.

## Resultats — Ponytail + Tool Calling

| Modele | ADD | BUG | SEARCH | README | RENAME | Score |
|--------|:---:|:---:|:-----:|:------:|:------:|:-----:|
| `gemma-4-31b` | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 |
| `gpt-oss-120b` (ILaaS) | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 |
| `gpt-oss-120b` (Albert) | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 |
| `mistral-medium-latest` | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 |
| `mistral-small-3.2-24b` | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 |
| `mistral-small-4-119b` | ✅ | ✅ | ✅ | ❌ | ✅ | 4/5 |
| `qwen-3.6-35b-instruct` | ✅ | ✅ | ✅ | ⚠️ | ✅ | 5/5 |
| `Ministral-3-8B` | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 |
| `Mistral-Small-3.2-24B` (Albert) | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 |
| `Qwen3-Coder-30B` | ✅ | ✅ | ✅ | ✅¹ | ✅ | 5/5 |

> ¹ Fixé avec `tool_choice: required`. `llama-3.1-8b` et `llama-3.3-70b` exclus (tool calling non supporté).

## Usage rapide

```powershell
python scripts/llm_chat.py list                          # lister les modeles
python scripts/llm_chat.py chat <modele> "prompt"        # chat one-shot
python scripts/llm_chat.py tools <modele>                # tester le tool calling
python scripts/llm_chat.py ponytest <modele>             # test ponytail + tools
python tests/run_scenarios.py --all                      # 5 scenarios sur 10 modeles
```

