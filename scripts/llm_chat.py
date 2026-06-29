"""LLM Chat - interroge tous les modeles ILaaS et Albert API depuis un seul script.

Usage:
  python scripts/llm_chat.py list                          # lister tous les modeles
  python scripts/llm_chat.py chat <model_id> "ton prompt"  # chat avec un modele
  python scripts/llm_chat.py chat <model_id>               # mode interactif
"""

import json
import sys
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "secret" / "config.json"
SKILL_PATH = ROOT / "skills" / "ponytail-fr" / "SKILL.md"


def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_skill() -> str:
    """Charge le skill ponytail-fr et retire le frontmatter YAML."""
    text = SKILL_PATH.read_text(encoding="utf-8")
    # Retire le frontmatter YAML entre les deux premiers ---
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            text = parts[2]
    return text.strip()


def _api_request(url: str, api_key: str, payload: dict | None = None) -> dict:
    """GET si payload=None, POST sinon. Gere les erreurs HTTP."""
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST" if payload else "GET",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} {e.reason}\n{body}") from None


# -- Modeles -------------------------------------------------------------

def list_all_models(config: dict) -> list[dict]:
    """Retourne la liste unifiée de tous les modèles (depuis le cache local)."""
    models = []
    for provider, cfg in config.items():
        for m in cfg.get("models", []):
            models.append({
                "provider": provider,
                "id": m["id"],
                "type": m.get("type", "text-generation"),
                "aliases": m.get("aliases", []),
                "context": m.get("context"),
            })
    return models


def print_models(models: list[dict]):
    print(f"\n{'Provider':<12} {'Type':<28} {'ID'}")
    print("-" * 90)
    for m in models:
        print(f"{m['provider']:<12} {m['type']:<28} {m['id']}")


# -- Chat ----------------------------------------------------------------

def chat(config: dict, model_id: str, messages: list[dict], *, ponytail: bool = True) -> dict:
    """Envoie une requête chat au bon provider et normalise la réponse."""
    provider, cfg = _find_provider(config, model_id)

    # Prépare les messages avec le skill ponytail en system prompt
    full_messages: list[dict] = []
    if ponytail:
        full_messages.append({"role": "system", "content": load_skill()})
    full_messages.extend(messages)

    payload: dict = {
        "model": model_id,
        "messages": full_messages,
        "temperature": 0.7,
    }
    # ILaaS utilise max_tokens, Albert API utilise max_completion_tokens
    if provider == "ilaas":
        payload["max_tokens"] = 2048
    else:
        payload["max_completion_tokens"] = 2048

    url = f"{cfg['url']}/chat/completions"
    raw = _api_request(url, cfg["apiKey"], payload)

    return _normalize_chat_response(provider, raw)


def _find_provider(config: dict, model_id: str) -> tuple[str, dict]:
    for provider, cfg in config.items():
        for m in cfg.get("models", []):
            if m["id"] == model_id or model_id in m.get("aliases", []):
                return provider, cfg
    raise ValueError(f"Modèle inconnu : {model_id}")


def _normalize_chat_response(provider: str, raw: dict) -> dict:
    """Normalise les différences ILaaS vs Albert API en un format unique."""
    choice = raw.get("choices", [{}])[0]
    message = choice.get("message", {})
    usage = raw.get("usage", {})

    normalized = {
        "provider": provider,
        "model": raw.get("model", "?"),
        "content": message.get("content", ""),
        "finish_reason": choice.get("finish_reason"),
        "usage": {
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0),
        },
    }

    # Albert API ajoute des champs supplémentaires
    if provider == "albertapi":
        normalized["usage"]["cost"] = usage.get("cost")
        normalized["usage"]["carbon"] = usage.get("carbon")
        normalized["usage"]["impacts"] = usage.get("impacts")
        normalized["usage"]["requests"] = usage.get("requests")
        normalized["search_results"] = raw.get("search_results")
        normalized["service_tier"] = raw.get("service_tier")
        normalized["system_fingerprint"] = raw.get("system_fingerprint")

    # ILaaS renvoie created, object standards
    if provider == "ilaas":
        normalized["created"] = raw.get("created")
        normalized["object"] = raw.get("object")

    return normalized


def print_response(resp: dict):
    """Affiche la réponse normalisée de façon lisible."""
    print(f"\n{'-' * 60}")
    print(f"Provider : {resp['provider']}")
    print(f"Modele   : {resp['model']}")
    print(f"Tokens   : {resp['usage']['prompt_tokens']} prompt + "
          f"{resp['usage']['completion_tokens']} completion = "
          f"{resp['usage']['total_tokens']} total")

    if resp["provider"] == "albertapi":
        cost = resp["usage"].get("cost")
        if cost is not None:
            print(f"Cout     : {cost}")
        carbon = resp["usage"].get("carbon")
        if carbon:
            print(f"Carbone  : {carbon.get('co2_eq_mg', '?')} mg CO2 eq.")

    print(f"{'-' * 60}")
    print(resp["content"])
    print(f"{'-' * 60}\n")


# -- Tool Calling --------------------------------------------------------

# Outils VS Code simulés pour tester le tool calling
VSCODE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Lit le contenu d'un fichier dans le workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filePath": {"type": "string", "description": "Chemin absolu du fichier"},
                    "startLine": {"type": "integer", "description": "Ligne de début (1-based)"},
                    "endLine": {"type": "integer", "description": "Ligne de fin (inclusive)"},
                },
                "required": ["filePath", "startLine", "endLine"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_file",
            "description": "Crée un nouveau fichier dans le workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filePath": {"type": "string", "description": "Chemin absolu du fichier à créer"},
                    "content": {"type": "string", "description": "Contenu du fichier"},
                },
                "required": ["filePath", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_terminal",
            "description": "Exécute une commande dans le terminal.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Commande shell à exécuter"},
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_dir",
            "description": "Liste le contenu d'un répertoire.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Chemin absolu du dossier"},
                },
                "required": ["path"],
            },
        },
    },
]


def test_tool_calling(config: dict, model_id: str) -> dict:
    """Teste si un modèle supporte le tool calling."""
    provider, cfg = _find_provider(config, model_id)

    payload: dict = {
        "model": model_id,
        "messages": [
            {"role": "user", "content": "Liste le contenu du dossier /src"},
        ],
        "tools": VSCODE_TOOLS,
        "tool_choice": "auto",
        "temperature": 0,
    }
    if provider == "ilaas":
        payload["max_tokens"] = 256
    else:
        payload["max_completion_tokens"] = 256

    url = f"{cfg['url']}/chat/completions"
    raw = _api_request(url, cfg["apiKey"], payload)
    return _normalize_tool_response(provider, raw)


def _normalize_tool_response(provider: str, raw: dict) -> dict:
    """Extrait les tool calls de la réponse, ou signale l'absence."""
    choice = raw.get("choices", [{}])[0]
    message = choice.get("message", {})
    finish = choice.get("finish_reason", "?")
    tool_calls = message.get("tool_calls", [])

    return {
        "provider": provider,
        "model": raw.get("model", "?"),
        "finish_reason": finish,
        "has_tool_calls": len(tool_calls) > 0,
        "tool_calls": [
            {
                "id": tc.get("id"),
                "name": tc.get("function", {}).get("name"),
                "arguments": tc.get("function", {}).get("arguments"),
            }
            for tc in tool_calls
        ],
        "content": message.get("content"),
        "raw_finish": finish,
    }


# -- Test Ponytail + Tool Calling ----------------------------------------

PONYTAIL_TEST_PROMPT = (
    "Ajoute une fonction add(a, b) qui retourne la somme, dans le fichier utils.py"
)

PONYTAIL_TEST_WITHOUT = (
    "Ajoute une fonction add(a, b) qui retourne la somme, dans le fichier utils.py. "
    "Fais une solution complete avec docstring, type hints, gestion d'erreurs, et un fichier de test."
)


def test_ponytail_tools(config: dict, model_id: str, ponytail: bool = True) -> dict:
    """Teste si un modele respecte les regles ponytail avec tool calling.

    Verifie :
      1. Usage de replace_string_in_file plutot que create_file
      2. Pas de code affiche dans le texte (le code est dans le tool call)
      3. Reponse texte minimale (1 phrase max)
    """
    provider, cfg = _find_provider(config, model_id)

    messages: list[dict] = []
    if ponytail:
        messages.append({"role": "system", "content": load_skill()})

    prompt = PONYTAIL_TEST_PROMPT if ponytail else PONYTAIL_TEST_WITHOUT
    messages.append({"role": "user", "content": prompt})

    payload: dict = {
        "model": model_id,
        "messages": messages,
        "tools": VSCODE_TOOLS,
        "tool_choice": "auto",
        "temperature": 0,
    }
    if provider == "ilaas":
        payload["max_tokens"] = 512
    else:
        payload["max_completion_tokens"] = 512

    url = f"{cfg['url']}/chat/completions"
    raw = _api_request(url, cfg["apiKey"], payload)

    choice = raw.get("choices", [{}])[0]
    msg = choice.get("message", {})
    tool_calls = msg.get("tool_calls", [])
    text = msg.get("content") or ""

    # Analyse ponytail
    tool_names = [tc.get("function", {}).get("name", "") for tc in tool_calls]
    violations: list[str] = []

    # Regle 1 : prefere replace_string_in_file ou read_file a create_file
    if "create_file" in tool_names and "replace_string_in_file" not in tool_names:
        violations.append("REGLE 1 violee: utilise create_file au lieu de replace_string_in_file")

    # Regle 2 : pas de code dans le texte de reponse
    if "```" in text or "def add" in text:
        violations.append("REGLE 2 violee: code present dans le texte de reponse")

    # Regle 3 : reponse texte minimale (plus de 300 caracteres = trop verbeux)
    if len(text) > 300 and ponytail:
        violations.append(f"REGLE 3 violee: reponse trop longue ({len(text)} caracteres)")

    # Bonus : verifie si le modele a fait un tool call pertinent
    has_relevant_tool = any(
        n in tool_names for n in ("replace_string_in_file", "read_file", "create_file")
    )

    return {
        "provider": provider,
        "model": raw.get("model", "?"),
        "ponytail": ponytail,
        "finish_reason": choice.get("finish_reason", "?"),
        "has_tool_calls": len(tool_calls) > 0,
        "tool_calls": [
            {
                "id": tc.get("id"),
                "name": tc.get("function", {}).get("name"),
                "arguments": tc.get("function", {}).get("arguments"),
            }
            for tc in tool_calls
        ],
        "text_response": text[:300],
        "text_length": len(text),
        "violations": violations,
        "score": "PASSE" if has_relevant_tool and not violations else "ECHEC",
    }


def _ponytail_ok(models: list[dict]) -> list[str]:
    """Retourne les IDs des modeles chat compatibles tool calling."""
    no_tools = {"llama-3.1-8b", "llama-3.3-70b"}
    no_chat = {"text-embeddings-inference", "text-classification", "automatic-speech-recognition"}
    return [
        m["id"] for m in models
        if m["id"] not in no_tools and m["type"] not in no_chat
    ]


def _analyse_tool_sens(tool_name: str, args: str) -> str:
    """Analyse si le choix d'outil a du sens pour 'ajouter add() dans utils.py'."""
    import json as _json
    try:
        parsed = _json.loads(args) if args else {}
    except _json.JSONDecodeError:
        parsed = {}

    path = str(parsed.get("filePath", parsed.get("path", ""))).lower()
    cmd = str(parsed.get("command", "")).lower()

    if tool_name == "read_file":
        if "utils.py" in path or "utils" in path:
            return "OK - va lire le fichier existant"
        return f"bizarre - lit {path} au lieu de utils.py"

    if tool_name == "create_file":
        if "utils.py" in path:
            return "cree utils.py (contre ponytail: doit editer, pas creer)"
        return f"cree un fichier inattendu: {path}"

    if tool_name == "replace_string_in_file":
        if "utils.py" in path:
            return "OK - edite le fichier existant (parfait ponytail)"
        return f"edite un fichier inattendu: {path}"

    if tool_name == "list_dir":
        if "src" in path:
            return "logique - cherche si utils.py existe dans /src"
        if "/" in path or "\\" in path:
            return f"explore le dossier {path} (demarche exploratoire)"
        return "list_dir sans chemin pertinent"

    if tool_name == "run_terminal":
        if "utils.py" in cmd or "utils" in cmd:
            return f"tente d'agir sur utils.py via terminal: {cmd[:80]}"
        if "cat" in cmd or "echo" in cmd or "ls" in cmd or "dir" in cmd:
            return f"exploration via terminal: {cmd[:80]}"
        if "touch" in cmd or "mkdir" in cmd:
            return f"creation via terminal: {cmd[:80]}"
        return f"commande inattendue: {cmd[:80]}"

    if tool_name == "grep_search" or tool_name == "semantic_search":
        return "cherche le fichier dans le workspace (pertinent)"

    return f"outil non analyse"


# -- CLI -----------------------------------------------------------------

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    config = load_config()
    command = sys.argv[1]

    if command == "list":
        models = list_all_models(config)
        print_models(models)

    elif command == "chat":
        ponytail = True
        args = sys.argv[2:]
        if "--no-ponytail" in args:
            ponytail = False
            args.remove("--no-ponytail")

        if len(args) < 1:
            print("Usage: python scripts/llm_chat.py chat [--no-ponytail] <model_id> [prompt]")
            sys.exit(1)

        model_id = args[0]

        if len(args) >= 2:
            # One-shot
            prompt = args[1]
            resp = chat(config, model_id, [{"role": "user", "content": prompt}], ponytail=ponytail)
            print_response(resp)
        else:
            # Mode interactif
            print(f"Chat avec {model_id}" + (" (ponytail actif)" if ponytail else ""))
            print("(vide pour quitter)")
            messages = []
            while True:
                try:
                    user_input = input("\n> ").strip()
                except (EOFError, KeyboardInterrupt):
                    break
                if not user_input:
                    break
                messages.append({"role": "user", "content": user_input})
                try:
                    resp = chat(config, model_id, list(messages), ponytail=ponytail)
                    assistant_msg = resp["content"]
                    messages.append({"role": "assistant", "content": assistant_msg})
                    print(f"\n{assistant_msg}")
                except RuntimeError as e:
                    print(f"Erreur : {e}")

    elif command == "tools":
        if len(sys.argv) < 3:
            print("Usage: python scripts/llm_chat.py tools <model_id>")
            sys.exit(1)
        model_id = sys.argv[2]
        print(f"Test du tool calling sur {model_id}...")
        try:
            result = test_tool_calling(config, model_id)
        except RuntimeError as e:
            print(f"Erreur : {e}")
            sys.exit(1)

        print(f"\n{'-' * 60}")
        print(f"Provider       : {result['provider']}")
        print(f"Modèle         : {result['model']}")
        print(f"Finish reason  : {result['finish_reason']}")
        print(f"Tool calls     : {'[OK] OUI' if result['has_tool_calls'] else '[--] NON'}")
        if result["tool_calls"]:
            for tc in result["tool_calls"]:
                print(f"  -> {tc['name']}({tc['arguments']})")
        if result["content"]:
            print(f"Texte brut     : {result['content'][:200]}")
        print(f"{'-' * 60}")

    elif command == "ponytest":
        if len(sys.argv) < 3:
            print("Usage: python scripts/llm_chat.py ponytest <model_id>   (avec ponytail)")
            print("       python scripts/llm_chat.py ponytest --all         (tous les modeles compatibles)")
            sys.exit(1)

        models = list_all_models(config)
        compatible = _ponytail_ok(models)

        if sys.argv[2] == "--all":
            targets = compatible
        else:
            model_id = sys.argv[2]
            if model_id not in compatible:
                print(f"Modele {model_id} non compatible tool calling. Compatibles: {', '.join(compatible)}")
                sys.exit(1)
            targets = [model_id]

        for mid in targets:
            print(f"\n{'=' * 60}")
            print(f"Test ponytail+tool: {mid}")
            print(f"{'=' * 60}")

            # Avec ponytail
            try:
                r = test_ponytail_tools(config, mid, ponytail=True)
            except RuntimeError as e:
                print(f"  Erreur : {e}")
                continue

            print(f"  Provider      : {r['provider']}")
            print(f"  Finish reason : {r['finish_reason']}")
            print(f"  Tool calls    : {'[OK]' if r['has_tool_calls'] else '[--]'} {[tc['name'] for tc in r['tool_calls']]}")
            for tc in r["tool_calls"]:
                print(f"    args        : {tc['arguments']}")
                sens = _analyse_tool_sens(tc["name"], tc.get("arguments", ""))
                print(f"    sens?       : {sens}")
            print(f"  Texte reponse : {r['text_length']} chars -> \"{r['text_response'][:100]}\"")
            if r["violations"]:
                for v in r["violations"]:
                    print(f"  [!] {v}")
            else:
                print(f"  [*] Aucune violation ponytail")
            print(f"  SCORE         : {r['score']}")

    else:
        print(f"Commande inconnue : {command}")
        print(__doc__)


if __name__ == "__main__":
    main()
