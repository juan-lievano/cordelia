"""Progressions songs have, a whole one a question: its chords typed, as many of them as `--gaps`.

The loops are the fifty of Joseph Luegers' "50 Chord Progressions" less its three blues (LOOPS: 47), by his
numbers and each as his page writes it out in C: the right hand's chord and a bass note under it, read off the
staves and moved to the session's key. `cordelia changes 1 10` asks his first ten. A question shows the loop
with `--gaps` of its chords left out, any of them, and the answer is those chords typed in order, a space
between: a chord is the number of its root against the major scale and then what kind it is, nothing for a
major chord and m for a minor one (1 5 6m 4; 2m7 57 1M7; MARKS), which is the Nashville way; a numeral is read
too (vi, V7). With as many gaps as a loop has chords it is all typed. Since 2026-12-29.

Until then the drill played one of a short list (the ten of TEN) with its chords drawn as the chords drill
lays them out and asked which, a digit a progression (a session without `loops`); what is here of that is
what the stats and the history read those sessions by.

It is played in time, in bars of four beats, a chord two of them, a soft click on every beat
from the start to the last answer. No cadence says the key (there was one until late 2026-12-29: a loop in a
minor key came after the major key's): the tonic does, which is neither. A question is the tonic in two octaves and a beat of rest (the first has two beats of rest before), the
progression `--hearings` times with nothing between, round as a song has it, two beats of louder clicks to
answer in, and the progression twice more as its chords and its name show (once, and a bar that led in before each question, until 2026-12-30). A progression that does not end on
a bar line holds its last chord to it.
"""

import math
import random
import re

from . import harmony, numerals, progressions
from ..score import Note
from ..scorer import EACH, PASS
from .numerals import DRONES
from .tonal import draw_key, key_pool, key_text, parse_key, parse_note

NAME = "changes"

# number: (what it is called, its numerals as the page has them, whether its key is a minor one, its chords). A chord is
# (what it is answered by, its notes in C: the bass note | the right hand's); a bass note the page has none for (20, 43,
# 46 and 49 have one staff) is the root. `5(7)`: the page's seventh is optional, so it is there in half the questions
# and the chord is 57 then (4's too, which the page writes V7: both are heard; and all four of 19's, which the page writes as triads and is as often played IVmaj7-V7-iii7-vi7: all or none). Where a page's chord letters are not what its numerals and its staff say, the staff is played:
# 13's letters are 12's (Am F C G under IV-V-I-vi, the bass F G C A), 48's G/B has D in the bass (V6/4, as its numerals say).
LOOPS = {
    1: ("Perfect Cadence", "V-I", False, (("5(7)", "G2 | B3 D4 (F4) G4"), ("1", "C3 | C4 E4 G4"))),
    2: ("Plagal Cadence", "IV-I", False, (("4", "F2 | C4 F4 A4"), ("1", "C3 | C4 E4 G4"))),
    3: ("Establishing the Key", "I-IV-V-I", False, (("1", "C3 | C4 E4 G4"), ("4", "F2 | C4 F4 A4"), ("5", "G2 | D4 G4 B4"), ("1", "C3 | E4 G4 C5"))),
    4: ("Minor Perfect Cadence", "V-i", True, (("5(7)", "G2 | B3 D4 (F4) G4"), ("1m", "C3 | C4 Eb4 G4"))),
    5: ("Minor Plagal Cadence", "iv-I", False, (("4m", "F2 | C4 F4 Ab4"), ("1", "C3 | C4 E4 G4"))),
    6: ("Major to Minor Plagal Cadence", "I-IV-iv-I", False, (("1", "C3 | C4 E4 G4"), ("4", "F2 | C4 F4 A4"), ("4m", "F2 | C4 F4 Ab4"), ("1", "C3 | C4 E4 G4"))),
    7: ("Jazz Turnaround", "ii7-V7-Imaj7", False, (("2m7", "D3 | C4 F4 A4"), ("57", "G2 | B3 D4 F4 G4"), ("1M7", "C3 | B3 E4 G4"))),
    8: ("Jazzier Jazz Turnaround", "ii7b5-V7-Imaj7", False, (("2m7b5", "D3 | D4 F4 Ab4 C5"), ("57", "G2 | D4 F4 G4 B4"), ("1M7", "C3 | C4 E4 G4 B4"))),
    9: ("Baba O'Riley", "I-V-IV", False, (("1", "C3 | C4 E4 G4"), ("5", "G2 | B3 D4 G4"), ("4", "F2 | A3 C4 F4"))),
    10: ("50s Pop", "I-vi-IV-V", False, (("1", "C3 | C4 E4 G4"), ("6m", "A2 | C4 E4 A4"), ("4", "F2 | C4 F4 A4"), ("5", "G2 | B3 D4 G4"))),
    11: ("Modern Pop", "I-V-vi-IV", False, (("1", "C3 | C4 E4 G4"), ("5", "G2 | B3 D4 G4"), ("6m", "A2 | C4 E4 A4"), ("4", "F2 | C4 F4 A4"))),
    12: ("Minor Pop", "vi-IV-I-V", False, (("6m", "A2 | A3 C4 E4"), ("4", "F2 | A3 C4 F4"), ("1", "C3 | G3 C4 E4"), ("5", "G2 | G3 B3 D4"))),
    13: ("Viva La Vida", "IV-V-I-vi", False, (("4", "F2 | F4 A4 C5"), ("5", "G2 | G4 B4 D5"), ("1", "C3 | G4 C5 E5"), ("6m", "A2 | A4 C5 E5"))),
    14: ("More Than a Feeling", "I-IV-vi-V", False, (("1", "C2 | C4 E4 G4"), ("4", "F2 | C4 F4 A4"), ("6m", "A2 | C4 E4 A4"), ("5", "G2 | B3 D4 G4"))),
    15: ("Island in the Sun", "vi-ii-V-I", False, (("6m", "A2 | C4 E4 A4"), ("2m", "D3 | D4 F4 A4"), ("5", "G2 | D4 G4 B4"), ("1", "C3 | E4 G4 C5"))),
    16: ("Believe", "I-V-ii-IV", False, (("1", "C3 | C4 E4 G4"), ("5", "G2 | B3 D4 G4"), ("2m", "D3 | D4 F4 A4"), ("4", "F2 | C4 F4 A4"))),
    17: ("She Loves You", "I-vi-iii-V", False, (("1", "C3 | C4 E4 G4"), ("6m", "A2 | C4 E4 A4"), ("3m", "E2 | B3 E4 G4"), ("5", "G2 | B3 D4 G4"))),
    18: ("Starlight", "I-ii-vi-IV", False, (("1", "C3 | C4 E4 G4"), ("2m", "D3 | D4 F4 A4"), ("6m", "A2 | C4 E4 A4"), ("4", "F2 | C4 F4 A4"))),
    19: ("Japanese Pop", "IV-V-iii-vi", False, (("4(M7)", "F2 | C4 (E4) F4 A4"), ("5(7)", "G2 | D4 (F4) G4 B4"), ("3m(7)", "E2 | (D4) E4 G4 B4"), ("6m(7)", "A2 | E4 (G4) A4 C5"))),
    20: ("Pachelbel", "I-V-vi-iii-IV-I-IV-V", False, (("1", "C3 | G4 C5 E5"), ("5", "G2 | G4 B4 D5"), ("6m", "A2 | E4 A4 C5"), ("3m", "E3 | E4 G4 B4"), ("4", "F2 | C4 F4 A4"), ("1", "C3 | C4 E4 G4"), ("4", "F2 | C4 F4 A4"), ("5", "G2 | D4 G4 B4"))),
    21: ("Descending Bass Cliché", "I-iii64-vi-I64-IV", False, (("1", "C3 | C4 E4 G4"), ("3m", "B2 | B3 E4 G4"), ("6m", "A2 | C4 E4 A4"), ("1", "G2 | C4 E4 G4"), ("4", "F2 | C4 F4 A4"))),
    22: ("Descending Line Cliché", "I-Imaj7-I7-IV", False, (("1", "C3 | E4 G4 C5"), ("1M7", "C3 | E4 G4 B4"), ("17", "C3 | E4 G4 Bb4"), ("4", "F3 | C4 F4 A4"))),
    23: ("Minor Descending Line Cliché", "i-imaj7-i7-iadd6", True, (("1m", "C3 | Eb4 G4 C5"), ("1mM7", "C3 | Eb4 G4 B4"), ("1m7", "C3 | Eb4 G4 Bb4"), ("1m6", "C3 | Eb4 G4 A4"))),
    24: ("Ascending Line Cliché", "I-I+-Iadd6-I7-IV", False, (("1", "C3 | C4 E4 G4"), ("1+", "C3 | C4 E4 Ab4"), ("16", "C3 | C4 E4 A4"), ("17", "C3 | C4 E4 Bb4"), ("4", "F3 | C4 F4 A4"))),
    25: ("Jolene", "i-bIII-bVII-i", True, (("1m", "C3 | C4 Eb4 G4"), ("b3", "Eb3 | Bb3 Eb4 G4"), ("b7", "Bb2 | Bb3 D4 F4"), ("1m", "C3 | C4 Eb4 G4"))),
    26: ("Polly", "i-bIII-bVII-bVI", True, (("1m", "C3 | C4 Eb4 G4"), ("b3", "Eb3 | Bb3 Eb4 G4"), ("b7", "Bb2 | Bb3 D4 F4"), ("b6", "Ab2 | Ab3 C4 Eb4"))),
    27: ("Lydian Jam", "I-II-I-II", False, (("1", "C3 | C4 E4 G4"), ("2", "D3 | D4 F#4 A4"), ("1", "C3 | C4 E4 G4"), ("2", "D3 | D4 F#4 A4"))),
    28: ("Dorian Jam", "i-IV-i-IV", True, (("1m", "C3 | C4 Eb4 G4"), ("4", "F2 | C4 F4 A4"), ("1m", "C3 | C4 Eb4 G4"), ("4", "F2 | C4 F4 A4"))),
    29: ("Mixolydian Jam", "I-bVII-IV-I", False, (("1", "C3 | C4 E4 G4"), ("b7", "Bb2 | Bb3 D4 F4"), ("4", "F2 | A3 C4 F4"), ("1", "C3 | C4 E4 G4"))),
    30: ("Phrygian Jam", "i-bII", True, (("1m", "C3 | C4 Eb4 G4"), ("b2", "Db3 | Db4 F4 Ab4"))),
    34: ("Andalusian Cadence", "i-bVII-bVI-V7", True, (("1m", "C3 | C4 Eb4 G4"), ("b7", "Bb2 | Bb3 D4 F4"), ("b6", "Ab2 | Ab3 C4 Eb4"), ("57", "G2 | F3 B3 D4"))),
    35: ("Can't Stop", "i-bVII-v-bVI", True, (("1m", "C3 | C4 Eb4 G4"), ("b7", "Bb2 | Bb3 D4 F4"), ("5m", "G2 | Bb3 D4 G4"), ("b6", "Ab2 | C4 Eb4 Ab4"))),
    36: ("Forget You", "I-II7-IV-I", False, (("1", "C3 | C4 E4 G4"), ("27", "D3 | C4 F#4 A4"), ("4", "F2 | C4 F4 A4"), ("1", "C3 | C4 E4 G4"))),
    37: ("Creep", "I-III-IV-iv", False, (("1", "C3 | C4 E4 G4"), ("3", "E3 | B3 E4 G#4"), ("4", "F3 | C4 F4 A4"), ("4m", "F3 | C4 F4 Ab4"))),
    38: ("Lay Lady Lay", "I-V-bVII-IV", False, (("1", "C3 | C4 E4 G4"), ("5", "G2 | B3 D4 G4"), ("b7", "Bb2 | Bb3 D4 F4"), ("4", "F2 | A3 C4 F4"))),
    39: ("Louie Louie", "I-IV-v-IV", False, (("1", "C3 | C4 E4 G4"), ("4", "F2 | C4 F4 A4"), ("5m", "G2 | D4 G4 Bb4"), ("4", "F2 | C4 F4 A4"))),
    40: ("Teen Spirit", "i5-IV5-bIII5-bVI5", True, (("1p", "C2 | C4 G4"), ("4p", "F2 | F4 C5"), ("b3p", "Eb2 | Eb4 Bb4"), ("b6p", "Ab2 | Ab4 Eb5"))),
    41: ("Hey Joe", "bVI-bIII-bVII-IV-I", False, (("b6", "Ab2 | Ab3 C4 Eb4"), ("b3", "Eb3 | G3 Bb3 Eb4"), ("b7", "Bb2 | Bb3 D4 F4"), ("4", "F3 | A3 C4 F4"), ("1", "C3 | G3 C4 E4"))),
    42: ("Radioactive", "i-bIII-bVII-IV", True, (("1m", "C3 | C4 Eb4 G4"), ("b3", "Eb3 | Bb3 Eb4 G4"), ("b7", "Bb2 | Bb3 D4 F4"), ("4", "F2 | A3 C4 F4"))),
    43: ("Hotel California", "i-V-bVII-IV-bVI-bIII-iv-V7", True, (("1m", "C3 | Eb4 G4 C5"), ("5", "G2 | D4 G4 B4"), ("b7", "Bb2 | D4 F4 Bb4"), ("4", "F2 | C4 F4 A4"), ("b6", "Ab2 | C4 Eb4 Ab4"), ("b3", "Eb3 | Bb3 Eb4 G4"), ("4m", "F2 | C4 F4 Ab4"), ("57", "G2 | B3 D4 F4 G4"))),
    44: ("Tritone Substitution", "bII7-I", False, (("b27", "Db3 | B3 F4 Ab4"), ("1", "C3 | C4 E4 G4"))),
    45: ("Backdoor", "iv7-bVII7-I", False, (("4m7", "F3 | C4 Eb4 F4 Ab4"), ("b77", "Bb2 | Bb3 D4 F4 Ab4"), ("1", "C3 | C4 E4 G4"))),
    46: ("Ragtime", "III7-VI7-II7-V7-I", False, (("37", "E3 | B3 D4 E4 G#4"), ("67", "A2 | A3 C#4 E4 G4"), ("27", "D3 | A3 C4 D4 F#4"), ("57", "G2 | G3 B3 D4 F4"), ("1", "C3 | G3 C4 E4"))),
    47: ("Mario Cadence", "bVI-bVII-I", False, (("b6", "Ab2 | C4 Eb4 Ab4"), ("b7", "Bb2 | D4 F4 Bb4"), ("1", "C3 | E4 G4 C5"))),
    48: ("Something Cadence", "IV-bIII-V64-I", False, (("4", "F2 | C4 F4 A4"), ("b3", "Eb2 | Eb4 G4 Bb4"), ("5", "D2 | D4 G4 B4"), ("1", "C2 | E4 G4 C5"))),
    49: ("Sir Duke Chorus", "I-#iv7-IVmaj7-ii7-V7", False, (("1", "C3 | C4 E4 G4"), ("#4m7", "F#2 | C#4 E4 F#4 A4"), ("4M7", "F2 | C4 E4 F4 A4"), ("2m7", "D3 | C4 D4 F4 A4"), ("57", "G2 | B3 D4 F4 G4"))),
    50: ("Joe Likes This One", "i-bVI-bVII-V7", True, (("1m", "C3 | C4 Eb4 G4"), ("b6", "Ab2 | C4 Eb4 Ab4"), ("b7", "Bb2 | Bb3 D4 F4"), ("57", "G2 | B3 D4 F4 G4"))),
}

# The marks after a chord's number, each with the semitones of the chord and how else it may be typed.
MARKS = {"": ("major", ()), "m": ("minor", ("-", "min")), "7": ("seventh", ("dom7",)), "M7": ("major seventh", ("maj7", "Maj7")), "m7": ("minor seventh", ("-7", "min7")),
         "m7b5": ("half-diminished", ("ø", "ø7", "-7b5")), "+": ("augmented", ("aug",)), "6": ("sixth", ("add6",)), "m6": ("minor sixth", ("madd6", "-6")),
         "mM7": ("minor with a major seventh", ("mmaj7", "mMaj7", "-M7")), "p": ("power chord: root and fifth", ("5",)), "o": ("diminished", ("dim", "°")), "o7": ("diminished seventh", ("dim7", "°7"))}
EXAMPLES = {"": "4", "m": "6m", "7": "57", "M7": "1M7", "m7": "2m7", "m7b5": "2m7b5", "+": "1+", "6": "16", "m6": "1m6", "mM7": "1mM7", "p": "1p", "o": "7o", "o7": "7o7"}
BRIEF = {"": "major", "m": "minor", "7": "7th", "M7": "maj7", "m7": "min7", "m7b5": "half-dim", "+": "aug", "6": "6th", "m6": "min6", "mM7": "min-maj7", "p": "power", "o": "dim", "o7": "dim7"}
TYPED = {typed: mark for mark, (_, others) in MARKS.items() for typed in (mark, *others)}
DEGREES = ("1", "b2", "2", "b3", "3", "4", "#4", "5", "b6", "6", "b7", "7")      # a root by its semitones over the tonic, as it is written here
MAJOR = (0, 2, 4, 5, 7, 9, 11)
ROMAN = ("i", "ii", "iii", "iv", "v", "vi", "vii")
NUMBERED = re.compile(r"([b#]?)([1-7])(.*)")
NUMERAL = re.compile(r"([b#]?)(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)(.*)")
# What follows a numeral, by its case, as a mark: V7 is 57 and ii7 2m7.
# A figure after a numeral is its inversion, as in the other drills (I6, I64, V65), and is read and dropped: no answer here
# has an inversion in it. So a sixth chord's numeral is Iadd6, and I6 is I (until 2026-12-30 I6 was the sixth chord).
FIGURES = {"6": "", "64": "", "65": "7", "43": "7", "42": "7"}
OPTION = re.compile(r"\((.*?)\)")      # in a loop's chord, what it has in half the questions: 5(7), 4(M7)
OPTION_NUMERAL = {"7": "7", "M7": "maj7"}
AFTER = {True: {"": "", "7": "7", "maj7": "M7", "M7": "M7", "+": "+", "add6": "6", "5": "p"},
         False: {"": "m", "7": "m7", "maj7": "mM7", "M7": "mM7", "add6": "m6", "5": "p", "7b5": "m7b5", "m7b5": "m7b5", "ø7": "m7b5", "ø": "m7b5", "o": "o", "°": "o", "o7": "o7", "°7": "o7"}}

# The ten the drill had until 2026-12-29, for the sessions of then: their order in the stats, what each was called.
TEN = ("I-V-I", "I-IV-I", "i-V-i", "i-iv-i", "I-V-vi-IV", "I-V-ii-IV", "I-iii-vi-V", "I-ii7-V7-Imaj7", "IVmaj7-V7-iii7-vi7", "i-bVII-bVI-V7")
NAMES = {"I-V-I": "authentic", "I-IV-I": "plagal", "i-V-i": "minor authentic", "i-iv-i": "minor plagal", "I-V-vi-IV": "axis", "I-V-ii-IV": "alt axis", "I-iii-vi-V": "mediant turnaround",
         "I-ii7-V7-Imaj7": "jazz", "IVmaj7-V7-iii7-vi7": "royal road", "i-bVII-bVI-V7": "andalusian"}
LABELS = TEN
SHORTHANDS = {"all": TEN}
voicing_word = progressions.voicing_word

INTRO_BEATS = progressions.INTRO_BEATS
OUTRO_SECONDS = progressions.OUTRO_SECONDS

BAR = 4                            # beats; a chord is two of them
LEAD_REST_BEATS = 2                # of the bar that leads in, before the tonic: the rest after the answer before
SOFT_CLICK_LEVELS = (0.3, 0.15)    # the click on a bar's first beat and on its others; the beats to answer in have progressions' louder one. By the numbers, not yet by ear
THINK_BEATS = 2                    # (a bar until 2026-12-30: too long after three hearings) of louder clicks between the last hearing and the answer: a session's `think`
ANSWER_HEARINGS = 2                # of the progression with its answer shown: a session's `shown` (once until 2026-12-30)
CURSOR = "█"                       # where the next character typed goes
BASSES = ("band", "piano", "either")      # --bass: the bass line as a band's bass has it, in its register and voice; as a piano's left hand, where the page has it, struck as the chords are; a coin's toss a question
ALL = 99                           # --gaps all, as a session has it: more than any loop has chords

# loops: the first and the last of the numbers asked; gaps: the chords of a loop to type; hearings: times a loop is played before the answer.
DEFAULTS = dict(minutes=5.0, key_pool=["all"], bpm=80.0, loops=[1, 5], gaps=1, hearings=2, drone="no", bass="band")
# What no flag sets: nothing is said, and no cadence is played.
FROZEN = dict(cadence=0, voice="default", answer="visual", voicing="close", inversions="root", smooth="no", arpeggio="none")


def canon(word):
    """A chord as typed -> as it is written here (6m, 57, b7), or None: its number and its mark, or its numeral."""
    numbered, numeral = NUMBERED.fullmatch(word), NUMERAL.fullmatch(word)
    if numbered:
        sign, step, mark = numbered[1], int(numbered[2]), TYPED.get(numbered[3])
    elif numeral:
        after, marks = numeral[3].replace("/", ""), AFTER[numeral[2].isupper()]
        figured = (marks.get(after[:-len(f)] + seventh) for f, seventh in FIGURES.items() if after.endswith(f))
        sign, step, mark = numeral[1], ROMAN.index(numeral[2].lower()) + 1, marks.get(after) or next((m for m in figured if m is not None), marks.get(after))
    else:
        return None
    return None if mark is None else DEGREES[(MAJOR[step - 1] + {"": 0, "b": -1, "#": 1}[sign]) % 12] + mark


def reader(config):
    """What a written answer's word is, for the scorer: word -> (the chord as it is written here, the same); a word that
    is no chord is itself, which is never right, and a chord passed (PASS) is passed. `exact`: 57 is no degree to bring
    into the octave."""
    def read(word):
        chord = PASS if word == PASS else canon(word) or word
        return chord, chord
    read.exact = True
    read.skips = True       # the space bar on a chord with nothing typed passes it (since 2026-12-30)
    return read


def numbers(config):
    """The numbers of the loops a session asks: those LOOPS has from its first to its last."""
    first, last = config["loops"][0], config["loops"][-1]
    return [n for n in LOOPS if first <= n <= last]


def listed(config):
    """The loops asked as words: `1-10`, `11`; for a session of the ten, the list as it was typed."""
    if "loops" not in config:
        return short(config["progressions"])
    return "-".join(map(str, dict.fromkeys((config["loops"][0], config["loops"][-1]))))


def gaps_text(config):
    return "all" if config["gaps"] >= max(len(LOOPS[n][3]) for n in numbers(config)) else str(config["gaps"])


def short(listed):
    return next((name for name, l in SHORTHANDS.items() if tuple(l) == tuple(listed)), " ".join(listed))


def hint(config, width):
    """How every kind of chord is typed: what goes after the root's number, a table, sevenths and the rest a column each."""
    columns = (("m", "b", "#", None, None), ("7", "M7", "m7", "m7b5", "mM7"), ("+", "6", "m6", "o", "o7"), ("p", None, None, None, None))
    words = dict(BRIEF, b="flat, before", **{"#": "sharp, before"})
    rows = ["    ".join(("" if m is None else m.ljust(7) + words[m]).ljust(20) for m in col).rstrip() for col in zip(*columns)]
    return "\n".join(["the root's number alone is major: 4", "", *rows, "", "space  next chord, or skips one with nothing typed"])


def romans(number, chords=None):
    """A loop's numerals, one a chord; `chords`: as it was played, so an optional seventh that was there shows (V7)."""
    out = LOOPS[number][1].split("-")
    return [r + OPTION_NUMERAL[OPTION.search(t)[1]] if OPTION.search(t) and c == spelled(t, True) else r
            for r, c, (t, _) in zip(out, chords or [spelled(t, True) for t, _ in LOOPS[number][3]], LOOPS[number][3])]


def spelled(token, optional):
    """A loop's chord as it is answered, with what it has in half the questions or without."""
    return OPTION.sub(r"\1" if optional else "", token)


HEARD_MINOR = {12: "i-bVI-bIII-bVII", 15: "i-iv-bVII-bIII", 19: "bVI-bVII-v-i"}      # a loop the page counts from the major key and the ear hears from its minor chord


def title(number):
    """The loop's name, and its numerals as heard where the page counts them from another chord."""
    name = LOOPS[number][0]
    return f"{name} ({HEARD_MINOR[number]})" if number in HEARD_MINOR else name


def widest(config):
    """The widest a chord is on the screen, as a number or as a numeral."""
    return max(len(w) for n in numbers(config) for w in (*romans(n), *(spelled(t, True) for t, _ in LOOPS[n][3]))) if "loops" in config else 0


def status(current, n, typed, config, item=None):
    """The question: the loop's chords in a row, each over its numeral, the ones asked as they are typed, `__` where
    none is yet, CURSOR after what is typed of the one being typed (`cursor`: which, as the screen gives it) and nothing under those (`question`: the item being asked, which the screen gives while it is; without
    it, a row as wide as the longest loop's). Under it, once the answer has come, the loop whole both ways and its name."""
    head = f"{current} / {n}   "
    pad = " " * (len(head) + 1)
    width = max(widest(config), 2) + len(CURSOR)
    row = lambda cells: "  ".join(c.ljust(width) for c in cells).rstrip()      # noqa: E731
    asked = config.get("question") or item
    meta = asked["meta"] if asked and asked.get("meta") else None
    if meta:
        at = config.get("cursor")
        words = [*typed, *[""] * len(meta["gaps"])]
        left = iter([(w + CURSOR).ljust(width, "_" if not w else " ") if k == at else w or "_" * width for k, w in enumerate(words)])
        cells = [next(left) if i in meta["gaps"] else t for i, t in enumerate(meta["chords"])]
        given = [" " * width if i in meta["gaps"] else r for i, r in enumerate(romans(meta["loop"], meta["chords"]))]
    else:
        cells = given = ["_" * width] * max(len(LOOPS[k][3]) for k in numbers(config))
    under = ""
    if item:
        loop = item["meta"].get("loop")
        name = title(loop) if loop else max((title(k) for k in numbers(config)), key=len)      # for the box being measured, the longest
        under = "\n".join(pad + line for line in (row(item["meta"].get("chords") or cells), row(romans(loop, item["meta"]["chords"]) if loop else cells), name))
    return f"{head}[{'  '.join(c.ljust(width) for c in cells)}]\n{pad}{row(given)}\n\n" + under


def heard(config, item):
    """A question's progression as its chords were heard, in a session of the ten."""
    return "-".join(item["meta"].get("numerals") or item["truth"].split("-"))


def exercise(config, brief=False):
    """What the session drilled, after the mode name in the stats: the loops, then what changes what is heard or asked."""
    if "loops" in config:
        return (listed(config), ", ".join([f"{gaps_text(config)} gap{'s' * (gaps_text(config) != '1')}", f"heard {config['hearings']}x", *numerals.context(config)]))
    laid = [w for w in voicing_word(config).split() if w not in ("root", "close")]
    return (short(config["progressions"]), ", ".join([*laid, *[p for p in harmony.exercise(config) if p not in ("open", "spread", "inverted")], f"heard {config['hearings']}x", *numerals.context(config)]))


def settings(config):
    """The session's settings for its box, as (name, value) rows."""
    return [("key", key_text(config)), ("progressions", f"{listed(config).replace('-', ' to ')} of Luegers' 50 Chord Progressions"),
            ("gaps", f"{gaps_text(config)}: the chords of each to type"), ("bass", {"band": "band: low, in a bass sound", "piano": "piano: in Luegers' octave, struck like the chords", "either": "band or piano, a coin toss each question"}.get(config["bass"], config["bass"])),
            ("drone", config["drone"]), ("hearings", f"{config['hearings']}"), ("bpm", f"{config['bpm']:g}")]


def bank(config, data_dir):
    return numerals.bank(config, data_dir)


def configure(a, last_config, rng):
    """A session config from the parsed flags, or a SystemExit saying why not."""
    pool = key_pool(a.key_pool)
    try:
        loops = [int(w) for w in a.loops]
    except ValueError:
        loops = []
    if not 1 <= len(loops) <= 2 or loops[-1] < loops[0]:
        raise SystemExit(f"the progressions to ask are their numbers, the first and the last: 1 10 (or one alone: 11); there are {len(LOOPS)}, numbered {min(LOOPS)} to {max(LOOPS)}")
    gaps = ALL if str(a.gaps).lower() == "all" else int(a.gaps) if str(a.gaps).isdigit() else 0
    if gaps < 1:
        raise SystemExit("--gaps is how many chords of a progression to type: 1 or more, or all")
    if a.hearings < 1:
        raise SystemExit("--hearings must be at least 1")
    if a.minutes <= 0:
        raise SystemExit("--minutes must be positive")
    if a.bass in harmony.BASSES:        # the last session's, from before the flag: no, yes
        a.bass = DEFAULTS["bass"]
    if a.bass not in BASSES:
        raise SystemExit(f"--bass is {', '.join(BASSES[:-1])} or {BASSES[-1]}")
    if a.drone not in DRONES:
        raise SystemExit(f"--drone is {' or '.join(DRONES)}")
    config = dict(minutes=a.minutes, key=draw_key(pool, rng, last_config), key_pool=pool, bpm=a.bpm, loops=loops, gaps=gaps, hearings=a.hearings, think=THINK_BEATS, shown=ANSWER_HEARINGS, bars=BAR,
                  written=True, keys=EACH, erase="one", drone=a.drone, bass=a.bass, tonic=len(progressions.TONIC),
                  **FROZEN, range=list(numerals.RANGE))
    asked = numbers(config)
    if not asked:
        raise SystemExit(f"no progression is numbered {listed(config)}: there are {len(LOOPS)}, {min(LOOPS)} to {max(LOOPS)} (31 to 33, the blues, are left out)")
    config["progressions"] = [LOOPS[n][1] for n in asked]
    return config


def written(config, number, seventh, low=False):
    """A loop as it is played in the session's key: (what a chord is answered by, its notes lowest first, the bass
    note the first) for each chord. `seventh`: whether a chord whose seventh is optional has it; `low`: the bass
    line where a bass has it, whole octaves from the page's so that its lowest note is the lowest there is from
    harmony.BASS_LOW (E1) up; else where the page has it."""
    up = (parse_key(config["key"]) + 6) % 12 - 6          # the page is in C: no further from it than a tritone down or a fourth up
    out = []
    for token, notes in LOOPS[number][3]:
        notes = [w for w in notes.replace("|", " ").split() if seventh or "(" not in w]
        out.append((spelled(token, seventh), [parse_note(w.strip("()")) + up for w in notes]))
    down = 12 * ((min(m[0] for _, m in out) - harmony.BASS_LOW) // 12) if low else 0
    return [(token, [m[0] - down, *m[1:]]) for token, m in out]


def draw(rng, config, count):
    """`count` of (the loop's number, whether its optional seventh is there, the chords left out): the loops asked
    dealt like a deck, each once before any comes again and never the same twice running where there is another,
    and `gaps` of its chords, any."""
    asked, deck, out = numbers(config), [], []
    while len(out) < count:
        if not deck:
            deck = rng.sample(asked, len(asked))
            if out and len(deck) > 1 and deck[-1] == out[-1][0]:
                deck[0], deck[-1] = deck[-1], deck[0]
        n = deck.pop()
        length = len(LOOPS[n][3])
        out.append((n, rng.random() < 0.5, sorted(rng.sample(range(length), min(config["gaps"], length)))))
    return out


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
        """What comes before question `idx`: the tonic in what is left of the bar the answer before ended in, and at a
        bar line (the first question) a bar that leads in, the tonic on its third beat. Returns next_t."""
        return self.to_bar(self.tonic(t if abs(self.to_bar(t) - t) > 1e-6 else t + LEAD_REST_BEATS * self.beat))

    def phrase(self, t, chords, low=False):
        """Question at t, a bar line: `chords` is (numeral, midis) for each chord. A loop that does not end on a bar
        line (three chords, five) holds its last chord to it, as a song would, so nothing is silent between one
        hearing and the next (until late 2026-12-29 there was rest to the bar line). Returns (window_end, next_t)."""
        held = [harmony.CHORD_BEATS] * (len(chords) - 1) + [harmony.CHORD_BEATS + -harmony.CHORD_BEATS * len(chords) % BAR]
        for _ in range(self.config["hearings"]):
            for (_, midis), beats in zip(chords, held):
                t = self.player.block(t, midis, beats, bassed=low)
        t = window_end = self.clicks(t, self.config["think"])
        for _ in range(self.config.get("shown", 1)):
            for (_, midis), beats in zip(chords, held):
                t = self.player.block(t, midis, beats, bassed=low)
        return window_end, t

    def phrase_beats(self, chords):
        whole = lambda beats: math.ceil(beats / BAR) * BAR      # noqa: E731
        ask = whole(sum(self.player.ask_beats(len(m)) for _, m in chords))
        again = whole(sum(self.player.again_beats(len(m)) for _, m in chords))
        return whole(LEAD_REST_BEATS + self.config["hearings"] * ask + self.config["think"] + self.config.get("shown", 1) * again)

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
    t = b.origin
    shortest = min(len(LOOPS[n][3]) for n in numbers(config))
    count = max(1, int((limit - t) // b.per_question(b.phrase_beats([(None, [0] * 4)] * shortest) * b.beat)))      # were all of them the shortest
    items = []
    for idx, (number, seventh, gaps) in enumerate(draw(rng, config, count)):
        low = {"band": True, "piano": False}.get(config["bass"], rng.random() < 0.5)
        chords = written(config, number, seventh, low)
        if items and t + b.per_question(b.phrase_beats(chords) * b.beat) > limit + 1e-6:
            break
        t = b.lead(t, idx, count)
        window_end, nxt = b.phrase(t, chords, low)
        tokens = [token for token, _ in chords]
        items.append(dict(idx=idx, truth=" ".join(tokens[i] for i in gaps), ask_s=t, window_end_s=window_end,
                          meta=dict(loop=number, name=LOOPS[number][0], numerals=LOOPS[number][1], chords=tokens, gaps=gaps, midis=[m for _, m in chords], low=low)))
        t = nxt
    t = b.to_bar(t)
    b.pulse(t)
    b.score.seconds = t + OUTRO_SECONDS
    return b.score, items, {t: t for n in numbers(config) for token, _ in LOOPS[n][3] for t in (spelled(token, True), spelled(token, False))}
