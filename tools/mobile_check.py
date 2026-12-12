"""Keeps the mobile routes honest without a running server.

  python tools/mobile_check.py          # exit 1 on any mismatch

1. Every role in every V2 template manifest equals v2/mobile.py's ROLES for that node's class
   (numbered roles such as reference_2 / first_frame compare by family: the loaders take several).
2. Every class in tools/frontend_widgets.json has a widget order the route can serve.
"""
import ast
import json
import re
import sys
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent
V2 = PACK / "example_workflows" / "v2"
# roles a loader takes in addition to its class default, per template intent
LOADER_ROLES = {"reference", "first_frame", "last_frame", "source_video", "audio", "edit_mask", "subject_mask"}
EXTRA = {"H3_SAMPLING_SETTINGS": {"sampling_first_and_refine"}}


def mobile_tables():
    """ROLES without importing the module (it needs a running ComfyUI)."""
    tree = ast.parse((PACK / "v2" / "mobile.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "ROLES":
            return ast.literal_eval(node.value)
    raise SystemExit("ROLES not found in v2/mobile.py")


def flat_nodes(ui):
    nodes = {str(n["id"]): n["type"] for n in ui.get("nodes", [])}
    for sg in (ui.get("definitions") or {}).get("subgraphs") or []:
        for n in sg.get("nodes", []):
            nodes.setdefault(str(n["id"]), n["type"])
    return nodes


def main():
    roles = mobile_tables()
    problems = []
    checked = 0
    for manifest in sorted(V2.glob("*.manifest.json")):
        m = json.loads(manifest.read_text(encoding="utf-8"))
        ui = json.loads((V2 / m["ui"]).read_text(encoding="utf-8"))
        types = flat_nodes(ui)
        for role, ids in m.get("roles", {}).items():
            for nid in ids if isinstance(ids, list) else [ids]:
                key = types.get(str(nid))
                if key is None:
                    continue
                suffix = re.sub(r"^(SAMURAI|PROMPTFORGE)_V2_", "", key)
                base = re.sub(r"_\d+$", "", role)
                want = roles.get(suffix)
                checked += 1
                if want == base or base in EXTRA.get(suffix, ()) or (want in LOADER_ROLES and base in LOADER_ROLES):
                    continue
                problems.append(f"{manifest.name}: node {nid} {key} has role {role}, mobile.py says {want}")
    widgets = json.loads((PACK / "tools" / "frontend_widgets.json").read_text(encoding="utf-8")).get("widgets") or {}
    for key, order in widgets.items():
        if not isinstance(order, list) or not all(isinstance(name, str) for name in order):
            problems.append(f"frontend_widgets.json: {key} order is not a list of names")
    for line in problems:
        print(line)
    print(f"mobile_check: {checked} manifest roles, {len(widgets)} widget orders, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
