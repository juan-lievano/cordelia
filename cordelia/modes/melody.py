"""Short melodies over a drone, their degrees said or shown after each.

The session opens with the key's cadence in four voices over the drone (I IV I V7 I, or
the same in minor, or the natural minor's own i VI VII i), so the key is set before anything is asked. Each question
is one melody of a few quarter notes, played a few times with a bar of
clicks between, then a bar of clicks to think, then its degrees are said, a beat each
(`--answer visual`: shown), and it is played once more. You type the degrees, one key per note, the space bar for
a note you pass on; a note past the last starts the answer over, backspace
takes the last one back, ctrl+w (or ctrl+u, or option+backspace) clears it,
and what stands when the answer starts is the answer.

The exercise is described on the command line, as in the degrees mode:
which degrees a melody may use (any of the twelve), how far under and over the tonic,
how many notes, how far a move tends to go, and how many times a melody is
played. There is no level table; these together are the exercise, and every answer is stored the same way (the degrees as a
space-separated string), so the stats read across them.
"""

import functools
import random

from .. import tunes
from ..score import Clip, Note, Score
from ..scorer import EACH, PASS
from ..staff import spell
from ..voice import VoiceBank
from .degrees import keymap as degrees_keymap
from .degrees import (ANSWERS, GAP, KEYS, RANGES, SEMITONES, SPOKEN, bass, both_ways, check_range, flat_hint, in_range,
                      parse_degrees, parse_range, range_name, range_words, short, span, span_text)
from .tonal import FLAT_ROW, NOTE_NAMES, draw_key, key_pool, key_text, parse_key, tonic_midi

NAME = "melody"

# The twelve degrees and the tonic on top, with their semitones above the tonic.
DEGREES = dict(SEMITONES, **{"8": 12})
LABEL = {semitones: d for d, semitones in SEMITONES.items()}

# The notes a melody is drawn from: every note of the session's range around the tonic
# (`--range`, as in the degrees mode, whose shorthands and rules these are) that is a degree
# of the list. A range whose middle is under C3 is a bass line: its notes are the
# bass voice, its drone an octave up, out of the line's way, and its answers spoken.
# Since 2026-11-14. Before, the list ran up from a tonic `octaves` times over (1, 2 or 3; with
# 8 in the list, the tonic on top of the last), that tonic the one putting the middle of the
# octaves nearest the `register`'s centre; those sessions have no `range`.
RANGE = RANGES["narrow"]       # what a melody session had before there were ranges, without an 8

# degrees: what a melody may use; length: how many notes;
# spread: how far a move tends to go, the weight of a move of d positions along the
# notes (the list, octave after octave) being spread ** (d - 1), so 0 is steps only
# and 1 is uniform over the other notes (never the same note twice running; the
# first note is uniform);
# tunes: a corpus of songs (tunes.py) whose phrases are dealt instead, and then no spread:
# every phrase of a song, whole, that is all notes of the session's, as often as the songs
# have it, the same note twice running too but not SAME times (those with one are not dealt,
# since the evening of 2026-12-08); `length` is then the fewest notes and the most,
# and the melodies of a session not all as long. Since 2026-12-08; `none` is the draw by spread;
# need (`--with`): degrees every melody has, each of them, in any octave: a melody without
# one is not dealt, by spread or from tunes. Since 2026-12-08; none before, and none unless said;
# hearings: how many times a melody is played before the answer;
# think: the beats of clicks between the last hearing and the answer.
DEFAULTS = dict(minutes=5.0, key_pool=["all"], bpm=55.0, degrees=("1", "2", "3", "4", "5"), length=4, spread=0.2, tunes="none", need=[],
                hearings=3, think=4, shape="none", answer="spoken")
FROZEN = dict(spread=0.2, think=2, shape="braille")      # settings no flag sets any more (2026-12-28), as they were last played

# shape: under the melody's answer, a mark under each note as high as the note is above the
# melody's lowest, a level per scale step; the levels a character has, low to high. A row of
# them is added for every that many steps the session's notes span. The slabs' middle six
# are Unicode 13 (U+1FB76 on), which not every terminal draws.
SHAPES = dict(none="", slabs="▁🭻🭺🭹🭸🭷🭶▔", braille="⣀⠤⠒⠉")

# A question, in beats: the melody, then two clicks and the melody again
# for each further hearing, a bar of clicks to think, the answer spoken a degree a beat, then the melody once more
# (or only the melody once more), and a beat of rest.
CLICK_BEATS = 2                # between hearings; since 2026-11-08, 4 before
ANSWER_CLICK_BEATS = DEFAULTS["think"]   # between the last hearing and the answer, unless the config's `think` says (since 2026-11-18)
REST_BEATS = 1                 # after the answer; 2 until 2026-11-14
INTRO_BEATS = 1                # the drone's fade-in, then the cadence, then the questions
CADENCE_REST_BEATS = 2         # after the cadence, before the first question
OUTRO_SECONDS = 2.0            # drone alone after the last answer, fading out
# A note rings RING past its beat, into the next, and fades over its last NOTE_FADE. Since
# 2026-12-07; before, 0.25 and a fade over the last 35% of the note, so each note was still at
# 0.6 of its level as the next began: two notes a step apart sounding together, which low in
# the range (C3 to Ab3, by the drone's loudest partial) was mud. Ending on the beat was
# staccato, with a fade of 0.12 and still with 0.25.
RING = 0.08
NOTE_FADE = 0.20
CHORD_RING = 0.25              # a chord of the cadence rings this long past its beats
CLICK_LEVEL = 0.5

# The cadence: chords a beat each, the last held, in the chords drill's struck tone, written
# in four voices as a hymn's are: a bass, two inner voices, and on top a tune that comes down
# by step to the tonic (3 4 3 2 1), no voice leaping where it can step or stay, the upper
# three moving against the bass. The major key's, I IV I V7 I (the second I over the fifth,
# the 7 of V7 coming from the tenor's 5 and falling to the 3), when the list has 3 and no b3;
# else the same in minor, with its V7, when the list has a 7; else the natural minor's own,
# i VI VII i under b3 b3 2 1, which has no chord off that scale and so no leading tone.
# Since 2026-12-09 (for an hour first as I IV V I in close position, every voice leaping).
# Before, 1, the asked degrees and 8 up the octave, a beat each, over the tonic and fifth an
# octave down: no third but the list's, so the list said what the key was and nothing else
# did; of a list of nine it was a crawl by semitones that said little of where the tonic is.
CADENCE_LAST_BEATS = 2
CADENCE_LEVELS = (0.5, 0.36, 0.36, 0.6)      # bass, tenor, alto, and the tune over them


def _cadence(third, sixth):
    """I IV I V7 I, or i iv i V7 i: each chord its bass, tenor, alto and soprano, as (degree, octave from the middle tonic)."""
    return ((("1", -1), ("5", 0), ("1", 1), (third, 1)), (("4", -1), (sixth, 0), ("1", 1), ("4", 1)),
            (("5", -1), ("5", 0), ("1", 1), (third, 1)), (("5", -1), ("4", 0), ("7", 0), ("2", 1)),
            (("1", -1), (third, 0), ("5", 0), ("1", 1)))


CADENCES = {"major": _cadence("3", "6"), "minor": _cadence("b3", "b6"),
            "natural": ((("1", -1), ("5", 0), ("1", 1), ("b3", 1)), (("b6", -2), ("b6", 0), ("1", 1), ("b3", 1)),
                        (("b7", -2), ("4", 0), ("b7", 0), ("2", 1)), (("1", -1), ("b3", 0), ("5", 0), ("1", 1)))}


def cadence(degrees):
    """Which cadence a list's key has: major, minor (i iv i V7 i) or natural (i VI VII i)."""
    return "major" if "3" in degrees and "b3" not in degrees else "minor" if "7" in degrees else "natural"


# A melody has repeats, so a key twice must stay two notes: the flat is the
# home-row key shifted instead (> is b3). A degree is typed the same in any
# octave (the scorer folds 8 to 1), and the 8 key (u, next along the row) is
# another 1 for the hand that reaches for it, as 9 (y) is another 2; before 2026-11-08, 8 and u were the tonic above.


def keymap(degrees=()):
    """Digits and home-row keys name the naturals, the shifted home-row key
    the flat under it; a degree the list asks only flat, or only natural, is that by either
    key (degrees.keymap, since 2026-11-16). The space bar passes a note (since 2026-12-03):
    its place is kept and it is not right, so the notes after it can be."""
    return {**{k: label for k, label in degrees_keymap(degrees).items() if len(k) == 1}, "space": PASS}


def notes(config):
    """The MIDI notes a melody is drawn from, low to high."""
    return [m for _, m in in_range(config)]


def label(config, midi):
    """The degree a note is in the session's key, in any octave."""
    return LABEL[(midi - parse_key(config["key"])) % 12]


def recipe(config, brief=False):
    """The exercise as words: the list (`brief`: by its scale's name), then the rest, the range
    first unless it is RANGE. Sessions before 2026-11-14 had a register and octaves instead
    of a range; before 2026-11-08 `step`, the share of moves to a neighbour, the rest uniform
    with repeats; the first (2026-11-03) drew every move uniformly."""
    if "tunes" in config:      # the first of them, the morning of 2026-12-08: the first and the last `length` notes of longer phrases too
        moves = f"{config['tunes']} tunes" + ("" if isinstance(config["length"], list) else ", cut")
    elif "spread" in config:
        moves = f"spread {config['spread']:g}"
    else:
        moves = "any move" if config["step"] is None else f"step {config['step']:g}"
    if "range" in config:
        where = [range_name(config)] if list(config["range"]) != list(RANGE) else []
    else:
        where = [*([config["register"]] if config.get("register", "middle") != "middle" else []),
                 *([f"{config['octaves']} octaves"] if config.get("octaves", 1) > 1 else [])]
    return ((short if brief else " ".join)(config["degrees"]),
            ", ".join([*where, f"{length_text(config)} notes", moves, *([f"with {' '.join(config['need'])}"] if config.get("need") else []), f"heard {config['hearings']}x"]))


def lengths(config):
    """The fewest notes of a session's melodies and the most: the same but with tunes."""
    length = config["length"]
    return tuple(length) if isinstance(length, list) else (length, length)


def length_text(config):
    """`6`, or `4 to 8`."""
    return " to ".join(map(str, dict.fromkeys(lengths(config))))


def exercise(config, brief=False):
    """What the session drilled, after the mode name in the stats."""
    return recipe(config, brief)


def settings(config):
    """The session's settings for its box, as (name, value) rows."""
    moves = (("tunes", f"{config['tunes']}, {len(set(dealt(config)))} phrases") if "tunes" in config else
             ("spread", f"{config['spread']:g}") if "spread" in config else
             ("step", "any move" if config["step"] is None else f"{config['step']:g}"))
    return [("key", key_text(config)), ("degrees", " ".join(config["degrees"])), ("range", span_text(config)),
            ("length", f"{length_text(config)} notes"), moves, *([("with", " ".join(config["need"]))] if config.get("need") else []), ("hearings", f"{config['hearings']}"), ("think", f"{think(config)} beats"),
            ("bpm", f"{config['bpm']:g}"), ("answer", config.get("answer", "sung"))]


def think(config):
    """The beats of clicks before the answer; sessions before 2026-11-18 had no setting for it."""
    return config.get("think", ANSWER_CLICK_BEATS)


class Builder:
    def __init__(self, config, bank):
        self.config = config
        self.bank = bank
        self.beat = 60.0 / config["bpm"]
        self.pc = parse_key(config["key"])
        self.low = bass(config)
        # the drone as under the degrees: its root two octaves under the middle-register tonic; one, over a bass line
        self.score = Score(drone={"midi": tonic_midi(self.pc) - (12 if self.low else 24)}, voice=bank.name)

    def midi(self, degree, octave=0):
        return tonic_midi(self.pc) + DEGREES[degree] + 12 * octave

    def melody(self, t, midis):
        """The notes a beat each from t. Returns next_t."""
        for m in midis:
            self.score.notes.append(Note(t, self.beat + RING, m, voice="bass" if self.low else "tone", fade=NOTE_FADE))
            t += self.beat
        return t

    def clicks(self, t, beats=CLICK_BEATS):
        for _ in range(beats):
            self.score.notes.append(Note(t, 0.03, 84, CLICK_LEVEL, voice="click"))
            t += self.beat
        return t

    def say(self, t, midis):
        """The answer: the degrees said, a beat each, and then the melody played once more (the words have
        no pitch to check the answer against). With --answer visual no voice at all: the melody is played once more
        as its degrees show. Until 2026-12-28 a melody could be sung back on its own pitches by a recorded singer
        (--answer sung, the meta's `answer` of its questions). Returns next_t."""
        for m in [] if self.config.get("answer") == "visual" else midis:
            self.score.clips.append(Clip(t, label(self.config, m)))
            t += self.beat
        return self.melody(t, midis)

    def phrase(self, t, midis):
        """Question at t. Returns (window_end, next_t)."""
        for i in range(self.config["hearings"]):
            if i:
                t = self.clicks(t)
            t = self.melody(t, midis)
        t = self.clicks(t, think(self.config))
        window_end = t
        t = self.say(t, midis)
        return window_end, t + REST_BEATS * self.beat

    def cadence(self, t):
        """The key's cadence (`cadence`) in four voices over the bass an octave under the
        middle-register tonic, a beat a chord, the last held, starting at t. Returns next_t."""
        chords = CADENCES[cadence(self.config["degrees"])]
        for i, chord in enumerate(chords):
            held = CADENCE_LAST_BEATS if i == len(chords) - 1 else 1
            for (degree, octave), level in zip(chord, CADENCE_LEVELS):
                self.score.notes.append(Note(t, held * self.beat + CHORD_RING, self.midi(degree, octave), level, voice="chord"))
            t += held * self.beat
        return t + CADENCE_REST_BEATS * self.beat

    def phrase_beats(self, midis):
        """How long the melody's question is: a spoken answer is the degrees, then the melody again."""
        hearings, notes = self.config["hearings"], len(midis)
        answer = notes if self.config.get("answer") == "visual" else 2 * notes
        return hearings * notes + (hearings - 1) * CLICK_BEATS + think(self.config) + answer + REST_BEATS


SAME = 3                       # a phrase of a tune with a note this many times running is not dealt: a fifth of
                               # Essen's of 6 to 8 notes, a seventh of the chorales' over `wide`, hardly one of the bass's
TRIES = 2000                   # melodies drawn for each one dealt before --with is said to ask too much


def next_note(rng, config, among, last):
    """Any other note, weighted spread ** (positions away - 1)."""
    i = among.index(last)
    others = [(m, abs(j - i)) for j, m in enumerate(among) if j != i]
    return rng.choices([m for m, _ in others], [config["spread"] ** (away - 1) for _, away in others])[0]


def placed(config, piece, among, middle=False):
    """A piece of a song (semitones over its tonic) as the session's notes: as far over the
    range's tonic as it was over the song's when those are all notes of the session's, else
    the nearest octave where they are (up before down). None when there is none. `middle`:
    over the key's middle tonic instead, whatever the range, for a piece that says where it
    was sung (a chorale's voice: the bass's lines low in the range, the soprano's high)."""
    low, _ = span(config)
    tonic = tonic_midi(parse_key(config["key"])) if middle else low + config["range"][1]
    for octave in (0, 1, -1, 2, -2, 3, -3):
        midis = [tonic + 12 * octave + s for s in piece]
        if among.issuperset(midis):
            return midis
    return None


def has(config, midis):
    """Whether the melody has every degree the session's melodies need (`--with`)."""
    return {label(config, m) for m in midis}.issuperset(config.get("need", ()))


def stuck(midis):
    """Whether the melody has one note SAME times running or more."""
    return any(len(set(midis[i:i + SAME])) == 1 for i in range(len(midis) - SAME + 1))


def dealt(config):
    """The melodies a session of tunes deals from, each as often as the songs have it, but none
    that says a note SAME times running. Where a
    piece is a voice's line (a chorale's) a bass line's session is dealt the bass's only: it
    is there to hear bass lines, and a soprano's two octaves down is not one."""
    among, low = set(notes(config)), bass(config)
    return [tuple(m) for m in (placed(config, p, among, voice is not None) for p, voice in tunes.pieces(config["tunes"], *lengths(config))
                               if not low or voice in (None, "bass"))
            if m and has(config, m) and not stuck(m)]


def draw(rng, config, count):
    """`count` melodies for the config as MIDI notes, never the same one twice in a row."""
    out, previous, among = [], None, notes(config)
    if "tunes" in config:
        deal = dealt(config)
        while len(out) < count:
            melody = list(rng.choice(deal))
            if melody != previous:
                out.append(melody)
                previous = melody
        return out
    # the first note: every degree as likely, whichever of its notes (so not the tonic twice
    # as often where the range has it at both ends; since 2026-11-15, any note equally before)
    first = [1 / sum(1 for other in among if (other - m) % 12 == 0) for m in among]
    tries = 0
    while len(out) < count:
        melody = [rng.choices(among, first)[0]]
        while len(melody) < config["length"]:
            melody.append(next_note(rng, config, among, melody[-1]))
        if melody != previous and has(config, melody):      # --with: drawn again until it has them
            out.append(melody)
            previous = melody
        tries += 1
        if tries > TRIES * (len(out) + 1):
            raise SystemExit(f"--with {' '.join(config['need'])}: not one melody in {TRIES} drawn has them, at this length and spread")
    return out


def bank(config, data_dir):
    """The spoken bank, with every degree the session can say."""
    b = VoiceBank("default", data_dir)
    if config.get("answer") != "visual":
        b.ensure({d: SPOKEN[d] for d in {label(config, m) for m in notes(config)}})
    return b


def configure(a, last_config, rng):
    """A session config from the parsed flags, or a SystemExit saying why not."""
    pool = key_pool(a.key_pool)
    degrees, spread, hearings, bpm = parse_degrees(a.degrees), a.spread, a.hearings, a.bpm
    length = a.length if isinstance(a.length, list) else [a.length]      # the last session's is a number, or with tunes two
    if len(length) > 2 or length[0] < 1 or length[-1] < length[0]:
        raise SystemExit("--length is the notes of a melody (6), or with --tunes the fewest and the most (4 8)")
    if a.tunes == "none" and length[0] != length[-1]:
        raise SystemExit(f"--length {length[0]} {length[-1]} is for --tunes; a drawn melody is always as long (--length {length[-1]})")
    length = length[0] if a.tunes == "none" else [length[0], length[-1]]
    need = [] if [str(w).lower() for w in a.need] == ["none"] else list(parse_degrees(["1" if w == "8" else w for w in a.need]))
    if not set(need) <= set(degrees):
        raise SystemExit(f"--with {' '.join(need)}: {' '.join(d for d in need if d not in degrees)} is not on the list")
    if len(need) > (length if a.tunes == "none" else length[-1]):
        raise SystemExit(f"--with {' '.join(need)}: more degrees than a melody has notes")
    if hearings < 1:
        raise SystemExit("--hearings must be at least 1")
    if a.think < 0:
        raise SystemExit("--think is 0 beats or more")
    if not 0 <= spread <= 1:
        raise SystemExit("--spread is 0 (steps only) to 1 (any other degree, equally)")
    if a.minutes <= 0:
        raise SystemExit("--minutes must be positive")
    if a.answer not in ANSWERS:
        raise SystemExit(f"--answer is {' or '.join(ANSWERS)}")
    if a.shape not in SHAPES:
        raise SystemExit(f"--shape is {', '.join(SHAPES)}")
    config = dict(minutes=a.minutes, key=draw_key(pool, rng, last_config), key_pool=pool, bpm=bpm, degrees=list(degrees),
                  range=parse_range(range_words(a, last_config, RANGE)),
                  length=length, **(dict(spread=spread) if a.tunes == "none" else dict(tunes=a.tunes)),
                  **(dict(need=need) if need else {}), hearings=hearings, think=a.think, shape=a.shape, answer=a.answer,
                  keys=length if a.tunes == "none" else EACH, erase="one")      # backspace takes back one note, since 2026-12-03; the whole answer before
    check_range(config, 2)      # two notes to move between
    if "tunes" in config and len(set(dealt(config))) < 2:
        raise SystemExit(f"--tunes {a.tunes}: its songs have fewer than two phrases of {length_text(config)} notes on these degrees in this range"
                         + (f" with {' '.join(need)}" if need else ""))
    return config


def hint(config, width):
    """The keys and the pass."""
    both = both_ways(config["degrees"])
    return GAP.join([KEYS, *filter(None, [flat_hint(config["degrees"]), both and f"flat {FLAT_ROW[int(both) - 1]}"]), "space passes a note"])


def step(config, midi):
    """The note's height in scale steps, spelt from its degree (b3 is on the third's line)."""
    return spell(NOTE_NAMES[parse_key(config["key"])], label(config, midi), midi)[0]


@functools.lru_cache
def reach(key, degrees, *among):
    """How many scale steps the session's notes span, both ends counted."""
    config = dict(key=key, degrees=degrees, range=among)
    steps = [step(config, m) for m in notes(config)]
    return max(steps) - min(steps) + 1


def shape(config, midis, width):
    """The --shape rows, top first: under each note (`width` columns, one between) its mark, in
    as few rows as the melody takes, right under it; then blank rows, as many as the widest
    melody of the session would need, so the panel is as tall for every question (and all of
    them blank without `midis`, before the answer)."""
    levels = SHAPES[config.get("shape", "none")]
    if not levels:
        return []
    rows = -(-reach(config["key"], tuple(config["degrees"]), *config["range"]) // len(levels))
    steps = [step(config, m) for m in midis or []]
    high = [s - min(steps) for s in steps]
    used = max(high, default=-1) // len(levels) + 1
    return [" ".join((levels[h % len(levels)] if h // len(levels) == r else " ") * width for h in high)
            for r in range(used - 1, -1, -1)] + [""] * (rows - used)


def status(current, n, typed, config, item=None):
    """The question, the degrees typed, and two lines under them the melody once its singing
    has started, as in degrees: the syllables are not always clear. Every degree as wide as
    the list's widest, so the notes are evenly spaced; under them the --shape rows."""
    width = max(map(len, config["degrees"]))
    slots = ["_"] * config["keys"]
    for i, k in enumerate(typed):
        slots[i] = k
    head = f"{current} / {n}   "
    under = lambda text: " " * (len(head) + 1) + text      # noqa: E731
    row = lambda labels: " ".join(l.rjust(width) for l in labels)      # noqa: E731
    return "\n".join([f"{head}[{row(slots)}]", "", under(row(item["truth"].split())) if item else "",
                      *map(under, shape(config, item and item["meta"].get("midis"), width))]).rstrip("\n")


def build_session(config, bank, rng=None):
    """Score + key items for a fresh session of config['minutes']."""
    rng = rng or random.Random()
    b = Builder(config, bank)
    limit = config["minutes"] * 60
    t = b.cadence(INTRO_BEATS * b.beat)
    count = max(1, int((limit - t) // ((b.phrase_beats([]) + (config["hearings"] + 1) * lengths(config)[0]) * b.beat)))   # were all of them shown, and the shortest
    items = []
    for idx, midis in enumerate(draw(rng, config, count)):
        if items and t + b.phrase_beats(midis) * b.beat > limit + 1e-6:      # the spoken ones are longer
            break
        window_end, nxt = b.phrase(t, midis)
        degrees = [label(config, m) for m in midis]
        items.append(dict(idx=idx, truth=" ".join(degrees), ask_s=t, window_end_s=window_end,
                          meta=dict(degrees=degrees, midis=midis, answer="visual" if config.get("answer") == "visual" else "spoken")))
        t = nxt
    b.score.seconds = t + OUTRO_SECONDS
    return b.score, items, keymap(config["degrees"])

