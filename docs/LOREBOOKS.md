# Lorebooks

A lorebook is a SillyTavern World Info JSON file in `lorebooks/`. The prompt writer only reads entries the request
activates; the request always wins over the entry text. Books are data, not code, and are not tracked by git.

## How an entry is chosen

- A key matches whole words, case-insensitive. `/regex/i` keys are allowed. A `selective` entry also needs one of its
  `keysecondary` keys.
- A keyword hit always beats meaning. With `semantic` on, entries close to the request may also activate, but under
  `(all books)` meaning cannot add an act, an ending or bare-skin detail to a clothed request.
- Only one entry survives per group. Acts, endings and foreplay are single across every book, so a request cannot
  stack two positions. An ethnicity book may give one woman and one man, split by the request's gender.
- `constant` entries always survive; the rest are ranked by hit strength, then `order`.
- Genital entries need a nude-leaning request before meaning alone may add them. A keyword still always works.
- Woman/man anatomy in a title follows the request's gender: a woman request does not get scrotum detail, a man
  request does not get vulva detail. A request with both (or a woman with a cock) keeps both.

## Writing an entry

- `comment` is the heading the writer sees. Put the attribute first: `Pussy, shaved`, not `Shaved pussy note`.
- `key` lists real synonyms. Add the absence word to the state it means: `hairless`, `waxed` and `bald` belong on the
  shaved entry, otherwise "hairless" embeds nearest to "hairy".
- `content` is a fact block, roughly 20-45 words: concrete nouns, verbs, geometry, texture. Do not repeat the camera,
  light or focus when another book owns them. Do not add a new person or act.
- `group` must name the one attribute: `body build`, `breast size`, `act`, `ending`, `foreplay`, `garment bra`.
  Shared groups are what stop contradictions.
- Keep `order` low for the default of a group; it is only a tiebreak.
- `priority` (optional integer) makes a specific entry beat its generic parent when both keywords hit: variants get 2 and
  broad parents stay 0. `Spitroast` and the other composed acts get 3, the generic `Threesome` gets -1.

## Check

```bash
python tools/lorebook_check.py            # keyword, grouping, gender, constants
python tools/lorebook_check.py --semantic # also the embedding cases
```

The check loads `v2/lorebook.py` on its own and needs no ComfyUI, queue or GPU. Run it after editing a book or the
matcher. The `hairless` case is the regression it exists for.
