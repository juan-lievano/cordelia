"""Short chord progressions in a key over a drone, answered a numeral a chord.

What `melody` is to the degrees drill: the numerals drill's question, several in a row. The
session opens with the key's cadence, as the numerals drill does, and before every
progression after the first the tonic sounds again in two octaves, the lower then the upper, half a beat each and a beat of rest
(since 2026-12-05; not where the cadence has just come again). Each question is a
progression of `--length` chords of the list, each played as the chords drill plays one
(harmony.py), heard `--hearings` times one after the other (two clicks between until 2026-12-29), then two beats of clicks (`think`),
and then the progression once more as its numerals show (`--answer spoken`: each said over
its chord). The numerals are written out, a space between them, `-` for a
chord you pass on; a chord past the last starts the answer over, backspace takes a letter
back, ctrl+w (or ctrl+u, or option+backspace) clears it, and what stands when the progression
comes again is the answer.

The list, the length and how the chords sound are the exercise. A progression is drawn a
chord at a time from the list, any other chord next, each as likely: nothing in it knows how
harmony moves, so most are progressions no song has. `--from bach` deals ones Bach wrote
instead (since 2026-12-22): every run of `--length` chords of a chorale's analysis
(tunes.spans: in one key, within one line of the hymn) whose chords are all on the list,
as often as the chorales have it; or with two numbers (`--length 3 6`, since 2026-12-29) every
stretch of that many chords, whole: from the line's start or a chord off the list to the
line's end or the next such chord, so the progressions are not all as long. The list still says which chords may come up; the
chorales say in what order.

A list with figures (numerals.py: `big18`) has each chord's lowest note where its numeral
says. The answer is written, the numerals typed out with a space between (numerals.py; since
2026-12-22, a key a chord before), each right as the chord it is or, with `--ask inversion`,
only figure and all; or a number a chord and no space, its root's (`--ask root`) or its lowest
note's (`--ask bass`).

How the chords are laid out is `--voicing`, harmony's words (close, open or spread, then inverted) or, as in
`changes`, smooth by itself (since 2026-12-28; from 2026-12-22 one word of root, any and smooth),
where the chords lead into one another as a hand on the keys moves and the bass notes, when
there are any, each go the nearest way from the one before, so they are heard as a line.
"""

import functools
import random

from .. import tunes
from ..score import Clip, Note
from ..scorer import EACH, PASS
from . import harmony, numerals
from .numerals import reader      # noqa: F401 (a session answered in writing is read as numerals' is)
from .tonal import parse_key, tonic_midi
from .numerals import ANSWERS, CHORDS, DRONES, bass, clip, minor, parse_numerals, roots, short
from .tonal import draw_key, key_pool, key_text

NAME = "progressions"

CLICK_BEATS = 2                # of clicks where no number is said (between hearings, until 2026-12-29)
REST_BEATS = 1                 # after the answer
INTRO_BEATS = numerals.INTRO_BEATS
OUTRO_SECONDS = numerals.OUTRO_SECONDS
CLICK_LEVEL = 0.5
TONIC = numerals.TONIC[:2]     # the tonic again before a progression: (octave from the middle-register tonic, level), one after the other
TONIC_BEATS = 1                # all of them take this long, each its share
TONIC_REST_BEATS = 1           # then silence, so it is not heard as part of the first chord

SMOOTH = True                      # --voicing has the word smooth here and in `changes` (harmony.read_voicing): close, root position and `smooth` yes
NEAREST = 2                        # with `smooth` a chord is one of this many nearest the chord before, each as likely (for `changes`' first hours, 2026-12-14,
                                   # the nearest alone, or one within half a semitone a note of it: a progression came out much the same each time)
SOURCES = ("bach",)                # --from: whose progressions are dealt (tunes.analysed)

# numerals: the chords a progression may use; length: how many, or of a source the fewest and the most, whole; hearings: how many times it
# is played before the answer; think: the beats of clicks between the last hearing and the answer;
# source: where the progressions are from, None for the draw.
DEFAULTS = dict(minutes=5.0, key_pool=["all"], bpm=80.0, numerals=numerals.SHORTHANDS["major"], length=4, hearings=2, think=4, ask_inversion="no", source=None, smooth="no",
                drone="no", cadence=4, voice="default", answer="visual", **dict(harmony.DEFAULTS, arpeggio="none"))
FROZEN = dict(voice="default", think=2)     # settings no flag sets any more (2026-12-28), as they were last played


def hint(config, width):
    """How an answer is written."""
    return numerals.hint(config, width) + f", into the chord before · space: the next chord · {PASS} passes one · ctrl+w, ctrl+u, option+backspace clear"


def smooth(config):
    """Whether the session's chords lead into one another."""
    return config.get("smooth", "no") == "yes"


def lengths(config):
    """The fewest chords a progression of the session has and the most."""
    length = config["length"]
    return tuple(length) if isinstance(length, list) else (length, length)


def length_text(config):
    """The length as words: `4`, or of whole stretches `3 to 6`."""
    return " to ".join(map(str, lengths(config) if isinstance(config["length"], list) else [config["length"]]))


def voicing_word(config):
    """The session's voicing as it is typed: harmony's words, or smooth (with harmony's before it for a session of
    `changes`' first day, 2026-12-14, when smooth was said beside them)."""
    words = harmony.voicing_words(config)
    return words if not smooth(config) else "smooth" if words == "close" else words + " smooth"


def recipe(config, brief=False):
    """The exercise as words: the list (`brief`: by its shorthand), then the rest."""
    return ((short if brief else " ".join)(config["numerals"]),
            ", ".join([*(["smooth"] if smooth(config) else []), *harmony.exercise(config), f"{length_text(config)} chords" + ", whole" * isinstance(config["length"], list), f"heard {config['hearings']}x",
                       *([f"from {config['source']}"] if config.get("source") else []), *numerals.context(config)]))


def exercise(config, brief=False):
    """What the session drilled, after the mode name in the stats."""
    return recipe(config, brief)


def settings(config):
    """The session's settings for its box, as (name, value) rows."""
    return [("key", key_text(config) + (" minor" if minor(config["numerals"]) else " major")), ("chords", " ".join(config["numerals"])),
            ("length", f"{length_text(config)} chords" + ", whole" * isinstance(config["length"], list)), ("from", config.get("source") or "the draw: any chord after any other"), ("asked", numerals.ask_word(config)),
            *[("voicing", voicing_word(config)) if name == "voicing" else (name, value) for name, value in harmony.settings(config)], ("drone", config["drone"]), numerals.cadence_row(config),
            ("hearings", f"{config['hearings']}"), ("think", f"{config['think']} beats"), ("bpm", f"{config['bpm']:g}"),
            ("answer", config["answer"]), ("voice", "none" if config["answer"] == "visual" else config.get("voice", "default"))]


def bank(config, data_dir):
    return numerals.bank(config, data_dir)


def configure(a, last_config, rng):
    """A session config from the parsed flags, or a SystemExit saying why not."""
    pool = key_pool(a.key_pool)
    chords = parse_numerals(a.numerals)
    if len(chords) < 2:
        raise SystemExit("a progression needs two chords to move between")
    length = a.length if isinstance(a.length, list) else [a.length]      # the last session's is a number, or of whole stretches two
    if len(length) > 2 or length[0] < 1 or length[-1] < length[0]:
        raise SystemExit("--length is the chords of a progression (4), or with --from the fewest and the most of a whole stretch (3 6)")
    length = length[0] if len(length) == 1 else length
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
    source = None if a.source in (None, "", "none") else a.source.lower()
    if source not in (None, *SOURCES):
        raise SystemExit(f"--from is {', '.join(SOURCES)}, or none for the draw")
    config = dict(minutes=a.minutes, key=draw_key(pool, rng, last_config), key_pool=pool, bpm=a.bpm, numerals=list(chords),
                  length=length, hearings=a.hearings, think=a.think, source=source, **numerals.asking(a),
                  smooth=a.smooth, **harmony.configure(a, last_config, numerals.RANGE),
                  drone=a.drone, cadence=a.cadence, voice=a.voice, answer=a.answer, keys=EACH if isinstance(length, list) else length,
                  erase="one",      # backspace takes back one chord, since 2026-12-03; the whole answer before
                  tonic=len(TONIC))     # octaves the tonic sounds in before each progression, since 2026-12-05; none before
    numerals.check_range(config)
    if isinstance(length, list) and not source:
        raise SystemExit(f"--length {length[0]} {length[1]} is for --from; a drawn progression is always as long (--length {length[1]})")
    if source and not dealt(source, tuple(chords), tuple(length) if isinstance(length, list) else length):
        raise SystemExit(f"--from {source}: no run of {length_text(config)} chords of it has only chords of the list ({short(chords)}); a longer list or another --length")
    return config


@functools.lru_cache
def runs(source, low):
    """The chords a source's pieces have one after the other, as (the piece, their labels): of every span of a
    chorale's analysis in a major key, or with `low` in a minor one, each stretch of chords that have a label
    (numerals.written), a chord written twice running once."""
    out = []
    for piece, spans in tunes.analysed(f"--from {source}"):
        for minor_key, words in spans:
            run = []
            for label in [numerals.written(w, low) for w in words if minor_key == low] + [None]:
                if label is None:
                    out, run = out + [(piece, tuple(run))] * (len(run) > 1), []
                elif not run or run[-1] != label:
                    run.append(label)
    return out


@functools.lru_cache
def dealt(source, chords, length):
    """Every progression of `length` chords the source has that stays on the list, as (its chords, the piece), each
    as often as it was written: a list of the minor key's chords is dealt what is in a minor key. `length` as (the
    fewest, the most): every stretch of chords on the list that is that long, whole, a chord off the list or a
    run's end on either side of it."""
    if isinstance(length, tuple):
        out = []
        for piece, run in runs(source, minor(chords)):
            stretch = []
            for label in [*run, None]:
                if label in chords:
                    stretch.append(label)
                else:
                    out, stretch = out + [(tuple(stretch), piece)] * (length[0] <= len(stretch) <= length[1]), []
        return out
    return [(run[i:i + length], piece) for piece, run in runs(source, minor(chords))
            for i in range(len(run) - length + 1) if set(run[i:i + length]) <= set(chords)]


def status(current, n, typed, config, item=None):
    """The question, the numerals typed, and two lines under them the progression once it
    comes again; every numeral set left in a column as wide as the list's widest, two spaces apart,
    a blank as wide as the column where none is typed yet, so the brackets hold the same even row whatever is in it
    (since 2026-12-05; before, set right and a space apart, `_` the blank)."""
    width = numerals.widest(config)
    head = f"{current} / {n}   "
    pad = " " * (len(head) + 1)
    row = lambda labels: "  ".join(l.ljust(width) for l in labels)      # noqa: E731
    slots = lambda labels: row([*labels, *["_" * width] * (config["keys"] - len(labels))])      # noqa: E731
    heard = item and (item["meta"].get("numerals") or [max([*item["truth"].split(), *config["numerals"]], key=len)] * config["keys"])     # the chords with their figures, as played
    low = pad + row(item["truth"].split()) + "\n" if item and numerals.bass_asked(config) else ""      # the bass notes asked, over the chords they are under
    return f"{head}[{slots(typed)}]\n\n" + (low + pad + row(heard) if item else "")


class Builder(numerals.Builder):
    def hearings(self):
        """1: a progression's hearings are whole progressions, played here, and the player plays each chord once."""
        return 1

    def clicks(self, t, beats=CLICK_BEATS):
        for _ in range(beats):
            self.score.notes.append(Note(t, 0.03, 84, CLICK_LEVEL, voice="click"))
            t += self.beat
        return t

    def tonic(self, t):
        """The tonic in the octaves of TONIC, lowest first, one after the other, then the rest. Returns next_t; t when the session has none."""
        if not self.config.get("tonic"):
            return t
        home = tonic_midi(parse_key(self.config["key"]))
        each = TONIC_BEATS * self.beat / self.config["tonic"]
        for i, (octave, level) in enumerate(TONIC[:self.config["tonic"]]):
            self.score.notes.append(Note(t + i * each, each, home + 12 * octave, level))
        return t + (TONIC_BEATS + TONIC_REST_BEATS) * self.beat

    def phrase(self, t, chords):
        """Question at t: `chords` is (numeral, midis) for each chord. Returns (window_end, next_t)."""
        for i in range(self.config["hearings"]):      # one after the other, nothing between (two clicks until late 2026-12-29)
            for _, midis in chords:
                t = self.player.ask(t, midis)
        t = self.clicks(t, self.config["think"])
        window_end = t
        for numeral, midis in chords:
            if not self.visual:
                self.score.clips.append(Clip(t, clip(numeral)))
            t = self.player.again(t, midis)
        return window_end, t + REST_BEATS * self.beat

    def phrase_beats(self, chords):
        ask = sum(self.player.ask_beats(len(m)) for _, m in chords)
        again = sum(self.player.again_beats(len(m)) for _, m in chords)
        hearings = self.config["hearings"]
        tonic = TONIC_BEATS + TONIC_REST_BEATS if self.config.get("tonic") else 0
        return tonic + hearings * ask + self.config["think"] + again + REST_BEATS

    def max_phrase(self):
        return self.phrase_beats([(None, [0] * self.most_notes())] * lengths(self.config)[1]) * self.beat

    def min_phrase(self):
        return self.phrase_beats([(None, [0] * self.most_notes())] * lengths(self.config)[0]) * self.beat


def draw(rng, config, count):
    """`count` progressions, each (a list of (numeral, root midi, inversion), the piece it is from or None): any
    chord of the list first, then any other, each as likely, or with a source one of the progressions it has
    (`dealt`), each as likely; whichever of a chord's roots in the range, in one of the positions it may be in.
    Never the same progression twice in a row, where there is another."""
    chords, out, previous = config["numerals"], [], None
    whole = isinstance(config["length"], list)
    written = dealt(config["source"], tuple(chords), tuple(config["length"]) if whole else config["length"]) if config.get("source") else None
    alone = len(set(n for n, _ in written)) == 1 if written else len(chords) ** config["length"] == 1
    while len(out) < count:
        if written:
            names, piece = rng.choice(written)
            names = list(names)
        else:
            names, piece = [rng.choice(chords)], None
            while len(names) < config["length"]:
                names.append(rng.choice([c for c in chords if c != names[-1]]))
        if names != previous or alone:
            out.append(([(n, rng.choice(roots(config, n)), rng.choice(numerals.positions(config, n, "any" if smooth(config) else None))) for n in names], piece))
            previous = names
    return out


def led(rng, config, heard):
    """The chords of a progression as (numeral, root, inversion, shape), the first as drawn (with `smooth` in any position) and its shape drawn too;
    with `smooth` each one after it one of the NEAREST nearest to the chord before it, of every root and shape it may have
    and every position: a hand that moves little turns its chords over. A chord whose lowest note its figure says has
    one position, so few ways to be laid out, and is the nearest of them alone."""
    out, last = [], None
    for n, root, inversion in heard:
        quality = CHORDS[n][1]
        if last is None or not smooth(config):
            form = (root, inversion, harmony.shape(config, rng, root, quality, inversion))
        else:
            turned = numerals.positions(config, n, "any")
            forms = {tuple(harmony.voicing(r, quality, s, i)): (r, i, s) for r in roots(config, n) for i in turned for s in harmony.shapes(config, r, quality, i)}
            near = sorted(rng.sample(sorted(forms), len(forms)), key=lambda notes: apart(notes, last))[:NEAREST if len(turned) > 1 else 1]      # dealt first, so chords as near as each other are in any order
            form = forms[rng.choice(near)]
        last = harmony.voicing(form[0], quality, form[2], form[1])
        out.append((n, *form))
    return out


def apart(a, b):
    """How far two chords are from each other: from each note of one to the nearest of the other, a note's share, both ways added."""
    return sum(min(abs(x - y) for y in b) for x in a) / len(a) + sum(min(abs(x - y) for x in a) for y in b) / len(b)


def voiced(b, config, forms):
    """A progression's chords as (numeral, midis), from `led`'s forms; with `smooth`, a bass note under each goes the
    nearest way from the one before it, so the bass notes are a line, the first of them the one nearest the middle
    of the two octaves a bass note may be in, so the line has room both ways."""
    line = smooth(config) and harmony.bassed(config)
    out, low = [], harmony.BASS_MIDDLE if line else None
    for n, root, inversion, s in forms:
        midis = b.midis(n, root, inversion, s, low)
        low = midis[0] if line else None
        out.append((n, midis))
    return out


def build_session(config, bank, rng=None):
    """Score + key items for a fresh session of config['minutes']."""
    rng = rng or random.Random()
    b = Builder(config, bank)
    limit = config["minutes"] * 60
    t = b.cadence(INTRO_BEATS * b.beat)
    count = max(1, int((limit - t) // b.per_question(b.min_phrase())))      # were all of them the shortest
    items = []
    for idx, (progression, piece) in enumerate(draw(rng, config, count)):
        if items and t + b.per_question(b.phrase_beats([(None, [0] * b.most_notes())] * len(progression)) * b.beat) > limit + 1e-6:
            break
        after = b.again(t, idx, count)
        t = b.tonic(t) if idx and after == t else after      # the cadence ends on the tonic: not twice
        forms = led(rng, config, progression)
        chords = voiced(b, config, forms)
        window_end, nxt = b.phrase(t, chords)
        items.append(dict(idx=idx, truth=" ".join(numerals.answer(config, n, m) for n, m in chords), ask_s=t, window_end_s=window_end,
                          meta=dict(numerals=[n for n, _ in chords], bass=[bass(n) for n, _ in chords], roots=[root for _, root, _, _ in forms],
                                    inversions=[inversion for _, _, inversion, _ in forms], shapes=[harmony.shape_name(s) for *_, s in forms], midis=[m for _, m in chords],
                                    **(dict(piece=piece) if piece else {}))))
        t = nxt
    b.score.seconds = t + OUTRO_SECONDS
    return b.score, items, numerals.keymap(config)
