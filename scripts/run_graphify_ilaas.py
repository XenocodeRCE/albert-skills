"""Hook Graphify pour ILaaS — traduit max_completion_tokens -> max_tokens.

Usage:
  python scripts/run_graphify_ilaas.py .                           # build graph
  python scripts/run_graphify_ilaas.py . --cluster-only            # cluster only
  python scripts/run_graphify_ilaas.py . --model llama-3.3-70b    # autre modele

NOTE: l'extraction semantique prend ~2-3 min par fichier sur ILaaS.
      7 fichiers = ~15-20 min. Attendez, ce n'est pas bloqué.
"""

import sys
from pathlib import Path

# --- Forcer le flush immediat sur tous les print (graphify bufferise) ---
import functools
_builtin_print = print

@functools.wraps(_builtin_print)
def _flushed_print(*args, **kwargs):
    kwargs.setdefault("flush", True)
    _builtin_print(*args, **kwargs)

# Remplacer print dans les modules de graphify
import builtins
builtins.print = _flushed_print

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Charger la config
import json
config = json.loads((ROOT / "secret" / "config.json").read_text("utf-8"))
ilaas_cfg = config["ilaas"]

# --- Monkey-patch du client OpenAI pour ILaaS ---
# Intercepte chat.completions.create pour renommer max_completion_tokens -> max_tokens

_original_create = None


def _patch_openai_for_ilaas():
    """Patch le client OpenAI pour traduire max_completion_tokens -> max_tokens + logging."""
    global _original_create
    from openai.resources.chat import completions as _chat_completions_mod

    _original_create = _chat_completions_mod.Completions.create

    _call_count = [0]  # mutable counter

    def _patched_create(self, **kwargs):
        if "max_completion_tokens" in kwargs:
            mct = kwargs.pop("max_completion_tokens")
            kwargs["max_tokens"] = min(mct, 8192)  # 8192 suffit, 4096 tronque le JSON
        kwargs.pop("stream_options", None)
        kwargs.pop("parallel_tool_calls", None)
        _call_count[0] += 1
        model = kwargs.get("model", "?")
        msg_count = len(kwargs.get("messages", []))
        payload_size = len(str(kwargs.get("messages", ""))) 
        mt = kwargs.get("max_tokens", "?")
        print(f"  [ilaas] #{_call_count[0]} -> {model} ({msg_count} msg, ~{payload_size//1024}KB, max_tokens={mt})...", end=" ", flush=True)
        try:
            result = _original_create(self, **kwargs)
            tokens = result.usage.completion_tokens if result.usage else 0
            print(f"OK ({tokens}t, {result.choices[0].finish_reason})")
            return result
        except Exception as e:
            print(f"ECHEC: {type(e).__name__}: {e}")
            raise

    _chat_completions_mod.Completions.create = _patched_create


# Appliquer le patch AVANT d'importer graphify
_patch_openai_for_ilaas()

# Configurer les variables d'environnement pour ILaaS
import os
os.environ["OPENAI_API_KEY"] = ilaas_cfg["apiKey"]
os.environ["OPENAI_BASE_URL"] = ilaas_cfg["url"]
print(f"[ilaas] backend: {ilaas_cfg['url']}")
os.environ["OPENAI_BASE_URL"] = ilaas_cfg["url"]

# Définir le modèle par défaut si pas passé en argument
if "--model" not in sys.argv:
    sys.argv.extend(["--model", "mistral-small-3.2-24b"])

# Lancer graphify
from graphify.__main__ import main

if __name__ == "__main__":
    main()
