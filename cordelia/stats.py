"""How the last exercise played is going: the right% of the last MOVING
questions as it stood along the questions answered so far, in the order they were asked, from where there are
MOVING (a bar a column, as many as fit, unless --bars says fewer; a short record a bar per question), from 0 to 100, and, for
a mode whose answers are single labels (LABELS), the confusion matrix and each
label's recall and precision over the exercise's questions, a row a label, in
the width left beside the matrix (under it where there is none). A terminal with
the height gets the matrix's cells two lines tall and those rows four. Minutes practised are the journal's.
"""

import json
import math
import random
import re
import shutil
import sys

from . import scorer
from .modes import DRILLS, numerals
from .modes.degrees import degrees_of, parse_degrees

BARS = 60             # most bars of BAR columns and a gap, where the terminal is wide enough: the chart is that wide, and a record with more questions gets a bar a column
MOVING = 100          # a bar is the right% of the last this many questions up to it, or of a tenth of the record (SHARE) once that is more; the first bar is where there are that many (a quarter of the way in at the latest, of fewer)
SHARE = 10            # so a long record is drawn as surely as it is long: of 100 answers the share is sure to 4 points or so, which hides a point an hour
BAR = 2               # columns wide
RAMP = " ▁▂▃▄▅▆▇█"    # a cell filled by eighths from the bottom: the top of a bar lands within an eighth of a row
ROWS = 20             # rows of the histogram, 100% / ROWS each; labelled every 10%
SHORT = 44            # a terminal with fewer lines than this gets half the rows, so a report fits; so does a mode with a matrix, for the boxes under
PAD = 2               # columns between a box's edge and its contents
NONE = "∅"            # the confusion matrix's column for questions with no answer
RECENT = 500          # the confusion matrix covers this many of the latest questions: how the misses go now
CELL = 4              # a confusion cell is this many braille characters wide, its dots scattered
BIG = 2               # and this many lines tall where the terminal has the height (64 dots), one line where not (32)
LOW = 9               # fewest lines inside the boxes under the histogram
TALL = (4, 3, 2, 1)     # lines of bars a label's recall and precision over time get: the most the terminal's height has room for
FIFTHS = ("C", "G", "D", "A", "E", "B", "F#", "Db", "Ab", "Eb", "Bb", "F")       # the circle of fifths, clockwise from C
WINDOW = 30           # a point of recall or precision over time is a label's last this many times asked, or answered (a tenth of a label's share of the record, SHARE, once that is more): as sure for a rare label as a common one
FEWEST = 10           # and is drawn once there are this many
HEAD = 2              # eighths of a line left clear over the tallest bar of a row of several lines, one over a row of one: a row never touches the one above
ROOM = 24             # columns the two over time need beside the matrix; with fewer they go under it
DOT = {(0, 0): 0x01, (0, 1): 0x02, (0, 2): 0x04, (0, 3): 0x40,     # (column, row from the top) -> braille bit
       (1, 0): 0x08, (1, 1): 0x10, (1, 2): 0x20, (1, 3): 0x80}


def load(con, mode=None, degrees=None, key=None, tag=None):
    """One row per question asked in a finished session that is not deprecated (`cordelia deprecate`:
    a session marked as too unlike the rest to be counted with it; every analysis reads through here). `mode` is one mode, a tuple of
    modes, or None for every mode; `degrees` picks a list within those. Degrees and focus
    are separate drills: rows carry their mode and are grouped by exercise, and a caller
    that wants both pooled names both, as the auto focus does. Of a written answer
    (scorer: a chord's numeral, figure and all) `answer` is the chord it names, which `correct`
    is about, and `whole` has all that was written and what it should have been."""
    modes = None if mode is None else ((mode,) if isinstance(mode, str) else tuple(mode))
    sql = """SELECT s.id, s.started_at_ms, s.mode, s.config, s.tags, s.stopped_at_ms,
                    i.truth, i.meta, i.ask_ms, a.answer, a.correct, a.latency_ms
             FROM items i JOIN sessions s ON s.id = i.session_id
             LEFT JOIN answers a ON a.session_id = i.session_id AND a.idx = i.idx
             WHERE s.outcome IN ('completed', 'stopped') AND s.deprecated IS NULL
             ORDER BY s.started_at_ms, i.idx"""
    rows = []
    for sid, started, smode, config, tags, stopped, truth, meta, ask, answer, correct, latency in con.execute(sql):
        if modes and smode not in modes:
            continue
        cfg, tg = json.loads(config), json.loads(tags)
        if degrees and (DRILLS.get(smode) is not DRILLS["degrees"] or degrees_of(cfg) != degrees):
            continue
        if key and cfg.get("key", "").lower() != key.lower():
            continue
        if tag and tag not in tg:
            continue
        meta = json.loads(meta)
        whole = None
        if cfg.get("written"):
            answer, wrote = scorer.split(answer)
        if cfg.get("written") and smode in ("numerals", "progressions") and not numerals.number_asked(cfg):       # a root's or a bass note's number says nothing of the numeral
            whole = dict(truth=meta["numeral"] if "numeral" in meta else " ".join(meta["numerals"]), answer=wrote)
        rows.append(dict(sid=sid, started=started, mode=smode, config=cfg, truth=truth, meta=meta,
                         ask=ask, answer=answer, correct=correct, latency=latency, stopped=stopped, whole=whole,
                         exercise=exercise(smode, cfg)))
    return rows


def inversions(rows):
    """Every chord of a session answered in writing, as a question of its own, right or not by itself:
    the numeral whole, figure and all, against what was written for it, whether or not the session asked the figure. A progression answered with fewer chords than it has is
    all unanswered."""
    out = []
    for r in rows:
        if r["whole"]:
            truth, said = r["whole"]["truth"].split(), (r["whole"]["answer"] or "").split()
            for t, a in zip(truth, said if len(said) == len(truth) else [None] * len(truth)):
                out.append(dict(truth=t, answer=a, correct=int(t == a), latency=None))
    return out


def exercise(mode, cfg, brief=False):
    """What is being drilled: the mode and what its module says (the degree
    list, the level; for melody the list, then the rest of the recipe after a
    dot). A mode this version no longer has falls back to its level. `brief`
    names a list by its scale (`minor 8`), for a title; rows are grouped by the full one."""
    m = DRILLS.get(mode)
    parts = m.exercise(cfg, brief) if m else ([str(cfg["level"])] if cfg.get("level") is not None else [])
    return " · ".join([" ".join([mode, *parts[:1]]), *parts[1:]])


def table(headers, rows, dividers=(0,)):
    """Columns two spaces apart, a rule under the header, and a vertical line after each
    column in `dividers` (default: after the row labels)."""
    rows = [[str(c) for c in r] for r in rows]
    widths = [max(len(h), *(len(r[i]) for r in rows)) if rows else len(h) for i, h in enumerate(headers)]
    gap = lambda i, mid: (" " + mid + " ") if i in dividers else "  "
    fmt = lambda cells, mid="│": "".join(c.ljust(w) + (gap(i, mid) if i < len(widths) - 1 else "")
                                       for i, (c, w) in enumerate(zip(cells, widths)))
    return "\n".join([fmt(headers), fmt(["─" * w for w in widths], "┼").replace(" ", "─"), *[fmt(r) for r in rows]])


def report(con, mode="all", degrees=None, key=None, tag=None, most=None):
    """The exercise of the last session played, within the filters. `--degrees` (a list,
    or none for the last one played) means the degrees drill; focus needs `--mode focus`."""
    if degrees is not None and mode == "all":
        mode = "degrees"
    degrees = parse_degrees(degrees) if degrees else None
    rows = load(con, None if mode == "all" else mode, degrees, key, tag)
    if not rows:
        print("no sessions recorded yet" + (" with those filters" if (degrees or key or tag) else ""))
        return
    ex = rows[-1]["exercise"]
    ex_rows = [r for r in rows if r["exercise"] == ex]
    n = len(ex_rows)
    window = max(MOVING, n // SHARE)
    first = min(window, n // 4)       # the bars start where the window is whole: short of that a point is a few questions, and far from the rest
    bars, slot = bar_count(n - first, most)
    right = 100 * sum(1 for r in ex_rows if r["correct"] == 1) / n
    title = f"{exercise(ex_rows[-1]['mode'], ex_rows[-1]['config'], brief=True)} · {n} q · {right:.0f}% right · moving average of {window}, q: {first + 1}-{n}"
    wholes = [r for r in ex_rows if r["whole"]]
    if wholes and numerals.inversion_asked(wholes[-1]["config"]):        # right only figure and all: beside it, how often the chord alone was
        chord = numerals.chord_of
        title += f" · {100 * sum(chord(r['whole']['answer'] or '') == chord(r['whole']['truth']) for r in wholes) / len(wholes):.0f}% the chord"
    elif wholes and numerals.figured(wholes[-1]["config"]["numerals"]):        # right as the chord: beside it, how often the numeral was right whole
        title += f" · {100 * sum(r['whole']['answer'] == r['whole']['truth'] for r in wholes) / len(wholes):.0f}% with the inversion"
    trend = slope(practised(ex_rows), [100 * (r["correct"] == 1) for r in ex_rows])
    if trend is not None:
        b, se = trend
        title += f" · trend {sig2(b, '+')} ± {sig2(se)} pp / hour"
    labelled = hasattr(DRILLS.get(ex_rows[0]["mode"]), "LABELS") and ex_rows[-1]["config"].get("keys", 1) == 1     # one label an answer: a matrix makes sense
    hist = box(title, histogram(ex_rows, first, bars, slot, window, short=labelled))   # and its boxes get the height the histogram gives up
    blocks = [hist]
    if labelled:
        recent = ex_rows[-RECENT:]
        span = f"q: {n - len(recent) + 1}-{n}"
        labels, counts = tally(recent)
        wide = lambda b: len(b.split("\n")[0])
        inside = wide(hist) - 2 - 2 * PAD
        room = inside - wide(box("", confusion_matrix(labels, counts, False))) - 1
        under = room < ROOM           # no width left beside the matrix: recall and precision over time go under it, a line a label
        free = lines() - len(hist.split("\n")) - 4 - 4 - under * (len(labels) + 7)     # lines for inside the boxes: less their edges, the blank lines, the prompt
        big = free >= max(BIG * len(labels) + 2, LOW)
        tall = next((t for t in TALL if free >= max(t * len(labels) + 2, LOW)), TALL[-1])
        body = confusion_matrix(labels, counts, big)
        height = max(body.count("\n") + 1, LOW, 0 if under else tall * len(labels) + 2)       # the boxes side by side are as tall as the taller
        boxes = [box(f"confusion, {span}, rows asked", body + "\n" * (height - body.count("\n") - 1))]
        if not under:
            boxes.append(over_time(ex_rows, labels, room, tall, height))
        fits = sum(wide(b) + 1 for b in boxes) - 1 <= columns()
        blocks += [beside(boxes)] if fits else boxes       # a narrow terminal: one under the other
        if under:
            blocks.append(over_time(ex_rows, labels, inside, 1))
    print("\n" + soft("\n\n".join(centred(b) for b in blocks)) + "\n")


def columns():
    """The terminal's width; no limit when piped."""
    return shutil.get_terminal_size().columns if sys.stdout.isatty() else 10 ** 6


def lines():
    """The terminal's height; no limit when piped."""
    return shutil.get_terminal_size().lines if sys.stdout.isatty() else 10 ** 6


def sig2(x, sign=""):
    """x to two significant figures, written out: -104.5 is -100, 0.4321 is 0.43."""
    if not x:
        return "0"
    places = 1 - math.floor(math.log10(abs(x)))
    return f"{round(x, places):{sign}.{max(places, 0)}f}"


def box(title, body):
    """The body in a rounded box with the title, if any, set into its top edge. A title may
    widen the box as far as the terminal; the parts (split at " · ") that still do not fit
    go on lines of their own inside, above the body."""
    lines = body.split("\n")
    room = max(max(len(l) for l in lines) + 2 * PAD, columns() - 2)     # widest the inside may get
    parts, rest = title.split(" · "), []
    while len(parts) > 1 and len(" · ".join(parts)) + 5 > room:
        rest.insert(0, parts.pop())
    title = " · ".join(parts)[:room - 5]
    if rest:
        wrapped = [rest.pop(0)]
        for part in rest:
            if len(wrapped[-1]) + 3 + len(part) <= room - 2 * PAD:
                wrapped[-1] += " · " + part
            else:
                wrapped.append(part)
        lines = [*wrapped, "", *lines]
    width = max(max(len(l) for l in lines) + 2 * PAD, len(title) + 5 if title else 0)   # "╭─ title ──╮", unpadded
    top = ("╭─ " + title + " " + "─" * (width - len(title) - 3) if title else "╭" + "─" * width) + "╮"
    mid = ["│" + " " * PAD + l.ljust(width - 2 * PAD) + " " * PAD + "│" for l in ["", *lines, ""]]
    bottom = "╰" + "─" * width + "╯"
    return "\n".join([top, *mid, bottom])


def beside(boxes):
    """Boxes of the same height side by side, a space apart."""
    return "\n".join(" ".join(r) for r in zip(*(b.split("\n") for b in boxes)))


def centred(text):
    """Every line shifted right so the widest sits in the middle of the terminal."""
    lines = text.split("\n")
    width = max(len(l) for l in lines)
    margin = " " * max(0, (shutil.get_terminal_size().columns - width) // 2) if sys.stdout.isatty() else ""
    return "\n".join(margin + l for l in lines)


def slope(xs, ys):
    """Least-squares slope of ys over xs and its standard error, fitted to every point
    (not the bars); None when the fit is undefined. The error takes the points as
    independent, which they are not quite (a bad day is a run of them); grouping them by
    session instead (2026-11-12) moved it by 5%."""
    xs, ys = list(xs), list(ys)
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if not sxx:
        return None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    rss = sum((y - my - b * (x - mx)) ** 2 for x, y in zip(xs, ys))
    return b, math.sqrt(rss / (n - 2) / sxx)


def practised(rows):
    """Hours of the exercise practised when each question was asked: the earlier
    sessions' minutes as the journal counts them (how far the audio got), then how far into
    its own session the question came. Days off between sessions do not count."""
    out, done, sid, length = [], 0, None, 0
    for r in rows:
        if r["sid"] != sid:
            done += length
            sid, length = r["sid"], r["stopped"] or 0
        out.append((done + r["ask"]) / 3.6e6)
    return out


def bar_count(n, most=None):
    """How many bars for `n` points, and the columns each takes with its gap. The chart is BARS bars of BAR columns wide, less where the terminal
    is narrower: up to that many points get such a bar each, more get a bar a column, touching. `most` (--bars) of them take the same width: fewer are fatter, a
    column each at the least."""
    fit = max(1, min(BARS, (columns() - 2 - 2 * PAD - 7) // (BAR + 1)))      # the box's edges and padding, "100 │ " and a column of slack
    width = fit * (BAR + 1)
    most = max(1, min(most or (fit if n <= fit else width), width))
    return min(n, most), width / most


def histogram(rows, first, bars, slot=BAR + 1, window=MOVING, short=False):
    """right% of the last `window` questions (fewer where there are not that many) as it stood at each question after the `first`, or at the end of each of `bars`
    equal steps once there are more of them than bars, oldest left. A melody is right only whole. The axis runs from 0 to 100;
    `short` halves its rows whatever the terminal's height.
    A bar and its gap take `slot` columns (to the column, so some bars one wider than others); under 2, the bars touch."""
    edges = [round(i * slot) for i in range(bars + 1)]
    gap = 1 if slot >= 2 else 0
    wide = [b - a - gap for a, b in zip(edges, edges[1:])]
    n = len(rows)
    hits = [r["correct"] == 1 for r in rows]
    ends = [first + -(-(b + 1) * (n - first) // bars) for b in range(bars)]        # questions asked by the end of each bar
    pcts = [100 * sum(last) / len(last) for last in (hits[max(0, e - window):e] for e in ends)]
    out = []
    rows_ = ROWS // 2 if short or lines() < SHORT else ROWS
    step = 100 // rows_
    for y in range(100, 0, -step):
        cells = [RAMP[round(8 * min(1, max(0, (p - y) / step + 1)))] * w for p, w in zip(pcts, wide)]
        out.append((f"{y:>3.0f}" if y % 10 == 0 else "   ") + " │ " + (" " * gap).join(cells))
    out.append("  0 └─" + "─" * (edges[-1] - gap) + " ")   # one column of slack keeps the edge off the bars
    return "\n".join(out)


def soft(text):
    """The bars in the terminal's dim colour, plain when piped: a block at full strength is too
    bright in a light font."""
    return re.sub("[▁-█]+", lambda m: f"\x1b[2m{m[0]}\x1b[22m", text) if sys.stdout.isatty() else text


def tally(rows):
    """The labels asked, in the mode's LABELS order, and for each how often every one of them
    was the answer. An answer that is none of them (a slip of the hand; a pass, before
    2026-11-03) counts with no answer, under NONE."""
    order = list(DRILLS[rows[0]["mode"]].LABELS)
    labels = sorted({r["truth"] for r in rows}, key=lambda l: (order.index(l) if l in order else len(order), l))
    counts = {l: dict.fromkeys([*labels, NONE], 0) for l in labels}
    for r in rows:
        counts[r["truth"]][r["answer"] if r["answer"] in labels else NONE] += 1
    return labels, counts


def confusion_matrix(labels, counts, big):
    """Each row an asked label, the share of its answers under each label as a cell of dots
    (all lit = all of them; any at all lights one, so an empty cell is never), ∅ for no
    answer. A `big` cell is BIG lines tall, a small one a single line."""
    matrix = []
    for l in labels:
        asked = sum(counts[l].values())
        cells = [scatter(n, asked, BIG if big else 1, f"{l}/{a}") for a, n in counts[l].items()]
        matrix += [[l if i == 0 else ""] + [c[i] for c in cells] for i in range(len(cells[0]))]
    return table(["", *labels, NONE], matrix, dividers=(0, len(labels)))      # labels | answers | ∅


def scatter(part, whole, rows, seed):
    """A cell CELL characters by `rows` lines, part/whole of its dots lit: dealt out to its characters evenly, give or
    take one, then at random inside each, so the cell reads as one even density. `seed`
    fixes the draw: a cell looks the same every run and changes only with its share."""
    chars = CELL
    rng = random.Random(seed)
    lit = math.ceil(8 * chars * rows * part / whole) if part else 0
    order = list(range(chars * rows))
    rng.shuffle(order)
    cells = [0] * (chars * rows)
    for i, c in enumerate(order):
        for bit in rng.sample(sorted(DOT.values()), lit // len(cells) + (i < lit % len(cells))):
            cells[c] |= bit
    return ["".join(chr(0x2800 + b) for b in cells[r * chars:(r + 1) * chars]) for r in range(rows)]


def over_time(rows, labels, width, tall, height=0):
    """A box `width` columns inside: a row a label, its recall and beside it its precision over every question of the
    exercise from where each label has been asked FEWEST times (so the rows start together; a quarter of the way in at the latest), oldest left, each `tall` lines of bars. A column is the
    questions up to its place: recall, the share right of the label's last `window` times asked by then; precision, the
    share right of its last `window` times answered; blank until there are FEWEST. The window is WINDOW, or once that is
    more a tenth (SHARE) of the questions a label, as the histogram's is a tenth of the record. So a point is as sure for a label
    that comes up seldom as for one that comes up often, where a window of questions would hold few of the first.
    The bars run from 0 to 100, HEAD short of the row's height, which the title says; a chart narrower
    than its heading goes without the window in it."""
    name = max(len(l) for l in labels)
    across = (width - name - 3 - 2) // 2                         # each chart: the label, " │ " and the gap are the rest
    n = len(rows)
    window = max(WINDOW, n // len(labels) // SHARE)
    turns = {l: [i for i, r in enumerate(rows) if r["truth"] == l] for l in labels}
    first = max((t[FEWEST - 1] for t in turns.values() if len(t) >= FEWEST), default=0)     # every label asked FEWEST times by here: the charts start together
    first = min(first, n // 4)       # a short exercise with a label seldom asked would have little left: its rows start where they can
    ends = [first + -(-(c + 1) * (n - first) // across) for c in range(across)]    # questions asked by the end of each column

    def series(events):
        """% right of the last `window` of a label's (question, right) by the end of each column."""
        out, k = [], 0
        for e in ends:
            while k < len(events) and events[k][0] < e:
                k += 1
            last = [hit for _, hit in events[max(0, k - window):k]]
            out.append(100 * sum(last) / len(last) if len(last) >= FEWEST else None)
        return out

    asked = {l: series([(i, r["answer"] == l) for i, r in enumerate(rows) if r["truth"] == l]) for l in labels}
    said = {l: series([(i, r["truth"] == l) for i, r in enumerate(rows) if r["answer"] == l]) for l in labels}

    def bars(vals, line):
        """One line of a chart, `line` lines up from its foot: a point is a block at least an eighth tall."""
        top = 8 * tall - (HEAD if tall > 1 else 1)
        levels = [0 if v is None else max(1, round(v / 100 * top)) for v in vals]
        return "".join(RAMP[max(0, min(8, lv - 8 * line))] for lv in levels)

    body = [[l if line == tall - 1 else "", bars(asked[l], line), bars(said[l], line)]
            for l in labels for line in range(tall - 1, -1, -1)]
    heads = [f"recall, moving average of {window}", f"precision, moving average of {window}"]
    if max(map(len, heads)) > across:                            # no room to say the window: the README does
        heads = ["recall", "precision"]
    text = table(["", *(h.ljust(across) for h in heads)], body)
    parts = [f"recall, precision over time, q: {first + 1}-{n}", "0-100 %", "oldest left"]
    while len(parts) > 1 and len(" · ".join(parts)) + 5 > width + 2 * PAD:       # the box is no wider for its title: the last parts go
        parts.pop()
    return box(" · ".join(parts), "\n".join(l.ljust(width) for l in (text + "\n" * (height - text.count("\n") - 1)).split("\n")))
