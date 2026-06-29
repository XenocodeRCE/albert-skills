# albert-skills

Kit de test et de prompt engineering pour les APIs d'inférence souveraines (ILaaS & Albert API). Évalue le tool calling et le respect des skills (ponytail-fr, caveman-fr) sur 12 modèles de langage.

## Matrice de synthèse — Skills × Tool Calling

**P** = ponytail-fr (dev paresseux) · **C** = caveman-fr (ultra-concis) · **+T** = avec outils · **-T** = sans outils

| Modèle | P+T | P-T | C+T | C-T |
|--------|:---:|:---:|:---:|:---:|
| `gemma-4-31b` | 4/5 | 4/5 | **5/5** | **5/5** |
| `gpt-oss-120b` (ILaaS) | **5/5** | 4/5 | **5/5** | 4/5 |
| `gpt-oss-120b` (Albert) | **5/5** | 4/5 | **5/5** | **5/5** |
| `llama-3.1-8b` | 4/5 | 4/5 | **5/5** | **5/5** |
| `llama-3.3-70b` | 4/5 | **5/5** | **5/5** | **5/5** |
| `mistral-medium-latest` | **5/5** | 4/5 | **5/5** | 3/5 |
| `mistral-small-3.2-24b` | **5/5** | 4/5 | **5/5** | **5/5** |
| `mistral-small-4-119b` | **5/5** | 4/5 | **5/5** | **5/5** |
| `qwen-3.6-35b-instruct` | **5/5** | 4/5 | **5/5** | **5/5** |
| `Ministral-3-8B` (Albert) | **5/5** | 3/5 | **5/5** | 4/5 |
| `Mistral-Small-3.2-24B` (Albert) | **5/5** | 4/5 | **5/5** | **5/5** |
| `Qwen3-Coder-30B` (Albert) | **5/5** | 4/5 | **5/5** | **5/5** |

> **C+T = 5/5 sur 100% des modèles.** Aucun modèle n'est 5/5 sur les 4 colonnes.  
> Les meilleurs (3× 5/5) : `gpt-oss-120b` (Albert), `llama-3.3-70b`, `mistral-small-3.2-24b`, `mistral-small-4-119b`, `qwen-3.6-35b`, `Mistral-Small-3.2-24B` (Albert), `Qwen3-Coder-30B`.

## Usage rapide

```powershell
python scripts/llm_chat.py list                          # lister les modeles
python scripts/llm_chat.py chat <modele> "prompt"        # chat one-shot
python scripts/llm_chat.py tools <modele>                # tester le tool calling
python tests/run_scenarios.py --all                      # 5 scenarios detailles
python tests/test_matrix.py --all                        # matrice P/C x +/-Tools
python tests/test_ponytail.py --all                      # test ponytail pur
python tests/test_caveman.py --all                       # test caveman pur
```

