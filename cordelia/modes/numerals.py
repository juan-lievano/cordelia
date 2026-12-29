"""Chords in a key, one at a time over a drone: which chord of the key is it.

The chords drill asks what a chord is by itself; this one asks where it sits. The session
opens with a cadence (I IV V I; i iv V i when the list is a minor one), so the key is in the
ear, and the drone holds its tonic throughout (`--drone no`: the cadence alone). Each
question is a chord of the list, played as the chords drill plays one (harmony.py: the
voicing, the inversions, the arpeggio, the register of the roots), then two beats to answer
in, the answer said or shown, and the chord again. This is to `progressions` what the degrees
drill is to `melody`: the same question, one at a time.

A session asks the list of chords given on the command line as Roman numerals; the list is
the exercise. A numeral is always spelt against the major scale, as a degree is (`b3` is
never `3`): the minor key's chords are i ii° bIII iv v bVI bVII, and bVI is the same label
borrowed into a major key. Upper case is major, lower minor; ° diminished, + augmented, 7 a
seventh (V7 dominant, ii7 minor, Imaj7 major, iiø7 half diminished, vii°7 diminished). A
chord is its root and its quality and has one label: a secondary dominant can be asked for
as it is thought of (`V7/V`), and is the chord it sounds as (`II7`).

A figure after a numeral says which of the chord's notes is the lowest, as figured bass does
(since 2026-12-22): I6 the third, I64 the fifth; V65, V43, V42 the third, the fifth and the
seventh of V7. A numeral with none has its root there. A list with a figure in it (`big18`:
Seth Monahan's eighteen chords of the classical style) is played with each chord's lowest
note where its numeral says.

An answer is written: the numeral typed out as it is read, capitals and all (since
2026-12-22; before, the root's degree on the degrees' keys, the key again or shifted for a
second chord on it, which a session's keymap still says). A chord is right as the chord it
is, whatever figure is written or none (I for an I64), and how often the numeral was right
whole is counted beside it; with `--ask inversion` it is right only figure and all. With
`--ask root` (since 2026-12-28) the answer is the number of the chord's root and nothing more: 5
for V, V7 and V65, one key a chord.
"""

import math
import random
import re

from ..score import Note, Score
from ..scorer import PASS
from ..voice import VoiceBank
from . import harmony
from .degrees import SEMITONES, SPOKEN
from .tonal import draw_key, key_pool, key_text, parse_key, tonic_midi

NAME = "numerals"

ROMAN = ("I", "II", "III", "IV", "V", "VI", "VII")
# quality: (the numeral's case, what follows it, the words after the degree when it is said)
SPELT = {
    "maj": (str.upper, "", ""),
    "min": (str.lower, "", " minor"),
    "dim": (str.lower, "°", " diminished"),
    "aug": (str.upper, "+", " augmented"),
    "dom7": (str.upper, "7", " seven"),
    "maj7": (str.upper, "maj7", " major seven"),
    "min7": (str.lower, "7", " minor seven"),
    "m7b5": (str.lower, "ø7", " half diminished"),
    "dim7": (str.lower, "°7", " diminished seven"),
}


def name(degree, quality):
    """The numeral of the chord of that quality on that degree: `bVI`, `ii°`, `V7`."""
    case, after, _ = SPELT[quality]
    return degree[:-1] + case(ROMAN[int(degree[-1]) - 1]) + after


# A figure, by how many notes the chord has: which of them is the lowest, the root first. A triad's is after its
# numeral (I6, ii°6), a seventh chord's where its 7 is (V65, iiø42, Imaj43). Since 2026-12-22.
FIGURES = {3: ("", "6", "64"), 4: ("7", "65", "43", "42")}


def spell(degree, quality, turned=0):
    """The numeral of that chord with that note of it the lowest: `V`, `V65`, `ii°6`."""
    plain, figures = name(degree, quality), FIGURES[len(harmony.QUALITIES[quality][0])]
    return (plain[:-1] if len(figures) == 4 else plain) + figures[turned]


# Every chord there is a numeral for: numeral -> (the degree its root is, its quality), in
# order up the octave and, on a root, plainest first and each from its root position on; and
# which note of it is the lowest (0 the root).
CHORDS = {spell(d, q, t): (d, q) for d in SEMITONES for q in SPELT for t in range(len(harmony.QUALITIES[q][0]))}
TURNED = {spell(d, q, t): t for d in SEMITONES for q in SPELT for t in range(len(harmony.QUALITIES[q][0]))}
LABELS = tuple(CHORDS)             # the order the stats list the chords in
# How else a numeral may be typed on the command line: the signs a keyboard lacks.
TYPED = (("m7b5", "ø7"), ("M7", "maj7"), ("o", "°"), ("#IV", "bV"), ("#iv", "bv"))
SLASHED = re.compile(r"(\d)/(\d)")   # a figure with a slash in it, as an analysis writes one: V6/5 is V65

SHORTHANDS = {
    "major": ("I", "ii", "iii", "IV", "V", "vi", "vii°"),
    "minor": ("i", "ii°", "bIII", "iv", "v", "bVI", "bVII"),       # the natural minor's own, as the degrees' `minor`: its V is asked for by name (minor V)
    "major7": ("Imaj7", "ii7", "iii7", "IVmaj7", "V7", "vi7", "viiø7"),
    "minor7": ("i7", "iiø7", "bIIImaj7", "iv7", "v7", "bVImaj7", "bVII7"),
    # Seth Monahan's Big 18 ("Building Your Vocabulary", lesson 16 of his classical harmony videos): the diatonic chords
    # the classical style is mostly made of, by his count; of the chords of the Bach chorales' analyses, 90 % in a major
    # key and 78 % in a minor one (counted 2026-12-22). The minor key's are 17 (no ii° on its root), its 7 always raised.
    "big18": ("I", "I6", "I64", "ii", "ii6", "ii7", "ii65", "ii42", "IV", "IV6", "V", "V6", "V7", "V65", "V43", "V42", "vi", "vii°6"),
    "big18-minor": ("i", "i6", "i64", "ii°6", "iiø7", "iiø65", "iiø42", "iv", "iv6", "V", "V6", "V7", "V65", "V43", "V42", "bVI", "vii°6"),
}
JOINED = {("big18", "minor"): "big18-minor", ("big18", "major"): "big18"}      # two words typed for one list
CADENCES = {False: ("I", "IV", "V", "I"), True: ("i", "iv", "V", "i")}      # by whether the list is a minor one

# --ask: what of a chord is the answer, each word as a config has it in `ask_inversion` (which was --ask-inversion no | yes until
# 2026-12-28): the number of its root (5), of its lowest note (7 for V65, since 2026-12-29), the chord it is (V7, or V65, or V43),
# or the numeral figure and all (V65)
ASKS = {"root": "root", "bass": "bass", "chord": "no", "inversion": "yes"}
ANSWERS = ("spoken", "visual")     # the numeral said, then the chord again; or the chord again and no voice (the answer is on the screen)
DRONES = ("yes", "no")
# Every chord of the list is as likely as another, the tonic's too (for the drill's first hours, 2026-12-02, the
# tonic's came half as often, as degree 1 does).

INTRO_BEATS = 1                # the drone's fade-in, then the cadence, then the questions
CADENCE_BEATS = 1              # each cadence chord, the last twice that
# The tonic is what the cadence is for, so it is in it three ways (since 2026-12-02, an hour after the drill began;
# before, the four chords and two beats of rest): held under all four chords, one and two octaves under the
# middle-register tonic, as the drone would be; and alone after the last chord, in three octaves.
PEDAL = ((-2, "bass", 0.5), (-1, "tone", 0.6))       # (octave from the middle-register tonic, the synth's voice, level)
TONIC = ((-1, 0.7), (0, 0.8), (1, 0.6))              # the tonic alone after the chords: (octave, level)
TONIC_BEATS = 2
CADENCE_REST_BEATS = 1         # after the tonic, before the first question
RING = 0.25                    # a held note rings this long past its beats
OUTRO_SECONDS = 2.0            # drone alone after the last answer, fading out
SPOKEN_OVER = 0.3              # seconds the end of the words may run into the chord again
LEVEL = 0.85                   # the chords, against the chords drill's: there is a drone under these
CLICK_LEVEL = 0.5              # a click on each of the two beats before the answer, as the chord fades (progressions has its own)
BASS = 1.25                    # a chord's lowest note against the rest of it, 2 dB up, so the root is easier to find
                               # (since 2026-12-02, later that day; 1 before, and the drill was "really tough")

# no `range` here: a session without one in the last config gets RANGE
RANGE = harmony.RANGES["wide"]     # where the drill starts: a chord of a key is the same chord wherever it sits, so hear it in more places
# cadence: the key's cadence again before every that many questions, 0 for at the start alone (since 2026-12-02, later
# that day; the sessions before have none and are 0). With `--drone no` it is what keeps the key in the ear: the drone
# is a note of its own under every chord, so iii over it is the tonic's major seventh in all but name. So a drill
# starts with no drone and the cadence every 4 (at first, for a few hours, the drone and no cadence again).
DEFAULTS = dict(minutes=4.0, key_pool=["all"], bpm=60.0, numerals=SHORTHANDS["major"], ask_inversion="no", hearings=1, drone="no", cadence=4, voice="default", answer="visual",
                **dict(harmony.DEFAULTS, arpeggio="none"))
FROZEN = dict(voice="default")     # settings no flag sets any more (2026-12-28)


def parse_numeral(word):
    """A numeral as typed -> its label, or None. `V7/ii` is the V7 of the key whose tonic is
    the ii: the chord a fifth over that root, which is the label it gets (VI7)."""
    for typed, spelt in TYPED:
        word = word.replace(typed, spelt)
    chord, _, of = SLASHED.sub(r"\1\2", word).partition("/")
    if chord not in CHORDS or (of and of not in CHORDS):
        return None
    if not of:
        return chord
    degree, quality = CHORDS[chord]
    return spell(degree_at(SEMITONES[degree] + SEMITONES[CHORDS[of][0]]), quality, TURNED[chord])


WRITTEN = re.compile(r"([b#]?)(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)(.*)")


def written(word, low=False):
    """A numeral as an analysis writes it (RomanText: `viio6`, `V6/5`, `ii/o7`, `V2`, `Cad64`, `V7/vi`) -> its label,
    or None for what has none (an augmented sixth, a Neapolitan). In a minor key (`low`) an analysis spells against
    the minor scale, where a label is always against the major one: its III is bIII, and its VI and VII in upper
    case are bVI and bVII (in lower case the raised ones: vii°). A major chord with a seventh on any degree but the
    fifth is left out, the analysts writing it both for the seventh the key has there and for a dominant one."""
    word = re.sub(r"\[.*?\]", "", word.replace("Cad64", "i64" if low else "I64").replace("/o", "ø"))
    word = re.sub(r"(?<!\d)2(?=$|/)", "42", SLASHED.sub(r"\1\2", word))
    parts = []
    for part in word.split("/"):
        m = WRITTEN.fullmatch(part)
        if not m:
            return None
        flat = low and not m[1] and (m[2].upper() == "III" or m[2] in ("VI", "VII"))
        parts.append(("b" if flat else m[1]) + m[2] + m[3])
    label = parse_numeral("/".join(parts))
    if label and len(parts) == 1 and CHORDS[label] != ("5", "dom7") and CHORDS[label][1] == "dom7":
        return None
    return label


def degree_at(semitones):
    """The degree that many semitones over the tonic, in any octave."""
    return next(d for d, s in SEMITONES.items() if s == semitones % 12)


def plain(numeral):
    """A numeral without its figure, the chord on its root: V65 is V7, I64 is I. What a chord is answered as."""
    return name(*CHORDS[numeral])


def bass(numeral):
    """The degree a chord's lowest note is: V65's is 7, I64's 5, IV's 4."""
    degree, quality = CHORDS[numeral]
    return degree_at(SEMITONES[degree] + harmony.QUALITIES[quality][0][TURNED[numeral]])


def asked(numerals):
    """The chords a list is answered as, each once and in LABELS order: its numerals without their figures."""
    plains = {plain(n) for n in numerals}
    return tuple(l for l in LABELS if l in plains)


def figured(numerals):
    """Whether a list says where a chord's lowest note is: some numeral of it has a figure."""
    return any(TURNED[n] for n in numerals)


def positions(config, numeral, inversions=None):
    """The positions the chord's notes over the bass may be in. In a list with figures the lowest note is the
    numeral's to say: with no bass note under the chords, the chord itself is turned as it says; with one, the bass
    note is that note (`Builder.midis`) and the chord over it is as --voicing has it, as it is in a list with none."""
    if figured(config["numerals"]) and not harmony.bassed(config):
        return [TURNED[numeral]]
    return harmony.positions(CHORDS[numeral][1], inversions or config["inversions"])


def parse_numerals(words):
    """Numerals and shorthands from the command line -> the list of chords, in LABELS order
    and without repeats, or a SystemExit saying why not."""
    words = list(words)
    for (first, second), one in JOINED.items():
        for i in range(len(words) - 1, 0, -1):
            if (words[i - 1].lower(), words[i].lower()) == (first, second):
                words[i - 1:i + 1] = [one]
    words = [w for word in words for w in SHORTHANDS.get(word.lower(), (word,))]
    labels = [parse_numeral(w) for w in words]
    bad = [w for w, l in zip(words, labels) if l is None]
    if bad:
        raise SystemExit(f"no such chord: {' '.join(bad)}. A numeral is I to VII (lower case: minor), b before it, and after it "
                         f"° (or o), +, 7, maj7, ø7 (or m7b5), °7, then a figure for the note in the bass (I6, I64; V65, V43, V42 of V7); "
                         f"V7/ii for the V7 of ii; or {', '.join(SHORTHANDS)}.")
    return tuple(l for l in LABELS if l in labels)


def short(numerals):
    """A list as the shorthand it holds whole and whatever else it has (`major bVI V7`), the
    one that leaves the least over; as it is when it holds none whole."""
    whole = [(word, [n for n in numerals if n not in chords]) for word, chords in SHORTHANDS.items() if set(chords) <= set(numerals)]
    if not whole:
        return " ".join(numerals)
    word, rest = min(whole, key=lambda w: len(w[1]))
    return " ".join([word, *rest])


def minor(numerals):
    """Whether the list is a minor key's: it has the minor tonic's chord and not the major one's."""
    on_tonic = {CHORDS[n][1] for n in numerals if CHORDS[n][0] == "1"}
    return bool(on_tonic & {"min", "min7"}) and not on_tonic & {"maj", "maj7"}


def inversion_asked(config):
    """Whether a chord is right only figure and all (--ask inversion), or as the chord it is whatever figure is written."""
    return config.get("ask_inversion", "no") == "yes"


def root_asked(config):
    """Whether a chord is answered by the number of its root alone (--ask root)."""
    return config.get("ask_inversion", "no") == "root"


def bass_asked(config):
    """Whether a chord is answered by the number of its lowest note alone (--ask bass)."""
    return config.get("ask_inversion", "no") == "bass"


def number_asked(config):
    """Whether a chord is answered by a degree's number (--ask root, --ask bass), not by a numeral."""
    return root_asked(config) or bass_asked(config)


def lowest(config, midis):
    """The degree of the lowest note sounding, whatever turned the chord: its figure, the voicing, a bass note under it."""
    return degree_at(min(midis) - tonic_midi(parse_key(config["key"])))


def ask_word(config):
    """--ask's word for the session: root, bass, chord or inversion."""
    return next(word for word, kept in ASKS.items() if kept == config.get("ask_inversion", "no"))


def answer(config, numeral, midis=None):
    """What a chord of the session is right by: its root's degree, its lowest note's as it sounds (`midis`), the chord
    without its figure, or the numeral whole."""
    if bass_asked(config):
        return lowest(config, midis)
    return CHORDS[numeral][0] if root_asked(config) else numeral if inversion_asked(config) else plain(numeral)


def answers(config):
    """Every answer the session's list has, each once: with --ask bass every note of every chord, as any may be the lowest."""
    if bass_asked(config):
        tones = {degree_at(SEMITONES[CHORDS[n][0]] + s) for n in config["numerals"] for s in harmony.QUALITIES[CHORDS[n][1]][0]}
        return tuple(d for d in SEMITONES if d in tones)
    return tuple(dict.fromkeys(answer(config, n) for n in LABELS if n in config["numerals"]))


SKELETON = re.compile(r"[°øo/+b]")


def reader(config):
    """What a written answer's word is, for the scorer: word -> (what the question is right or wrong by, the
    numeral whole). The first is the chord the word names, without its figure, or with --ask-inversion yes the
    numeral whole. A word is the numeral as typed (`parse_numeral`: o for °, V6/5), capitals and all: v is not V.
    Its signs and its flat may be left out where one chord of the list alone is spelt so but for them (`vii6`,
    `ii7`, `VI` in a list with vii°6, iiø7 and bVI and no vii, ii7 or VI). A word that is no numeral is itself,
    which is never right, and a chord passed (PASS) is passed. With --ask root a word is the root's degree, its
    flat left out where the list has one root on that number (6 for bVI), or any numeral on that root, and is
    both of the two; with --ask bass the lowest note's degree, read the same way but for the numeral."""
    if number_asked(config):
        degrees = answers(config)

        def number(word):
            if word == PASS:
                return PASS, PASS
            same = [d for d in degrees if d.lstrip("b") == word]
            label = None if word in SEMITONES or bass_asked(config) else parse_numeral(word)
            degree = same[0] if len(same) == 1 else CHORDS[label][0] if label else word
            return degree, degree
        number.ends = str.isdigit      # a digit is a whole answer: no space between a progression's
        return number
    by = {}
    for label in [*config["numerals"], *map(plain, config["numerals"])]:
        by.setdefault(SKELETON.sub("", label), set()).add(label)

    def read(word):
        if word == PASS:
            return PASS, PASS
        same = by.get(SKELETON.sub("", word), ())
        label = next(iter(same)) if len(same) == 1 else parse_numeral(word)
        return (label if inversion_asked(config) else plain(label), label) if label else (word, word)
    return read


def chord_of(written):
    """Numerals as they are stored, a space between -> each as the chord it is, without its figure; a word that is no numeral as it is."""
    return " ".join(plain(w) if w in CHORDS else w for w in written.split())


def hint(config, width):
    """How an answer is written."""
    if bass_asked(config):
        return "the number of the chord's lowest note, one key a chord: 7 for V65, 5 for I64, 1 for I (b before it, or without where the list has one such note) · backspace takes one back"
    if root_asked(config):
        return "the number of the chord's root, one key a chord: 5 for V, V7, V65 (b before it, or without where the list has one such root: 6 for bVI) · backspace takes one back"
    return ("write the numeral, capitals and all: V7, ii, vii° (o for °, ø or /o; the sign or the flat may go where the list has one such chord: vii)"
            + (" · its figure too: V65, I64" if inversion_asked(config) else " · a figure is welcome and not needed: I is right for I64")
            + " · backspace takes a letter back")


def widest(config):
    """The widest numeral a question's panel may show: a chord of the list with its figure."""
    return max(map(len, config["numerals"]))


def status(current, n, typed, config, item=None):
    """The question, the chord typed, and two lines under it the right answer once it has been
    given, under the typed one: the chord with its figure, as it was played, whether or not the
    figure was asked."""
    head = f"{current} / {n}   "
    numeral = item and (item["meta"].get("numeral") or max([item["truth"], *config["numerals"]], key=len))
    return f"{head}[{typed[-1] if typed else ' '}]\n\n" + (" " * (len(head) + 1) + numeral if item else "")


def clip(numeral):
    """The voice bank's label for a numeral: not the numeral itself, IV and iv being one file name on a Mac."""
    return "numeral " + " ".join(CHORDS[numeral])


def spoken(numerals):
    """The words for each chord of a list: a chord is said without its figure."""
    return {clip(n): SPOKEN[CHORDS[n][0]] + SPELT[CHORDS[n][1]][2] for n in numerals}


def exercise(config, brief=False):
    """What the session drilled, after the mode name in the stats: its list (`brief`: by its
    shorthand), then what of the voicing and the arpeggio changes what is heard before the
    answer, and whether there was no drone."""
    return ((short if brief else " ".join)(config["numerals"]), *harmony.exercise(config),
            *([f"heard {config['hearings']}x"] if config.get("hearings", 1) > 1 else []), *context(config))


def context(config):
    """What of the way the key is kept in the ear makes a session another exercise: no drone, the cadence again every so often."""
    return [*(["the inversion asked"] if inversion_asked(config) else ["the root asked"] if root_asked(config) else ["the bass asked"] if bass_asked(config) else []),
            *(["no drone"] if config["drone"] == "no" else []), *([f"cadence every {config['cadence']}"] if config.get("cadence") else [])]





def settings(config):
    """The session's settings for its box, as (name, value) rows."""
    return [("key", key_text(config) + (" minor" if minor(config["numerals"]) else " major")), ("chords", " ".join(config["numerals"])),
            ("asked", ask_word(config)), *harmony.settings(config), ("hearings", f"{config.get('hearings', 1)}"), ("drone", config["drone"]), cadence_row(config), ("bpm", f"{config['bpm']:g}"),
            ("answer", config["answer"]), ("voice", "none" if config["answer"] == "visual" else config.get("voice", "default"))]


def cadence_row(config):
    every = config.get("cadence", 0)
    return ("cadence", f"before every {every} questions" if every else "at the start")


def bank(config, data_dir):
    b = VoiceBank(config.get("voice", "default"), data_dir)
    if config["answer"] != "visual":
        b.ensure(spoken(asked(config["numerals"])))
    return b


def configure(a, last_config, rng):
    """A session config from the parsed flags, or a SystemExit saying why not."""
    pool = key_pool(a.key_pool)
    numerals = parse_numerals(a.numerals)
    if a.minutes <= 0:
        raise SystemExit("--minutes must be positive")
    if a.answer not in ANSWERS:
        raise SystemExit(f"--answer is {' or '.join(ANSWERS)}")
    if a.drone not in DRONES:
        raise SystemExit(f"--drone is {' or '.join(DRONES)}")
    if a.cadence < 0:
        raise SystemExit("--cadence is a number of questions, or 0 for the start alone")
    if a.hearings < 1:
        raise SystemExit("--hearings must be at least 1")
    config = dict(minutes=a.minutes, key=draw_key(pool, rng, last_config), key_pool=pool, bpm=a.bpm, numerals=list(numerals),
                  **asking(a), **harmony.configure(a, last_config, RANGE), hearings=a.hearings, drone=a.drone, cadence=a.cadence, voice=a.voice, answer=a.answer, keys=1)
    check_range(config)
    return config


def asking(a):
    """What of a chord the session asks (--ask), as its settings, or a SystemExit saying why not: `ask_inversion`,
    and `written`, which has the answers read as words (scorer), as every session's are since 2026-12-22."""
    kept = ASKS.get(a.ask_inversion, a.ask_inversion)       # a word of --ask; or as the last session has it, and as --ask-inversion took it
    if kept not in ASKS.values():
        raise SystemExit("--ask is root (the number of the chord's root: 5 for V7), bass (the number of its lowest note: 7 for V65), chord (the chord it is: V7, with any figure or none) or inversion (right only figure and all: V65)")
    if kept == "yes" and a.answer != "visual":
        raise SystemExit("--ask inversion: the figure is shown, not said: --answer visual")
    return dict(ask_inversion=kept, written=True)


def roots(config, numeral):
    """The roots the chord may have in the session's key: every note of the range that is its degree."""
    pc = (parse_key(config["key"]) + SEMITONES[CHORDS[numeral][0]]) % 12
    return [m for m in harmony.roots(config) if m % 12 == pc]


def check_range(config):
    """A SystemExit when the range has no root for some chord of the list in the session's key."""
    missing = [n for n in config["numerals"] if not roots(config, n)]
    if missing:
        raise SystemExit(f"--range {' '.join(config['range'])}: no root in it for {' '.join(missing)} in {config['key']}; an octave at least")


class Builder:
    def __init__(self, config, bank):
        self.config = config
        self.bank = bank
        self.beat = 60.0 / config["bpm"]
        self.visual = config["answer"] == "visual"
        tonic = tonic_midi(parse_key(config["key"]))
        # the drone as under the degrees: its root two octaves under the middle-register tonic
        self.score = Score(drone={"midi": tonic - 24} if config["drone"] == "yes" else None, voice=bank.name)
        self.player = harmony.Player(self.score, self.beat, config["arpeggio"], LEVEL, BASS, harmony.bassed(config), CLICK_LEVEL, self.hearings())

    def hearings(self):
        """Times the player plays a chord over before the answer."""
        return self.config.get("hearings", 1)

    def voice_beats(self, numeral):
        return 0 if self.visual else max(1, math.ceil((self.bank.seconds(clip(numeral)) - SPOKEN_OVER) / self.beat))

    def midis(self, numeral, root, inversion=0, shape="close", near=None):
        """The chord's notes, lowest first; its bass note, when the session has one, the note the numeral's figure
        says (the root with none), near the bass note `near` when that is said."""
        return harmony.voicing(root, CHORDS[numeral][1], shape, inversion, harmony.bassed(self.config), TURNED[numeral], near)

    def most_notes(self):
        return harmony.most_notes(self.config, [CHORDS[n][1] for n in self.config["numerals"]])

    def cadence(self, t):
        """The key's cadence in close root-position chords around the middle of the range, a
        beat each and the last two, over the tonic held low; then the tonic alone in three
        octaves. Starting at t. Returns next_t."""
        middle = dict(self.config, range=list(harmony.RANGE))
        chords = CADENCES[minor(self.config["numerals"])]
        tonic = tonic_midi(parse_key(self.config["key"]))
        held = CADENCE_BEATS * (len(chords) + 1) * self.beat
        for octave, voice, level in PEDAL:
            self.score.notes.append(Note(t, held + RING, tonic + 12 * octave, level, voice=voice))
        for i, numeral in enumerate(chords):
            notes = harmony.voicing(roots(middle, numeral)[0], CHORDS[numeral][1])
            t = self.player.block(t, notes, CADENCE_BEATS * (2 if i == len(chords) - 1 else 1), bassed=False)
        for octave, level in TONIC:
            self.score.notes.append(Note(t, TONIC_BEATS * self.beat + RING, tonic + 12 * octave, level))
        return t + (TONIC_BEATS + CADENCE_REST_BEATS) * self.beat

    def cadence_seconds(self):
        return (CADENCE_BEATS * (len(CADENCES[False]) + 1) + TONIC_BEATS + CADENCE_REST_BEATS) * self.beat

    def again(self, t, idx, count):
        """The cadence once more when question `idx` of `count` is one it comes before, unless
        half a round of questions or fewer are left: a cadence for the last one or two is
        the session ending on a wait. Returns next_t."""
        every = self.config.get("cadence", 0)
        return self.cadence(t) if every and idx and idx % every == 0 and count - idx > every // 2 else t

    def per_question(self, seconds):
        """A question's seconds with its share of the cadences that come back."""
        every = self.config.get("cadence", 0)
        return seconds + (self.cadence_seconds() / every if every else 0)

    def phrase(self, t, numeral, midis):
        """Question at t. Returns (window_end, next_t)."""
        return self.player.question(t, midis, None if self.visual else clip(numeral), self.voice_beats(numeral))

    def max_phrase(self):
        numerals = self.config["numerals"]
        return self.player.question_beats(self.most_notes(), max(self.voice_beats(n) for n in numerals)) * self.beat


def draw(rng, config, count):
    """(numeral, root midi, inversion): a chord of the list, each as likely; whichever of its
    roots in the range; one of the positions it may be in. Never the exact same question
    twice in a row."""
    numerals = config["numerals"]
    out = []
    for _ in range(count):
        while True:
            n = rng.choice(numerals)
            q = (n, rng.choice(roots(config, n)), rng.choice(positions(config, n)))
            if not out or q != out[-1] or len(numerals) == 1:
                break
        out.append(q)
    return out


def build_session(config, bank, rng=None):
    """Score + key items for a fresh session of config['minutes']."""
    rng = rng or random.Random()
    b = Builder(config, bank)
    limit = config["minutes"] * 60
    t = b.cadence(INTRO_BEATS * b.beat)
    count = max(1, int((limit - t) // b.per_question(b.max_phrase())))
    items = []
    for idx, (numeral, root, inversion) in enumerate(draw(rng, config, count)):
        t = b.again(t, idx, count)
        shape = harmony.shape(config, rng, root, CHORDS[numeral][1], inversion)
        midis = b.midis(numeral, root, inversion, shape)
        window_end, nxt = b.phrase(t, numeral, midis)
        degree, quality = CHORDS[numeral]
        items.append(dict(idx=idx, truth=answer(config, numeral, midis), ask_s=t, window_end_s=window_end,
                          meta=dict(numeral=numeral, degree=degree, quality=quality, bass=bass(numeral), root_midi=root, inversion=inversion, shape=harmony.shape_name(shape), midis=midis)))
        t = nxt
    b.score.seconds = t + OUTRO_SECONDS
    return b.score, items, keymap(config)


def keymap(config):
    """What a session answered in writing has for a keymap: no keys, each answer there may be as itself."""
    return {n: n for n in answers(config)}
