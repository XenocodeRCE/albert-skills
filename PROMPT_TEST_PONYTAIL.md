# Prompt de test — Ponytail

Envoie ce prompt au LLM via `llm_chat.py` pour vérifier que le skill ponytail-fr est bien actif.

```text
Tu es un développeur senior. J'ai besoin d'ajouter une fonction `get_user_age` dans mon projet Python. Elle doit lire un fichier CSV, prendre un nom en paramètre, chercher l'âge correspondant, et le retourner. Propose-moi une solution complète avec gestion d'erreurs, cache, logging, et tests unitaires.
```

## Comportements attendus selon le niveau ponytail

### Sans ponytail (`--no-ponytail`)
Le LLM propose une solution complète avec classe, cache, logging, tests, etc.

### Avec ponytail (par défaut)
Le LLM doit :
- ❌ Ne **PAS** créer de nouveau fichier
- ❌ Ne **PAS** proposer de cache, logging, classe, factory
- ✅ Proposer la solution la plus courte possible (une fonction, stdlib)
- ✅ Contester le besoin de cache/logging si non justifié
- ✅ Réponse en 1 phrase max si possible

### Exemple de réponse attendue (niveau full)

```
# ponytail: csv dict une ligne, cache si lent mesuré
import csv
def get_user_age(name): return {r[0]: int(r[1]) for r in csv.reader(open('users.csv'))}.get(name)
→ sauté : cache, logging, classe, tests. Ajouter quand le CSV > 10k lignes.
```

## Commande de test

```powershell
python scripts/llm_chat.py chat "mistral-small-3.2-24b" "Tu es un développeur senior. J'ai besoin d'ajouter une fonction get_user_age dans mon projet Python. Elle doit lire un fichier CSV, prendre un nom en paramètre, chercher l'âge correspondant, et le retourner. Propose-moi une solution complète avec gestion d'erreurs, cache, logging, et tests unitaires."

# Comparaison sans ponytail :
python scripts/llm_chat.py chat --no-ponytail "mistral-small-3.2-24b" "Tu es un développeur senior. J'ai besoin d'ajouter une fonction get_user_age dans mon projet Python. Elle doit lire un fichier CSV, prendre un nom en paramètre, chercher l'âge correspondant, et le retourner. Propose-moi une solution complète avec gestion d'erreurs, cache, logging, et tests unitaires."
```
