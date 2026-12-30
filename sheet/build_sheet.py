"""The progressions of `cordelia changes` on one printed page, to play at a piano: python3 sheet/build_sheet.py

Every note is read from changes.LOOPS and engraved by LilyPond (brew install lilypond); nothing is written by hand,
so the sheet is rebuilt when the table changes. Out, in sheet/build/: changes-letter.pdf, two staves in C as Luegers'
pages have them, and changes-letter-one.pdf, one staff in G with a larger staff (LAYOUTS), and the .ly each was engraved
from. As it engraves, LilyPond says every notehead it draws, and those are checked against LOOPS.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from cordelia.modes import changes  # noqa: E402

# What is not gone below to make it fit: the staff's height, and the type of the numerals and the names.
MIN_STAFF_MM, MIN_TEXT_PT = 6.0, 9.0
# A sheet's file name ends in its layout's. staff: mm, the height of a staff's five lines; roman, name, number: pt, the
# numerals over the chords, a progression's name, its number before the name.
# "": two staves in C, as Luegers' pages have them.
# "-one": one staff. The lowest note of a chord is its bass, to play as low as one likes: where the right hand's lowest
# note has the bass note's name nothing is added (79 chords), and where it has not the bass note is put under the chord,
# in the octave next below, a note like the others (105; none is a second from the note above it). A fifth up, in G with its
# sharp at the clef: in C 265 of the notes are on ledger lines, in G 61.
LAYOUTS = {"": dict(grand=True, staff=6.0, roman=9.5, name=9.0, number=8.0, systems=6, key="C", up=(0, 0), sharps=""),
           "-one": dict(grand=False, staff=7.0, roman=11.0, name=10.0, number=9.0, systems=7, key="G", up=(4, 7), sharps="F")}
MARGIN_MM = 7.0         # of white on every side
BRACE_MM = 2.0          # the brace is drawn left of where the staves begin
NAME_FONT = "Avenir Next Condensed"      # macOS has it; a narrow one, or the names and not the chords say how wide a progression is
STAFF_TO_STAFF = 8.5    # staff spaces from the treble staff's middle line to the bass staff's: the same in every system, and room for 34's F3 under three ledger lines
PAPERS = {"letter": (279.4, 215.9)}      # mm, on its side; carta, what is printed on in Colombia (A4, 297 by 210, fitted too)
LILYPONDS = ("lilypond", "/opt/homebrew/bin/lilypond", "/usr/local/bin/lilypond")

LETTERS = "CDEFGAB"
SEMITONES = (0, 2, 4, 5, 7, 9, 11)
SIGNS = {"b": -1, "": 0, "#": 1}
NOTE = re.compile(r"(\()?([A-G])([b#]?)(\d)\)?")
PLAIN, OPTIONAL, BASS = 0, 1, 2      # what a note is: one of the chord's; one that may be left out, a gray notehead, the others' shape and size (in parentheses it ran into the note a second above; a small one and a black one looked odd); the bass note put under the right hand's chord


def parsed(notes):
    """`G2 | B3 D4 (F4) G4` -> the bass note and the right hand's, each (letter, sign, octave, what it is)."""
    bass, _, right = notes.partition("|")
    read = lambda text: [(m[2], m[3], int(m[4]), OPTIONAL if m[1] else PLAIN) for m in map(NOTE.fullmatch, text.split())]
    return read(bass), read(right)


def height(note):
    """Where a note is on a staff, in steps."""
    return note[2] * 7 + LETTERS.index(note[0])


def midi(note):
    return 12 * (note[2] + 1) + SEMITONES[LETTERS.index(note[0])] + SIGNS[note[1]]


def moved(note, up):
    """A note `up` higher, (steps, semitones): a fifth is (4, 7)."""
    at = LETTERS.index(note[0]) + up[0]
    there = (LETTERS[at % 7], "", note[2] + at // 7, note[3])
    sign = {v: k for k, v in SIGNS.items()}[midi(note) + up[1] - midi(there)]
    return (there[0], sign, there[2], note[3])


def chords(number, layout=""):
    """A loop's chords as a layout draws them, each {staff: its notes}."""
    size, out = LAYOUTS[layout], []
    for _, notes in changes.LOOPS[number][3]:
        (bass,), right = parsed(notes)
        if size["grand"]:
            out.append({"down": [bass], "up": right})
            continue
        low = min(right, key=height)
        under = []
        if (bass[0], bass[1]) != (low[0], low[1]):
            octave = max(o for o in range(low[2] - 1, low[2] + 1) if height((bass[0], "", o)) < height(low))
            under = [(bass[0], bass[1], octave, BASS)]
        out.append({"up": [moved(n, size["up"]) for n in under + right]})
    return out


def restored(number, layout):
    """The notes of a loop that get a sign they would not have, (chord, letter, octave): a natural in C, or what the
    key has at the clef, where the last chord before to have that letter had it otherwise. A note the key has not is
    given its sign every time it is written."""
    out, last, sharps = set(), {}, LAYOUTS[layout]["sharps"]
    for i, staves in enumerate(chords(number, layout)):
        notes = [n for staff in staves.values() for n in staff]
        for letter, sign, octave, _ in notes:
            if sign == ("#" if letter in sharps else "") and last.get(letter, sign) != sign:
                out.add((i, letter, octave))
        last.update({letter: sign for letter, sign, _, _ in notes})
    return out


TWEAKS = {PLAIN: "", OPTIONAL: "\\tweak color #(rgb-color 0.55 0.55 0.55) ", BASS: ""}


def pitch(letter, sign, octave, kind, forced):
    marks = "'" * (octave - 3) if octave >= 3 else "," * (3 - octave)
    return TWEAKS[kind] + letter.lower() + {"": "", "b": "es", "#": "is"}[sign] + marks + ("!" if forced else "")


def chord(notes, i, forced):
    return "<" + " ".join(pitch(l, s, o, kind, (i, l, o) in forced) for l, s, o, kind in notes) + ">1"


def quoted(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def numerals(number):
    """changes.romans, a seventh that is optional in parentheses as its notehead is: V(7)."""
    plain = changes.LOOPS[number][1].split("-")
    return [p + "(" + r[len(p):] + ")" if r != p and r.startswith(p) else r for r, p in zip(changes.romans(number), plain)]


def source(paper, layout):
    size = LAYOUTS[layout]
    grand = size["grand"]
    up, down, romans, names = [], [], [], []
    font = lambda weight, pt, text: f'\\override #\'(font-name . "{NAME_FONT}, {weight}") \\abs-fontsize #{pt} {quoted(text)}'
    for number in changes.LOOPS:
        forced, cs = restored(number, layout), chords(number, layout)
        up.append(" ".join(chord(c["up"], i, forced) for i, c in enumerate(cs)) + ' \\bar "||"')
        down.append(" ".join(chord(c.get("down", []), i, forced) for i, c in enumerate(cs)) + ' \\bar "||"')
        romans.append(" ".join(f"\\markup \\pad-x #0.25 \\abs-fontsize #{size['roman']} {quoted(r)}1" for r in numerals(number)))
        called, _, heard = changes.title(number).partition(" (")
        name = (f"\\markup \\concat {{ {font('Medium', size['number'], str(number))} \\hspace #0.7 {font('Semi-Bold', size['name'], called)}"
                + (f" \\hspace #0.5 {font('Medium', size['name'], '(' + heard)}" if heard else "") + " \\hspace #1.2 }1")
        names.append(name + " \\skip1" * (len(cs) - 1))
    join = lambda parts: "\n    ".join(parts)
    line = f"cordelia changes: its {len(changes.LOOPS)} progressions, in {size['key']}. A gray note is optional, and so is the (7) it adds to the numeral."
    if not grand:
        line += " The lowest note of a chord is its bass."
    staves = f"""\\new PianoStaff <<
  \\new Staff = "up" {{ \\cadenzaOn \\accidentalStyle forget
    {join(up)}
  }}
  \\new Staff = "down" {{ \\clef bass \\cadenzaOn \\accidentalStyle forget
    {join(down)}
  }}
  >>""" if grand else f"""\\new Staff = "up" {{ \\key {size['key'].lower()} \\major \\cadenzaOn \\accidentalStyle forget
    {join(up)}
  }}"""
    return f"""\\version "2.26.0"
#(set-global-staff-size {size['staff'] / 25.4 * 72.27:.3f})

#(define (said context)
  (make-engraver
    (listeners
      ((note-event engraver event)
        (let ((p (ly:event-property event 'pitch)))
          (format (current-error-port) "NOTE ~a ~a ~a ~a ~a ~a\\n"
            (ly:context-id context) (ly:moment-main (ly:context-current-moment context))
            (ly:pitch-notename p) (ly:pitch-alteration p) (ly:pitch-octave p)
            (let ((tweaks (ly:event-property event 'tweaks '()))) (cond ((assq 'color tweaks) 1) (else 0)))))))))

\\paper {{
  paper-width = {PAPERS[paper][0]}\\mm
  paper-height = {PAPERS[paper][1]}\\mm
  top-margin = {MARGIN_MM}\\mm
  bottom-margin = {MARGIN_MM}\\mm
  left-margin = {MARGIN_MM + BRACE_MM * grand}\\mm
  right-margin = {MARGIN_MM}\\mm
  indent = 0
  page-count = 1
  system-count = {size['systems']}
  ragged-bottom = ##f
  ragged-last-bottom = ##f
  ragged-last = ##f
  print-page-number = ##f
  markup-system-spacing = #'((basic-distance . 0) (minimum-distance . 0) (padding . 1.2) (stretchability . 0))
  system-system-spacing = #'((basic-distance . 0) (minimum-distance . 0) (padding . 0.8) (stretchability . 10))
}}
\\header {{ tagline = ##f }}

\\markup \\abs-fontsize #7 {quoted(line)}

\\score {{
  <<
  \\new Lyrics \\with {{ \\override LyricText.self-alignment-X = #LEFT }} \\lyricmode {{
    {join(names)}
  }}
  \\new Lyrics \\lyricmode {{
    {join(romans)}
  }}
  {staves}
  >>
  \\layout {{
    \\context {{ \\Score \\remove Bar_number_engraver }}
    \\context {{ \\PianoStaff \\override StaffGrouper.staff-staff-spacing = #'((basic-distance . {STAFF_TO_STAFF}) (minimum-distance . {STAFF_TO_STAFF}) (padding . 0.5) (stretchability . 0)) }}
    \\context {{ \\Staff \\remove Time_signature_engraver \\consists #said }}
    \\context {{ \\Lyrics
      \\override VerticalAxisGroup.nonstaff-relatedstaff-spacing = #'((basic-distance . 0) (minimum-distance . 0) (padding . 0.7) (stretchability . 0))
      \\override VerticalAxisGroup.nonstaff-nonstaff-spacing = #'((basic-distance . 0) (minimum-distance . 0) (padding . 0.5) (stretchability . 0))
    }}
  }}
}}
"""


def expected(layout):
    """Every note a layout has, as LilyPond says a notehead: (staff, the chord's place on the page, step, alteration, octave, what it is).
    In the layout of two staves these are LOOPS' own; in the other the same a fifth up, which is checked here, less the bass notes left out."""
    out, at, size = [], 0, LAYOUTS[layout]
    for number in changes.LOOPS:
        for (_, notes), staves in zip(changes.LOOPS[number][3], chords(number, layout)):
            (bass,), right = parsed(notes)
            drawn = [n for staff in staves.values() for n in staff]
            assert sorted(midi(n) for n in drawn if n[3] != BASS) == sorted(midi(n) + size["up"][1] for n in (right if not size["grand"] else [bass] + right))
            assert size["grand"] or (midi(min(drawn, key=height)) - midi(bass) - size["up"][1]) % 12 == 0, "the lowest note is not the bass"
            for staff, ns in staves.items():
                out += [(staff, at, LETTERS.index(l), {"": "0", "b": "-1/2", "#": "1/2"}[s], o - 4, int(kind == OPTIONAL)) for l, s, o, kind in ns]
            at += 1
    return out, at


def lilypond():
    for candidate in (os.environ.get("LILYPOND"), *LILYPONDS):
        if candidate and shutil.which(candidate):
            return shutil.which(candidate)
    raise SystemExit("no lilypond: brew install lilypond (or LILYPOND=/path/to/lilypond)")


def main():
    build = HERE / "build"
    build.mkdir(exist_ok=True)
    for layout, size in LAYOUTS.items():
        assert size["staff"] >= MIN_STAFF_MM and min(size["roman"], size["name"]) >= MIN_TEXT_PT, "under the sizes that are read from the piano's stand"
        want, count = expected(layout)
        for paper in PAPERS:
            ly = build / f"changes-{paper}{layout}.ly"
            ly.write_text(source(paper, layout))
            run = subprocess.run([lilypond(), "-o", str(ly.with_suffix("")), str(ly)], capture_output=True, text=True)
            drawn = [(s, int(at), int(step), alt, int(octave), int(opt))
                     for s, at, step, alt, octave, opt in re.findall(r"^NOTE (\S+) (\S+) (\S+) (\S+) (\S+) (\S+)$", run.stderr, re.M)]
            rest = "\n".join(l for l in run.stderr.splitlines() if not l.startswith("NOTE"))
            if run.returncode:
                raise SystemExit(rest)
            assert sorted(drawn) == sorted(want), f"{ly.name}: the notes drawn are not those of LOOPS"
            pages = len(re.findall(rb"/Type\s*/Page\b", ly.with_suffix(".pdf").read_bytes()))
            assert pages == 1, f"{ly.name}: {pages} pages"
            # LilyPond guesses two pages before it lays one out, and says so; that it then had to squeeze the page is another matter
            warnings = [l for l in rest.splitlines() if "warning" in l and "too few pages" not in l]
            assert not any("over-full" in w or "compress" in w or "line breaking" in w for w in warnings), "\n".join(warnings)
            print(f"{ly.with_suffix('.pdf').relative_to(HERE.parent)}: {len(changes.LOOPS)} progressions, {count} chords, {len(drawn)} notes drawn, all as LOOPS has them"
                  + ("" if size["grand"] else " a fifth up, with the bass notes put under their chords") + f"; 1 page on its side, {size['systems']} systems, staff {size['staff']} mm, "
                  f"numerals {size['roman']} pt, names {size['name']} pt" + "".join("\n  " + w for w in warnings))


if __name__ == "__main__":
    main()
