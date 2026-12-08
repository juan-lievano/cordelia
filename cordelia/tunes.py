"""Tunes from songs, as semitones over each song's tonic, for the melody drill to deal.

A corpus is a folder under `data/corpora/` of Humdrum `**kern` files, one song each, one
voice, its key said once (`*G:`, `*d:`) and its phrases in braces. The one there is so far
is the Essen Folksong Collection (README), and a folder of it is a corpus too
(`essen/europa`). A song is read as its phrases, a phrase as its notes' semitones over the
song's tonic: of a note held over a tie the first part, no grace notes, no rests, and
nothing of how long a note is. A song of two keys, or of more than one voice, or of no
key, is left out (5 of Essen's 8473). Reading all of Essen takes under a second, so
nothing of it is kept.
"""

import functools
import re

from . import store

CLONE = "git clone --depth 1 https://github.com/ccarh/essen-folksong-collection"

PITCH_CLASS = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)
KEY = re.compile(r"\*([A-Ga-g])([#\-]*):")
NOTE = re.compile(r"([a-gA-G]+)([#\-n]*)")
SKIP = "qr]_"                  # a grace note, a rest, the end and the middle of a tie


def root():
    return store.data_dir() / "corpora"


def midi(token):
    """A kern note's MIDI number (c is middle C, cc the one over, C the one under), or None."""
    m = NOTE.search(token)
    if not m:
        return None
    letters, marks = m.groups()
    octave = 60 + 12 * (len(letters) - 1) if letters[0].islower() else 48 - 12 * (len(letters) - 1)
    return octave + PITCH_CLASS[letters[0].lower()] + marks.count("#") - marks.count("-")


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
        if not any(c in line for c in SKIP) and midi(line) is not None:
            phrase.append(midi(line))
        if "}" in line:
            phrase = None
    phrases = [p for p in phrases if p]
    if tonic is None or not phrases:
        return None
    lowest = min(map(min, phrases))
    tonic += 12 * round((lowest - tonic) / 12)
    return [[n - tonic for n in p] for p in phrases]


@functools.lru_cache
def phrases(corpus):
    """Every phrase of every song of the corpus, or a SystemExit saying how to get it."""
    folder = root() / corpus
    files = sorted(folder.rglob("*.krn")) if folder.is_dir() and ".." not in corpus else []
    if not files:
        raise SystemExit(f"--tunes {corpus}: no songs under {folder}. Essen is had by\n"
                         f"  mkdir -p {root()} && {CLONE} {root() / 'essen'}")
    return [p for f in files for p in song(f.read_text(errors="replace")) or []]


def pieces(corpus, shortest, longest):
    """The phrases of `shortest` to `longest` notes, whole, as often as the songs have them."""
    return [tuple(p) for p in phrases(corpus) if shortest <= len(p) <= longest]
