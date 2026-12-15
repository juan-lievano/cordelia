"""Progressions songs have, a whole one a question: which of the list is it.

The progressions drill asks every chord of a progression nothing has; this one plays a
progression of a short list (at first the ten of TEN) and asks which, each chord as the
chords drill plays one (harmony.py), and the answer is one key, a digit a progression.

It is played in time, in bars of four beats, a chord two of them, a soft click on every beat
from the first cadence to the last answer (since 2026-12-14, some hours after the drill
began; before, as a progression of `progressions`: two clicks between the hearings, a beat of
rest, no click under the chords). The cadence is two bars. A question is a bar that leads in
(two beats of rest, the tonic in two octaves on the third, as before a progression of that
drill; before a cadence, a bar of rest), the progression `--hearings` times with nothing
between, round as a song has it, a bar of louder clicks to answer in, and the progression
once more as its name shows. Whatever does not end on a bar line (a list whose longest is
three chords, an arpeggio) is followed by rest to it.

How the chords are laid out is one word of three (`--voicing`, VOICINGS). root: every chord close
and in root position. any: every chord drawn by itself, in any position and any of the ways a
piano or a guitar would spread it. smooth: the chords of a progression lead into one another,
the first a close chord in any position, each one after it one of the two close chords nearest
the chord before, each as likely, of every octave of its root and every position, as a hand
on the keys moves; so a progression is not laid out the same way twice, and never far apart.
"""

import math
import random

from . import harmony, numerals, progressions
from .chords import UNDER
from .numerals import ANSWERS, CHORDS, DRONES, LABELS as NUMERALS, clip, minor, parse_numeral, roots
from ..score import Clip, Note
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

BAR = 4                            # beats; a chord is two of them
LEAD_REST_BEATS = 2                # of the bar that leads in, before the tonic: the rest after the answer before
SOFT_CLICK_LEVELS = (0.3, 0.15)    # the click on a bar's first beat and on its others; the beats to answer in have progressions' louder one. By the numbers, not yet by ear
# --voicing here is one word, each the settings it is (harmony's and `smooth`); for the drill's first day, 2026-12-14, harmony's
# words and `smooth` beside them, so a session of that day may have a voicing that is none of the three.
VOICINGS = {"root": dict(voicing="close", inversions="root", smooth="no"), "any": dict(voicing="any", inversions="any", smooth="no"),
            "smooth": dict(voicing="close", inversions="root", smooth="yes")}
NEAREST = 2                        # with `smooth` a chord is one of this many nearest the chord before, each as likely (for its first hours, 2026-12-14,
                                   # the nearest alone, or one within half a semitone a note of it: a progression came out much the same each time)

THINK_BEATS = BAR                  # of louder clicks between the last hearing and the answer: a session's `think`. No flag for it since the end
                                   # of 2026-12-14 (--think before, 2 at first): the hearings one after the other are the time to think
# hearings: how many times a progression is played before the answer.
DEFAULTS = dict(minutes=5.0, key_pool=["all"], bpm=80.0, progressions=TEN, hearings=1, smooth="no",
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
    laid = [w for w in voicing_word(config).split() if w not in ("root", "close")]
    return (short(config["progressions"]), ", ".join([*laid, *[p for p in harmony.exercise(config) if p not in ("open", "spread", "inverted")], f"heard {config['hearings']}x", *numerals.context(config)]))


def voicing_word(config):
    """The session's voicing as its word of VOICINGS; as harmony's words (and smooth) for a session whose voicing is none of them."""
    mine = {name: config.get(name, "no") for name in VOICINGS["root"]}
    return next((word for word, settings in VOICINGS.items() if settings == mine), " ".join([harmony.voicing_words(config), *(["smooth"] if smooth(config) else [])]))


def smooth(config):
    """Whether the session's chords lead into one another."""
    return config.get("smooth", "no") == "yes"


def settings(config):
    """The session's settings for its box, as (name, value) rows."""
    return [("key", key_text(config) + (" minor" if minor(config["numerals"]) else " major")), ("progressions", " ".join(config["progressions"])),
            *[("voicing", voicing_word(config)) if name == "voicing" else (name, value) for name, value in harmony.settings(config)], ("drone", config["drone"]), numerals.cadence_row(config),
            ("hearings", f"{config['hearings']}"), ("bpm", f"{config['bpm']:g}"),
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
                  hearings=a.hearings, think=THINK_BEATS,
                  smooth=a.smooth, bars=BAR,       # played in bars of that many beats, a click on each, since 2026-12-14; a session without it was not
                  **harmony.configure(a, last_config, numerals.RANGE),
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
        q = (p, [(n, rng.choice(roots(config, n)), rng.choice(harmony.positions(CHORDS[n][1], "any" if smooth(config) else config["inversions"])))
                 for n in padded(rng, chords_of(p), config["length"])])
        if not out or q != out[-1]:
            out.append(q)
    return out


def led(rng, config, heard):
    """The chords of a progression as (numeral, root, inversion, shape), the first as drawn (with `smooth` in any position) and its shape drawn too;
    with `smooth` each one after it one of the NEAREST nearest to the chord before it, of every root and shape it may have
    and every position: a hand that moves little turns its chords over."""
    out, last = [], None
    for n, root, inversion in heard:
        quality = CHORDS[n][1]
        if last is None or not smooth(config):
            form = (root, inversion, harmony.shape(config, rng, root, quality, inversion))
        else:
            forms = {tuple(harmony.voicing(r, quality, s, i)): (r, i, s) for r in roots(config, n) for i in harmony.positions(quality, "any")
                     for s in harmony.shapes(config, r, quality, i)}
            near = sorted(rng.sample(sorted(forms), len(forms)), key=lambda notes: apart(notes, last))[:NEAREST]      # dealt first, so chords as near as each other are in any order
            form = forms[rng.choice(near)]
        last = harmony.voicing(form[0], quality, form[2], form[1])
        out.append((n, *form))
    return out


def apart(a, b):
    """How far two chords are from each other: from each note of one to the nearest of the other, a note's share, both ways added."""
    return sum(min(abs(x - y) for y in b) for x in a) / len(a) + sum(min(abs(x - y) for x in a) for y in b) / len(b)


class Builder(progressions.Builder):
    """A progression's question in bars of BAR beats from the first cadence on."""

    def __init__(self, config, bank):
        super().__init__(config, bank)
        self.origin = INTRO_BEATS * self.beat
        self.loud = set()           # the beats that have their click already: the ones to answer in

    def beats(self, t):
        return (t - self.origin) / self.beat

    def to_bar(self, t):
        """t, or the next bar line when it is not on one."""
        return self.origin + math.ceil(self.beats(t) / BAR - 1e-6) * BAR * self.beat

    def clicks(self, t, beats=0):
        self.loud |= {round(self.beats(t)) + i for i in range(beats)}
        return super().clicks(t, beats)

    def due(self, idx, count):
        """Whether the cadence comes again before question `idx` of `count` (numerals.Builder.again's rule)."""
        every = self.config.get("cadence", 0)
        return bool(every and idx and idx % every == 0 and count - idx > every // 2)

    def lead(self, t, idx, count):
        """What comes before question `idx`: nothing before the first, the cadence having just been; a bar of rest and
        the cadence where it comes again; else the bar that leads in, the tonic on its third beat. Returns next_t."""
        if not idx:
            return t
        if self.due(idx, count):
            return self.cadence(t + BAR * self.beat)
        return self.to_bar(self.tonic(t + LEAD_REST_BEATS * self.beat))

    def phrase(self, t, chords):
        """Question at t, a bar line: `chords` is (numeral, midis) for each chord. Returns (window_end, next_t)."""
        for _ in range(self.config["hearings"]):
            for _, midis in chords:
                t = self.player.ask(t, midis)
            t = self.to_bar(t)
        t = window_end = self.clicks(t, self.config["think"])
        for numeral, midis in chords:
            if not self.visual:
                self.score.clips.append(Clip(t, clip(numeral)))
            t = self.player.again(t, midis)
        return window_end, self.to_bar(t)

    def phrase_beats(self, chords):
        whole = lambda beats: math.ceil(beats / BAR) * BAR      # noqa: E731
        ask = whole(sum(self.player.ask_beats(len(m)) for _, m in chords))
        again = sum(self.player.again_beats(len(m)) for _, m in chords)
        return BAR + self.config["hearings"] * ask + whole(self.config["think"] + again)

    def pulse(self, end):
        """A soft click on every beat from the first cadence to `end` that has none yet, a bar's first a little louder."""
        for k in range(round(self.beats(end))):
            if k not in self.loud:
                self.score.notes.append(Note(self.origin + k * self.beat, 0.03, 84, SOFT_CLICK_LEVELS[bool(k % BAR)], voice="click"))


def build_session(config, bank, rng=None):
    """Score + key items for a fresh session of config['minutes']."""
    rng = rng or random.Random()
    b = Builder(config, bank)
    limit = config["minutes"] * 60
    t = b.cadence(b.origin)
    count = max(1, int((limit - t) // b.per_question(b.max_phrase())))
    items = []
    for idx, (progression, heard) in enumerate(draw(rng, config, count)):
        t = b.lead(t, idx, count)
        forms = led(rng, config, heard)
        chords = [(n, b.midis(n, root, inversion, s)) for n, root, inversion, s in forms]
        window_end, nxt = b.phrase(t, chords)
        items.append(dict(idx=idx, truth=progression, ask_s=t, window_end_s=window_end,
                          meta=dict(progression=progression, numerals=[n for n, _ in chords], roots=[root for _, root, _, _ in forms],
                                    inversions=[inversion for _, _, inversion, _ in forms], shapes=[harmony.shape_name(s) for *_, s in forms], midis=[m for _, m in chords])))
        t = nxt
    b.pulse(t)
    b.score.seconds = t + OUTRO_SECONDS
    return b.score, items, keymap(config["progressions"])
