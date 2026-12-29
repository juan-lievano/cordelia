"""Scale degrees over a drone.

The session opens with the tonic, the fifth and the tonic an octave up, so
the key is set in the ear before anything is asked. Each question: the note sounds for two beats, two beats of silence to
answer in, then the voice says the degree, the note sounds again, and a
beat of rest. With `--answer visual` (since 2026-11-20) no voice: the
answer is written on the screen as the note sounds again. The right answer is always given, nothing is ever judged out
loud, and the register varies so that the degree, not the pitch, is what
is being asked: every note of the list within the session's range around the
tonic (`--range`) can come up.

A session asks the list of degrees given on the command line, any subset
of the twelve (`major`, `minor` and `all` stand for three of them); the
list is the exercise, and a new list is a new exercise. Flats are typed by
pressing the degree's key twice and are stored as their own labels (`b3`
is never `3`), so the record says what was asked whatever the list.
"""

import math
import random

from ..score import Clip, Note, Score
from ..voice import VoiceBank
from .tonal import (FLAT_ROW, HOME_ROW, MAX_BPM, MIN_BPM, NOTE_NAMES, PITCH_CLASS, draw_key, key_pool, key_text, note_name,  # noqa: F401
                    parse_key, parse_note, tonic_midi)

NAME = "degrees"

# Every degree there is, in order up the octave, with its semitones above
# the tonic. A label is what is asked, typed, spoken and stored; the number
# only tells the synth which note to play.
SEMITONES = {"1": 0, "b2": 1, "2": 2, "b3": 3, "3": 4, "4": 5, "b5": 6, "5": 7, "b6": 8, "6": 9, "b7": 10, "7": 11}
SPOKEN = {"1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven",
          "b2": "flat two", "b3": "flat three", "b5": "flat five", "b6": "flat six", "b7": "flat seven"}

# A session asks a list of degrees, any subset of the twelve, given on the
# command line; the list is the exercise, there is no level table. These
# words stand for a list when typing, and are expanded before anything is
# stored, so the record only ever holds the list.
SHORTHANDS = {
    "major": ("1", "2", "3", "4", "5", "6", "7"),
    "minor": ("1", "2", "b3", "4", "5", "b6", "b7"),
    "minors": ("1", "2", "b3", "4", "5", "b6", "6", "b7", "7"),      # the natural, harmonic and melodic minor together (since 2026-12-09)
    "all": tuple(SEMITONES),
}

# Degree 1 is the easy one, so it turns up half as often as any other; a degree's weight is
# shared out evenly over its notes in the range, so one that is there more times over (the
# tonic at both ends of an octave) is asked no more often for it. Since 2026-11-15: before,
# the weight was each note's, which made no difference but to b5, the one degree with a
# single note in the range there was (the middle), and so asked half as often as the others.
WEIGHT = {"1": 1}
DEFAULT_WEIGHT = 2
# --range: how far the session's notes go under and over the tonic, in semitones, and before
# them the lowest the tonic may be: the tonic is that note or the first one over it, so the
# range moves with the key and is the same degrees in every one. `--range E1 0 12` is the
# tonic (E1 to Eb2) up to the tonic an octave over it; without the note the tonic is the
# middle-register one, TONIC up. Every note of the range that is a degree of the list is
# asked. These words stand for a range when typing, as `minor` does for a list, and are
# expanded before anything is stored: the record only ever holds the note and the two
# numbers. Since 2026-11-14. RANGE is what the degrees mode did before, with no setting for
# it; the melody mode had --octaves and --register; those sessions have no `range`. (For a
# few hours of that day a range was two fixed notes whatever the key, `["E1", "E2"]`.)
TONIC = "G3"
# narrow: the list once, the tonic up to the seventh. middle: what the degrees mode always
# did, the fifth under the tonic to the fourth over its octave. wide: three octaves, the one
# under the tonic and the two over it. low and high: the tonic to its octave, in the bass and
# an octave over the middle. (On 2026-11-14 `middle` was G3 0 12 and `wide` G3 5 17; what is
# stored is the note and the numbers, so those sessions say what they were.)
RANGES = {"narrow": (TONIC, 0, 11), "middle": (TONIC, 5, 17), "wide": (TONIC, 12, 24), "low": ("E1", 0, 12), "high": ("G4", 0, 12)}
RANGE = RANGES["middle"]       # degrees' when none was ever given
LOWEST, HIGHEST = 28, 96       # E1, C7: lower and the pitch is hard to hear, higher and the tone is thin
BASS_UNDER = 48                # a range whose middle (over the keys) is under C3 is a bass line: the bass voice,
                               # and the drone an octave up, out of its way
# A note is louder an octave under the middle-register tonic and softer an octave over it.
OCTAVE_LEVELS = {-1: 1.1, 0: 1.0, 1: 0.9}

NOTE_BEATS = 2
PAUSE_BEATS = 2
AGAIN_BEATS = 2
REST_BEATS = 1
# The spoken word is as long at any tempo, and gets the beats it lasts; its end may be under
# the note that follows by this much, so that "flat seven" (0.8 s) is still one beat at 100 BPM
# and a quick session is not slowed by it. Since 2026-11-16; none before.
SPOKEN_OVER = 0.3
INTRO_BEATS = 1                # the drone's fade-in, then the cadence, then the questions
CADENCE = (("1", 0), ("5", 0), ("1", 1))   # (degree, octave): tonic, fifth, tonic an octave up
CADENCE_BEATS = 1              # each cadence note
CADENCE_REST_BEATS = 2         # after the last one, before the first question
# When the list is the major or the minor scale, the session opens with the scale instead, as
# a melody session does: 1 up to the tonic on top, a beat each, the last held, over the tonic
# and fifth an octave down, so a new key is set in the ear before the first question (most
# wanted in a short focus session). Since 2026-11-14; before, the cadence above for any list.
SCALE_LAST_BEATS = 2
SCALE_BASS = (("1", -1), ("5", -1))
SCALE_BASS_LEVEL = 0.25        # each of the two, as under the melody mode's scale (0.4 until 2026-12-07)
OUTRO_SECONDS = 2.0            # drone alone after the last answer, fading out
RING = 0.25                    # a note rings this long past its beats
# The question's note is held its NOTE_BEATS and then fades through the pause, gone as the answer comes.
# Since 2026-12-02; before, it rang RING past its beats and the pause was the drone alone. A click on each
# beat of the pause says when the answer comes, which the note's end used to.
CLICK_LEVEL = 0.5

# no `range` here: a session without one in the last config gets RANGE (see range_words)
DEFAULTS = dict(minutes=4.0, key_pool=["all"], bpm=50.0, degrees=SHORTHANDS["major"], voice="default", answer="spoken")
ANSWERS = ("spoken", "visual")   # the word then the note again, or the note again and no voice (the answer is on the screen). Until 2026-12-28 also
                                 # sung, the degree's syllable sung on the note by a recorded singer, which old sessions' configs still say
FROZEN = dict(voice="default")   # settings no flag sets any more (2026-12-28)

# Sessions before 2026-11-05 had a scale instead of a list and stored a degree
# as its position in that scale; the scale's labels turn those into labels.
OLD_SCALES = {"major": ("1", "2", "3", "4", "5", "6", "7"),
              "natural-minor": ("1", "2", "b3", "4", "5", "b6", "b7"),
              "harmonic-minor": ("1", "2", "b3", "4", "5", "b6", "7")}


def parse_range(words):
    """`--range` words (a shorthand; or the semitones under and over the tonic, with the
    lowest note the tonic may be before them or TONIC) -> [note, under, over], or a SystemExit
    saying why not."""
    words = [str(w) for w in words]
    said = " ".join(words)
    if len(words) == 1 and words[0].lower() in RANGES:
        return list(RANGES[words[0].lower()])
    words = [TONIC, *words] if len(words) == 2 else words
    if len(words) != 3 or parse_note(words[0]) is None or not all(w.isdigit() for w in words[1:]):
        raise SystemExit(f"--range is {', '.join(RANGES)}, or the semitones under and over the tonic (5 17), "
                         f"before them the lowest the tonic may be (E1 0 12; else {TONIC})")
    floor, under, over = parse_note(words[0]), int(words[1]), int(words[2])
    if floor - under < LOWEST or floor + 11 + over > HIGHEST:
        raise SystemExit(f"--range {said}: in some key that goes under {note_name(LOWEST)} or over {note_name(HIGHEST)}")
    return [note_name(floor), under, over]


def range_words(a, last_config, default):
    """The range a session starts from: --range, else the last session's, else `default`."""
    return a.range or (last_config or {}).get("range") or default


def range_name(config):
    """The range as its shorthand when it has one, else `G3 -5 +17`; '' for a session from
    before there were ranges."""
    if not config.get("range"):
        return ""
    if len(config["range"]) == 2:       # the two fixed notes of a few hours of 2026-11-14
        return "-".join(config["range"])
    floor, under, over = config["range"]
    return next((name for name, r in RANGES.items() if list(r) == list(config["range"])), f"{floor} -{under} +{over}")


def span(config):
    """The session's lowest and highest note: its tonic is the first at or over the range's
    note, and the range so far under and over it."""
    floor, under, over = config["range"]
    tonic = parse_note(floor) + (parse_key(config["key"]) - parse_note(floor)) % 12
    return tonic - under, tonic + over


def span_text(config):
    """`B1 to B2 (low)`, `D3 to C5 (G3 -5 +17)`: the session's notes, and the range they come from."""
    low, high = span(config)
    return f"{note_name(low)} to {note_name(high)} ({range_name(config)})"


def bass(config):
    """Whether the session is a bass line: the middle of its range, over the twelve keys, under BASS_UNDER."""
    if "range" not in config:
        return False
    floor, under, over = config["range"]
    return parse_note(floor) + 5.5 + (over - under) / 2 < BASS_UNDER


def in_range(config):
    """The session's notes, low to high, as (label, midi): every note of the range that is a
    degree of the list in the key."""
    pc, (low, high) = parse_key(config["key"]), span(config)
    label = {(pc + s) % 12: d for d, s in SEMITONES.items()}
    return [(label[m % 12], m) for m in range(low, high + 1) if label[m % 12] in config["degrees"]]


def flat_keys(degrees):
    """The degrees whose keys all mean the flat: those the list asks flat and not natural
    (minor: 3 6 7). Since 2026-11-16; before, a plain key was always the natural."""
    return sorted(d[1:] for d in degrees if d.startswith("b") and d[1:] not in degrees)


def keymap(degrees=()):
    """Digits and home-row keys name the naturals; the same key twice names the flat under it
    (`33` is b3; once more, `333`, is 3 again), and so does the home-row key shifted (`>` is b3);
    8 (or u) is another 1 and 9 (or y) another 2, an octave up. That for a degree the list asks
    both ways, or neither; one it asks only flat, or only natural, is that whatever the key,
    plain, twice or shifted (since 2026-11-16: `3` is b3 in minor, `33` is 3 in major; before,
    every degree was typeable whatever the list asked)."""
    km = {}
    for d, keys, shifted in [*((d, (str(d), HOME_ROW[d - 1]), FLAT_ROW[d - 1]) for d in range(1, 8)),
                             (1, "8u", None), (2, "9y", "Y")]:
        natural, flat = str(d), f"b{d}" if f"b{d}" in SEMITONES else None
        only = None if (natural in degrees) == (flat in degrees) else natural if natural in degrees else flat
        for k in keys:
            km[k] = only or natural
            if flat and not only:
                km[k + k] = flat
        if shifted and flat:
            km[shifted] = only or flat
    return dict(sorted(km.items(), key=lambda kv: SEMITONES[kv[1]]))


def both_ways(degrees):
    """The first degree the list asks flat and natural, as its digit, or none."""
    return next((d[1:] for d in degrees if d.startswith("b") and d[1:] in degrees), None)


KEYS = f"1-9 {HOME_ROW}uy"      # the hint's first words
GAP = " · "                     # between the hint's parts


def flat_hint(degrees):
    """The hint's part for the plain keys that mean flats (`3 6 7 = b3 b6 b7`), or none."""
    flat = flat_keys(degrees)
    return f"{' '.join(flat)} = {' '.join('b' + d for d in flat)}" if flat else ""


LABELS = tuple(dict.fromkeys(keymap().values()))   # the order the stats list the degrees in


def parse_degrees(words, table=SEMITONES):
    """Labels and shorthands from the command line -> the list of degrees, in
    order up the octave and without repeats, or a SystemExit saying why not.
    `table` is the labels allowed, with their semitones."""
    labels = []
    for w in words:
        labels += SHORTHANDS.get(w.lower(), (w,))
    bad = [l for l in labels if l not in table]
    if bad:
        raise SystemExit(f"no such degree: {' '.join(bad)}. Use {' '.join(table)}, or {', '.join(SHORTHANDS)}.")
    return tuple(sorted(set(labels), key=table.get))


def degrees_of(config):
    """The degrees a session asked, for sessions from before the list too."""
    if "degrees" in config:
        return tuple(config["degrees"])
    return OLD_SCALES[config.get("scale", "major")]


def short(degrees):
    """A list as the scale it holds whole and whatever else it has (`minor 8`, `major b7`), the
    scale that leaves the least over; as it is when it holds neither whole. For a title: the
    stored list stays the full one."""
    whole = [(name, [d for d in degrees if d not in scale]) for name, scale in SHORTHANDS.items() if set(scale) <= set(degrees)]
    if not whole:
        return " ".join(degrees)
    name, rest = min(whole, key=lambda w: len(w[1]))
    return " ".join([name, *rest])


def exercise(config, brief=False):
    """What the session drilled, after the mode name in the stats: its degree list (`brief`: by
    its scale's name), and its range when that is not RANGE (which the sessions from before
    there were ranges count as)."""
    ranged = config.get("range") and list(config["range"]) != list(RANGE)
    return ((short if brief else " ".join)(degrees_of(config)), *([range_name(config)] if ranged else []))


def spoken(degrees):
    return {label: SPOKEN[label] for label in degrees}


def settings(config):
    """The session's settings for its box, as (name, value) rows."""
    return [("key", key_text(config)), ("degrees", " ".join(degrees_of(config))), ("range", span_text(config)),
            ("bpm", f"{config['bpm']:g}"), ("answer", config.get("answer", "spoken")),
            ("voice", "none" if config.get("answer") == "visual" else config.get("voice", "default"))]


def bank(config, data_dir):
    """The spoken bank, with every answer the session can give."""
    b = VoiceBank(config.get("voice", "default"), data_dir)
    if config.get("answer") != "visual":
        b.ensure(spoken(degrees_of(config)))
    return b


def configure(a, last_config, rng):
    """A session config from the parsed flags, or a SystemExit saying why not."""
    pool = key_pool(a.key_pool)
    degrees = parse_degrees(a.degrees)
    if a.minutes <= 0:
        raise SystemExit("--minutes must be positive")
    if a.answer not in ANSWERS:
        raise SystemExit(f"--answer is {' or '.join(ANSWERS)}")
    config = dict(minutes=a.minutes, key=draw_key(pool, rng, last_config), key_pool=pool, bpm=a.bpm, degrees=list(degrees),
                  range=parse_range(range_words(a, last_config, RANGE)), voice=a.voice, answer=a.answer, keys=1)
    check_range(config, 1)
    return config


def check_range(config, least):
    """A SystemExit when the range holds under `least` notes of the list in the session's key."""
    if len(in_range(config)) < least:
        raise SystemExit(f"--range {' '.join(map(str, config['range']))}: it holds {len(in_range(config))} of "
                         f"{' '.join(config['degrees'])}, and a session needs {least}; a wider one")


def hint(config, width):
    """The keys."""
    plain, both = flat_hint(degrees_of(config)), both_ways(degrees_of(config))
    return GAP.join([KEYS, *filter(None, [plain, both and f"flat {both * 2} {FLAT_ROW[int(both) - 1]}"])])


def status(current, n, typed, config, item=None):
    """The question, the key typed, and two lines under it the right answer once it has been said,
    under the typed one."""
    head = f"{current} / {n}   "
    return f"{head}[{typed[-1] if typed else ' '}]\n\n" + (" " * (len(head) + 1) + item["truth"] if item else "")


class Builder:
    def __init__(self, config, bank):
        self.config = config
        self.bank = bank
        self.beat = 60.0 / config["bpm"]
        self.tonic = tonic_midi(parse_key(config["key"]))
        self.low = bass(config)
        # the root two octaves under the middle-register tonic; one, over a bass line
        self.score = Score(drone={"midi": self.tonic - (12 if self.low else 24)}, voice=bank.name)

    def midi(self, label, octave):
        return self.tonic + SEMITONES[label] + 12 * octave

    def answer_beats(self, clip, over=0.0):
        """The beats the voice gets: what the clip lasts, less the `over` seconds its end may
        run into what follows."""
        return max(1, math.ceil((self.bank.seconds(clip) - over) / self.beat))

    def octave(self, midi):
        """The octave a note is in, counted from the middle-register tonic's (0), and
        no further than one either way."""
        return max(-1, min(1, (midi - self.tonic) // 12))

    def phrase(self, t, label, midi):
        """Question at t. Returns (window_end, next_t)."""
        beat = self.beat
        level, voice = OCTAVE_LEVELS[self.octave(midi)], "bass" if self.low else "tone"
        self.score.notes.append(Note(t, (NOTE_BEATS + PAUSE_BEATS) * beat, midi, level, voice=voice, fade=PAUSE_BEATS * beat))
        voice_t = t + (NOTE_BEATS + PAUSE_BEATS) * beat
        for i in range(PAUSE_BEATS):
            self.score.notes.append(Note(t + (NOTE_BEATS + i) * beat, 0.03, 84, CLICK_LEVEL, voice="click"))
        voice_beats = 0
        if self.config.get("answer") != "visual":
            self.score.clips.append(Clip(voice_t, label))
            voice_beats = self.answer_beats(label, SPOKEN_OVER)
        again = voice_t + voice_beats * beat
        self.score.notes.append(Note(again, AGAIN_BEATS * beat + RING, midi, level, voice=voice))
        return voice_t, again + (AGAIN_BEATS + REST_BEATS) * beat

    def cadence(self, t):
        """Tonic, fifth, tonic an octave up, starting at t; or, when the list is the major or
        the minor scale, that scale up to the octave over the tonic and fifth. Returns next_t."""
        beat = self.beat
        scale = next((s for s in (SHORTHANDS["major"], SHORTHANDS["minor"]) if set(s) == set(degrees_of(self.config))), None)
        if scale:
            steps = [(d, 0) for d in scale] + [("1", 1)]
            beats = len(steps) - 1 + SCALE_LAST_BEATS
            for label, octave in SCALE_BASS:
                self.score.notes.append(Note(t, beats * beat + RING, self.midi(label, octave), SCALE_BASS_LEVEL))
            for i, (label, octave) in enumerate(steps):
                held = SCALE_LAST_BEATS if i == len(steps) - 1 else 1
                self.score.notes.append(Note(t, held * beat + RING, self.midi(label, octave)))
                t += held * beat
            return t + CADENCE_REST_BEATS * beat
        for label, octave in CADENCE:
            self.score.notes.append(Note(t, CADENCE_BEATS * beat + RING,
                                         self.midi(label, octave), OCTAVE_LEVELS[octave]))
            t += CADENCE_BEATS * beat
        return t + CADENCE_REST_BEATS * beat

    def max_phrase(self):
        visual = self.config.get("answer") == "visual"
        longest = 0 if visual else max(self.answer_beats(l, SPOKEN_OVER) for l in degrees_of(self.config))
        return (NOTE_BEATS + PAUSE_BEATS + longest + AGAIN_BEATS + REST_BEATS) * self.beat


def pool(config):
    """((label, midi), weight) for every question the session can ask: the notes of its range;
    a degree's WEIGHT, split evenly over its notes. (Before 2026-11-14 a question was (label, octave); see RANGES.
    Until 2026-12-28 `cordelia focus` gave each degree a share by its trouble, which its sessions' configs say.)"""
    qs = in_range(config)
    notes = {d: sum(1 for q in qs if q[0] == d) for d in config["degrees"]}
    return [(q, WEIGHT.get(q[0], DEFAULT_WEIGHT) / notes[q[0]]) for q in qs]


def draw(rng, config, count):
    """(label, midi) pairs, never the exact same question twice in a row."""
    questions = [q for q, _ in pool(config)]
    weights = [w for _, w in pool(config)]
    out = []
    for _ in range(count):
        q = rng.choices(questions, weights)[0]
        while out and q == out[-1] and len(questions) > 1:
            q = rng.choices(questions, weights)[0]
        out.append(q)
    return out


def build_session(config, bank, rng=None):
    """Score + key items for a fresh session of config['minutes']."""
    rng = rng or random.Random()
    b = Builder(config, bank)
    limit = config["minutes"] * 60
    t = b.cadence(INTRO_BEATS * b.beat)
    count = max(1, int((limit - t) // b.max_phrase()))
    items = []
    for idx, (label, midi) in enumerate(draw(rng, config, count)):
        window_end, nxt = b.phrase(t, label, midi)
        items.append(dict(idx=idx, truth=label, ask_s=t, window_end_s=window_end, meta=dict(degree=label, midi=midi)))
        t = nxt
    b.score.seconds = t + OUTRO_SECONDS
    return b.score, items, keymap(degrees_of(config))

