#!/usr/bin/env python3
"""Checks how lorebooks fire, without ComfyUI and without a generation.

Run from anywhere:
    python tools/lorebook_check.py            # keyword, grouping and gender checks
    python tools/lorebook_check.py --semantic # also loads the embedding model (slow, may download)

The tool loads v2/lorebook.py on its own: it stubs the v2 package and the node API, so the
rest of the custom node does not need to import.
"""
import argparse
import importlib.util
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load():
    class Any:
        def __init__(self, *args, **kwargs):
            self.__dict__.update(kwargs)

        def __call__(self, *args, **kwargs):
            return Any(*args, **kwargs)

        def __getattr__(self, name):
            return Any()

    io = types.ModuleType("comfy_api.latest.io")
    io.__file__ = "comfy_api_stub.py"
    io.__getattr__ = lambda name: Any()
    io.ComfyNode = Any
    io.Custom = lambda *args, **kwargs: Any()
    latest = types.ModuleType("comfy_api.latest")
    latest.io = io
    api = types.ModuleType("comfy_api")
    api.latest = latest
    sys.modules.update({"comfy_api": api, "comfy_api.latest": latest, "comfy_api.latest.io": io})
    # the module registers a route; the server and aiohttp stubs keep the real ComfyUI out of it
    server = types.ModuleType("server")
    server.PromptServer = Any()
    aiohttp = types.ModuleType("aiohttp")
    aiohttp.web = Any()
    sys.modules.update({"server": server, "aiohttp": aiohttp})
    package = types.ModuleType("SamuraiForge")
    package.__path__ = [str(ROOT)]
    sys.modules["SamuraiForge"] = package
    inner = types.ModuleType("Samurai Forge.v2")
    inner.__path__ = [str(ROOT / "v2")]
    sys.modules["Samurai Forge.v2"] = inner
    for name in ("contracts", "lorebook"):
        spec = importlib.util.spec_from_file_location(f"Samurai Forge.v2.{name}", ROOT / "v2" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    return sys.modules["Samurai Forge.v2.lorebook"]


L = load()
ALL = L.ALL_BOOKS
CASES = [
    # (name, book, text, limit, must include, must exclude, semantic)
    ("hairless picks shaved over hairy", "genitals.json", "a hairless pussy", 4, ["Pussy, shaved"], ["Pussy, hairy"], False),
    ("hairy pussy still picks hairy", "genitals.json", "a hairy pussy", 4, ["Pussy, hairy"], ["Pussy, shaved"], False),
    ("hairless body does not add a cock", ALL, "hairless woman, full body", 8, ["Body hair, hairless"], ["Cock, straight and average", "Pussy, hairy"], False),
    ("hairless man does not add a pussy", ALL, "hairless man, portrait", 8, ["Body hair, hairless"], ["Pussy, shaved", "Pussy, hairy"], False),
    ("gender splits the ethnicity pair", "ethnicities.json", "a polish woman", 4, ["Polish woman"], ["Polish man"], False),
    ("both genders keep both ethnicity entries", "ethnicities.json", "a polish man and a polish woman", 4, ["Polish man", "Polish woman"], [], False),
    ("one act per group", ALL, "missionary on the bed", 8, ["Missionary"], [], False),
    ("anal only keeps anal acts", ALL, "anal from behind", 8, ["Anal, doggy style"], ["Missionary", "Doggy style"], False),
    ("not in her anus stays vaginal", ALL, "doggy style, not in her anus", 8, ["Doggy style"], ["Anal, doggy style"], False),
    ("absence words do not fire the act", ALL, "missionary, no blowjob", 8, ["Missionary"], ["Blowjob, kneeling"], False),
    ("absence words cover a named act", "sex_image.json", "no anal", 8, [], ["Anal, doggy style"], False),
    ("lesbian act stays scissoring", ALL, "two women scissoring", 8, ["Scissoring"], ["Missionary"], False),
    ("a foreplay entry is not doubled across the sex books", ALL, "hair pulling", 8, ["Hair pulling"], [], False),
    ("a setting does not steal the act", ALL, "blowjob in the shower", 8, ["Blowjob, kneeling", "Shower, standing"], ["Against the wall"], False),
    ("a specific act beats its generic parent", ALL, "two men and a woman, spitroast", 8, ["Spitroast"], ["Threesome, two men"], False),
    ("a generic act still beats descriptive noise", ALL, "threesome on a bed", 6, ["Threesome, two men"], [], False),
    ("a variant beats the base position", ALL, "missionary, legs on shoulders", 8, ["Missionary, legs on shoulders"], ["Missionary"], False),
    ("a pussy request does not add balls", ALL, "hairy pussy", 8, ["Pussy, hairy"], ["Balls, hairy"], False),
    ("hairless and shaved entries do not stack", ALL, "hairless pussy", 8, ["Pussy, shaved"], ["Pubic hair, hairless", "Pussy, hairy"], False),
    ("a cock request does not add a pussy", ALL, "thick cock", 8, ["Cock, thick"], ["Pussy, shaved", "Pussy, hairy"], False),
    ("constant beats the limit", "genitals.json", "a plain request", 1, [], [], False),
]

def toggles():
    # a disabled entry must not come back through its constant flag or through its key
    import json
    payload = {"entries": {"0": {"comment": "Always", "key": ["target"], "content": "kept", "constant": True, "order": 500},
                           "1": {"comment": "Keyed", "key": ["target"], "content": "hit", "order": 1}}}
    path = L.FOLDER / "zz_check.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    try:
        got = [entry["comment"] for entry in L.matched("zz_check.json", "target", 4, False, .45, {"zz_check.json": [0]})]
        report(got == ["Keyed"], "a disabled entry stays out even under its key", str(got))
    finally:
        path.unlink(missing_ok=True)


failures = 0


def report(ok, label, detail=""):
    global failures
    if not ok:
        failures += 1
    print(("PASS " if ok else "FAIL ") + label + (f"  [{detail}]" if not ok and detail else ""))


def run(limit_only=False):
    for label, book, text, limit, must, must_not, semantic in CASES:
        if limit_only and semantic:
            continue
        got = [entry.get("comment") for entry in L.matched(book, text, limit, semantic, .45)]
        missing = [name for name in must if name not in got]
        present = [name for name in must_not if name in got]
        duplicate = len(got) != len(set(got))
        report(not missing and not present and not duplicate, label, f"got={got} missing={missing} unwanted={present}")
    # every entry must carry the fields the loader reads
    for book in L.books():
        for entry in L.load(book):
            if not entry.get("comment") or not entry.get("key") or not entry.get("content", "").strip():
                report(False, f"{book}: entry without comment, key or content", entry.get("comment", "?"))
    report(True, f"{len(L.books())} books load")


def constants():
    # inject a constant entry into a scratch book to prove the limit cannot drop it
    import json
    payload = {"entries": {"0": {"comment": "Always", "key": [], "content": "kept", "constant": True, "order": 500},
                           "1": {"comment": "Keyed", "key": ["target"], "content": "hit", "order": 1}}}
    path = L.FOLDER / "zz_check.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    try:
        got = [entry["comment"] for entry in L.matched("zz_check.json", "target", 1)]
        report(got == ["Always"], "constant survives a limit of one", str(got))
    finally:
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--semantic", action="store_true", help="also run the embedding cases")
    args = parser.parse_args()
    run()
    constants()
    toggles()
    if args.semantic:
        got = [entry.get("comment") for entry in L.matched("sex_image.json", "a portrait, no blowjob", 8, True, .45)]
        report("Blowjob, kneeling" not in got, "semantic does not re-add a denied act", str(got))
        got = [entry.get("comment") for entry in L.matched("wardrobe.json", "she wears something on her legs", 4, True, .45)]
        report(bool(got), "semantic alone activates a descriptive entry", str(got))
        got = [entry.get("comment") for entry in L.matched(ALL, "golden light", 6, True, .45)]
        report("Golden hour" in got, "semantic finds a close light", str(got))
        got = [entry.get("comment") for entry in L.matched(ALL, "a portrait", 8, True, .45)]
        report(not any(entry.get("group") == "act" for entry in L.matched(ALL, "a portrait", 8, True, .45)), "semantic adds no act to a portrait", str(got))
        got = [entry.get("comment") for entry in L.matched(ALL, "a woman with long hair, portrait", 10, True, .45)]
        report("Pubic hair, full" not in got, "semantic adds no pubic detail to a clothed portrait", str(got))
        got = [entry.get("comment") for entry in L.matched(ALL, "a hairless woman, nude", 8, True, .45)]
        report("Pussy, shaved" in got and "Pussy, hairy" not in got, "semantic keeps hairless on a nude", str(got))
        got = [entry.get("comment") for entry in L.matched(ALL, "a nude woman on a bed", 8, True, .45)]
        report(not any((entry.get("group") or "").startswith("garment") and entry.get("group") != "garment state" for entry in L.matched(ALL, "a nude woman on a bed", 8, True, .45)), "semantic adds no garment to a nude", str(got))
    print(f"\n{failures} failure(s)")
    sys.exit(1 if failures else 0)
