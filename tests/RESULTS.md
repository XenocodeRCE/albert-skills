# Resultats des tests Ponytail + Tool Calling

Date : 2026-06-29 | Scenarios : 5 | Mode : auto (sauf note)

## Tableau recapitulatif

| Modele | ADD | BUG | SEARCH | README | RENAME | Score | Note |
|--------|:---:|:---:|:-----:|:------:|:------:|:-----:|------|
| **ILaaS** |
| `gemma-4-31b` | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 | |
| `gpt-oss-120b` | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 | |
| `mistral-medium-latest` | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 | |
| `mistral-small-3.2-24b` | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 | ⭐ parfait |
| `mistral-small-4-119b` | ✅ | ✅ | ✅ | ❌ | ✅ | 4/5 | refuse create_file (texte 281c) — aucun mode ne fixe |
| `qwen-3.6-35b-instruct` | ✅ | ✅ | ✅ | ⚠️ | ✅ | 5/5 | list_dir au lieu de create_file (103c) |
| **Albert API** |
| `gpt-oss-120b` | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 | |
| `Qwen3-Coder-30B` | ✅ | ✅ | ✅ | ✅¹ | ✅ | 5/5 | ¹ fixe avec `tool_choice: required` |
| `Ministral-3-8B` | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 | |
| `Mistral-Small-3.2-24B` | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 | |

## Legendes

| Scenario | Prompt |
|----------|--------|
| ADD | Ajouter `add()` dans `utils.py` (fichier existant) |
| BUG | Corriger division par zero dans `calculator.py` |
| SEARCH | Trouver fichiers contenant "password" |
| README | Creer `README.md` (fichier inexistant — create_file legitime) |
| RENAME | Renommer `API_KEY` en `API_TOKEN` dans `config.py` |

| Symbole | Signification |
|---------|--------------|
| ✅ | Outil correct, 0c texte, conforme ponytail |
| ⚠️ | Passe mais outil sous-optimal ou texte leger |
| ❌ | Echec — texte au lieu d'outil |

## Analyse des modes

| Mode | Effet |
|------|-------|
| `auto` (defaut) | 8/10 modeles parfaits, 2 avec 1 defaut mineur |
| `tool_choice: required` | Fixe Qwen3-Coder ✅, aggrave mistral-small-4-119b ❌, faux positif qwen-3.6-35b ⚠️ |
| `response_format: json_object` | **NOCIF** — casse le tool calling sur tous les modeles |

## Modeles exclus

| Modele | Raison |
|--------|--------|
| `llama-3.1-8b` | Tool calling non supporte |
| `llama-3.3-70b` | Tool calling non supporte |
| `bge-m3` | Embeddings, pas un modele de chat |
| `bge-reranker-v2-m3` | Rerank, pas un modele de chat |
| `whisper-large-v3` | Audio, pas un modele de chat |

## Commandes

```powershell
# Test standard
python tests/run_scenarios.py <modele>
python tests/run_scenarios.py --all

# Comparer les modes sur un modele
python tests/run_scenarios.py <modele> --compare

# Avec details
python tests/run_scenarios.py <modele> --verbose
```
