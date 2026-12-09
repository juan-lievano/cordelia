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
(the bass's and the inner voices' with the soprano's, one bag), and the tonic is that of
the key each note is heard in, as its analyst wrote it (`analysis`), since a chorale
leaves its key and comes back: read against the chorale's key, a phrase in the dominant
would be a tune full of #4. The analyses are a second folder, `when-in-rome` (ANALYSES):
Tymoczko's and his colleagues', a file a chorale, written against these very files, chord
by chord with its bar and beat and the key said wherever it changes. A phrase ends at a
fermata of the soprano's and where the key changes. A chorale whose analysis counts its
bars another way is left out (SITS; 9 of the 370). Until 2026-12-09 the tonic was guessed,
one a phrase between two fermatas, from how long each note was heard (Krumhansl and
Schmuckler's way): right for 8 phrases in 10, mostly a fifth off for the rest, and no
help where the key changed inside the phrase, as in nearly half. A voice's line is kept
where it was sung, the bass low and the soprano high (`MIDDLE`), where a song of Essen's
is only so far over its tonic, and a session that is a bass line is dealt the bass's lines
only. Its phrases are long beside a song's (a fifth of the lower voices' ten notes or
more), so one longer than a session wants is cut in two (`cut`), which no song of
Essen's is.
"""

import functools
import re

from . import store

SOURCES = {"essen": "https://github.com/ccarh/essen-folksong-collection",
           "bach": "https://github.com/craigsapp/bach-370-chorales",
           "when-in-rome": "https://github.com/MarkGotham/When-in-Rome"}      # no songs: the chorales' analyses (ANALYSES)

PITCH_CLASS = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)
KEY = re.compile(r"\*([A-Ga-g])([#\-]*):")
NOTE = re.compile(r"[a-gA-G]+")
LENGTH = re.compile(r"(\d+)(\.*)")
METRE = re.compile(r"Time [Ss]ignature:\s*(\d+)/(\d+)")       # of an analysis (RomanText), as are the next three
BAR = re.compile(r"m(\d+)\s+(.*)")
BEAT = re.compile(r"b[\d.]+")
KEY_SAID = re.compile(r"[A-Ga-g][#b\-]*:")
VOICES = ("bass", "tenor", "alto", "soprano")      # a chorale's columns, left to right, in every file
ANALYSES = "when-in-rome/Corpus/Early_Choral/Bach,_Johann_Sebastian/Chorales"      # under data/corpora: a folder a chorale, by its number
ROOTS = {"I": 0, "i": 0, "V": 7, "V7": 7}      # the chords whose bass note the numeral alone says, as semitones over the tonic
SITS = 0.75                    # an analysis sits on its chorale when this share of its ROOTS chords are over that bass note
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


def analysis(text):
    """A chorale's chords as its analyst wrote them (RomanText: `m3 b2 D: V6 b3 I`), each as
    (bar, quarter notes into it, the tonic of the key it is heard in, 0 to 11, the numeral),
    in the order written. A bar said a second way (`m11var1`) is not read."""
    out, tonic, beat = [], None, 1.0
    for line in text.splitlines():
        metre = METRE.match(line)
        if metre:      # a beat is a quarter, or what the metre counts in: a half in 3/2, three eighths in 9/8
            count, of = int(metre[1]), int(metre[2])
            beat = 1.5 if of == 8 and count > 3 and count % 3 == 0 else 4 / of
        bar = BAR.match(line)
        at = 0.0
        for word in bar[2].split() if bar else ():
            if BEAT.fullmatch(word):
                at = (float(word[1:]) - 1) * beat
            elif KEY_SAID.fullmatch(word):
                tonic = (PITCH_CLASS[word[0].lower()] + word.count("#") - word[1:].count("b") - word.count("-")) % 12
            elif "|" not in word and tonic is not None:
                out.append((int(bar[1]), at, tonic, word))
    return out


def rows(text):
    """A chorale's lines of notes, each as (bar, quarter notes into it, the voices' tokens):
    the bar the last numbered barline said (a repeat sign inside a bar starts none), and
    the notes before the first are bar 0, as far into it as a whole bar less them is long."""
    out, ends, bar, start, now, whole, numbered = [], None, 0, 0.0, 0.0, 4.0, False
    for line in text.splitlines():
        voices = line.split("\t")
        if line.startswith("*M") and "/" in voices[0] and voices[0][2].isdigit():
            count, of = voices[0][2:].split("/")
            whole = int(count) * 4 / int(of)
        elif line.startswith("=") and re.match(r"=+\d", line):
            if not numbered:
                out = [(0, whole - now + into, v) for _, into, v in out]
            bar, start, numbered = int(re.search(r"\d+", line)[0]), now, True
        elif line and line[0] not in "!*=":
            ends = ends or [0.0] * len(voices)
            for i, cell in enumerate(voices):
                for token in cell.split(" "):
                    if "q" not in token and (midi(token) is not None or "r" in token):
                        ends[i] = now + beats(token)
            out.append((bar, now - start, voices))
            now = min([e for e in ends if e > now + 1e-9], default=now)
    return out


def chorale(text, chords):
    """A chorale's phrases, voice after voice, each as (notes, how many beats each lasts, the voice): a
    voice's notes as semitones over the tonic of the key its analyst hears them in (`chords`,
    as `analysis` reads them; a note is in the key of the last chord at or before it), in
    the octave from MIDDLE up: so a bass line's notes are mostly under 0 and a soprano's over
    it, and played over a middle tonic each is within half an octave of where it was sung.
    A phrase ends at a fermata of the soprano's and where the key changes, so each is in one
    key. Nothing when the analysis does not sit on these notes (SITS): its bars are then
    counted another way, and its keys would fall on the wrong notes."""
    lines = rows(text)
    if not lines or not chords:
        return []
    said = sorted(((bar, into), tonic) for bar, into, tonic, _ in chords)
    bass, sounding = {}, None
    for bar, into, voices in lines:
        token = voices[0].split(" ")[-1]
        sounding = None if "r" in token else midi(token) % 12 if midi(token) is not None else sounding
        bass[bar, round(into, 3)] = sounding
    plain = [(bass.get((bar, round(into, 3))), (tonic + ROOTS[numeral]) % 12) for bar, into, tonic, numeral in chords if numeral in ROOTS]
    if not plain or sum(a == b for a, b in plain) < SITS * len(plain):
        return []
    tonics, parts, at, new = [], [], 0, True      # the key of each line, and which phrase it is of
    for bar, into, voices in lines:
        while at + 1 < len(said) and said[at + 1][0] <= (bar, into + 1e-9):
            at += 1
        new = new or said[at][1] != tonics[-1]
        parts.append((parts[-1] if parts else -1) + new)
        tonics.append(said[at][1])
        new = ";" in voices[-1]
    out = []
    for column in range(len(lines[0][2])):
        phrases = {}
        for (_, _, voices), tonic, part in zip(lines, tonics, parts):
            token = voices[column].split(" ")[-1]
            notes, lasts, _ = phrases.setdefault(part, ([], [], tonic))
            if midi(token) is not None and "r" not in token and "q" not in token:
                if held(token):
                    lasts[-1:] = [l + beats(token) for l in lasts[-1:]]
                else:
                    notes.append(midi(token))
                    lasts.append(beats(token))
        out += [([n - (MIDDLE + (tonic - MIDDLE) % 12) for n in notes], lasts, VOICES[column]) for notes, lasts, tonic in phrases.values() if notes]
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
    def read(file):
        text = file.read_text(errors="replace")
        return chorale(text, heard(file)) if "**kern\t" in text else song(text)
    return [p for file in files for p in read(file) or []]


def heard(file):
    """The analysis of the chorale in the file (`chor012.krn`: chorale 12's), none where there
    is none of that number, or a SystemExit saying how to get them all."""
    folder = root() / ANALYSES
    if not folder.is_dir():
        at = root() / "when-in-rome"
        raise SystemExit(f"--tunes bach: the chorales' keys are read from their analyses, and there are none under {folder}. They are had by\n"
                         f"  git clone --depth 1 --filter=blob:none --sparse {SOURCES['when-in-rome']} {at} && "
                         f"git -C {at} sparse-checkout set '{ANALYSES.split('/', 1)[1]}'")
    number = re.search(r"\d+", file.stem)
    written = folder / f"{int(number[0]):03}" / "analysis.txt" if number else None
    return analysis(written.read_text(errors="replace")) if written and written.is_file() else []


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
