"""Chord qualities, one chord at a time.

No drone: the question is the quality of the chord relative to its own
root, and a key under it would give the ear something else to hear it
against. The root changes every question. The chord sounds for two beats and,
with `--arpeggio before`, comes back one note at a time from the bass up and
holds, so the intervals inside it can be heard before answering; then two
beats to answer in, the voice names it, and the chord sounds again (as its
arpeggio with `--arpeggio after`). With `--answer visual` no voice: the
answer is written on the screen as the chord sounds again. A click on each of
the two beats to answer in and on no other, as in the degrees and the numerals
drills, so that the clicks say the answer is coming (from 2026-12-02 to
2026-12-07 a soft click on every other beat too, and the two were only louder).
An answer counts anywhere before the voice.

The chord's root sounds (`root`, a flag until 2026-12-28) alone for a beat before the chord, a place to hear
the chord from (its flat fifth, say), and holds on under the chord and
its arpeggio, in the sustained voice, until the answer. The root is the chord's own: the
lowest of its notes that is one, so an inverted chord stays inverted. The question, and the
time to answer, are counted from the chord. The root comes where the beat of rest after the chord
before would be (since 2026-12-07; before, after that rest, two beats of next to nothing).

A session asks the list of qualities given on the command line (`triads`,
`sevenths` and `all` stand for three of them); the list is the exercise, with
how the chords are voiced, whether the arpeggio is heard before the answer and whether the root is heard first
(harmony.py: `--voicing`, `--bass`, `--arpeggio`, `--range`). Until
2026-12-02 there were six levels instead, each a list, a voicing and a place
for the arpeggio at once (OLD_LEVELS); `read` gives those sessions' settings.

The ten qualities and the three lists follow Joe Luegers' "The 10 Best
Chords" (Epic Ear Training): the triads and the bare fifth first, the
sevenths next, then all ten. Every answer is stored as the quality's label,
so the stats read across the lists.
"""

import math
import random

from ..score import Note, Score
from ..voice import VoiceBank
from . import harmony
from .tonal import HOME_ROW
from .harmony import QUALITIES

NAME = "chords"

TRIADS = ("maj", "min", "sus4", "aug", "5")
# Sevenths least to most tense, Luegers' ranking.
SEVENTHS = ("min7", "maj7", "m7b5", "dom7", "dim7")
LABELS = TRIADS + SEVENTHS       # what may be asked, and the order the stats list the qualities in
SHORTHANDS = {"triads": TRIADS, "sevenths": SEVENTHS, "all": LABELS}

# One hand answers, on the nine keys the degrees are answered on and the one beside them: each
# quality has a digit, and the key that sits under that digit on a layer (as HOME_ROW; u and y
# are 8 and 9, o is 0). Laid out as on a number pad, a family a column, plainest in the middle:
#     7 maj7   8 min7   9 dom7
#     4 maj    5 min    6 sus4    0 aug
#     1 5      2 m7b5   3 dim7
# Until 2026-12-02 a letter each (M m s a 5, n j h d o), which took both hands and a shift.
PAD = (("maj7", "min7", "dom7"), ("maj", "min", "sus4", "aug"), ("5", "m7b5", "dim7"))
DIGIT = {"5": 1, "m7b5": 2, "dim7": 3, "maj": 4, "min": 5, "sus4": 6, "maj7": 7, "min7": 8, "dom7": 9, "aug": 0}
UNDER = "o" + HOME_ROW + "uy"    # the key under each digit, 0 to 9

# The levels there were until 2026-12-02: (the list, the voicing, where the arpeggio went).
OLD_LEVELS = {1: (TRIADS, "close", "before"), 2: (SEVENTHS, "close", "before"), 3: (LABELS, "open", "before"),
              4: (TRIADS, "close", "after"), 5: (SEVENTHS, "close", "after"), 6: (LABELS, "open", "after")}

INTRO_BEATS = 2                # two clicks before the first question
OUTRO_SECONDS = 0.0            # no drone to fade, so nothing after the last rest
CLICK_LEVEL = 0.5              # the beats to answer in
SOFT_CLICK_LEVEL = 0.2         # the two before the first question
ROOTS = ("no", "yes")           # the chord's root alone before the chord and on under it, until the answer. Since 2026-12-06; none before
ROOT_BEATS = 1                 # the root alone
ROOT_LEVEL = 0.8               # struck, as a note of the chord is: by the numbers, not yet by ear
HELD_LEVEL = 0.3               # the held root, in the sustained voice, under a chord that dies away: by the numbers too
ANSWERS = ("spoken", "visual")   # the quality said, then the chord again; or the chord again and no voice (the answer is on the screen)

# no `range` here: a session without one in the last config gets harmony.RANGE
DEFAULTS = dict(minutes=4.0, bpm=50.0, qualities=TRIADS, voice="default", answer="spoken", root="no", **harmony.DEFAULTS)
FROZEN = dict(voice="default", root="yes")      # settings no flag sets any more (2026-12-28), as they were last played


def read(config):
    """A session's config as one of today's: a session from before 2026-12-02 has a level, and
    gets the list, the voicing and the arpeggio that level was, root position, the one range
    there was and a spoken answer."""
    if config is None or "qualities" in config:
        return config
    qualities, voicing, arpeggio = OLD_LEVELS[config["level"]]
    return dict(config, qualities=list(qualities), voicing=voicing, inversions="root", arpeggio=arpeggio, bass="no",
                range=list(harmony.RANGE), answer="spoken")


def parse_qualities(words):
    """Labels and shorthands from the command line -> the list of qualities, in LABELS order
    and without repeats, or a SystemExit saying why not."""
    labels = []
    for w in words:
        labels += SHORTHANDS.get(w.lower(), (w,))
    bad = [l for l in labels if l not in LABELS]
    if bad:
        raise SystemExit(f"no such chord: {' '.join(bad)}. Use {' '.join(LABELS)}, or {', '.join(SHORTHANDS)}.")
    return tuple(l for l in LABELS if l in labels)


def short(qualities):
    """A list as its shorthand when it has one (`sevenths`), else as it is."""
    return next((name for name, l in SHORTHANDS.items() if tuple(l) == tuple(qualities)), " ".join(qualities))


def keymap(qualities):
    """Each quality's digit and the key under it."""
    return {k: q for q in qualities for k in (str(DIGIT[q]), UNDER[DIGIT[q]])}


def spoken(qualities):
    return {q: QUALITIES[q][1] for q in qualities}


def exercise(config, brief=False):
    """What the session drilled, after the mode name in the stats: its list, then what of
    the voicing and the arpeggio changes what is heard before the answer."""
    config = read(config)
    return (short(config["qualities"]), *harmony.exercise(config), *(["root"] if rooted(config) else []))


def rooted(config):
    """Whether the session's chords have their root before them."""
    return config.get("root", "no") == "yes"


def settings(config):
    """The session's settings for its box, as (name, value) rows."""
    return [("chords", " ".join(config["qualities"])), *harmony.settings(config), ("root", config.get("root", "no")), ("bpm", f"{config['bpm']:g}"),
            ("answer", config["answer"]), ("voice", "none" if config["answer"] == "visual" else config.get("voice", "default"))]


def bank(config, data_dir):
    b = VoiceBank(config.get("voice", "default"), data_dir)
    if config["answer"] != "visual":
        b.ensure(spoken(config["qualities"]))
    return b


def configure(a, last_config, rng):
    """A session config from the parsed flags, or a SystemExit saying why not."""
    qualities = parse_qualities(a.qualities)
    if a.minutes <= 0:
        raise SystemExit("--minutes must be positive")
    if a.answer not in ANSWERS:
        raise SystemExit(f"--answer is {' or '.join(ANSWERS)}")
    if a.root not in ROOTS:
        raise SystemExit(f"--root is {' or '.join(ROOTS)}")
    return dict(minutes=a.minutes, bpm=a.bpm, qualities=list(qualities), **harmony.configure(a, last_config),
                voice=a.voice, answer=a.answer, root=a.root, keys=1)


def hint(config, width):
    """The keys as they lie under the hand, a row of the number pad a line: the digit, the
    chord (not the key under the digit: on a keyboard with a number layer that is the digit), and where there is room its spelling against the major scale."""
    asked = set(config["qualities"])
    columns = [i for i in range(max(map(len, PAD))) if any(row[i] in asked for row in PAD if i < len(row))]   # a column nothing is asked from is left out
    def lines(spelt):
        cell = lambda q: f"[{DIGIT[q]}] {q}" + (f"{' ' * (5 - len(q))} {QUALITIES[q][2]}" if spelt else "")  # noqa: E731
        wide = max(len(cell(q)) for q in asked) + 3
        return ["".join((cell(row[i]) if i < len(row) and row[i] in asked else "").ljust(wide) for i in columns).rstrip()
                for row in PAD if asked & set(row)]
    return "\n".join(lines(True) if max(map(len, lines(True))) <= width else lines(False))


def status(current, n, typed, config, item=None):
    """The question, the chord typed, and two lines under it the right answer once it has been
    given, under the typed one."""
    head = f"{current} / {n}   "
    return f"{head}[{typed[-1] if typed else ' '}]\n\n" + (" " * (len(head) + 1) + item["truth"] if item else "")


class Builder:
    def __init__(self, config, bank):
        self.config = config
        self.bank = bank
        self.beat = 60.0 / config["bpm"]
        self.visual = config["answer"] == "visual"
        self.score = Score(voice=bank.name)
        self.player = harmony.Player(self.score, self.beat, config["arpeggio"], bassed=harmony.bassed(config), clicks=CLICK_LEVEL)

    def voice_beats(self, quality):
        return 0 if self.visual else max(1, math.ceil(self.bank.seconds(quality) / self.beat))

    def phrase(self, t, quality, midis, root):
        """Question at t: with --root the chord's root alone first, then held under the
        chord until the answer, and no rest after the chord again: the next root is there. Returns (the chord's start, window_end, next_t)."""
        start = t
        if rooted(self.config):
            lead = next(m for m in midis[self.player.bassed:] if (m - root) % 12 == 0)
            t += ROOT_BEATS * self.beat
            self.score.notes.append(Note(start, t - start + harmony.RING, lead, ROOT_LEVEL, voice="chord"))
        ask = t
        window_end, t = self.player.question(t, midis, None if self.visual else quality, self.voice_beats(quality))
        if rooted(self.config):
            t -= harmony.REST_BEATS * self.beat
            self.score.notes.append(Note(start, window_end - start, lead, HELD_LEVEL, voice="tone", fade=harmony.PAUSE_BEATS * self.beat))
        return ask, window_end, t

    def count_in(self):
        """A soft click on each beat before the first question."""
        for i in range(INTRO_BEATS):
            self.score.notes.append(Note(i * self.beat, 0.03, 84, SOFT_CLICK_LEVEL, voice="click"))

    def max_phrase(self):
        qualities = self.config["qualities"]
        widest = harmony.most_notes(self.config, qualities)
        return ((ROOT_BEATS - harmony.REST_BEATS) * rooted(self.config) + self.player.question_beats(widest, max(self.voice_beats(q) for q in qualities))) * self.beat


def draw(rng, config, count):
    """(root midi, quality, inversion): the root and the quality each drawn evenly, then one
    of the positions the chord may be in; never the exact same chord twice in a row."""
    questions = [(r, q) for r in harmony.roots(config) for q in config["qualities"]]
    out = []
    for _ in range(count):
        while True:
            root, quality = rng.choice(questions)
            q = (root, quality, rng.choice(harmony.positions(quality, config["inversions"])))
            if not out or q != out[-1] or len(questions) == 1:
                break
        out.append(q)
    return out


def build_session(config, bank, rng=None):
    """Score + key items for a fresh session of config['minutes']."""
    rng = rng or random.Random()
    b = Builder(config, bank)
    limit = config["minutes"] * 60
    b.count_in()
    t = INTRO_BEATS * b.beat
    count = max(1, int((limit - t) // b.max_phrase()))
    items = []
    for idx, (root, quality, inversion) in enumerate(draw(rng, config, count)):
        shape = harmony.shape(config, rng, root, quality, inversion)
        midis = harmony.voicing(root, quality, shape, inversion, harmony.bassed(config))
        ask, window_end, t = b.phrase(t, quality, midis, root)
        items.append(dict(idx=idx, truth=quality, ask_s=ask, window_end_s=window_end,
                          meta=dict(quality=quality, root=harmony.root_name(root), root_midi=root, inversion=inversion, shape=harmony.shape_name(shape), midis=midis)))
    b.score.seconds = t + OUTRO_SECONDS + harmony.REST_BEATS * b.beat * rooted(config)     # the last chord's rest, which no root took
    return b.score, items, keymap(config["qualities"])
