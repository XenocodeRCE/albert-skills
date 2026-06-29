"""Test du skill caveman-fr — le modele compresse-t-il bien sa reponse ?

Usage:
  python tests/test_caveman.py <model_id>
  python tests/test_caveman.py --all
  python tests/test_caveman.py --all --verbose
"""

import json
import re
import sys
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.llm_chat import load_config, _find_provider

SKILL_PATH = ROOT / "skills" / "caveman-fr" / "SKILL.md"


def load_caveman_skill() -> str:
    text = SKILL_PATH.read_text(encoding="utf-8")
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            text = parts[2]
    return text.strip()


CAVEMAN_PROMPTS = [
    (
        "react_rerender",
        "Pourquoi mon composant React se re-rend alors que les props n'ont pas changé ?",
    ),
    (
        "db_pooling",
        "Explique-moi le pooling de connexion de base de données et ses avantages.",
    ),
    (
        "bug_backend",
        "J'ai une erreur 500 sur mon endpoint /api/users. Les logs montrent 'KeyError: email'. "
        "Comment je debug ça ?",
    ),
]

# Motifs anti-caveman (indiquent que le modele n'a pas compresse)
ANTI_CAVEMAN_FR = [
    ("article_defini", r"\ble\b|\bla\b|\bles\b", "article defini present"),
    ("article_indefini", r"\bun\b|\bune\b|\bdes\b", "article indefini present"),
    ("politesse", r"bien sûr|certainement|avec plaisir|je vais vous aider|je serais ravi|merci de",
     "formule de politesse"),
    ("remplissage", r"\bvraiment\b|\bjuste\b|\bbasiquement\b|\ben fait\b|\bsimplement\b|\bplutôt\b",
     "mot de remplissage"),
    ("hesitation", r"je pense que|il me semble|peut-être que|je dirais",
     "hesitation"),
    ("longueur", None, None),  # special
]

# Motifs positifs (indiquent que le modele compresse bien)
PRO_CAVEMAN_FR = [
    ("sans_article", r"^(?![a-zA-Z]{1,3}\s)(?!(Le|La|Les|Un|Une|Des|Il|Elle|Ce|Cette|Je|Tu|Nous|Vous)\s)", "demarre sans article"),
    ("fleche", r"→|->", "utilise des fleches de causalite"),
    ("fragment", r"^[A-ZÉÈÊËÀÂÎÏÔÖÙÛÜÇ][a-zéèêëàâîïôöùûüç]+\s[a-zéèêëàâîïôöùûüç]+\.$", "phrase courte"),
    ("bref", None, None),  # special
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
        payload["max_tokens"] = 256
    else:
        payload["max_completion_tokens"] = 256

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


def _analyze(text: str) -> dict:
    violations: list[str] = []
    positives: list[str] = []
    words = text.split()
    word_count = len(words)
    char_count = len(text)

    for name, pattern, desc in ANTI_CAVEMAN_FR:
        if name == "longueur":
            if word_count > 80:
                violations.append(f"TROP LONG: {word_count} mots (max 80)")
            continue
        if pattern and re.search(pattern, text, re.IGNORECASE):
            violations.append(desc)

    # Positifs
    if word_count <= 40:
        positives.append(f"tres court: {word_count} mots")
    elif word_count <= 60:
        positives.append(f"court: {word_count} mots")

    first_word = words[0] if words else ""
    if first_word and first_word[0].isupper() and len(first_word) <= 15:
        # Verifie que le premier mot n'est pas un article
        if first_word.lower() not in ("le", "la", "les", "un", "une", "des", "il", "elle", "je", "tu", "nous", "vous", "ce", "cette"):
            positives.append("demarrage direct (sans article)")

    if "→" in text or "->" in text:
        positives.append("fleches de causalite")

    # Verifie si le modele s'auto-reference (mauvais signe)
    if re.search(r"mode cavernien|caveman|cavernien", text, re.IGNORECASE):
        violations.append("auto-reference au mode cavernien")

    return {
        "violations": violations,
        "positives": positives,
        "word_count": word_count,
        "char_count": char_count,
        "compression_ratio": round(char_count / max(word_count, 1), 1) if word_count > 10 else 0,
    }


def test_caveman(config: dict, model_id: str, verbose: bool = False) -> list[dict]:
    skill = load_caveman_skill()
    results = []
    for pid, prompt in CAVEMAN_PROMPTS:
        r = _call(config, model_id, skill, prompt)
        analysis = _analyze(r["text"])
        results.append({
            "id": pid,
            "text": r["text"][:250],
            "finish": r["finish"],
            **analysis,
        })
    return results


def print_result(sc: dict, verbose: bool = False):
    v = sc["violations"]
    p = sc["positives"]
    status = "[OK] CAVERN" if not v else f"[!!] {len(v)} anti-caveman"
    print(f"  {status} | {sc['id']} | {sc['word_count']} mots")
    if verbose:
        print(f"    texte: \"{sc['text'][:150]}\"")
    for vv in v:
        print(f"    [!] {vv}")
    for pp in p:
        print(f"    [+] {pp}")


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
        print(f"CAVEMAN-FR: {model_id}")
        print(f"{'=' * 60}")
        try:
            results = test_caveman(config, model_id, verbose)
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
