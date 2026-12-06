"""Lorebooks: background entries the prompt writer reads when the request names their keys.

A book is a SillyTavern World Info JSON file in the pack's lorebooks folder, so books can be written in SillyTavern's editor.
Read per entry: key, keysecondary with selective (any secondary key must also match), content, comment (the title),
constant, disable and order (lower comes first). Keys match whole words without case; a key written /like this/i is a regex.

With `semantic` on, entries are also ranked by meaning: one small embedding model (BAAI/bge-small-en-v1.5, about 130 MB,
downloaded on first use) embeds the request and the entry texts, and entries close enough to the request activate even
when the wording differs. Keyword hits still win; vectors only add entries, they never remove a keyword hit.
"""
import json
import re
from pathlib import Path

import numpy as np
import torch
from comfy_api.latest import io

from .contracts import schema as nodes_schema, PIPE, ensure_pipe, evolve

FOLDER = Path(__file__).resolve().parent.parent / "lorebooks"
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
ALL_BOOKS = "(all books)"
# the generic legacy book and the SFW pose list repeat what the sex books say, so ALL leaves them out
ALL_SKIP = {"promptforge_positions.json", "sfw_poses.json"}
Pipe = io.Custom(PIPE)
HEAD = ("# Background knowledge\n"
        "Facts about what this request names. Use those that fit it. The request wins over every line here, "
        "nothing here adds a person, act or object the request does not have, and nothing is copied word for word.")

_EMBEDDER = {}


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


def _entry_text(entry):
    return " ".join([entry.get("comment") or "", *(entry.get("key") or []), entry["content"]]).strip()


def _embedder():
    """The embedding model and its tokenizer, loaded once per session; a download only happens the first time."""
    if "model" not in _EMBEDDER:
        from transformers import AutoModel, AutoTokenizer
        print(f"[PromptForge] lorebook vectors: loading {EMBED_MODEL} (downloaded on first use)...", flush=True)
        tokenizer = AutoTokenizer.from_pretrained(EMBED_MODEL)
        model = AutoModel.from_pretrained(EMBED_MODEL).eval()
        model.to("cuda" if torch.cuda.is_available() else "cpu")
        _EMBEDDER.update(tokenizer=tokenizer, model=model)
    return _EMBEDDER["tokenizer"], _EMBEDDER["model"]


def _embed(texts):
    tokenizer, model = _embedder()
    vectors = []
    with torch.no_grad():
        for start in range(0, len(texts), 32):
            batch = tokenizer(texts[start:start + 32], padding=True, truncation=True, max_length=256, return_tensors="pt").to(model.device)
            hidden = model(**batch).last_hidden_state
            mask = batch["attention_mask"].unsqueeze(-1)
            pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1)
            vectors.append(torch.nn.functional.normalize(pooled, dim=-1).cpu().numpy())
    return np.concatenate(vectors) if vectors else np.zeros((0, 384), dtype=np.float32)


def _vectors(name):
    """The book's entry vectors, cached next to the book and rebuilt when the book changes."""
    entries = load(name)
    path = FOLDER / f"{name}.vectors.npz"
    stamp = (FOLDER / name).stat().st_mtime_ns
    try:
        saved = np.load(path)
        if int(saved["stamp"]) == stamp and saved["v"].shape[0] == len(entries):
            return saved["v"]
    except (OSError, ValueError, KeyError):
        pass
    vectors = _embed([_entry_text(entry) for entry in entries])
    np.savez(path, v=vectors, stamp=stamp)
    return vectors


def matched(name, text, limit, semantic=False, threshold=.45):
    """The entries the text activates, constant ones included, best first, at most limit of them.
    A keyword hit beats vector similarity, and only the best entry of each `group` survives, so one position does not drag in another.
    `name` may be ALL_BOOKS: every book is searched and the same group rule applies across all of them."""
    # "not in her anus" is not an anal act, so it is cut before any key or comment matches
    text = re.sub(r"(?i)\b(?:not|never|no)\s+(?:in\s+)?(?:(?:her|his|the)\s+)?(?:anus|anal)\b", "", text)
    # "the anus stays empty" is a vaginal act: anus hits count only when the act itself is anal
    anal = re.search(r"(?i)\banal(?:ly)?\b|\bin (?:her |his |the )?anus\b|\b(?:enters?|entering|inside) (?:her |his )?anus\b", text)
    lower = text.lower()
    pool = []
    for book in (books() if name == ALL_BOOKS else [name]):
        if name == ALL_BOOKS and book in ALL_SKIP:
            continue
        entries = load(book)
        hits = []
        for entry in entries:
            keys = [key for key in entry.get("key") or () if key.strip() and _key(key).search(text)
                    and (anal or key.lower().strip() not in ("anal", "anus", "anally"))]
            secondary = entry.get("keysecondary")
            if keys and entry.get("selective") and secondary and not any(_key(key).search(text) for key in secondary if key.strip()):
                keys = []
            hits.append(keys)
        named = [sum(2 for word in re.findall(r"[a-z]{3,}", entry.get("comment", "").lower()) if word != "anal" and word in lower) for entry in entries]
        scores = [(1.0 + len(keys) + sum(len(key.split()) for key in keys) + extra) if keys else 0.0 for keys, extra in zip(hits, named)]
        if semantic and len(entries):
            try:
                query = _embed([text])[0]
                vectors = _vectors(book)
                if len(vectors) == len(entries):
                    scores = [max(score, min(.99, float(value))) for score, value in zip(scores, vectors @ query)]
            except Exception as error:  # a download or model failure must not stop the prompt
                print(f"[PromptForge] lorebook vectors unavailable ({error}); using keys only.", flush=True)
        pool += [(score, entry) for score, entry, keys in zip(scores, entries, hits)
                 if entry.get("constant") or keys or (semantic and score >= threshold)]
    pool.sort(key=lambda item: (-item[0], item[1].get("order", 100)))
    anal_act = anal and any("anal" in key.lower() for _, entry in pool for key in entry.get("key") or ())
    kept, groups = [], set()
    for score, entry in pool:
        group = entry.get("group")
        if group == "act" and anal_act and not any("anal" in key.lower() for key in entry.get("key") or ()):
            continue
        if group and group in groups and not entry.get("constant"):
            continue
        if group:
            groups.add(group)
        kept.append(entry)
        if len(kept) >= limit:
            break
    return kept


def section(entries):
    return "\n\n" + HEAD + "".join(f"\n\n## {entry.get('comment') or entry['key'][0]}\n{entry['content'].strip()}" for entry in entries)


class Lorebook(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return nodes_schema("", "LOREBOOK", "Lorebook (experimental)", description="Gives the prompt writer the entries of a lorebook whose keys or meaning the request matches. "
                            "Books are SillyTavern World Info JSON files in the PromptForge lorebooks folder.",
                            inputs=[Pipe.Input("pipe"),
                                    io.Combo.Input("book", options=[ALL_BOOKS, *(books() or ["none"])],
                                                   tooltip="One book, or all books: the entries closest to the request are chosen from whichever books have any, still one per group."),
                                    io.Int.Input("max_entries", default=4, min=1, max=32, tooltip="Most entries one request may activate; lower order values come first."),
                                    io.Combo.Input("semantic", options=["off", "vectors"], default="off",
                                                   tooltip="vectors: also activate entries that mean the same as the request, using a small embedding model that downloads on first use. Keyword hits still win."),
                                    io.Float.Input("threshold", default=.45, min=.2, max=.9, step=.05, tooltip="How close the meaning must be to activate an entry (vectors only). Higher is stricter."),
                                    io.Combo.Input("position_reference", options=["replace", "keep"], default="replace",
                                                   tooltip="replace: the writer reads the book instead of the built-in position reference an idea gets for a named act. keep: it reads both."),
                                    io.Boolean.Input("enabled", default=True, optional=True, tooltip="Off keeps the book connected but unused, so the node can stay in a workflow."),
                                    io.String.Input("book_file", default="", optional=True,
                                                    tooltip="A file name in the lorebooks folder, e.g. from Lorebook Write. Overrides the picker and needs no restart.")])

    @classmethod
    def execute(cls, pipe, book, max_entries=4, semantic="off", threshold=.45, position_reference="replace", enabled=True, book_file=""):
        pipe = ensure_pipe(pipe)
        if not enabled:
            return io.NodeOutput(pipe)
        book = book_file.strip() or book
        if "/" in book or "\\" in book:
            raise ValueError("A lorebook file name has no folders.")
        if book != ALL_BOOKS:
            load(book)
        books = [*pipe["settings"].get("lorebooks", []),
                 {"book": book, "max_entries": max_entries, "semantic": semantic == "vectors", "threshold": threshold, "position_reference": position_reference}]
        return io.NodeOutput(evolve(pipe, "lorebooks", books, invalidate=("text", "positive", "negative")))


class LorebookWrite(io.ComfyNode):
    """Writes a World Info book into the lorebooks folder, so books can be authored in the graph."""

    @classmethod
    def define_schema(cls):
        return nodes_schema("", "LOREBOOK_WRITE", "Lorebook Write (experimental)",
                            description="Save a book as SillyTavern World Info JSON in the PromptForge lorebooks folder. Wire the output into a Lorebook node's book_file.",
                            inputs=[io.String.Input("name", default="my_book", tooltip="File name without .json; letters, digits, spaces, dashes, underscores."),
                                    io.String.Input("entries", default='[{"comment": "Example", "key": ["example"], "content": "What the writer should know."}]', multiline=True,
                                                    tooltip="A JSON list of entries: comment, key, keysecondary, selective, constant, disable, order, content."),
                                    io.Boolean.Input("overwrite", default=True)],
                            outputs=[io.String.Output("book")])

    @classmethod
    def execute(cls, name="my_book", entries="[]", overwrite=True):
        stem = re.sub(r"[^\w .()-]", "", name.strip().removesuffix(".json")) or "my_book"
        path = FOLDER / f"{stem}.json"
        if path.exists() and not overwrite:
            return io.NodeOutput(path.name)
        data = json.loads(entries)
        if isinstance(data, list):
            data = {"entries": {str(i): entry for i, entry in enumerate(data)}}
        elif isinstance(data, dict) and isinstance(data.get("entries"), list):
            data["entries"] = {str(i): entry for i, entry in enumerate(data["entries"])}
        if not isinstance(data, dict) or not isinstance(data.get("entries"), dict):
            raise ValueError("Entries must be a JSON list or an object with an entries list.")
        for entry in data["entries"].values():
            if not isinstance(entry, dict) or not str(entry.get("content", "")).strip():
                raise ValueError("Every entry needs content.")
            entry.setdefault("key", [])
            entry.setdefault("comment", "")
            entry.setdefault("order", 100)
            entry.setdefault("disable", False)
            entry.setdefault("constant", False)
            entry.setdefault("selective", False)
            entry.setdefault("keysecondary", [])
            if not isinstance(entry["key"], list):
                entry["key"] = [str(entry["key"])]
        FOLDER.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"[PromptForge] lorebook written: {path.name} ({len(data['entries'])} entries)", flush=True)
        return io.NodeOutput(path.name)


NODES = [Lorebook, LorebookWrite]
NODE_CLASS_MAPPINGS = {node.define_schema().node_id: node for node in NODES}
NODE_DISPLAY_NAME_MAPPINGS = {node.define_schema().node_id: node.define_schema().display_name for node in NODES}
