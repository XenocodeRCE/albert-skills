# Graph Report - .  (2026-06-29)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 90 nodes · 161 edges · 14 communities (12 shown, 2 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 3 edges (avg confidence: 0.75)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4a223015`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- [[_COMMUNITY_Ponytail-Caveman Scoring|Ponytail-Caveman Scoring]]
- [[_COMMUNITY_Model Scenario Testing|Model Scenario Testing]]
- [[_COMMUNITY_Caveman Skill Testing|Caveman Skill Testing]]
- [[_COMMUNITY_Ponytail Skill Testing|Ponytail Skill Testing]]
- [[_COMMUNITY_LLM Chat Interface|LLM Chat Interface]]
- [[_COMMUNITY_Tool-Calling Compatibility|Tool-Calling Compatibility]]
- [[_COMMUNITY_Skill Test Results|Skill Test Results]]
- [[_COMMUNITY_Graphify ILaaS Hooks|Graphify ILaaS Hooks]]
- [[_COMMUNITY_Ponytail Tool Compliance|Ponytail Tool Compliance]]
- [[_COMMUNITY_Chat Response Normalizer|Chat Response Normalizer]]
- [[_COMMUNITY_Tool-Calling Support Check|Tool-Calling Support Check]]
- [[_COMMUNITY_Faulty Calculator Tests|Faulty Calculator Tests]]
- [[_COMMUNITY_Utility Functions|Utility Functions]]

## God Nodes (most connected - your core abstractions)
1. `_find_provider()` - 12 edges
2. `list_all_models()` - 11 edges
3. `load_config()` - 10 edges
4. `main()` - 10 edges
5. `load_skill()` - 8 edges
6. `chat()` - 7 edges
7. `test_tool_calling()` - 6 edges
8. `test_ponytail_tools()` - 6 edges
9. `run_scenario()` - 6 edges
10. `test_combo()` - 6 edges

## Surprising Connections (you probably didn't know these)
- `main()` --calls--> `load_config()`  [EXTRACTED]
  tests/run_scenarios.py → scripts/llm_chat.py
- `main()` --calls--> `load_config()`  [EXTRACTED]
  tests/test_caveman.py → scripts/llm_chat.py
- `main()` --calls--> `load_config()`  [EXTRACTED]
  tests/test_ponytail.py → scripts/llm_chat.py
- `run_scenario()` --calls--> `load_skill()`  [EXTRACTED]
  tests/run_scenarios.py → scripts/llm_chat.py
- `compatible_models()` --calls--> `list_all_models()`  [EXTRACTED]
  tests/test_caveman.py → scripts/llm_chat.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Test Scenarios** — tests_run_scenarios, tests_test_matrix, tests_test_ponytail, tests_test_caveman [EXTRACTED 0.75]
- **Ponytail and Caveman Skills** — skills_caveman_SKILL, skills_caveman-fr_SKILL, skills_ponytail-fr_SKILL [INFERRED 0.75]
- **Graphify Related Skills** — skills_graphify_SKILL, skills_graphify_SKILL_2 [EXTRACTED 0.75]

## Communities (14 total, 2 thin omitted)

### Community 0 - "Ponytail-Caveman Scoring"
Cohesion: 0.20
Nodes (14): Path, load_config(), _call(), compatible_models(), _fmt(), _load_skill(), main(), Matrice complete — teste ponytail-fr & caveman-fr, avec & sans tool calling. (+6 more)

### Community 1 - "Model Scenario Testing"
Cohesion: 0.27
Nodes (10): list_all_models(), Retourne la liste unifiée de tous les modèles (depuis le cache local)., _api_request(), compatible_models(), main(), print_result(), Test runner — evalue les modeles sur des scenarios ponytail + tool calling.  U, Modeles chat avec tool calling. (+2 more)

### Community 2 - "Caveman Skill Testing"
Cohesion: 0.36
Nodes (9): _find_provider(), _analyze(), _call(), compatible_models(), load_caveman_skill(), main(), print_result(), Test du skill caveman-fr — le modele compresse-t-il bien sa reponse ?  Usage: (+1 more)

### Community 3 - "Ponytail Skill Testing"
Cohesion: 0.33
Nodes (9): load_skill(), Charge le skill ponytail-fr et retire le frontmatter YAML., _call(), _check_violations(), compatible_models(), main(), print_result(), Test du skill ponytail-fr — le modele respecte-t-il les regles paresseuses ? (+1 more)

### Community 4 - "LLM Chat Interface"
Cohesion: 0.33
Nodes (4): Prompt de test — Ponytail, print_response(), LLM Chat - interroge tous les modeles ILaaS et Albert API depuis un seul script., Affiche la réponse normalisée de façon lisible.

### Community 5 - "Tool-Calling Compatibility"
Cohesion: 0.33
Nodes (6): _analyse_tool_sens(), main(), _ponytail_ok(), print_models(), Retourne les IDs des modeles chat compatibles tool calling., Analyse si le choix d'outil a du sens pour 'ajouter add() dans utils.py'.

### Community 6 - "Skill Test Results"
Cohesion: 0.33
Nodes (6): Caveman-fr Skill, Caveman Skill, Graphify Skill, Graphify Skill (Honesty Rules), Ponytail-fr Skill, Résultats des tests Ponytail + Tool Calling

### Community 7 - "Graphify ILaaS Hooks"
Cohesion: 0.40
Nodes (3): _patch_openai_for_ilaas(), Hook Graphify pour ILaaS — traduit max_completion_tokens -> max_tokens.  Usage, Patch le client OpenAI pour traduire max_completion_tokens -> max_tokens + loggi

### Community 8 - "Ponytail Tool Compliance"
Cohesion: 0.50
Nodes (4): _api_request(), Teste si un modele respecte les regles ponytail avec tool calling.      Verifi, GET si payload=None, POST sinon. Gere les erreurs HTTP., test_ponytail_tools()

### Community 9 - "Chat Response Normalizer"
Cohesion: 0.50
Nodes (4): chat(), _normalize_chat_response(), Normalise les différences ILaaS vs Albert API en un format unique., Envoie une requête chat au bon provider et normalise la réponse.

### Community 10 - "Tool-Calling Support Check"
Cohesion: 0.50
Nodes (4): _normalize_tool_response(), Teste si un modèle supporte le tool calling., Extrait les tool calls de la réponse, ou signale l'absence., test_tool_calling()

## Knowledge Gaps
- **2 isolated node(s):** `Prompt de test — Ponytail`, `Graphify Skill (Honesty Rules)`
  These have ≤1 connection - possible missing edges or undocumented components.
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `_find_provider()` connect `Caveman Skill Testing` to `Ponytail-Caveman Scoring`, `Model Scenario Testing`, `Ponytail Skill Testing`, `LLM Chat Interface`, `Ponytail Tool Compliance`, `Chat Response Normalizer`, `Tool-Calling Support Check`?**
  _High betweenness centrality (0.088) - this node is a cross-community bridge._
- **Why does `list_all_models()` connect `Model Scenario Testing` to `Ponytail-Caveman Scoring`, `Caveman Skill Testing`, `Ponytail Skill Testing`, `LLM Chat Interface`, `Tool-Calling Compatibility`?**
  _High betweenness centrality (0.083) - this node is a cross-community bridge._
- **Why does `load_config()` connect `Ponytail-Caveman Scoring` to `Model Scenario Testing`, `Caveman Skill Testing`, `Ponytail Skill Testing`, `LLM Chat Interface`, `Tool-Calling Compatibility`?**
  _High betweenness centrality (0.060) - this node is a cross-community bridge._
- **What connects `LLM Chat - interroge tous les modeles ILaaS et Albert API depuis un seul script.`, `Charge le skill ponytail-fr et retire le frontmatter YAML.`, `GET si payload=None, POST sinon. Gere les erreurs HTTP.` to the rest of the system?**
  _27 weakly-connected nodes found - possible documentation gaps or missing edges._