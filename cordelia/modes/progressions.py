"""Short chord progressions in a key over a drone, answered a numeral a chord.

What `melody` is to the degrees drill: the numerals drill's question, several in a row. The
session opens with the key's cadence, as the numerals drill does, and before every
progression after the first the tonic sounds again in two octaves, the lower then the upper, half a beat each and a beat of rest
(since 2026-12-05; not where the cadence has just come again). Each question is a
progression of `--length` chords of the list, each played as the chords drill plays one
(harmony.py), heard `--hearings` times with two clicks between, then `--think` beats of clicks,
and then the progression once more as its numerals show (`--answer spoken`: each said over
its chord). The numerals are typed one a chord, on the degrees' keys, the space bar for a
chord you pass on; a chord past the last starts the answer over, backspace takes the last one
back, ctrl+w (or ctrl+u, or option+backspace) clears it, and what stands when the progression
comes again is the answer.

The list, the length and how the chords sound are the exercise. A progression is drawn a
chord at a time from the list, any other chord next, each as likely: nothing in it knows how
harmony moves yet (README, To do), so most are progressions no song has.
"""

import random

from ..score import Clip, Note
from ..scorer import PASS
from . import harmony, numerals
from .tonal import parse_key, tonic_midi
from .numerals import ANSWERS, CHORDS, DRONES, clip, minor, on_key, parse_numerals, roots, short
from .tonal import FLAT_ROW, HOME_ROW, draw_key, key_pool, key_text

NAME = "progressions"

CLICK_BEATS = 2                # between hearings
REST_BEATS = 1                 # after the answer
INTRO_BEATS = numerals.INTRO_BEATS
OUTRO_SECONDS = numerals.OUTRO_SECONDS
CLICK_LEVEL = 0.5
TONIC = numerals.TONIC[:2]     # the tonic again before a progression: (octave from the middle-register tonic, level), one after the other
TONIC_BEATS = 1                # all of them take this long, each its share
TONIC_REST_BEATS = 1           # then silence, so it is not heard as part of the first chord

# numerals: the chords a progression may use; length: how many; hearings: how many times it
# is played before the answer; think: the beats of clicks between the last hearing and the answer.
DEFAULTS = dict(minutes=5.0, key_pool=["all"], bpm=80.0, numerals=numerals.SHORTHANDS["major"], length=4, hearings=2, think=4,
                drone="no", cadence=4, voice="default", answer="visual", **dict(harmony.DEFAULTS, arpeggio="none"))


def keymap(chords):
    """A chord is answered by its root's degree, on the degrees' keys; the second chord of the
    list on a degree by the home-row key shifted (a key twice is two chords here). The space
    bar passes a chord, as it does a melody's note (since 2026-12-03)."""
    return {**numerals.keymap(chords, again=False), "space": PASS}


def hint(config, width):
    """The keys, and the degrees that have two chords of the list, the shifted key's second."""
    two = [f"{FLAT_ROW[d - 1]} {labels[1]}" for d, labels in on_key(config["numerals"]).items() if len(labels) > 1]
    return f"1-7 {HOME_ROW}" + (f" · shifted: {'   '.join(two)}" if two else "") + " · space passes a chord"


def recipe(config, brief=False):
    """The exercise as words: the list (`brief`: by its shorthand), then the rest."""
    return ((short if brief else " ".join)(config["numerals"]),
            ", ".join([*harmony.exercise(config), f"{config['length']} chords", f"heard {config['hearings']}x",
                       *numerals.context(config)]))


def exercise(config, brief=False):
    """What the session drilled, after the mode name in the stats."""
    return recipe(config, brief)


def settings(config):
    """The session's settings for its box, as (name, value) rows."""
    return [("key", key_text(config) + (" minor" if minor(config["numerals"]) else " major")), ("chords", " ".join(config["numerals"])),
            ("length", f"{config['length']} chords"), *harmony.settings(config), ("drone", config["drone"]), numerals.cadence_row(config),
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
    if a.length < 1:
        raise SystemExit("--length must be at least 1")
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
    crowded = [" ".join(labels) for labels in on_key(chords).values() if len(labels) > 2]
    if crowded:
        raise SystemExit(f"{'; '.join(crowded)}: a key answers two chords here, itself and shifted; fewer chords on that degree")
    config = dict(minutes=a.minutes, key=draw_key(pool, rng, last_config), key_pool=pool, bpm=a.bpm, numerals=list(chords),
                  length=a.length, hearings=a.hearings, think=a.think, **harmony.configure(a, last_config, numerals.RANGE),
                  drone=a.drone, cadence=a.cadence, voice=a.voice, answer=a.answer, keys=a.length,
                  erase="one",      # backspace takes back one chord, since 2026-12-03; the whole answer before
                  tonic=len(TONIC))     # octaves the tonic sounds in before each progression, since 2026-12-05; none before
    numerals.check_range(config)
    return config


def status(current, n, typed, config, item=None):
    """The question, the numerals typed, and two lines under them the progression once it
    comes again; every numeral set left in a column as wide as the list's widest, two spaces apart,
    a blank as wide as the column where none is typed yet, so the brackets hold the same even row whatever is in it
    (since 2026-12-05; before, set right and a space apart, `_` the blank)."""
    width = max(map(len, config["numerals"]))
    slots = ["_" * width] * config["keys"]
    for i, k in enumerate(typed):
        slots[i] = k
    head = f"{current} / {n}   "
    row = lambda labels: "  ".join(l.ljust(width) for l in labels)      # noqa: E731
    return f"{head}[{row(slots)}]\n\n" + (" " * (len(head) + 1) + row(item["truth"].split()) if item else "")


class Builder(numerals.Builder):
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
        for i in range(self.config["hearings"]):
            if i:
                t = self.clicks(t)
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
        return tonic + hearings * ask + (hearings - 1) * CLICK_BEATS + self.config["think"] + again + REST_BEATS

    def max_phrase(self):
        return self.phrase_beats([(None, [0] * self.most_notes())] * self.config["length"]) * self.beat


def draw(rng, config, count):
    """`count` progressions, each a list of (numeral, root midi, inversion): any chord of the
    list first, then any other, each as likely; whichever of a chord's roots in the range, in
    one of the positions it may be in. Never the same progression twice in a row."""
    chords, out, previous = config["numerals"], [], None
    while len(out) < count:
        names = [rng.choice(chords)]
        while len(names) < config["length"]:
            names.append(rng.choice([c for c in chords if c != names[-1]]))
        if names != previous or len(chords) ** config["length"] == 1:
            out.append([(n, rng.choice(roots(config, n)), rng.choice(harmony.positions(CHORDS[n][1], config["inversions"]))) for n in names])
            previous = names
    return out


def build_session(config, bank, rng=None):
    """Score + key items for a fresh session of config['minutes']."""
    rng = rng or random.Random()
    b = Builder(config, bank)
    limit = config["minutes"] * 60
    t = b.cadence(INTRO_BEATS * b.beat)
    count = max(1, int((limit - t) // b.per_question(b.max_phrase())))
    items = []
    for idx, progression in enumerate(draw(rng, config, count)):
        after = b.again(t, idx, count)
        t = b.tonic(t) if idx and after == t else after      # the cadence ends on the tonic: not twice
        shapes = [harmony.shape(config, rng, root, CHORDS[n][1], inversion) for n, root, inversion in progression]
        chords = [(n, b.midis(n, root, inversion, s)) for (n, root, inversion), s in zip(progression, shapes)]
        window_end, nxt = b.phrase(t, chords)
        items.append(dict(idx=idx, truth=" ".join(n for n, _ in chords), ask_s=t, window_end_s=window_end,
                          meta=dict(numerals=[n for n, _ in chords], roots=[root for _, root, _ in progression],
                                    inversions=[inversion for _, _, inversion in progression], shapes=[harmony.shape_name(s) for s in shapes], midis=[m for _, m in chords])))
        t = nxt
    b.score.seconds = t + OUTRO_SECONDS
    return b.score, items, keymap(config["numerals"])
