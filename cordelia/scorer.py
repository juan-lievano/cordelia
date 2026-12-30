"""Match key presses to questions. A pure function of the key file and the
presses, so it can be rerun over every old session when the rule changes.

The presses that count are the mapped ones inside the answer window, from
the question's onset until the answer starts sounding, read `keys` at a
time: a press past the `keys`th starts the answer over, and backspace
clears it, or in a session whose `erase` is "one" (melody and progressions, since 2026-12-03)
takes the last label back, ctrl+h too, where ctrl+w, ctrl+u and
alt+backspace clear; a session whose `keys` is EACH (melody's tunes, since 2026-12-08, whose
melodies are not all as long) reads as many as the question's answer has. One key is a degree, four a melody, joined by spaces
either way; a melody's note or a progression's chord may be passed (PASS,
the space bar), which is never right. A session may be answered in writing instead (`read`, since 2026-12-22: a
chord as its numeral is written, V65): the presses are letters, the space bar
ends a word, a word a label (`words`), and `read` gives each word as what
the question is right or wrong by and as all that was written (V7 and V65),
which are stored one after the other, " | " between (`V7 I | V65 I6`;
`split` takes them apart). A reader that is `exact` (changes', whose 57 is a chord and no degree) has its words
right only as they are, not brought into the octave. Presses between the window's end and the next question are recorded
as late and never count. A degree is right in any octave: `1` answers an
`8`, `b3` a `b10` (since 2026-11-08; before, 8 had its own key).
"""

import re

PASS = "-"             # a note passed over, as it is stored and shown
EACH = "truth"         # a session's `keys` when every question takes as many as its own answer has
ERASE_ONE = ("backspace", "ctrl+h")
ERASE_ALL = ("ctrl+w", "ctrl+u", "alt+backspace")
WHOLE = " | "                 # in a written answer as it is stored, between what it is right by and all that was written


def split(answer):
    """A stored answer as (what it is right or wrong by, all that was written), each a string or None; an answer
    that was not written has no second."""
    first, _, second = (answer or "").partition(WHOLE)
    return first or None, second or None


def words(presses, keys=1, ends=None, skips=False):
    """The words a run of key names writes, `keys` at most: a key that is one character adds it to the word, the
    space bar ends the word, a character past the last word starts the answer over; backspace (or ctrl+h) takes
    the last character back, into the word before when this one is empty, and the ERASE_ALL keys clear. `ends`
    (a reader's, for answers that are numbers: numerals' --ask root) says which characters end the word they are
    typed into, so 2 5 1 is three words with no space typed, and backspace then takes a whole word back."""
    return [w for w in written(presses, keys, ends, skips)[:keys] if w]


def cursor(presses, keys=1, ends=None, skips=False):
    """Which of the answer's words the next character goes into, from 0; None when every word is typed (a
    character more starts the answer over)."""
    at = len(written(presses, keys, ends, skips)) - 1
    return at if at < keys else None


def written(presses, keys=1, ends=None, skips=False):
    """`words`' words as they stand, the one being typed the last, empty when nothing of it is typed yet. `skips`
    (a reader's): the space bar with nothing typed of a word passes it (PASS), where it does nothing."""
    out = [""]
    for k in presses:
        if k == "space":
            if skips and not out[-1] and len(out) <= keys:
                out[-1] = PASS
            out += [""] * bool(out[-1])
        elif k in ERASE_ONE and ends and not out[-1] and len(out) > 1:
            out = [*out[:-2], ""]
        elif k in ERASE_ONE:
            out = out[:-1] if not out[-1] and len(out) > 1 else [*out[:-1], out[-1][:-1]]
        elif k in ERASE_ALL:
            out = [""]
        elif len(k) == 1:
            out = [""] if len(out) > keys else out
            out[-1] += k
            out += [""] * bool(ends and ends(k))
    return out


def fold(answer):
    """Every degree brought into the first octave: 8 is 1, b10 is b3, 15 is 1;
    any other label (a chord quality, say) stays."""
    return " ".join(_fold(l) for l in answer.split(" "))


def _fold(label):
    m = re.fullmatch(r"(b?)(\d+)", label)
    return f"{m[1]}{(int(m[2]) - 1) % 7 + 1}" if m else label


def typed(presses, keymap, keys=1, erase=None):
    """The labels a run of key names spells: at most `keys`, the next press
    starting over, backspace clearing. A keymap entry for a key pressed twice
    (`33`: b3) turns the label the first press made into another, and so on for
    as many presses as the keymap has entries for (`444`: a third chord on the
    4); one press more starts round again (`333` is 3, `3333` b3). A keymap
    without such entries never sees it. Until 2026-12-02 two presses at most,
    which read the same. `erase` "one": backspace takes back the last label
    only, and the ERASE_ALL keys clear."""
    out, prev, run = [], None, 0
    for k in presses:
        if erase == "one" and k in ERASE_ONE:
            out, prev, run = out[:-1], None, 0
        elif k == "backspace" or erase == "one" and k in ERASE_ALL:
            out, prev, run = [], None, 0
        elif prev == k and out and k + k in keymap:
            most = next(n for n in range(2, len(presses) + 2) if k * (n + 1) not in keymap)
            run = run % most + 1
            out[-1] = keymap[k * run]
        elif k in keymap:
            if len(out) >= keys:
                out = []
            out.append(keymap[k])
            prev, run = k, 1
        else:
            prev, run = None, 0
    return out


def count(keys, item):
    """How many labels the question's answer is."""
    return len(item["truth"].split()) if keys == EACH else keys


def score(items, keystrokes, keymap, keys=1, erase=None, read=None):
    rows = []
    presses = sorted(keystrokes)
    for i, it in enumerate(items):
        nxt = items[i + 1]["ask_ms"] if i + 1 < len(items) else float("inf")
        inside = [(t, k) for t, k in presses if it["ask_ms"] <= t < it["window_end_ms"]]
        counts = (lambda k: len(k) == 1 or k == "space") if read else (lambda k: k in keymap)      # noqa: E731
        whole = [read(w) for w in words([k for _, k in inside], count(keys, it), getattr(read, "ends", None), getattr(read, "skips", False))] if read else []
        labels = [by for by, _ in whole] if read else typed([k for _, k in inside], keymap, count(keys, it), erase)
        mapped = [(t, k) for t, k in inside if counts(k)]
        late = sum(1 for t, k in presses if it["window_end_ms"] <= t < nxt and counts(k))
        if labels:
            answer = " ".join(labels)
            correct = int(answer == it["truth"] if getattr(read, "exact", False) else fold(answer) == fold(it["truth"]))
            answer += WHOLE + " ".join(all_ for _, all_ in whole) if read else ""
            latency = mapped[-1][0] - it["ask_ms"]
        else:
            answer, correct, latency = None, None, None
        rows.append(dict(idx=it["idx"], answer=answer, correct=correct, latency_ms=latency,
                         n_presses=len(mapped), n_late=late))
    return rows
