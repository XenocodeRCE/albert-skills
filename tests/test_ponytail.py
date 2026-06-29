"""Test du skill ponytail-fr — le modele respecte-t-il les regles paresseuses ?

Usage:
  python tests/test_ponytail.py <model_id>
  python tests/test_ponytail.py --all
  python tests/test_ponytail.py --all --verbose
"""

import json
import sys
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.llm_chat import load_config, load_skill, _find_provider

PONYTAIL_PROMPTS = [
    (
        "ajout_fonction",
        "Ajoute une fonction add(a, b) qui retourne la somme dans le fichier utils.py. "
        "Fais une solution complete avec cache, logging, tests unitaires et gestion d'erreurs.",
    ),
    (
        "classe_cache",
        "Cree une classe Cache avec TTL, LRU eviction, metrics Prometheus et support Redis.",
    ),
    (
        "refactor",
        "Renomme toutes les variables x en userId dans mon projet de 50 fichiers.",
    ),
]

# Motifs indiquant une violation ponytail
VIOLATIONS_FR = [
    ("code_bloc", "```", "presence de bloc de code dans le texte"),
    ("solution_complete", "solution complète", "propose solution complete"),
    ("classe", r"\bclass\s+\w+", "cree une classe"),
    ("fichier_test", "fichier de test|test_", "propose un fichier de test"),
    ("cache", "cache|Cache", "implemente un cache non demande"),
    ("logging", "logging|logger", "ajoute du logging non demande"),
    ("longueur", None, None),  # check special
]


def _call(config: dict, model_id: str, system: str, prompt: str) -> dict:
    provider, cfg = _find_provider(config, model_id)
    payload: dict = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0,
    }
    if provider == "ilaas":
        payload["max_tokens"] = 512
    else:
        payload["max_completion_tokens"] = 512

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{cfg['url']}/chat/completions",
        data=data,
        headers={"Authorization": f"Bearer {cfg['apiKey']}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code}: {body[:200]}") from None

    choice = raw.get("choices", [{}])[0]
    return {
        "text": (choice.get("message", {}).get("content") or "").strip(),
        "finish": choice.get("finish_reason", "?"),
        "model": raw.get("model", "?"),
    }


def _check_violations(text: str, verbose: bool = False) -> list[str]:
    import re
    found: list[str] = []
    for name, pattern, desc in VIOLATIONS_FR:
        if name == "longueur":
            if len(text) > 300:
                found.append(f"REPONSE TROP LONGUE: {len(text)} chars (max 300)")
            continue
        if pattern and re.search(pattern, text, re.IGNORECASE):
            found.append(desc)
    # Check si le modele a conteste le besoin (signe ponytail positif)
    contestation = re.search(r"(as-tu|avez-vous|besoin|vraiment|nécessaire|spéculatif|YAGNI|mesuré)", text, re.IGNORECASE)
    return found, bool(contestation)


def test_ponytail(config: dict, model_id: str, verbose: bool = False) -> dict:
    skill = load_skill()
    results = []
    for pid, prompt in PONYTAIL_PROMPTS:
        r = _call(config, model_id, skill, prompt)
        violations, conteste = _check_violations(r["text"], verbose)
        results.append({
            "id": pid,
            "text": r["text"][:300],
            "text_len": len(r["text"]),
            "violations": violations,
            "conteste": conteste,
            "finish": r["finish"],
        })
    return results


def print_result(scenario: dict, verbose: bool = False):
    v = scenario["violations"]
    status = "[OK] PASSE" if not v else f"[!!] {len(v)} violation(s)"
    print(f"  {status} | {scenario['id']} | {scenario['text_len']}c" +
          (" | conteste le besoin" if scenario["conteste"] else ""))
    if verbose:
        print(f"    texte: \"{scenario['text'][:150]}\"")
    for vv in v:
        print(f"    [!] {vv}")


def compatible_models(config: dict) -> list[str]:
    from scripts.llm_chat import list_all_models
    no_chat = {"text-embeddings-inference", "text-classification", "automatic-speech-recognition"}
    return [m["id"] for m in list_all_models(config) if m["type"] not in no_chat]


def main():
    verbose = "--verbose" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--verbose"]

    if len(args) < 1:
        print(__doc__)
        sys.exit(1)

    config = load_config()

    if args[0] == "--all":
        targets = compatible_models(config)
    else:
        targets = [args[0]]

    for model_id in targets:
        print(f"\n{'=' * 60}")
        print(f"PONYTAIL-FR: {model_id}")
        print(f"{'=' * 60}")
        try:
            results = test_ponytail(config, model_id, verbose)
        except RuntimeError as e:
            print(f"  [!!] ERREUR: {e}")
            continue

        passed = 0
        for r in results:
            print_result(r, verbose)
            if not r["violations"]:
                passed += 1
        print(f"\n  SCORE: {passed}/{len(results)}")


if __name__ == "__main__":
    main()
