"""Agentic writing: the finished draft is checked against the request and only the parts found wrong are written again.

The draft is the one the writer gives without agentic. Code looks for quoted text that is not there word for word and for parts of the
request the draft shows no trace of. The writer model is then asked once, without reasoning, what the draft changed, left out or added
uninvited, and a finding counts only when its quotes bear it out. A draft without findings stays as it is. Otherwise a short second turn
rewrites the named sentences (tags for Anima), and each edit is kept only when it settles its finding and loses nothing else.
"""
import itertools
import json
import re
from collections import Counter

SYSTEM = ("You check an image or video prompt against the user's request. A fault is: something the request states that the prompt changes (another colour, number, side, size, "
          "person, action or spoken words, or a detail given to the wrong person), something requested that is nowhere in the prompt, or a person, animal or main object the user "
          "never asked for. More detail of looks, clothing, light, place and camera is not a fault.")
_TEXT = {"type": "string"}
_NUMBER = {"type": "integer"}


def _object(properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def _list(item):
    return {"type": "array", "items": item, "maxItems": 8}


FAULTS = _object({"faults": _list(_object({"request": _TEXT, "prompt": _TEXT, "kind": {"type": "string", "enum": ["changed", "missing", "invented"]}}))})
EDITS = _object({"edits": _list(_object({"n": _NUMBER, "text": _TEXT})), "add": _list(_object({"after": _NUMBER, "text": _TEXT}))})

_STOP = set("""a an the of to in on at and or with her his hers she he is are be as it its their them they there this that these those by for from but one each also very into over under while which who
then other another keep keeps unchanged change put make makes give gives seen picture image photo video scene shot view hold holds holding wear wears wearing
reference references ref int much than him herself himself""".split())
_CLAUSE = re.compile(r"\s*\n\s*|(?<=[.!?])\s+|(?<=[.!?][\"”])\s+|[,;:]\s+(?![^\"]*\"[^\"]*(?:\"[^\"]*\"[^\"]*)*$)|\s+and\s+(?=(?:a|an|the|she|he|her|his|one|two|three|four|five|six)\b)")
# the headings, list marks and line labels of a structured request organise it and state nothing
_LAYOUT = re.compile(r"(?m)^\s*(?:(?:-|\d+\.)\s+)?(?:[A-Z][A-Za-z ]{0,30}:(?:\s+|$))?")
# a request names its spoken lines and written text in double quotes
_QUOTED = re.compile(r"[\"“]([^\"“”\n]+)[\"”]")
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\[\"'<])|(?<=</d>)\s+")
# a clause that rules something out is no fact the prompt has to state
_RULED_OUT = re.compile(r"(?i)\b(?:no|not|never|nobody|nothing|without|avoid|don't)\b")
# the words a draft most easily swaps: each may stand only where the request does not say another of its kind
_VALUES = [dict.fromkeys(group.split()) for group in
           ("red orange yellow green blue navy purple pink black white grey gray brown silver gold golden ginger blonde", "two three four five six seven eight nine ten", "left right")]
# shot labels, dialogue tags and reference labels an edit may not lose
_MARKS = re.compile(r"\[Shot \d+\]|</?d>|<(?:Picture|Video|Audio|Subject) \d+>")


def _content(text):
    """The words that carry a fact, cut to a rough stem: "pushes slowly" and "slow push" are the same two."""
    return {re.sub(r"(?<=...)(?:ing|ly|es|ed|s)$", "", word)[:5] for word in re.findall(r"[a-z0-9]+", text.lower()) if word not in _STOP}


def _words(text):
    return " " + " ".join(re.findall(r"\w+", text.lower())) + " "


def _parts(request):
    """The request cut into the clauses that each state something."""
    pieces = (piece.strip(" .") for piece in _CLAUSE.split(_LAYOUT.sub("", request)))
    return [piece for piece in pieces if _content(piece) and not _RULED_OUT.search(piece)]


def _pieces(text, tagged):
    """The sentences of a prompt, section headings left out; the tags of a tag line."""
    if tagged:
        return [tag.strip() for tag in text.split(",") if tag.strip()]
    return [piece for line in text.split("\n") if not re.fullmatch(r"[a-z_]+:|", line.strip()) for piece in _SENTENCE.split(line.strip())]


def _covered(part, pieces, tagged):
    """The share of a clause's words that one place of the prompt holds; a tag line spreads a clause over many tags."""
    want = _content(part)
    return max((len(want & _content(piece)) / len(want) for piece in ([" ".join(pieces)] if tagged else pieces)), default=0)


def _unquoted(request, text):
    written = _words(text)
    return [line for line in _QUOTED.findall(request) if _words(line) not in written]


def _traceless(request, text):
    """Clauses of the request of which fewer than half the words appear anywhere in the prompt."""
    have = _content(text)
    return [part for part in _parts(request) if len(_content(part) & have) < len(_content(part)) / 2]


def leaves_out_most(request, text):
    """A draft that went somewhere else: editing sentences cannot repair it, it has to be written again."""
    parts = _parts(request)
    return len(parts) > 2 and len(_traceless(request, text)) > len(parts) / 2


def _verified(faults, request, pieces, text, tagged, pictures):
    """The reported faults their quotes bear out, each with the number of the sentence it is in."""
    asked, have = _content(request), _content(text)
    found = []
    for fault in faults:
        kind, wanted = fault["kind"], fault["request"].strip().strip("\"'")
        quote = re.sub(r"^\d+\.\s*", "", fault["prompt"].strip().strip("\"'"))
        want, said = _content(wanted), _content(quote)
        number = next((n for n, piece in enumerate(pieces, 1) if len(quote) > 2 and _words(quote) in _words(piece)), None)
        if kind == "invented":
            # the writer saw the reference pictures and this check does not: what they show is not invented
            if pictures or not number or not said - asked:
                continue
        elif not want or len(want - asked) > len(want) / 3:
            continue
        elif kind == "missing":
            if _covered(wanted, pieces, tagged) == 1 or len(want & have) >= len(want) * .75:
                continue
            number = None
        # a changed fact is about the same thing, says something the request does not and drops something it does
        elif not number or not want & said or not said - want or not want - said:
            continue
        if not any(other["number"] == number and other["request"] == wanted for other in found):
            found.append({"kind": kind, "request": wanted, "prompt": quote if number else "", "number": number})
    return found


def _swapped(request, pieces):
    """Colours, numbers and sides the prompt gives a thing for which the request names another: "a red umbrella" for "a yellow umbrella"."""
    asked, found = request.lower(), []
    written = " . ".join(pieces).lower()
    for group in _VALUES:
        values = "|".join(group)
        for match in re.finditer(rf"\b({values})\b((?: (?!(?:{values})\b)[a-z]+){{1,2}})", asked):
            value, named = match.group(1), list(itertools.takewhile(lambda word: word not in _STOP, match.group(2).split()))
            things = [word.rstrip("s") for word in named if len(word) > 2]
            if not things:
                continue
            near = rf"\b({values})\b(?:[ -][a-z]+){{0,2}}[ -](?:{'|'.join(things)})"
            said = {hit.group(1) for hit in re.finditer(near, written)}
            wrong = said - {hit.group(1) for hit in re.finditer(near, asked)}
            if not wrong or value in said:
                continue
            wrongly = near.replace(f"({values})", f"({'|'.join(wrong)})")
            number, hit = next(((n, re.search(wrongly, piece.lower())) for n, piece in enumerate(pieces, 1) if re.search(wrongly, piece.lower())), (0, None))
            if hit:
                found.append({"kind": "changed", "request": " ".join([value, *named]), "prompt": hit.group(0), "number": number})
    return found


def _code_findings(request, text, pieces, found):
    """Faults that need no model: swapped colours, numbers and sides, quoted text that is not word for word in the prompt, and clauses with no trace in it."""
    found = found + [swap for swap in _swapped(request, pieces) if not any(other["number"] == swap["number"] for other in found)]
    named = _content(" ".join(fault["request"] for fault in found))
    lines = [{"kind": "missing", "request": f"\"{line}\", word for word", "prompt": "", "number": None, "line": line} for line in _unquoted(request, text)]
    return found + lines + [{"kind": "missing", "request": part, "prompt": "", "number": None} for part in _traceless(request, text)
                            if not _content(part) <= named and not any(line["line"] in part for line in lines)]


def _lost(request, old, new, tagged, problems):
    """Whether an edit costs something: a clause less completely stated, a quoted line, a label, or a new failed check."""
    before, after = _pieces(old, tagged), _pieces(new, tagged)
    return (any(_covered(part, after, tagged) < _covered(part, before, tagged) for part in _parts(request))
            or not set(_unquoted(request, new)) <= set(_unquoted(request, old))
            or bool(Counter(_MARKS.findall(old)) - Counter(_MARKS.findall(new)))
            or len(problems(new)) > len(problems(old)))


def _revised(text, tagged, piece, written, after=False):
    """The prompt with one sentence or tag replaced, removed (written is empty) or followed by another."""
    if after:
        written = f"{piece}{', ' if tagged else ' '}{written}"
    if tagged:
        return ", ".join(tag for tag in (written if tag == piece else tag for tag in _pieces(text, True)) if tag)
    return re.sub(r"[ \t]+$", "", re.sub(r"[ \t]{2,}", " ", text.replace(piece, written, 1)), flags=re.M)


def _apply(text, reply, findings, request, tagged, problems):
    """The text with each edit that settles a finding and loses nothing."""
    pieces = _pieces(text, tagged)
    missing = [fault for fault in findings if fault["kind"] == "missing"]
    kept = []

    def written_text(value):
        # a writer copies the sentence number or the section heading it was shown in front of its text
        return re.sub(r"^(?:\d+\. |[a-z]+(?:_[a-z]+)+:\s*)", "", " ".join(value.split())).strip(", " if tagged else " ")

    def settles(written):
        current = _pieces(text, tagged)
        return [fault for fault in missing if (_words(fault["line"]) in _words(written) if "line" in fault else
                                               _covered(fault["request"], [written], tagged) > _covered(fault["request"], current, tagged))]

    for edit in reply["edits"]:
        if not 0 < edit["n"] <= len(pieces) or pieces[edit["n"] - 1] not in text:
            continue
        piece, written = pieces[edit["n"] - 1], written_text(edit["text"])
        named = [fault for fault in findings if fault["number"] == edit["n"]]
        label = re.match(r"\[Shot \d+\] *", piece)
        if label and written and label.group().strip() not in written:
            written = label.group() + written
        candidates = []
        # an uninvited thing goes; only when its sentence also holds something asked for is the rewrite taken
        if any(fault["kind"] == "invented" for fault in named):
            candidates.append("")
        # a correction swaps a few words; a rewrite that drops the sentence's detail is worse than what it repairs
        if written and written != piece and (tagged or len(_content(piece) - _content(written)) <= 3):
            candidates.append(written)
        for candidate in candidates:
            settled = settles(candidate)
            if not settled and not (named and all(_words(fault["prompt"]) not in _words(candidate) for fault in named)):
                continue
            new = _revised(text, tagged, piece, candidate)
            if not _lost(request, text, new, tagged, problems):
                text = new
                missing = [fault for fault in missing if fault not in settled]
                kept.append({"n": edit["n"], "text": candidate})
                break
    for added in reply["add"]:
        written, current = written_text(added["text"]), _pieces(text, tagged)
        settled = settles(written)
        if not written or not settled:
            continue
        # the number is the draft's; an edit made above may have rewritten that sentence
        anchor = pieces[min(max(added["after"], 1), len(pieces)) - 1]
        new = _revised(text, tagged, anchor if anchor in current else current[-1], written, after=True)
        if not _lost(request, text, new, tagged, problems):
            text = new
            missing = [fault for fault in missing if fault not in settled]
            kept.append(added)
    return text, kept


def review(turn, request, text, tagged, pictures, problems, rounds, seed):
    """Checks and repairs the draft over `turn(messages, schema, temperature, seed)`; returns the text and a record of each turn.

    `problems(text)` lists the failed format checks of a prompt, so an edit cannot break one.
    """
    steps = []
    kind = "tag" if tagged else "sentence"
    # the video templates mark speech, and a line added in plain quotes would not be spoken
    spoken = "A spoken line is written <d>[Language] the words</d>. " if "_description:" in text else ""
    for index in range(rounds):
        pieces = _pieces(text, tagged)
        if not pieces:
            break
        numbered = "\n".join(f"{n}. {piece}" for n, piece in enumerate(pieces, 1))
        shared = f"REQUEST:\n{request}\n\nPROMPT:\n{numbered}\n\n"
        ask = (f"{shared}Compare them fact by fact: every colour, number, left and right, size, spoken line, and which person or object has which detail. Then look for people, "
               "animals or main objects the request never mentions. Answer with only JSON: {\"faults\": [{\"request\": \"the request's words\", \"prompt\": \"the prompt's words, copied "
               "exactly\", \"kind\": \"changed|missing|invented\"}]} and an empty list when there are none.")
        try:
            reply = json.loads(turn([{"role": "system", "content": SYSTEM}, {"role": "user", "content": ask}], FAULTS, 0, seed + index))
            found = _verified(reply["faults"], request, pieces, text, tagged, pictures)
            found = _code_findings(request, text, pieces, found)
            steps.append({"step": "check", "reply": reply, "findings": found})
            if not found:
                break
            listed = "\n".join(
                f"- {kind} {fault['number']} says \"{fault['prompt']}\", the request says \"{fault['request']}\"" if fault["kind"] == "changed" else
                f"- {kind} {fault['number']} adds \"{fault['prompt']}\", which the request never asks for" if fault["kind"] == "invented" else
                f"- nowhere in the prompt: {fault['request']}" for fault in found)
            repair = (f"{shared}A check reported:\n{listed}\n\nRepair only these. edits: for each reported {kind} that really is wrong, its number n and the whole corrected {kind}, "
                      f"keeping everything else it says; text \"\" removes a {kind} that only holds an uninvited thing. add: for each thing that really is nowhere, one new {kind} "
                      f"stating it in plain words and the number it follows. {spoken}Leave out any report that is mistaken. Never mention the request or what is absent. Answer with only JSON: "
                      "{\"edits\": [{\"n\": 1, \"text\": \"...\"}], \"add\": [{\"after\": 1, \"text\": \"...\"}]}")
            reply = json.loads(turn([{"role": "system", "content": SYSTEM}, {"role": "user", "content": repair}], EDITS, 0, seed + index))
        except ValueError as exc:
            # the draft already passed the checks; a turn that fails costs only the review
            steps.append({"step": "failed", "reply": str(exc)})
            break
        revised, kept = _apply(text, reply, found, request, tagged, problems)
        steps.append({"step": "fix", "reply": reply, "kept": kept})
        if revised == text:
            break
        text = revised
    return text, steps
