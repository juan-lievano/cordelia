"""The progressions of `cordelia changes` on one printed page, to play at a piano: python3 sheet/build_sheet.py

Every note is read from changes.LOOPS and engraved by LilyPond (brew install lilypond); nothing is written by hand,
so the sheet is rebuilt when the table changes. Out: sheet/build/changes-a4.pdf and changes-letter.pdf, and the
.ly each was engraved from. As it engraves, LilyPond says every notehead it draws, and those are checked against LOOPS.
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
STAFF_MM = 6.0          # the height of a staff's five lines
ROMAN_PT = 9.5          # the numerals over the chords
NAME_PT = 9.0           # a progression's name
NUMBER_PT = 8.0         # its number, before the name
OPTIONAL_SIZE = -3      # a notehead that is optional, in LilyPond's steps: 0.7 of the others (in parentheses it ran into the note a second above)
MARGIN_MM = 7.0         # of white on every side
BRACE_MM = 2.0          # the brace is drawn left of where the staves begin
SYSTEMS = 6             # on the page, which is on its side: six long systems have more height each than nine across a standing page
NAME_FONT = "Avenir Next Condensed"      # macOS has it; a narrow one, or the names and not the chords say how wide a progression is
STAFF_TO_STAFF = 8.5    # staff spaces from the treble staff's middle line to the bass staff's: the same in every system, and room for 34's F3 under three ledger lines
PAPERS = {"a4": (297.0, 210.0), "letter": (279.4, 215.9)}      # mm, on its side
LILYPONDS = ("lilypond", "/opt/homebrew/bin/lilypond", "/usr/local/bin/lilypond")

STEPS = "cdefgab"
NOTE = re.compile(r"(\()?([A-G])([b#]?)(\d)\)?")


def parsed(notes):
    """`G2 | B3 D4 (F4) G4` -> the bass note and the right hand's, each (letter, sign, octave, whether optional)."""
    bass, _, right = notes.partition("|")
    read = lambda text: [(m[2], m[3], int(m[4]), bool(m[1])) for m in map(NOTE.fullmatch, text.split())]
    return read(bass), read(right)


def chords(number):
    return [parsed(notes) for _, notes in changes.LOOPS[number][3]]


def naturals(number):
    """The notes of a loop that get a natural sign, (chord, letter, octave): the last chord before to have that letter
    had it flat or sharp. Nothing else is added to what LOOPS has; a flat or a sharp is written on every note it is on."""
    out, last = set(), {}
    for i, (bass, right) in enumerate(chords(number)):
        for letter, sign, octave, _ in bass + right:
            if not sign and last.get(letter):
                out.add((i, letter, octave))
        last.update({letter: sign for letter, sign, _, _ in bass + right})
    return out


def pitch(letter, sign, octave, natural=False, optional=False):
    marks = "'" * (octave - 3) if octave >= 3 else "," * (3 - octave)
    return (f"\\tweak font-size #{OPTIONAL_SIZE} " if optional else "") + letter.lower() + {"": "", "b": "es", "#": "is"}[sign] + marks + ("!" if natural else "")


def chord(notes, i, forced):
    return "<" + " ".join(pitch(l, s, o, (i, l, o) in forced, opt) for l, s, o, opt in notes) + ">1"


def quoted(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def numerals(number):
    """changes.romans, a seventh that is optional in parentheses as its notehead is: V(7)."""
    plain = changes.LOOPS[number][1].split("-")
    return [p + "(" + r[len(p):] + ")" if r != p and r.startswith(p) else r for r, p in zip(changes.romans(number), plain)]


def source(paper, systems=SYSTEMS):
    up, down, romans, names = [], [], [], []
    for number in changes.LOOPS:
        forced, cs = naturals(number), chords(number)
        up.append(" ".join(chord(right, i, forced) for i, (_, right) in enumerate(cs)) + ' \\bar "||"')
        down.append(" ".join(chord(bass, i, forced) for i, (bass, _) in enumerate(cs)) + ' \\bar "||"')
        romans.append(" ".join(f"\\markup \\pad-x #0.25 \\abs-fontsize #{ROMAN_PT} {quoted(r)}1" for r in numerals(number)))
        called, _, heard = changes.title(number).partition(" (")
        font = lambda weight, pt, text: f'\\override #\'(font-name . "{NAME_FONT}, {weight}") \\abs-fontsize #{pt} {quoted(text)}'
        name = (f"\\markup \\concat {{ {font('Medium', NUMBER_PT, str(number))} \\hspace #0.7 {font('Semi-Bold', NAME_PT, called)}"
                + (f" \\hspace #0.5 {font('Medium', NAME_PT, '(' + heard)}" if heard else "") + " \\hspace #1.2 }1")
        names.append(name + " \\skip1" * (len(cs) - 1))
    line = f"cordelia changes: its {len(changes.LOOPS)} progressions, in C, by their numbers. A small note is optional, and so is the seventh it adds to the numeral, which is in parentheses."
    join = lambda parts: "\n    ".join(parts)
    return f"""\\version "2.26.0"
#(set-global-staff-size {STAFF_MM / 25.4 * 72.27:.3f})

#(define (said context)
  (make-engraver
    (listeners
      ((note-event engraver event)
        (let ((p (ly:event-property event 'pitch)))
          (format (current-error-port) "NOTE ~a ~a ~a ~a ~a ~a\\n"
            (ly:context-id context) (ly:moment-main (ly:context-current-moment context))
            (ly:pitch-notename p) (ly:pitch-alteration p) (ly:pitch-octave p)
            (if (assq 'font-size (ly:event-property event 'tweaks '())) 1 0)))))))

\\paper {{
  paper-width = {PAPERS[paper][0]}\\mm
  paper-height = {PAPERS[paper][1]}\\mm
  top-margin = {MARGIN_MM}\\mm
  bottom-margin = {MARGIN_MM}\\mm
  left-margin = {MARGIN_MM + BRACE_MM}\\mm
  right-margin = {MARGIN_MM}\\mm
  indent = 0
  page-count = 1
  system-count = {systems}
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
  \\new PianoStaff <<
  \\new Staff = "up" {{ \\cadenzaOn \\accidentalStyle forget
    {join(up)}
  }}
  \\new Staff = "down" {{ \\clef bass \\cadenzaOn \\accidentalStyle forget
    {join(down)}
  }}
  >>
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


def expected():
    """Every note LOOPS has, as LilyPond says a notehead: (staff, the chord's place on the page, step, alteration, octave, optional)."""
    out, at = [], 0
    for number in changes.LOOPS:
        for bass, right in chords(number):
            for staff, notes in (("down", bass), ("up", right)):
                out += [(staff, at, STEPS.index(l.lower()), {"": "0", "b": "-1/2", "#": "1/2"}[s], o - 4, int(opt)) for l, s, o, opt in notes]
            at += 1
    return out, at


def lilypond():
    for candidate in (os.environ.get("LILYPOND"), *LILYPONDS):
        if candidate and shutil.which(candidate):
            return shutil.which(candidate)
    raise SystemExit("no lilypond: brew install lilypond (or LILYPOND=/path/to/lilypond)")


def main():
    assert STAFF_MM >= MIN_STAFF_MM and min(ROMAN_PT, NAME_PT) >= MIN_TEXT_PT, "under the sizes that are read from the piano's stand"
    build = HERE / "build"
    build.mkdir(exist_ok=True)
    want, count = expected()
    for name in PAPERS:
        ly = build / f"changes-{name}.ly"
        ly.write_text(source(name))
        run = subprocess.run([lilypond(), "-o", str(ly.with_suffix("")), str(ly)], capture_output=True, text=True)
        drawn = [(s, int(at), int(step), alt, int(octave), int(opt))
                 for s, at, step, alt, octave, opt in re.findall(r"^NOTE (\S+) (\S+) (\S+) (\S+) (\S+) (\S+)$", run.stderr, re.M)]
        rest = "\n".join(l for l in run.stderr.splitlines() if not l.startswith("NOTE"))
        if run.returncode:
            raise SystemExit(rest)
        assert sorted(drawn) == sorted(want), f"{name}: the notes drawn are not those of LOOPS"
        pages = len(re.findall(rb"/Type\s*/Page\b", ly.with_suffix(".pdf").read_bytes()))
        assert pages == 1, f"{name}: {pages} pages"
        # LilyPond guesses two pages before it lays one out, and says so; that it then had to squeeze the page is another matter
        warnings = [l for l in rest.splitlines() if "warning" in l and "too few pages" not in l]
        assert not any("over-full" in w or "compress" in w or "line breaking" in w for w in warnings), "\n".join(warnings)
        print(f"{ly.with_suffix('.pdf').relative_to(HERE.parent)}: {len(changes.LOOPS)} progressions, {count} chords, {len(drawn)} notes drawn, all as LOOPS has them; "
              f"1 page on its side, {SYSTEMS} systems, staff {STAFF_MM} mm, numerals {ROMAN_PT} pt, names {NAME_PT} pt" + "".join("\n  " + w for w in warnings))


if __name__ == "__main__":
    main()
