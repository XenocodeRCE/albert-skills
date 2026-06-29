"""LLM Chat — interroge tous les modèles ILaaS et Albert API depuis un seul script.

Usage:
  python scripts/llm_chat.py list                          # lister tous les modèles
  python scripts/llm_chat.py chat <model_id> "ton prompt"  # chat avec un modèle
  python scripts/llm_chat.py chat <model_id>               # mode interactif
"""

import json
import sys
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "secret" / "config.json"


def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def _api_request(url: str, api_key: str, payload: dict | None = None) -> dict:
    """GET si payload=None, POST sinon. Gère les erreurs HTTP."""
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


# ── Modèles ──────────────────────────────────────────────────────────────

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


# ── Chat ─────────────────────────────────────────────────────────────────

def chat(config: dict, model_id: str, messages: list[dict]) -> dict:
    """Envoie une requête chat au bon provider et normalise la réponse."""
    provider, cfg = _find_provider(config, model_id)

    payload: dict = {
        "model": model_id,
        "messages": messages,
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
    print(f"\n{'─' * 60}")
    print(f"Provider : {resp['provider']}")
    print(f"Modèle   : {resp['model']}")
    print(f"Tokens   : {resp['usage']['prompt_tokens']} prompt + "
          f"{resp['usage']['completion_tokens']} complétion = "
          f"{resp['usage']['total_tokens']} total")

    if resp["provider"] == "albertapi":
        cost = resp["usage"].get("cost")
        if cost is not None:
            print(f"Coût     : {cost}")
        carbon = resp["usage"].get("carbon")
        if carbon:
            print(f"Carbone  : {carbon.get('co2_eq_mg', '?')} mg CO₂ eq.")

    print(f"{'─' * 60}")
    print(resp["content"])
    print(f"{'─' * 60}\n")


# ── CLI ──────────────────────────────────────────────────────────────────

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
        if len(sys.argv) < 3:
            print("Usage: python scripts/llm_chat.py chat <model_id> [prompt]")
            sys.exit(1)

        model_id = sys.argv[2]

        if len(sys.argv) >= 4:
            # One-shot
            prompt = sys.argv[3]
            resp = chat(config, model_id, [{"role": "user", "content": prompt}])
            print_response(resp)
        else:
            # Mode interactif
            print(f"Chat avec {model_id} (vide pour quitter)")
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
                    resp = chat(config, model_id, list(messages))
                    assistant_msg = resp["content"]
                    messages.append({"role": "assistant", "content": assistant_msg})
                    print(f"\n{assistant_msg}")
                except RuntimeError as e:
                    print(f"Erreur : {e}")

    else:
        print(f"Commande inconnue : {command}")
        print(__doc__)


if __name__ == "__main__":
    main()
