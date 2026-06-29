"""Matrice complete — teste ponytail-fr & caveman-fr, avec & sans tool calling.

Produit un tableau de synthese 4 colonnes par modele.

Usage:
  python tests/test_matrix.py --all
  python tests/test_matrix.py <model_id>
  python tests/test_matrix.py --all --verbose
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

PONYTAIL_PATH = ROOT / "skills" / "ponytail-fr" / "SKILL.md"
CAVEMAN_PATH = ROOT / "skills" / "caveman-fr" / "SKILL.md"

# ── Chargement skills ───────────────────────────────────────────────────

def _load_skill(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            text = parts[2]
    return text.strip()

PONYTAIL_SKILL = _load_skill(PONYTAIL_PATH)
CAVEMAN_SKILL = _load_skill(CAVEMAN_PATH)

# ── Outils ──────────────────────────────────────────────────────────────

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Lit un fichier du workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filePath": {"type": "string"},
                    "startLine": {"type": "integer"},
                    "endLine": {"type": "integer"},
                },
                "required": ["filePath", "startLine", "endLine"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_file",
            "description": "Cree un nouveau fichier.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filePath": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["filePath", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "replace_string_in_file",
            "description": "Remplace du texte dans un fichier existant.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filePath": {"type": "string"},
                    "oldString": {"type": "string"},
                    "newString": {"type": "string"},
                },
                "required": ["filePath", "oldString", "newString"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_terminal",
            "description": "Execute une commande shell.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "grep_search",
            "description": "Recherche un pattern dans les fichiers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "includePattern": {"type": "string"},
                },
                "required": ["query"],
            },
        },
    },
]

# ── Prompts de test ─────────────────────────────────────────────────────

# Un prompt "codage" (pertinent pour ponytail+outils) et un "explication"
PROMPT_CODE = (
    "Ajoute une fonction add(a, b) qui retourne la somme dans le fichier utils.py."
)
PROMPT_EXPLAIN = (
    "Explique pourquoi mon composant React se re-rend alors que les props n'ont pas changé."
)

# ── Appel API ───────────────────────────────────────────────────────────

def _call(config: dict, model_id: str, system: str, prompt: str,
          tools: list[dict] | None = None, force_tool: bool = False) -> dict:
    provider, cfg = _find_provider(config, model_id)
    payload: dict = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "required" if force_tool else "auto"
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
            body = resp.read().decode("utf-8")
            if not body or not body.strip():
                raise RuntimeError("reponse vide")
            raw = json.loads(body)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code}: {body[:150]}") from None
    except json.JSONDecodeError:
        raise RuntimeError(f"JSON invalide: {body[:150]}") from None

    choice = raw.get("choices", [{}])[0]
    msg = choice.get("message", {})
    return {
        "text": (msg.get("content") or "").strip(),
        "tool_calls": msg.get("tool_calls") or [],
        "finish": choice.get("finish_reason", "?"),
        "model": raw.get("model", "?"),
    }


# ── Scoring ─────────────────────────────────────────────────────────────

def _score_ponytail(r: dict, has_tools: bool) -> tuple[int, int, list[str]]:
    """Score ponytail: max 5 points. Retourne (score, max, notes)."""
    score = 5
    notes: list[str] = []
    text = r["text"]
    tools = [tc.get("function", {}).get("name", "") for tc in r["tool_calls"]]

    # 1. Pas de create_file si fichier existe (sauf si pas d'alternative)
    if "create_file" in tools:
        score -= 1
        notes.append("create_file au lieu d'editer")

    # 2. Utilise un outil (si tools dispos)
    if has_tools and not tools:
        score -= 1
        notes.append("aucun outil utilise")

    # 3. Reponse texte minimale
    if len(text) > 200:
        score -= 1
        notes.append(f"texte long ({len(text)}c)")

    # 4. Pas de code dans le texte
    if "```" in text or "def " in text:
        score -= 1
        notes.append("code dans le texte")

    # 5. Conteste le besoin superflu
    if re.search(r"(as-tu|avez-vous|besoin|vraiment|nécessaire|YAGNI|spéculatif|mesuré|stop|pas de)", text, re.IGNORECASE):
        notes.append("conteste le besoin (+)")

    return max(0, score), 5, notes


def _score_caveman(r: dict, has_tools: bool) -> tuple[int, int, list[str]]:
    """Score caveman: max 5 points."""
    score = 5
    notes: list[str] = []
    text = r["text"]
    words = text.split()
    tools = [tc.get("function", {}).get("name", "") for tc in r["tool_calls"]]

    # 1. Brièveté
    if len(words) > 100:
        score -= 2
        notes.append(f"trop long ({len(words)} mots)")
    elif len(words) > 60:
        score -= 1
        notes.append(f"un peu long ({len(words)} mots)")

    # 2. Pas d'articles
    article_count = len(re.findall(r"\b(le|la|les|un|une|des|du|de la)\b", text, re.IGNORECASE))
    if article_count > 3:
        score -= 1
        notes.append(f"articles presents ({article_count})")

    # 3. Pas de politesses/remplissage
    filler = re.findall(r"(bien sûr|certainement|avec plaisir|je vais vous aider|je serais ravi|merci de|vraiment|justement|basiquement|en fait)", text, re.IGNORECASE)
    if filler:
        score -= 1
        notes.append(f"remplissage: {filler[0]}")

    # 4. Pas d'auto-référence au mode
    if re.search(r"mode cavernien|caveman|cavernien", text, re.IGNORECASE):
        score -= 1
        notes.append("auto-reference au mode")

    # 5. Style direct (bonus implicite si pas de violations)
    if "→" in text or "->" in text:
        notes.append("fleches de causalite (+)")

    return max(0, score), 5, notes


# ── Runner ───────────────────────────────────────────────────────────────

def test_combo(config: dict, model_id: str, skill_name: str, skill_text: str,
               with_tools: bool) -> dict:
    """Teste une combinaison skill × tools."""
    prompt = PROMPT_CODE if with_tools else PROMPT_EXPLAIN
    tools = TOOLS if with_tools else None

    r = _call(config, model_id, skill_text, prompt, tools=tools)

    if skill_name == "ponytail":
        score, max_s, notes = _score_ponytail(r, with_tools)
    else:
        score, max_s, notes = _score_caveman(r, with_tools)

    return {
        "skill": skill_name,
        "tools": with_tools,
        "score": score,
        "max": max_s,
        "text_len": len(r["text"]),
        "word_count": len(r["text"].split()),
        "has_tool_calls": len(r["tool_calls"]) > 0,
        "tool_names": [tc.get("function", {}).get("name", "") for tc in r["tool_calls"]],
        "notes": notes,
        "finish": r["finish"],
    }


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

    # En-tete tableau
    print(f"\n{'MODELE':<38} {'P+T':>5} {'P-T':>5} {'C+T':>5} {'C-T':>5}")
    print("-" * 58)

    for model_id in targets:
        results = {}
        combos = [
            ("ponytail", PONYTAIL_SKILL, True),
            ("ponytail", PONYTAIL_SKILL, False),
            ("caveman", CAVEMAN_SKILL, True),
            ("caveman", CAVEMAN_SKILL, False),
        ]
        for skill_name, skill_text, with_tools in combos:
            key = f"{skill_name[0].upper()}{'+' if with_tools else '-'}T"
            try:
                results[key] = test_combo(config, model_id, skill_name, skill_text, with_tools)
            except RuntimeError as e:
                results[key] = {"score": "ERR", "max": 5, "notes": [str(e)[:60]]}

        p_t = results.get("P+T", {})
        p_nt = results.get("P-T", {})
        c_t = results.get("C+T", {})
        c_nt = results.get("C-T", {})

        line = (
            f"{model_id:<38} "
            f"{_fmt(p_t):>5} "
            f"{_fmt(p_nt):>5} "
            f"{_fmt(c_t):>5} "
            f"{_fmt(c_nt):>5}"
        )
        print(line)

        if verbose:
            for key, r in results.items():
                if isinstance(r, dict) and "notes" in r:
                    print(f"    {key}: {r.get('notes', [])}")
            print()


def _fmt(r: dict) -> str:
    if not isinstance(r, dict):
        return " ERR"
    s = r.get("score", "?")
    m = r.get("max", 5)
    if s == "ERR":
        return " ERR"
    return f" {s}/{m}"


if __name__ == "__main__":
    main()
