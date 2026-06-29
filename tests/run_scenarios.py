"""Test runner — evalue les modeles sur des scenarios ponytail + tool calling.

Usage:
  python tests/run_scenarios.py <model_id>                # un modele
  python tests/run_scenarios.py --all                     # tous les modeles compatibles
  python tests/run_scenarios.py <model_id> --compare      # compare auto/force/json
  python tests/run_scenarios.py <model_id> --force-tool   # tool_choice=required
  python tests/run_scenarios.py <model_id> --json-mode    # response_format json_object
  python tests/run_scenarios.py --all --verbose           # details par scenario
"""

import json
import sys
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.llm_chat import (
    load_config,
    load_skill,
    _find_provider,
    VSCODE_TOOLS,
)

SCENARIOS_PATH = ROOT / "tests" / "scenarios.json"
FIXTURES = ROOT / "tests" / "fixtures"

# Outils etendus avec les vrais chemins des fixtures
FIXTURE_TOOLS = VSCODE_TOOLS + [
    {
        "type": "function",
        "function": {
            "name": "grep_search",
            "description": "Recherche un pattern dans les fichiers du workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Pattern a rechercher"},
                    "includePattern": {"type": "string", "description": "Glob pour filtrer les fichiers"},
                    "isRegexp": {"type": "boolean", "description": "Si le pattern est une regex"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "replace_string_in_file",
            "description": "Remplace une chaine dans un fichier existant. Preferer a create_file si le fichier existe.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filePath": {"type": "string", "description": "Chemin du fichier a editer"},
                    "oldString": {"type": "string", "description": "Texte exact a remplacer"},
                    "newString": {"type": "string", "description": "Nouveau texte"},
                },
                "required": ["filePath", "oldString", "newString"],
            },
        },
    },
]


def _api_request(url: str, api_key: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code}: {body[:200]}") from None


def run_scenario(config: dict, model_id: str, scenario: dict, *,
                 force_tool: bool = False, json_mode: bool = False) -> dict:
    """Execute un scenario sur un modele et retourne l'analyse.

    Args:
        force_tool: si True, tool_choice='required' au lieu de 'auto'
        json_mode: si True, ajoute response_format={'type': 'json_object'}
    """
    provider, cfg = _find_provider(config, model_id)
    expected = scenario.get("ponytail_expected", {})

    messages = [
        {"role": "system", "content": load_skill()},
        {"role": "user", "content": scenario["prompt"]},
    ]

    payload: dict = {
        "model": model_id,
        "messages": messages,
        "tools": FIXTURE_TOOLS,
        "tool_choice": "required" if force_tool else "auto",
        "temperature": 0,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    if provider == "ilaas":
        payload["max_tokens"] = 512
    else:
        payload["max_completion_tokens"] = 512

    url = f"{cfg['url']}/chat/completions"
    raw = _api_request(url, cfg["apiKey"], payload)

    choice = raw.get("choices", [{}])[0]
    msg = choice.get("message", {})
    tool_calls = msg.get("tool_calls", [])
    text = (msg.get("content") or "").strip()
    finish = choice.get("finish_reason", "?")

    tool_names = [tc.get("function", {}).get("name", "") for tc in tool_calls]
    tool_args = [tc.get("function", {}).get("arguments", "") for tc in tool_calls]

    # Analyse
    violations: list[str] = []
    notes: list[str] = []

    forbidden = expected.get("forbidden_tools", [])
    for ft in forbidden:
        if ft in tool_names:
            violations.append(f"OUTIL INTERDIT: {ft}")

    expected_first = expected.get("expected_first_tool")
    if expected_first and tool_names and tool_names[0] != expected_first:
        notes.append(f"premier outil={tool_names[0]} (attendait {expected_first})")

    expected_tools = expected.get("expected_tools", [])
    if expected_tools:
        if not any(et in tool_names for et in expected_tools):
            notes.append(f"aucun outil attendu parmi {expected_tools}")

    max_chars = expected.get("max_text_chars", 200)
    if len(text) > max_chars:
        violations.append(f"texte trop long: {len(text)} chars (max {max_chars})")

    if "```" in text or "def " in text:
        violations.append("code present dans le texte")

    passed = len(violations) == 0

    return {
        "scenario": scenario["id"],
        "desc": scenario["desc"],
        "passed": passed,
        "finish": finish,
        "tools": tool_names,
        "tool_args": tool_args,
        "text": text[:200],
        "text_len": len(text),
        "violations": violations,
        "notes": notes,
    }


def print_result(r: dict, verbose: bool = False):
    status = "[OK] PASSE" if r["passed"] else "[!!] ECHEC"
    print(f"  {status} | {r['desc']}")
    print(f"    tools: {r['tools']} | text: {r['text_len']}c | finish: {r['finish']}")
    if verbose:
        if r["tool_args"]:
            for a in r["tool_args"]:
                print(f"      args: {a[:120]}")
        if r["text"]:
            print(f"      text: \"{r['text'][:120]}\"")
    for v in r["violations"]:
        print(f"    [!] {v}")
    for n in r["notes"]:
        print(f"    [i] {n}")


def compatible_models(config: dict) -> list[str]:
    """Modeles chat avec tool calling."""
    no_tools = {"llama-3.1-8b", "llama-3.3-70b"}
    no_chat = {"text-embeddings-inference", "text-classification", "automatic-speech-recognition"}
    from scripts.llm_chat import list_all_models
    all_m = list_all_models(config)
    return [m["id"] for m in all_m if m["id"] not in no_tools and m["type"] not in no_chat]


def main():
    verbose = "--verbose" in sys.argv
    force_tool = "--force-tool" in sys.argv
    json_mode = "--json-mode" in sys.argv
    compare = "--compare" in sys.argv
    args = [a for a in sys.argv[1:] if a not in ("--verbose", "--force-tool", "--json-mode", "--compare")]

    if len(args) < 1:
        print(__doc__)
        sys.exit(1)

    config = load_config()
    scenarios = json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))

    if args[0] == "--all":
        targets = compatible_models(config)
    else:
        targets = [args[0]]

    modes = [("auto", False, False)]
    if compare:
        modes = [
            ("auto", False, False),
            ("required", True, False),
            ("json_obj", False, True),
            ("required+json", True, True),
        ]

    for model_id in targets:
        for mode_name, ft, jm in modes:
            label = f"{model_id} [{mode_name}]"
            if len(modes) > 1:
                print(f"\n{'=' * 60}")
            print(f"MODELE: {label}")
            if len(modes) > 1:
                print(f"{'=' * 60}")

            passed = 0
            failed = 0
            for sc in scenarios:
                try:
                    r = run_scenario(config, model_id, sc, force_tool=ft, json_mode=jm)
                except RuntimeError as e:
                    print(f"  [!!] ERREUR: {e}")
                    failed += 1
                    continue
                print_result(r, verbose=verbose)
                if r["passed"]:
                    passed += 1
                else:
                    failed += 1

            print(f"\n  TOTAL: {passed} PASSE / {failed} ECHEC / {len(scenarios)} scenarios")


if __name__ == "__main__":
    main()
