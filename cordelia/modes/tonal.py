"""The key a drill is in: what every drill that sounds over a tonic shares.

Note names and keys from the command line, the list of keys a session's tonic is drawn
from, where the tonic sits, and the keys under the hand that the degrees of a key are
answered on. Until 2026-12-02 in the degrees mode, which the others took them from.
"""

PITCH_CLASS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NOTE_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
MIN_BPM, MAX_BPM = 20, 240


def key_pool(words):
    """`--key` words -> the keys a session is drawn from, as note names; `all` is the twelve.
    A SystemExit when a word is not a note name."""
    pool = []
    for w in words:
        if w.lower() == "all":
            pool += NOTE_NAMES
            continue
        pc = parse_key(w)
        if pc is None:
            raise SystemExit(f"--key {w!r} is not a note name (or all)")
        pool.append(NOTE_NAMES[pc])
    return list(dict.fromkeys(pool))


def draw_key(pool, rng, last_config):
    """A key from the pool, not the last session's when the pool has another."""
    last = last_config and last_config.get("key")
    return rng.choice([k for k in pool if k != last] or pool)


def tonic_midi(pc):
    """The middle-register tonic: G3 to F#4, the octave that puts the exercise
    where sung melodies sit (most questions then fall in G3-G5), and in the
    melody mode keeps every sung note within six semitones of a sample."""
    return 60 + pc if pc <= 6 else 48 + pc


def parse_note(text):
    """'E1', 'eb3', 'F#4' -> its MIDI note (C4 is 60), or None."""
    name, octave = text.rstrip("0123456789"), text[len(text.rstrip("0123456789")):]
    pc = parse_key(name) if name else None
    return None if pc is None or not octave else 12 * (int(octave) + 1) + PITCH_CLASS[name[0].upper()] + (pc - PITCH_CLASS[name[0].upper()] + 6) % 12 - 6


def note_name(midi):
    return f"{NOTE_NAMES[midi % 12]}{midi // 12 - 1}"


def parse_key(text):
    """'G', 'f#', 'Bb' -> pitch class 0-11, or None."""
    key = text.strip().capitalize().replace("s", "#")
    root, accidental = key[:1], key[1:]
    if root not in PITCH_CLASS or accidental not in ("", "#", "b"):
        return None
    return (PITCH_CLASS[root] + {"": 0, "#": 1, "b": -1}[accidental]) % 12


# The digits, and the keys that sit under them on a layer, so one hand can
# answer without the layer key: h , . n e i l stand in for 1-7.
HOME_ROW = "h,.neil"
FLAT_ROW = "H<>NEIL"    # the home-row keys shifted: the flat under each


def key_text(config):
    """The session's key and the list it was drawn from: `Eb (from D Eb E F F#)`, `Eb (from all 12)`."""
    pool = config.get("key_pool")
    drawn = "" if pool is None else " (from all 12)" if len(pool) == 12 else f" (from {' '.join(pool)})"
    return NOTE_NAMES[parse_key(config["key"])] + drawn
