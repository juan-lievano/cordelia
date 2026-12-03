"""How a chord sounds: its notes and the way they are played.

One place for every drill that asks chords, alone (`chords`) or in a key: the qualities, a
chord's notes from its root (close or open, in root position or inverted), the register the
roots are drawn from, and the chord as a block, as an arpeggio, or as both. A drill says what
it asks and what the right answer is; what a chord is and how it is played is said here, and
so are the flags for it (`--voicing`, `--inversions`, `--arpeggio`, `--range`).
"""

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

VOICINGS = ("close", "open")       # open: the lowest note an octave under the rest
INVERSIONS = ("root", "any")       # any: each chord in one of its positions, drawn afresh; the root no longer the bass
# A bass note: the chord's root once more in the bass register (BASS_LOW up to the Eb over it, a bass guitar's
# lowest octave), under the chord wherever that is and however it is turned, as a band's bass is under its
# guitar or piano. In the synth's bass voice, which is made to be heard that low (on headphones: small
# speakers give little of it). Since 2026-12-02, an hour or two after the flags; a session without the
# setting had none. For its first minutes C2 to B2, in the chord's own struck voice.
BASSES = ("no", "yes")
BASS_LOW = 28                      # E1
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


def voicing(root, quality, open_=False, inversion=0, bass=False):
    """MIDI notes, lowest first. Inverted, the chord stays around its root: the third in the
    bass is over the root, the fifth or the seventh in the bass under it. Open, the bass is an
    octave under the rest. With `bass`, the root once more under it all, in the bass register."""
    notes = [root + i for i in QUALITIES[quality][0]]
    notes = notes[inversion:] + [n + 12 for n in notes[:inversion]]
    if notes[0] - root >= 6:
        notes = [n - 12 for n in notes]
    if open_:
        notes[0] -= 12
    low = BASS_LOW + (root - BASS_LOW) % 12
    while low >= notes[0]:       # an open chord turned over and low in the range: the bass still under it
        low -= 12
    return [*([low] if bass else []), *notes]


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
    return [("range", f"roots {low} to {high} ({range_name(config)})"), ("voicing", config["voicing"]),
            ("inversions", config["inversions"]), ("bass", config.get("bass", "no")), ("arpeggio", config["arpeggio"])]


def exercise(config):
    """What of the chord settings makes a session another exercise: whatever changes what is
    heard before the answer. Not whether the arpeggio comes after the answer or never."""
    return [*(["open"] if config["voicing"] == "open" else []), *(["inversions"] if config["inversions"] == "any" else []),
            *(["bass"] if bassed(config) else []),
            *({"before": ["arpeggio first"], "only": ["arpeggio only"]}.get(config["arpeggio"], [])),
            *([range_name(config)] if list(config["range"]) != list(RANGE) else [])]


def root_name(midi):
    return NOTE_NAMES[midi % 12]


class Player:
    """Writes chords into a score, at `beat` seconds a beat: the question's sound and, once the
    answer is given, the chord again, each as --arpeggio says."""

    def __init__(self, score, beat, arpeggio, level=1.0, bass=1.0, bassed=False, clicks=0.0):
        """`level`: every note against the chords drill's; `bass`: the lowest note of a chord against the
        rest of it; `bassed`: the chords come with a bass note under them (voicing's `bass`), their first; `clicks`: the level
        of a click on each beat of a question's pause, for a drill that has no clicks of its own."""
        self.score, self.beat, self.arpeggio_when, self.level, self.bass, self.bassed = score, beat, arpeggio, level, bass, bassed
        self.clicks = clicks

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

    def block(self, t, midis, beats=CHORD_BEATS, bassed=None, tail=0):
        for i in range(len(midis)):
            self.score.notes.append(self.note(t, beats * self.beat, midis, i, CHORD_LEVEL, bassed, tail))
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
            self.score.notes.append(self.note(start, end - start, midis, i, ARPEGGIO_LEVEL, tail=tail))
        return end

    def ask(self, t, midis, tail=0):
        """The question: the chord, the chord then its arpeggio, or the arpeggio alone, the last
        of them fading through `tail` beats more. Returns next_t, the tail not counted."""
        broken = self.arpeggio_when in ("before", "only")
        if self.arpeggio_when != "only":
            t = self.block(t, midis, tail=0 if broken else tail)
        return self.arpeggio(t, midis, tail) if broken else t

    def again(self, t, midis):
        """The chord once the answer is given: the arpeggio when that is where it goes, else the chord. Returns next_t."""
        return self.arpeggio(t, midis) if self.arpeggio_when == "after" else self.block(t, midis)

    def ask_beats(self, n):
        """How long the question of an n-note chord is."""
        return (CHORD_BEATS if self.arpeggio_when != "only" else 0) + (self.arpeggio_beats(n) if self.arpeggio_when in ("before", "only") else 0)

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
