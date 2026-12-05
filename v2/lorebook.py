"""Lorebooks: background entries the prompt writer reads when the request names their keys.

A book is a SillyTavern World Info JSON file in the pack's lorebooks folder, so books can be written in SillyTavern's editor.
Read per entry: key, keysecondary with selective (any secondary key must also match), content, comment (the title),
constant, disable and order (lower comes first). Keys match whole words without case; a key written /like this/i is a regex.
"""
import json
import re
from pathlib import Path

from comfy_api.latest import io

from .contracts import schema as nodes_schema, PIPE, ensure_pipe, evolve

FOLDER = Path(__file__).resolve().parent.parent / "lorebooks"
Pipe = io.Custom(PIPE)
HEAD = ("# Background knowledge\n"
        "Facts about what this request names. Use those that fit it. The request wins over every line here, "
        "nothing here adds a person, act or object the request does not have, and nothing is copied word for word.")


def books():
    return sorted(path.name for path in FOLDER.glob("*.json"))


def _key(key):
    regex = re.fullmatch(r"/(.+)/([a-z]*)", key.strip())
    if regex:
        return re.compile(regex.group(1), re.I if "i" in regex.group(2) else 0)
    return re.compile(rf"(?<!\w){re.escape(key.strip())}(?!\w)", re.I)


def load(name):
    # the combo value comes back from the client: only a file listed in the folder is opened
    if name not in books():
        raise ValueError(f"Lorebook not found in {FOLDER}: {name}")
    entries = json.loads((FOLDER / name).read_text(encoding="utf-8"))["entries"]
    return [entry for entry in (entries.values() if isinstance(entries, dict) else entries) if not entry.get("disable") and entry.get("content", "").strip()]


def matched(name, text, limit):
    """The entries the text activates, constant ones included, in book order, at most limit of them."""
    found = [entry for entry in load(name) if entry.get("constant") or any(_key(key).search(text) for key in entry.get("key") or () if key.strip()) and (
        not entry.get("selective") or not entry.get("keysecondary") or any(_key(key).search(text) for key in entry["keysecondary"] if key.strip()))]
    return sorted(found, key=lambda entry: entry.get("order", 100))[:limit]


def section(entries):
    return "\n\n" + HEAD + "".join(f"\n\n## {entry.get('comment') or entry['key'][0]}\n{entry['content'].strip()}" for entry in entries)


class Lorebook(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return nodes_schema("", "LOREBOOK", "Lorebook (experimental)", description="Gives the prompt writer the entries of a lorebook whose keys the request names. "
                            "Books are SillyTavern World Info JSON files in the PromptForge lorebooks folder.",
                            inputs=[Pipe.Input("pipe"),
                                    io.Combo.Input("book", options=books() or ["none"], tooltip="A World Info JSON file from the PromptForge lorebooks folder."),
                                    io.Int.Input("max_entries", default=4, min=1, max=32, tooltip="Most entries one request may activate; lower order values come first."),
                                    io.Combo.Input("position_reference", options=["replace", "keep"], default="replace",
                                                   tooltip="replace: the writer reads the book instead of the built-in position reference an idea gets for a named act. keep: it reads both.")])

    @classmethod
    def execute(cls, pipe, book, max_entries=4, position_reference="replace"):
        load(book)
        return io.NodeOutput(evolve(ensure_pipe(pipe), "lorebook", {"book": book, "max_entries": max_entries, "position_reference": position_reference},
                                    invalidate=("text", "positive", "negative")))


NODES = [Lorebook]
NODE_CLASS_MAPPINGS = {node.define_schema().node_id: node for node in NODES}
NODE_DISPLAY_NAME_MAPPINGS = {node.define_schema().node_id: node.define_schema().display_name for node in NODES}
