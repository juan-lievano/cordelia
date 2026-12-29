"""How a chord sounds: its notes and the way they are played.

One place for every drill that asks chords, alone (`chords`) or in a key: the qualities, a
chord's notes from its root (close or open, in root position or inverted), the register the
roots are drawn from, and the chord as a block, as an arpeggio, or as both. A drill says what
it asks and what the right answer is; what a chord is and how it is played is said here, and
so are the flags for it (`--voicing`, `--bass`, `--arpeggio`, `--range`).
"""

import itertools
import math

from ..score import Clip, Note
from .tonal import NOTE_NAMES, note_name, parse_note

# label: (semitones above the root, the words the voice says, the spelling against the major scale)
QUALITIES = {
    "maj": ((0, 4, 7), "major", "1 3 5"),
    "min": ((0, 3, 7), "minor", "1 ♭3 5"),
    "sus4": ((0, 5, 7), "sus four", "1 4 5"),
    "aug": ((0, 4, 8), "augmented", "1 3 ♯5"),
    "5": ((0, 7), "five", "1 5"),
    "dim": ((0, 3, 6), "diminished", "1 ♭3 ♭5"),
    "min7": ((0, 3, 7, 10), "minor seven", "1 ♭3 5 ♭7"),
    "maj7": ((0, 4, 7, 11), "major seven", "1 3 5 7"),
    "m7b5": ((0, 3, 6, 10), "half diminished", "1 ♭3 ♭5 ♭7"),
    "dom7": ((0, 4, 7, 10), "dominant seven", "1 3 5 ♭7"),
    "dim7": ((0, 3, 6, 9), "diminished seven", "1 ♭3 ♭5 ♭♭7"),
}

# How a chord's notes are spread over its lowest (which --inversions chooses). close: within an octave (1 3 5).
# open: the lowest an octave under the rest (1 . 3 5), a left hand's bass under a right hand's chord. Every chord
# of a session one or the other, or with --voicing any each chord in one of all the ways a piano or a guitar
# might lay it out (`spreads`), drawn afresh and each as likely: every note over the lowest in the octave over
# it or the next (1 5 10, the open triad; a seventh's 1 5 7 10), and then perhaps the lowest again an octave up
# (1 3 5 8; 1 5 8 10, a barre chord's low strings) and, in a triad, one more note doubled over that (1 5 8 10 12,
# the whole barre chord; 1 3 5 8 10, an open C), never a doubling a semitone from its neighbour. Of those, the
# ones that keep the top note under CEILING and the lowest over FLOOR (close always may): a chord high in the
# range stays tight and one low in it is not opened into the bass, as it would be played. Since 2026-12-02,
# some hours after close and open.
# On the command line all of how the notes are laid out is one flag, --voicing, and its words (since 2026-12-14; before,
# --voicing close | open | any and --inversions root | any): close, open or spread (the `any` here), and with it inverted
# (`inversions` any). No other words (since 2026-12-28; until then `any` was spread inverted and `root` close in root position,
# which GONE says). A drill whose chords can lead into one another (`progressions`, `changes`: SMOOTH) has `smooth` too, said
# alone. A session's settings are kept as they were: `voicing`, `inversions`, `smooth`.
VOICINGS = ("close", "open", "any")
WIDTHS = {"close": "close", "open": "open", "spread": "any"}      # the word -> `voicing` as a config has it
GONE = {"root": "close", "any": "spread inverted"}                # the shortcuts there were until 2026-12-28, each as it is said now
VOICING_HELP = ("--voicing is how wide (close, open or spread) and then inverted where any note may be the lowest: "
                "--voicing close, --voicing spread inverted. What is not said is close, the root the lowest")
SMOOTH_HELP = "; or smooth by itself: each chord close and the nearest to the one before"
CEILING = 81                       # A5
FLOOR = 40                         # E2: an open chord's lowest stays over the octave a bass note is in
MOST = 5                           # the notes of the widest spread
INVERSIONS = ("root", "any")       # any: each chord in one of its positions, drawn afresh; the root no longer the bass
# A bass note: the chord's root once more in the bass register (BASS_LOW up to the Eb over it, a bass guitar's
# lowest octave), under the chord wherever that is and however it is turned, as a band's bass is under its
# guitar or piano. In the synth's bass voice, which is made to be heard that low (on headphones: small
# speakers give little of it). Since 2026-12-02, an hour or two after the flags; a session without the
# setting had none. For its first minutes C2 to B2, in the chord's own struck voice.
BASSES = ("no", "yes")
BASS_LOW = 28                      # E1
BASS_MIDDLE = 40                   # E2: a bass line (`voicing`'s `near`) is in the two octaves from BASS_LOW, and starts near their middle
BASS_LEVEL = 0.6                   # the bass note, against a note of the chord's CHORD_LEVEL: by the numbers, not yet by ear
# The arpeggio: the chord a note at a time from the bass up, each held. before: the chord,
# then its arpeggio, then the answer; only: the arpeggio and no chord, the chord once the
# answer is given; after: the chord, and the arpeggio once the answer is given; none: the chord
# both times.
ARPEGGIOS = ("before", "only", "after", "none")
# The lowest and highest a root may be. middle: the octave the drill had until 2026-12-02, so
# the widest close chord tops out around D5. wide: two octaves; no lower, since a close third
# under C3 is a blur.
RANGES = {"middle": ("F3", "E4"), "wide": ("C3", "B4")}
RANGE = RANGES["middle"]
LOWEST, HIGHEST = 48, 83           # C3, B5: the roots --range may ask for

DEFAULTS = dict(voicing="close", inversions="root", arpeggio="before", bass="no")

CHORD_BEATS = 2
PAUSE_BEATS = 2                # the answer window's last beats, after the chord (and its arpeggio), which rings on
                               # through them, fading, gone as the answer comes (since 2026-12-02; before, cut RING past its beats)
REST_BEATS = 1
ARPEGGIO_BEATS = 0.5           # between the notes of the arpeggio
ARPEGGIO_HOLD_BEATS = 1        # the whole chord held after the last note enters, at least;
                               # the arpeggio is rounded up to whole beats so the clicks stay on the beat
RING = 0.25
CHORD_LEVEL = 0.8              # per note in the block: 0.55 sat 4-5 dB under a melody note once the strike decayed
ARPEGGIO_LEVEL = 1.0


def spreads(count):
    """Every way to lay out a chord of `count` notes: each a tuple, a note for each entry, as
    (which note of the close chord, lowest 0; octaves over its place there). Close first, open second."""
    out = [tuple((i, 0) for i in range(count)), ((0, -1), *((i, 0) for i in range(1, count)))]
    for lifts in itertools.product((0, 1), repeat=count - 1):
        body = [(0, 0), *((i + 1, lift) for i, lift in enumerate(lifts))]
        doubled = [(i, 1) for i, lift in body[1:] if not lift] if count == 3 else []
        for extra in ([], [(0, 1)], *([(0, 1), d] for d in doubled)):
            out.append(tuple([*body, *extra]))
    return list(dict.fromkeys(out))


def spread(notes, shape):
    """A close chord's notes, lowest first, laid out as `shape` says: close, open, or one of `spreads`."""
    shape = {"close": spreads(len(notes))[0], "open": spreads(len(notes))[1]}.get(shape, shape)
    return sorted(notes[i] + 12 * octave for i, octave in shape)


def voicing(root, quality, shape="close", inversion=0, bass=False, under=0, near=None):
    """MIDI notes, lowest first. Inverted, the chord stays around its root: the third in the
    bass is over the root, the fifth or the seventh in the bass under it. Then laid out as
    `shape` says. With `bass`, one note more under it all, in the bass register: the chord's
    root, or the note of it `under` says (1 its third, as a numeral's figure does: I6), in
    the octave from BASS_LOW up, or of that and the next the one nearer `near` (the bass note
    before it, so a bass line moves as one)."""
    notes = [root + i for i in QUALITIES[quality][0]]
    said = notes[under]
    notes = notes[inversion:] + [n + 12 for n in notes[:inversion]]
    if notes[0] - root >= 6:
        notes = [n - 12 for n in notes]
    notes = spread(notes, shape)
    low = BASS_LOW + (said - BASS_LOW) % 12
    if near is not None and abs(low + 12 - near) < abs(low - near):
        low += 12
    while low >= notes[0]:       # an open chord turned over and low in the range: the bass still under it
        low -= 12
    return [*([low] if bass else []), *notes]


def shapes(config, root, quality, inversion=0):
    """The shapes a chord may have: the one --voicing names, or with any, those of `spreads` that
    keep this chord between FLOOR and CEILING and put no two notes a semitone apart that the
    close chord does not; close always may."""
    if config["voicing"] != "any":
        return [config["voicing"]]
    close = voicing(root, quality, "close", inversion)
    rubs = lambda notes: sum(b - a == 1 for a, b in zip(notes, notes[1:]))      # noqa: E731
    fits = [close]
    out = [spreads(len(close))[0]]
    for s in spreads(len(close))[1:]:
        notes = voicing(root, quality, s, inversion)
        if notes[0] >= FLOOR and notes[-1] <= max(CEILING, close[-1]) and rubs(notes) <= rubs(close) and notes not in fits:
            fits.append(notes)
            out.append(s)
    return out


def shape(config, rng, root, quality, inversion=0):
    """The shape of the next chord: one of `shapes`, each as likely."""
    return config["voicing"] if config["voicing"] != "any" else rng.choice(shapes(config, root, quality, inversion))


def shape_name(shape):
    """A shape for a question's record: close, open, or `0 2 0+ 1+`, the close chord's notes
    from the lowest up, + for each octave up."""
    return shape if isinstance(shape, str) else " ".join(f"{i}{'+' * octave}{'-' * -octave}" for i, octave in sorted(shape, key=lambda e: (e[1], e[0])))


def most_notes(config, qualities):
    """The most notes a chord of the session can have: the widest quality, or the widest
    spread, and the bass note."""
    return max([len(QUALITIES[q][0]) for q in qualities] + [MOST] * (config["voicing"] == "any")) + bassed(config)


def bassed(config):
    """Whether the session's chords have a bass note under them."""
    return config.get("bass", "no") == "yes"


def positions(quality, inversions):
    """The inversions a chord may be asked in: every note of it in the bass, or the root alone.
    The bare fifth is always on its root: turned over it is a fourth, which nobody calls a five."""
    return range(len(QUALITIES[quality][0]) if inversions == "any" and quality != "5" else 1)


def parse_range(words):
    """`--range` words (a shorthand, or the lowest and the highest root as two notes) ->
    [low, high] as note names, or a SystemExit saying why not."""
    words = [str(w) for w in words]
    if len(words) == 1 and words[0].lower() in RANGES:
        return list(RANGES[words[0].lower()])
    notes = [parse_note(w) for w in words]
    if len(notes) != 2 or None in notes or notes[0] > notes[1]:
        raise SystemExit(f"--range is {', '.join(RANGES)}, or the lowest and the highest root (C3 B4)")
    if notes[0] < LOWEST or notes[1] > HIGHEST:
        raise SystemExit(f"--range {' '.join(words)}: a root is {note_name(LOWEST)} to {note_name(HIGHEST)}")
    return [note_name(n) for n in notes]


def range_name(config):
    """The range as its shorthand when it has one, else `C3-G4`."""
    return next((name for name, r in RANGES.items() if list(r) == list(config["range"])), "-".join(config["range"]))


def roots(config):
    """Every root the session can ask, as MIDI notes."""
    low, high = map(parse_note, config["range"])
    return range(low, high + 1)


def read_voicing(a, smooth=False):
    """The words after --voicing, when there are any, as the settings they are: what is not said is close and in
    root position. `smooth`: the drill has the word smooth too, said alone. With no word, the settings are left
    for the last session's. A SystemExit for a word that is none of them, and for --inversions, which the words
    took the place of."""
    how = VOICING_HELP + (SMOOTH_HELP if smooth else "")
    if getattr(a, "inversions", None) is not None and not isinstance(a.voicing, str):
        raise SystemExit("--inversions is a word of --voicing now. " + how)
    if not isinstance(a.voicing, list):
        return
    words = [w.lower() for w in a.voicing]
    if not words:
        a.voicing = None
        return
    for word in words:
        if word in GONE:
            raise SystemExit(f"--voicing {word} is --voicing {GONE[word]} now. " + how)
        if word not in (*WIDTHS, "inverted", *(["smooth"] if smooth else [])):
            raise SystemExit(f"--voicing {word}: " + how)
    widths = [w for w in words if w in WIDTHS]
    if len(widths) > 1 or "smooth" in words and len(words) > 1:
        raise SystemExit(f"--voicing {' '.join(words)}: " + how)
    a.voicing = WIDTHS[widths[0]] if widths else "close"
    a.inversions = "any" if "inverted" in words else "root"
    if smooth:
        a.smooth = "yes" if "smooth" in words else "no"


def voicing_words(config):
    """A session's voicing as it is typed: `close`, `spread inverted`."""
    shape = config.get("voicing", "close")
    return " ".join([{"any": "spread"}.get(shape, shape), *(["inverted"] if config.get("inversions") == "any" else [])])


def configure(a, last_config, default=RANGE):
    """The chord settings of a session config from the parsed flags, or a SystemExit saying why not.
    `default`: the range of a drill's first session."""
    for name, allowed in (("voicing", VOICINGS), ("inversions", INVERSIONS), ("arpeggio", ARPEGGIOS), ("bass", BASSES)):
        if getattr(a, name) not in allowed:
            raise SystemExit(f"--{name} is {' or '.join(allowed)}")
    return dict(voicing=a.voicing, inversions=a.inversions, arpeggio=a.arpeggio, bass=a.bass,
                range=parse_range(a.range or (last_config or {}).get("range") or default))


def settings(config):
    """The chord settings for the session's box, as (name, value) rows."""
    low, high = config["range"]
    return [("range", f"roots {low} to {high} ({range_name(config)})"), ("voicing", voicing_words(config)), ("bass", config.get("bass", "no")), ("arpeggio", config["arpeggio"])]


def exercise(config):
    """What of the chord settings makes a session another exercise: whatever changes what is
    heard before the answer. Not whether the arpeggio comes after the answer or never."""
    return [*({"open": ["open"], "any": ["spread"]}.get(config["voicing"], [])), *(["inverted"] if config["inversions"] == "any" else []),
            *(["bass"] if bassed(config) else []),
            *({"before": ["arpeggio first"], "only": ["arpeggio only"]}.get(config["arpeggio"], [])),
            *([range_name(config)] if list(config["range"]) != list(RANGE) else [])]


def root_name(midi):
    return NOTE_NAMES[midi % 12]


class Player:
    """Writes chords into a score, at `beat` seconds a beat: the question's sound and, once the
    answer is given, the chord again, each as --arpeggio says."""

    def __init__(self, score, beat, arpeggio, level=1.0, bass=1.0, bassed=False, clicks=0.0, hearings=1):
        """`level`: every note against the chords drill's; `bass`: the lowest note of a chord against the
        rest of it; `bassed`: the chords come with a bass note under them (voicing's `bass`), their first; `clicks`: the level
        of a click on each beat of a question's pause, for a drill that has no clicks of its own."""
        self.score, self.beat, self.arpeggio_when, self.level, self.bass, self.bassed = score, beat, arpeggio, level, bass, bassed
        self.clicks, self.hearings = clicks, hearings      # hearings: times the question's sound is played before the answer

    def note(self, t, dur, midis, i, level, bassed=None, tail=0):
        """Note `i` of a chord: the bass note in the bass voice at its own level, the others
        struck, the lowest of them `bass` times the rest when there is no bass note. With
        `tail` beats, it rings that much longer than `dur` and fades through them; else RING more."""
        dur, fade = (dur + tail * self.beat, tail * self.beat) if tail else (dur + RING, None)
        if self.bassed if bassed is None else bassed:
            if i == 0:
                return Note(t, dur, midis[0], BASS_LEVEL * self.level, voice="bass", fade=fade)
            return Note(t, dur, midis[i], level * self.level, voice="chord", fade=fade)
        return Note(t, dur, midis[i], level * self.level * (self.bass if i == 0 else 1), voice="chord", fade=fade)

    def thin(self, midis, bassed=None):
        """What a chord of more than four notes is turned down by, each note, so that a doubled
        chord is no louder than a seventh chord: by the notes' power."""
        count = len(midis) - (self.bassed if bassed is None else bassed)
        return min(1.0, math.sqrt(4 / count))

    def block(self, t, midis, beats=CHORD_BEATS, bassed=None, tail=0):
        level = CHORD_LEVEL * self.thin(midis, bassed)
        for i in range(len(midis)):
            self.score.notes.append(self.note(t, beats * self.beat, midis, i, level, bassed, tail))
        return t + beats * self.beat

    @staticmethod
    def arpeggio_beats(n):
        return math.ceil(ARPEGGIO_BEATS * (n - 1) + ARPEGGIO_HOLD_BEATS)

    def arpeggio(self, t, midis, tail=0):
        """From the bass up, each note entering half a beat after the last and
        holding until the section ends. Returns next_t."""
        end = t + self.arpeggio_beats(len(midis)) * self.beat
        for i, m in enumerate(midis):
            start = t + i * ARPEGGIO_BEATS * self.beat
            self.score.notes.append(self.note(start, end - start, midis, i, ARPEGGIO_LEVEL * self.thin(midis), tail=tail))
        return end

    def ask(self, t, midis, tail=0):
        """The question: the chord, the chord then its arpeggio, or the arpeggio alone, `hearings` times one
        after the other, the last of them fading through `tail` beats more. Returns next_t, the tail not counted."""
        broken = self.arpeggio_when in ("before", "only")
        for left in reversed(range(self.hearings)):
            last = 0 if left else tail
            if self.arpeggio_when != "only":
                t = self.block(t, midis, tail=0 if broken else last)
            if broken:
                t = self.arpeggio(t, midis, last)
        return t

    def again(self, t, midis):
        """The chord once the answer is given: the arpeggio when that is where it goes, else the chord. Returns next_t."""
        return self.arpeggio(t, midis) if self.arpeggio_when == "after" else self.block(t, midis)

    def ask_beats(self, n):
        """How long the question of an n-note chord is."""
        return self.hearings * ((CHORD_BEATS if self.arpeggio_when != "only" else 0) + (self.arpeggio_beats(n) if self.arpeggio_when in ("before", "only") else 0))

    def again_beats(self, n):
        return self.arpeggio_beats(n) if self.arpeggio_when == "after" else CHORD_BEATS

    def question(self, t, midis, clip=None, clip_beats=0):
        """A question at t: its sound, PAUSE_BEATS more to answer in, the voice's `clip` when
        there is one (`clip_beats` long), the chord again and a rest. Returns (window_end, next_t)."""
        voice_t = self.ask(t, midis, PAUSE_BEATS) + PAUSE_BEATS * self.beat
        for i in range(PAUSE_BEATS if self.clicks else 0):
            self.score.notes.append(Note(voice_t - (PAUSE_BEATS - i) * self.beat, 0.03, 84, self.clicks, voice="click"))
        if clip:
            self.score.clips.append(Clip(voice_t, clip))
        t = self.again(voice_t + clip_beats * self.beat, midis)
        return voice_t, t + REST_BEATS * self.beat

    def question_beats(self, n, clip_beats=0):
        """How long the question of an n-note chord is."""
        return self.ask_beats(n) + PAUSE_BEATS + clip_beats + self.again_beats(n) + REST_BEATS
