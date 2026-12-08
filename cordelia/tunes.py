"""Tunes from songs, as semitones over a tonic, for the melody drill to deal.

A corpus is a folder under `data/corpora/` of Humdrum `**kern` files, one song each, and a
folder of one is a corpus too (`essen/europa`). Each is as it was fetched (SOURCES), nothing
of it changed or left out, so what is not read today (titles, regions, the other voices)
is still there. A song is read as its phrases, a phrase as its notes' semitones over a
tonic: of a note held over a tie the first part, no grace notes, no rests, and nothing of
how long a note is. Reading all of a corpus takes under a second, so nothing read is kept.

`essen`, the Essen Folksong Collection: one voice, the key said once (`*G:`, `*d:`), the
phrases in braces; the tonic is the song's. A song of two keys, or of no key, is left out
(5 of 8473).

`bach`, the 370 chorales Bach set in four voices: every voice's line is a tune
(the bass's and the inner voices' with the soprano's, one bag), a phrase ends at a fermata
of the soprano's, and the tonic is each phrase's own, guessed (`key`), since a chorale
leaves its key and comes back: read against the chorale's key, a phrase in the dominant
would be a tune full of #4. A voice's line is kept where it was sung, the bass low and the
soprano high (`MIDDLE`), where a song of Essen's is only so far over its tonic, and a
session that is a bass line is dealt the bass's lines only. Its phrases are long (half of the lower voices' ten notes or
more) and not many, so one longer than a session wants is cut in two (`cut`), which no
song of Essen's is.
"""

import functools
import re

from . import store

SOURCES = {"essen": "https://github.com/ccarh/essen-folksong-collection",
           "bach": "https://github.com/craigsapp/bach-370-chorales"}

PITCH_CLASS = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)
KEY = re.compile(r"\*([A-Ga-g])([#\-]*):")
NOTE = re.compile(r"[a-gA-G]+")
LENGTH = re.compile(r"(\d+)(\.*)")
VOICES = ("bass", "tenor", "alto", "soprano")      # a chorale's columns, left to right, in every file
MIDDLE = 55                    # G3: a chorale's tonic is the one from here up to F#4, as the drills' middle tonic is (tonal.tonic_midi)


def held(token):
    """Whether the token is the rest of a note held over a tie, its middle or its end; one that
    also starts a tie (`[2a]`, in 11 of Essen's songs) is a note, and until late 2026-12-08 was left out."""
    return ("]" in token or "_" in token) and "[" not in token


def note(token):
    """The MIDI number of a note that starts at the token: no rest, no grace note, no rest of
    a held note. None for those."""
    return None if "r" in token or "q" in token or held(token) else midi(token)


def root():
    return store.data_dir() / "corpora"


def midi(token):
    """A kern note's MIDI number (c is middle C, cc the one over, C the one under), or None."""
    m = NOTE.search(token)
    if not m:
        return None
    letters = m[0]
    octave = 60 + 12 * (len(letters) - 1) if letters[0].islower() else 48 - 12 * (len(letters) - 1)
    # the sharps and flats wherever the token has them: 44 of Essen's notes have other marks
    # between (`4ggx#`, `4ff//#`), and were read a semitone flat until late 2026-12-08
    return octave + PITCH_CLASS[letters[0].lower()] + token.count("#") - token.count("-")


def beats(token):
    """How long a kern note is, in quarter notes (`4.` is one and a half, `0` a breve)."""
    m = LENGTH.search(token)
    return 4 / (int(m[1]) or 0.5) * (2 - 0.5 ** len(m[2])) if m else 0


# How much of a piece in a key is each of the twelve notes over its tonic, major and minor:
# Temperley's revision of the Kostka-Payne profiles (Music and Probability, 2007).
PROFILES = ((0.748, 0.060, 0.488, 0.082, 0.670, 0.460, 0.096, 0.715, 0.104, 0.366, 0.057, 0.400),
            (0.712, 0.084, 0.474, 0.618, 0.049, 0.460, 0.105, 0.747, 0.404, 0.067, 0.133, 0.330))


def key(heard):
    """The tonic (0 to 11) of the key whose profile goes best with how long each of the twelve
    pitch classes was heard (`heard`, C first): the Krumhansl-Schmuckler way, by correlation.
    Over the chorales' phrases, all four voices heard, 88 % end with the bass on this tonic
    or its fifth, and 55 % are in the chorale's own key, the rest mostly its dominant or
    relative (counted 2026-12-08)."""
    def fit(profile, tonic):
        turned = [profile[(i - tonic) % 12] for i in range(12)]
        a, b = sum(heard) / 12, sum(turned) / 12
        spread = (sum((x - a) ** 2 for x in heard) * sum((y - b) ** 2 for y in turned)) ** 0.5
        return sum((x - a) * (y - b) for x, y in zip(heard, turned)) / spread if spread else 0
    return max((fit(profile, tonic), tonic) for profile in PROFILES for tonic in range(12))[1]


def chorale(text):
    """A chorale's phrases, voice after voice, each as (notes, how many beats each lasts, the voice): a
    voice's notes as semitones over the phrase's own tonic, the one `key` guesses from the
    four voices between two fermatas, in the octave from MIDDLE up: so a bass line's notes are
    mostly under 0 and a soprano's over it, and played over a middle tonic each is within
    half an octave of where it was sung."""
    lines = [l.split("\t") for l in text.splitlines() if l and l[0] not in "!*="]
    tonics, heard = [], [0] * 12
    for voices in lines:
        for token in " ".join(voices).split(" "):
            if midi(token) is not None and "r" not in token and "q" not in token:
                heard[midi(token) % 12] += beats(token)
        if ";" in voices[-1]:
            tonics.append(key(heard))
            heard = [0] * 12
    tonics.append(key(heard))
    out = []
    for column in range(len(lines[0]) if lines else 0):
        phrases, notes, lasts, at = [], [], [], 0
        for voices in lines:
            token = voices[column].split(" ")[-1]
            if midi(token) is not None and "r" not in token and "q" not in token:
                if held(token):
                    lasts[-1:] = [l + beats(token) for l in lasts[-1:]]
                else:
                    notes.append(midi(token))
                    lasts.append(beats(token))
            if ";" in voices[-1]:
                phrases.append((notes, lasts, tonics[at]))
                notes, lasts, at = [], [], at + 1
        phrases.append((notes, lasts, tonics[at]))
        out += [([n - (MIDDLE + (tonic - MIDDLE) % 12) for n in notes], lasts, VOICES[column]) for notes, lasts, tonic in phrases if notes]
    return out


def song(text):
    """The song's phrases, each its notes as semitones over the tonic, or None for a song left
    out. The tonic is the one nearest the song's lowest note, so a tune that lies between
    two tonics is over the lower (0 to 12) and one that lies around a tonic has it in its
    middle (-5 to 7), as it was sung."""
    tonic, phrases, phrase = None, [], None
    for line in text.splitlines():
        if "\t" in line:
            return None
        key = KEY.fullmatch(line)
        if key:
            if tonic is not None:
                return None
            tonic = PITCH_CLASS[key[1].lower()] + key[2].count("#") - key[2].count("-")
        if not line or line[0] in "!*=":
            continue
        if "{" in line or phrase is None:
            phrase = []
            phrases.append(phrase)
        if note(line) is not None:
            phrase.append(note(line))
        if "}" in line:
            phrase = None
    phrases = [p for p in phrases if p]
    if tonic is None or not phrases:
        return None
    lowest = min(map(min, phrases))
    tonic += 12 * round((lowest - tonic) / 12)
    return [([n - tonic for n in p], None, None) for p in phrases]


@functools.lru_cache
def phrases(corpus):
    """Every phrase of every song of the corpus, as (notes, how long each lasts, the voice whose
    line it is; a song's phrase, which is not to be cut and is nobody's line, None for both),
    or a SystemExit saying how to get it."""
    folder = root() / corpus
    files = sorted(folder.rglob("*.krn")) if folder.is_dir() and ".." not in corpus else []
    if not files:
        name = corpus.split("/")[0]
        raise SystemExit(f"--tunes {corpus}: no songs under {folder}" + (f". {name} is had by\n  mkdir -p {root()} && "
                         f"git clone --depth 1 {SOURCES[name]} {root() / name}" if name in SOURCES else f"; there are {', '.join(SOURCES)}"))
    texts = (f.read_text(errors="replace") for f in files)
    return [p for text in texts for p in (chorale if "**kern\t" in text else song)(text) or []]


def cut(notes, lasts, shortest, longest):
    """A phrase of more than `longest` notes as its parts, cut in two and each part again
    until none is too long: after the note that lasts longest of those that leave `shortest`
    notes or more either side (a held note is where a line breathes), of several as long
    the one nearest the middle. A phrase that cannot be cut so gives nothing."""
    if len(notes) <= longest:
        return [tuple(notes)] if len(notes) >= shortest else []
    places = range(shortest, len(notes) - shortest + 1)
    if not places:
        return []
    at = max(places, key=lambda i: (lasts[i - 1], -abs(i - len(notes) / 2)))
    return cut(notes[:at], lasts[:at], shortest, longest) + cut(notes[at:], lasts[at:], shortest, longest)


def pieces(corpus, shortest, longest):
    """The phrases of `shortest` to `longest` notes, as often as the songs have them, each as
    (notes, the voice whose line it is, as the chorales' are, over a middle tonic; else None):
    whole, and of a corpus whose phrases may be cut (the chorales again) the parts of the
    longer ones."""
    return [(piece, voice) for notes, lasts, voice in phrases(corpus)
            for piece in (cut(notes, lasts, shortest, longest) if lasts else [tuple(notes)] if shortest <= len(notes) <= longest else [])]
