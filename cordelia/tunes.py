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
(the bass's and the inner voices' with the soprano's, one bag), a phrase is a line of the
hymn, from one fermata of the soprano's to the next, and its tonic is that of the key its
first strong beat is heard in, as its analyst wrote it (`analysis`), since a chorale
leaves its key and comes back: read against the chorale's key, a line in the dominant
would be a tune full of #4. The analyses are a second folder, `when-in-rome` (ANALYSES):
Tymoczko's and his colleagues', a file a chorale, written against these very files, chord
by chord with its bar and beat and the key said wherever it changes. Nearly half the
lines change key on the way to their fermata, and are read as if they did not: over one
drone a tune has one tonic, and where a listener gives up the old one is not written
anywhere. A chorale whose analysis counts its
bars another way is left out (SITS; 9 of the 370). Until 2026-12-09 the tonic was guessed,
one a line, from how long each note was heard (Krumhansl and
Schmuckler's way): right for 8 lines in 10, mostly a fifth off for the rest. A voice's line is kept
where it was sung, the bass low and the soprano high (`MIDDLE`), where a song of Essen's
is only so far over its tonic, and a session that is a bass line is dealt the bass's lines
only. Its phrases are long beside a song's (a fifth of the lower voices' ten notes or
more), so where a song's phrase is dealt whole or not at all, of a chorale's every run of
notes from strong beat to strong beat is a melody too (`pieces`).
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


def spans(text):
    """A chorale's chords as its analyst wrote them, in spans: each (whether its key is a minor one, the numerals in
    the order written), a span ending where the key changes, at a fermata (`||`) and where bars are not written out
    (`m5-6 = m1-2`), so two chords next to each other in one were heard one after the other in one key and one
    line of the hymn. A bar said a second way (`m11var1`) is not read. For the progressions drill (since 2026-12-22)."""
    out, minor, span = [], None, []
    for line in text.splitlines():
        bar = BAR.match(line)
        if not bar and re.match(r"m\d", line) and "var" not in line.split()[0]:
            out, span = out + [(minor, span)], []
        for word in bar[2].split() if bar else ():
            if KEY_SAID.fullmatch(word) or "|" in word:
                out, span = out + [(minor, span)], []
                minor = word[0].islower() if KEY_SAID.fullmatch(word) else minor
            elif not BEAT.fullmatch(word) and minor is not None:
                span.append(word)
    return [(low, words) for low, words in out + [(minor, span)] if words]


@functools.lru_cache
def analysed(flag="--from bach"):
    """Every analysed chorale's spans of chords (`spans`), as (the chorale's number, its spans), or a SystemExit saying how to get the analyses."""
    return [(folder.name, spans((folder / "analysis.txt").read_text(errors="replace")))
            for folder in sorted(analyses(flag).iterdir()) if (folder / "analysis.txt").is_file()]


def analyses(flag):
    """The folder of the chorales' analyses, or a SystemExit saying how to get them, for the flag that needs them."""
    folder = root() / ANALYSES
    if not folder.is_dir():
        at = root() / "when-in-rome"
        raise SystemExit(f"{flag}: the chorales' chords and keys are read from their analyses, and there are none under {folder}. They are had by\n"
                         f"  git clone --depth 1 --filter=blob:none --sparse {SOURCES['when-in-rome']} {at} && "
                         f"git -C {at} sparse-checkout set '{ANALYSES.split('/', 1)[1]}'")
    return folder


def rows(text):
    """A chorale's lines of notes, each as (bar, quarter notes into it, the voices' tokens,
    whether it is on a strong beat): the bar the last numbered barline said (a repeat sign
    inside a bar starts none), and the notes before the first are bar 0, as far into it as
    a whole bar less them is long. The strong beats are a bar's first, and of a bar of four
    quarters the third."""
    strong = lambda into, whole: abs(into) < 1e-6 or whole == 4 and abs(into - 2) < 1e-6
    out, ends, bar, start, now, whole, numbered = [], None, 0, 0.0, 0.0, 4.0, False
    for line in text.splitlines():
        voices = line.split("\t")
        if line.startswith("*M") and "/" in voices[0] and voices[0][2].isdigit():
            count, of = voices[0][2:].split("/")
            whole = int(count) * 4 / int(of)
        elif line.startswith("=") and re.match(r"=+\d", line):
            if not numbered:
                out = [(0, whole - now + into, v, strong(whole - now + into, whole)) for _, into, v, _ in out]
            bar, start, numbered = int(re.search(r"\d+", line)[0]), now, True
        elif line and line[0] not in "!*=":
            ends = ends or [0.0] * len(voices)
            for i, cell in enumerate(voices):
                for token in cell.split(" "):
                    if "q" not in token and (midi(token) is not None or "r" in token):
                        ends[i] = now + beats(token)
            out.append((bar, now - start, voices, strong(now - start, whole)))
            now = min([e for e in ends if e > now + 1e-9], default=now)
    return out


def chorale(text, chords):
    """A chorale's phrases, voice after voice, each as (notes, where a run of them may start
    and where end, a list each of a yes or no a note, the voice). A phrase is a line of the
    hymn, from one fermata of the soprano's to the next, and its notes are semitones over
    one tonic: that of the key its analyst hears its first strong beat in (`chords`, as
    `analysis` reads them; a note is in the key of the last chord at or before it, and the
    beat or so before the bar that most lines start with is often still in the key the line
    before ended in). A line that leaves that key, as nearly half do, is heard as not
    leaving it: one that goes from E to B is a tune in E that ends on its 5, by way of a #4.
    The tonic is in the octave from MIDDLE up: so a bass line's notes are mostly under 0 and
    a soprano's over it, and played over a middle tonic each is within half an octave of
    where it was sung. A run starts on the phrase's first note or one that starts on a
    strong beat (`rows`), and ends on its last or one on a strong beat. Nothing when the
    analysis does not sit on these notes (SITS): its bars are then counted another way, and
    its keys would fall on the wrong notes."""
    lines = rows(text)
    if not lines or not chords:
        return []
    said = sorted(((bar, into), tonic) for bar, into, tonic, _ in chords)
    bass, sounding = {}, None
    for bar, into, voices, _ in lines:
        token = voices[0].split(" ")[-1]
        sounding = None if "r" in token else midi(token) % 12 if midi(token) is not None else sounding
        bass[bar, round(into, 3)] = sounding
    plain = [(bass.get((bar, round(into, 3))), (tonic + ROOTS[numeral]) % 12) for bar, into, tonic, numeral in chords if numeral in ROOTS]
    if not plain or sum(a == b for a, b in plain) < SITS * len(plain):
        return []
    tonics, parts, at, new = [], [], 0, True      # each phrase's tonic, None until its first strong beat, and which phrase each line is of
    for bar, into, voices, strong in lines:
        while at + 1 < len(said) and said[at + 1][0] <= (bar, into + 1e-9):
            at += 1
        tonics += [None] if new else []
        if tonics[-1] is None and (strong or ";" in voices[-1]):
            tonics[-1] = said[at][1]
        parts.append(len(tonics) - 1)
        new = ";" in voices[-1]
    tonics[-1] = said[at][1] if tonics[-1] is None else tonics[-1]
    out = []
    for column in range(len(lines[0][2])):
        phrases = {}
        for (_, _, voices, strong), part in zip(lines, parts):
            token = voices[column].split(" ")[-1]
            if note(token) is not None:
                notes, strongs = phrases.setdefault(part, ([], []))
                notes.append(midi(token))
                strongs.append(strong)
        for part, (notes, strongs) in phrases.items():
            low = MIDDLE + (tonics[part] - MIDDLE) % 12
            out.append(([n - low for n in notes], ([True] + strongs[1:], strongs[:-1] + [True]), VOICES[column]))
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
    return [([n - tonic for n in p], None, None) for p in phrases]      # a song's phrase is dealt whole or not at all


@functools.lru_cache
def phrases(corpus):
    """Every phrase of every song of the corpus, as (notes, where a run of them may start and
    where end, the voice whose line it is; a song's phrase, which is dealt whole and is
    nobody's line, None for both),
    or a SystemExit saying how to get it. A corpus named with a voice after it (`bach-soprano`)
    is that voice's lines of it only."""
    name, _, voice = corpus.rpartition("-")
    if name and voice in VOICES:
        return [p for p in phrases(name) if p[2] == voice]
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
    folder = analyses("--tunes bach")
    number = re.search(r"\d+", file.stem)
    written = folder / f"{int(number[0]):03}" / "analysis.txt" if number else None
    return analysis(written.read_text(errors="replace")) if written and written.is_file() else []


def pieces(corpus, shortest, longest):
    """The melodies of `shortest` to `longest` notes, as often as the songs have them, each as
    (notes, the voice whose line it is, as the chorales' are, over a middle tonic; else None):
    a song's phrases that are so long, whole, and of a chorale's phrase every run of so many
    notes from a place it may start to one it may end (`chorale`), the whole phrase one of
    them. Until 2026-12-09 a chorale's phrase was dealt whole, a longer one cut in two after
    its longest held note, and a part still too long again."""
    return [(tuple(notes[i:j + 1]), voice) for notes, places, voice in phrases(corpus)
            for i in range(len(notes)) if not places or places[0][i]
            for j in (range(i + shortest - 1, min(i + longest, len(notes))) if places else [len(notes) - 1] if i == 0 and shortest <= len(notes) <= longest else [])
            if not places or places[1][j]]
