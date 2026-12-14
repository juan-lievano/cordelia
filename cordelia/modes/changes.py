"""Progressions songs have, a whole one a question: which of the list is it.

The progressions drill asks every chord of a progression nothing has; this one plays a
progression of a short list (at first the ten of TEN) and asks which. It sounds as a
progression of that drill does (the cadence, the tonic again before each, `--hearings` times
with two clicks between, `--think` beats of clicks, then once more as its name shows), each
chord as the chords drill plays one (harmony.py), and the answer is one key, a digit a
progression.

A progression is written as its numerals with a dash between (`I-V-vi-IV`), any numerals of
the numerals drill; the list is the exercise. So that how many chords are heard says nothing,
every progression is as long as the longest of the list: a shorter one says one of its chords
twice running, whichever of them drawn afresh each question (I-V-I is heard I-I-V-I, I-V-V-I
or I-V-I-I), and the chord said twice is drawn each time as any chord is, its root's octave,
its position and its voicing as the flags let them vary. That a chord comes twice can still be
heard: a progression of two chords is one of two chords however it is laid out.
"""

import random

from . import harmony, numerals, progressions
from .chords import UNDER
from .numerals import ANSWERS, CHORDS, DRONES, LABELS as NUMERALS, minor, parse_numeral, roots
from .tonal import draw_key, key_pool, key_text

NAME = "changes"

# The progressions the drill starts with: the two-chord ones in major and minor, three loops of pop songs,
# the jazz ii-V-I and its longer turn, and the minor key's way down to its V.
TEN = ("I-V-I", "I-IV-I", "i-V-i", "i-iv-i", "I-V-vi-IV", "I-V-ii-IV", "I-iii-vi-V", "I-ii7-V7-Imaj7", "IVmaj7-V7-iii7-vi7", "i-bVII-bVI-V7")
# Each on the digit it is answered by, laid out as on a number pad, as the chords drill's are: the minor key's on
# the bottom row, each two-chord one under its major twin; the major key's plain ones and then the sevenths on
# the middle row; the loops of four triads on the top row.
#     7 I-V-vi-IV   8 I-V-ii-IV   9 I-iii-vi-V
#     4 I-V-I       5 I-IV-I      6 I-ii7-V7-Imaj7   0 IVmaj7-V7-iii7-vi7
#     1 i-V-i       2 i-iv-i      3 i-bVII-bVI-V7
# For the drill's first hour, 2026-12-14, 1 to 9 and 0 in TEN's order (a session's keymap says which it had).
PAD = ((7, 8, 9), (4, 5, 6, 0), (1, 2, 3))
DIGIT = {"i-V-i": 1, "i-iv-i": 2, "i-bVII-bVI-V7": 3, "I-V-I": 4, "I-IV-I": 5, "I-ii7-V7-Imaj7": 6, "IVmaj7-V7-iii7-vi7": 0,
         "I-V-vi-IV": 7, "I-V-ii-IV": 8, "I-iii-vi-V": 9}
# What each is called: shown beside it in the box, no part of the answer. One a session adds has none. `alt axis` is the drill's own
# word for the axis with ii where its vi is, and `mediant turnaround` one site's (tunableapp.com); the rest are what they are called.
NAMES = {"I-V-I": "authentic", "I-IV-I": "plagal", "i-V-i": "minor authentic", "i-iv-i": "minor plagal", "I-V-vi-IV": "axis", "I-V-ii-IV": "alt axis", "I-iii-vi-V": "mediant turnaround",
         "I-ii7-V7-Imaj7": "jazz", "IVmaj7-V7-iii7-vi7": "royal road", "i-bVII-bVI-V7": "andalusian"}
HINT_CENTRED = True                # the box sets the keys in its middle, not at its left
LABELS = TEN                       # the order the stats list them in; one a session adds comes after
SHORTHANDS = {"all": TEN}
MOST = 10                          # a digit each

INTRO_BEATS = progressions.INTRO_BEATS
OUTRO_SECONDS = progressions.OUTRO_SECONDS

# hearings: how many times a progression is played before the answer; think: the beats of clicks
# between the last hearing and the answer. One key answers, so less of both than a progression typed chord by chord.
DEFAULTS = dict(minutes=5.0, key_pool=["all"], bpm=80.0, progressions=TEN, hearings=1, think=2,
                drone="no", cadence=4, voice="default", answer="visual", **dict(harmony.DEFAULTS, arpeggio="none"))


def parse_progressions(words):
    """Progressions and shorthands from the command line -> the list, each as its label, in
    LABELS order (then as typed) and without repeats, or a SystemExit saying why not."""
    words = [w for word in words for w in SHORTHANDS.get(word.lower(), (word,))]
    out = []
    for word in words:
        chords = [parse_numeral(w) for w in word.split("-")]
        if None in chords or len(chords) < 2:
            raise SystemExit(f"no such progression: {word}. A progression is its numerals with a dash between (I-V-vi-IV), "
                             f"each as for `numerals`; or {', '.join(SHORTHANDS)}.")
        out.append("-".join(chords))
    out = list(dict.fromkeys(out))
    return tuple(sorted(out, key=lambda p: LABELS.index(p) if p in LABELS else len(LABELS)))


def chords_of(progression):
    return progression.split("-")


def digits(listed):
    """progression -> its digit: one of TEN its own, any other the lowest digit left."""
    own = {p: DIGIT[p] for p in listed if p in DIGIT}
    free = [d for d in (*range(1, 10), 0) if d not in own.values()]
    return {p: own[p] if p in own else free.pop(0) for p in listed if p in own or free}


def keymap(listed):
    """Each progression's digit and the key under it (as the chords drill's)."""
    return {k: p for p, d in digits(listed).items() for k in (str(d), UNDER[d])}


def short(listed):
    return next((name for name, l in SHORTHANDS.items() if tuple(l) == tuple(listed)), " ".join(listed))


def hint(config, width):
    """The digits and their progressions as they lie under the hand, a row of the number pad a line, what each is called
    on the line under it and a line of nothing between the rows (since 2026-12-14, later that day; beside it in brackets
    before, which was 131 columns), a column nothing is asked from left out; in a box too narrow for that, in the
    digits' order, as many a line as fit, and no names."""
    by = {d: p for p, d in digits(config["progressions"]).items()}
    at = {d: f"[{d}] {p}" for d, p in by.items()}
    under = {d: " " * 4 + NAMES.get(p, "") for d, p in by.items()}
    columns = [i for i in range(max(map(len, PAD))) if any(row[i] in at for row in PAD if i < len(row))]
    wide = {i: max(len(cells[row[i]]) for cells in (at, under) for row in PAD if i < len(row) and row[i] in at) + 3 for i in columns}
    line = lambda cells, row: "".join((cells.get(row[i], "") if i < len(row) else "").ljust(wide[i]) for i in columns).rstrip()      # noqa: E731
    rows = [[line(at, row), *([line(under, row)] if any(by.get(d) in NAMES for d in row) else [])] for row in PAD if set(row) & set(at)]
    lines = [l for i, row in enumerate(rows) for l in ([""] * bool(i and len(row) > 1) + row)]
    if max(map(len, lines)) <= width:
        return "\n".join(lines)
    cells = [at[d] for d in (*range(1, 10), 0) if d in at]
    per = max(1, (width + 3) // (max(map(len, cells)) + 3))
    return "\n".join("".join(c.ljust(max(map(len, cells)) + 3) for c in cells[i:i + per]).rstrip() for i in range(0, len(cells), per))


def status(current, n, typed, config, item=None):
    """The question, the progression typed, and two lines under it the right one once it has come again, as it was
    heard: a shorter one with the chord it said twice (I-IV-IV-I; since 2026-12-14, later that day, its name alone before)."""
    head = f"{current} / {n}   "
    return f"{head}[{typed[-1] if typed else ' '}]\n\n" + (" " * (len(head) + 1) + heard(config, item) if item else "")


def heard(config, item):
    """A question's progression as its chords were heard; for one with no record of them (the box being measured), as wide as it may be heard."""
    chords = chords_of(item["truth"])
    return "-".join(item["meta"].get("numerals") or chords + [max(chords, key=len)] * (config.get("length", 0) - len(chords)))


def exercise(config, brief=False):
    """What the session drilled, after the mode name in the stats: the list, then what changes what is heard."""
    return (short(config["progressions"]), ", ".join([*harmony.exercise(config), f"heard {config['hearings']}x", *numerals.context(config)]))


def settings(config):
    """The session's settings for its box, as (name, value) rows."""
    return [("key", key_text(config) + (" minor" if minor(config["numerals"]) else " major")), ("progressions", " ".join(config["progressions"])),
            ("length", f"{config['length']} chords"), *harmony.settings(config), ("drone", config["drone"]), numerals.cadence_row(config),
            ("hearings", f"{config['hearings']}"), ("think", f"{config['think']} beats"), ("bpm", f"{config['bpm']:g}"),
            ("answer", config["answer"]), ("voice", "none" if config["answer"] == "visual" else config.get("voice", "default"))]


def bank(config, data_dir):
    return numerals.bank(config, data_dir)


def configure(a, last_config, rng):
    """A session config from the parsed flags, or a SystemExit saying why not."""
    pool = key_pool(a.key_pool)
    listed = parse_progressions(a.progressions)
    if len(listed) < 2:
        raise SystemExit("which of one progression is no question: two at least")
    if len(listed) > MOST:
        raise SystemExit(f"{len(listed)} progressions: a digit answers each, so {MOST} at most")
    if a.hearings < 1:
        raise SystemExit("--hearings must be at least 1")
    if a.think < 0:
        raise SystemExit("--think is 0 beats or more")
    if a.minutes <= 0:
        raise SystemExit("--minutes must be positive")
    if a.answer not in ANSWERS:
        raise SystemExit(f"--answer is {' or '.join(ANSWERS)}")
    if a.drone not in DRONES:
        raise SystemExit(f"--drone is {' or '.join(DRONES)}")
    if a.cadence < 0:
        raise SystemExit("--cadence is a number of questions, or 0 for the start alone")
    heard = {c for p in listed for c in chords_of(p)}
    config = dict(minutes=a.minutes, key=draw_key(pool, rng, last_config), key_pool=pool, bpm=a.bpm, progressions=list(listed),
                  numerals=[n for n in NUMERALS if n in heard],        # every chord a progression of the list has: what the cadence, the voice and the range are worked out from
                  length=max(len(chords_of(p)) for p in listed),       # chords heard in each, the shorter ones with a chord twice
                  hearings=a.hearings, think=a.think, **harmony.configure(a, last_config, numerals.RANGE),
                  drone=a.drone, cadence=a.cadence, voice=a.voice, answer=a.answer, keys=1, tonic=len(progressions.TONIC))
    numerals.check_range(config)
    return config


def padded(rng, chords, length):
    """The chords as `length` of them: one of them, each as likely, said twice running, until there are that many."""
    chords = list(chords)
    while len(chords) < length:
        i = rng.randrange(len(chords))
        chords.insert(i, chords[i])
    return chords


def draw(rng, config, count):
    """`count` of (progression, its chords as heard): a progression of the list, each as likely,
    as long as the longest, each chord (numeral, root midi, inversion) with whichever of its
    roots in the range and one of the positions it may be in. Never the exact same question twice in a row."""
    out = []
    while len(out) < count:
        p = rng.choice(config["progressions"])
        q = (p, [(n, rng.choice(roots(config, n)), rng.choice(harmony.positions(CHORDS[n][1], config["inversions"])))
                 for n in padded(rng, chords_of(p), config["length"])])
        if not out or q != out[-1]:
            out.append(q)
    return out


def build_session(config, bank, rng=None):
    """Score + key items for a fresh session of config['minutes']."""
    rng = rng or random.Random()
    b = progressions.Builder(config, bank)
    limit = config["minutes"] * 60
    t = b.cadence(INTRO_BEATS * b.beat)
    count = max(1, int((limit - t) // b.per_question(b.max_phrase())))
    items = []
    for idx, (progression, heard) in enumerate(draw(rng, config, count)):
        after = b.again(t, idx, count)
        t = b.tonic(t) if idx and after == t else after      # the cadence ends on the tonic: not twice
        shapes = [harmony.shape(config, rng, root, CHORDS[n][1], inversion) for n, root, inversion in heard]
        chords = [(n, b.midis(n, root, inversion, s)) for (n, root, inversion), s in zip(heard, shapes)]
        window_end, nxt = b.phrase(t, chords)
        items.append(dict(idx=idx, truth=progression, ask_s=t, window_end_s=window_end,
                          meta=dict(progression=progression, numerals=[n for n, _ in chords], roots=[root for _, root, _ in heard],
                                    inversions=[inversion for _, _, inversion in heard], shapes=[harmony.shape_name(s) for s in shapes], midis=[m for _, m in chords])))
        t = nxt
    b.score.seconds = t + OUTRO_SECONDS
    return b.score, items, keymap(config["progressions"])
