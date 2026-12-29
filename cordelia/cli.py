"""cordelia: ear training that writes down every answer. The drills are `degrees`, `melody`, `chords`, `numerals`, `progressions` and `changes`. See README.md."""

import argparse
import difflib
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import time

from . import full, history, journal, review, scorer, staff, stats, store
from .collector import collect
from .modes import DRILLS, MODES, changes, chords, degrees, harmony, melody, numerals, progressions, tonal
from .synth import render
from .voice import SINGERS


KEY_HELP = ("the keys a session's tonic is drawn from, not the last session's when there is another: "
            "C D E F G A B with # or b, or all")


# A drill's list as it is typed, for the message when a flag is not one.
EXAMPLES = dict(degrees="1 b3 5 --bpm 70", focus="minor --minutes 3", melody="minor --length 3", chords="maj7 dom7 --voicing open inverted",
                numerals="big18 --bass yes", progressions="big18 --from bach --voicing smooth", changes="I-V-I I-IV-I I-V-vi-IV --voicing smooth")


# `cordelia --help`: the drills by what they ask, a line and a command each, where argparse lists every subcommand in a row.
HELP = """cordelia: ear training that writes down every answer.

notes in a key
  degrees        one note: which degree of the scale            cordelia degrees minor
  focus          degrees, half of them the ones giving trouble  cordelia focus minor
  melody         a short melody, sung back                      cordelia melody minor --tunes bach

a chord by itself, no key
  chords         which kind: major, min7, dom7                  cordelia chords sevenths

chords in a key
  numerals       one chord: which chord of the key              cordelia numerals big18 --bass yes --ask root
  progressions   a few in a row, an answer a chord              cordelia progressions big18 --from bach --voicing smooth --bass yes
  changes        a whole progression: which of ten songs have   cordelia changes

the record
  stats          the last exercise: right %, trend, mix-ups (--full: everything)
  history        the settings a drill has been played with      cordelia history numerals
  journal        minutes practised, a cell a day
  review         a listening track for degrees mixed up; not recorded

housekeeping     rescore · deprecate · tags · data

cordelia alone plays the last drill again; a drill alone, its last session's settings.
cordelia <drill> --help lists its flags; CHEATSHEET.md has every command in a line.
"""


def main(argv=None):
    p = argparse.ArgumentParser(prog="cordelia", description=__doc__)
    p.format_help = lambda: HELP
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("degrees", help="scale degrees over a drone, the answer spoken after each")
    degree_flags(d)
    session_flags(d)

    f = sub.add_parser("focus", help="degrees with half the questions on the ones giving trouble; its own settings")
    degree_flags(f)
    f.add_argument("--on", nargs="*", metavar="DEGREE",
                   help="half the questions evenly over the list, half over these; nothing after it: auto, each "
                        "degree by its trouble (see --by), "
                        "worked out afresh each round (default: the last focus session's way)")
    f.add_argument("--by", help="auto's rule: recall, each degree by its miss rate over its own latest "
                                f"{degrees.PER_DEGREE}; thompson, "
                                f"by the chance it is the weakest, from the list's latest {degrees.SHARED} "
                                "(default: the last focus session's; recall)")
    session_flags(f)
    f.epilog = ("Every setting left out is the last focus session's (before the first, the last degrees "
                "session's), --run too; the sessions are degrees sessions, and stats keep them with their list.")

    m = sub.add_parser("melody", help="short melodies over a drone, sung back after each")
    m.add_argument("degrees", nargs="*", metavar="DEGREE",
                   help=f"the degrees a melody may use, from {' '.join(degrees.SEMITONES)}; "
                        + ", ".join(f"{w} = {' '.join(l)}" for w, l in degrees.SHORTHANDS.items()))
    range_flag(m, "a melody is drawn from every note of the list within it. A melody with a note no singer "
                  "recorded is spoken, not sung, as is every melody of a range whose middle is under C3 (a bass line)")
    m.add_argument("--length", type=int, nargs="+", metavar="NOTES", help="notes in a melody; with --tunes, the fewest and the most (4 8)")
    m.add_argument("--spread", type=float,
                   help="how far a move tends to go: a move of d positions along the notes weighs spread^(d-1), "
                        "so 0 is steps only, 1 any other note equally, 0.2 mostly steps with the odd third")
    m.add_argument("--tunes", metavar="CORPUS",
                   help="deal phrases of songs instead, and no --spread: every phrase of a song under data/corpora/CORPUS "
                        "(essen, essen/europa, bach, ...) that is --length notes (4 8: four to eight), whole, and stays on the list "
                        "and in the range, as often as the songs have it; of bach every voice's line, a line from fermata to fermata in the key its analysis says it starts in, and any run of it from strong beat to strong beat, and of bach-soprano (-alto, -tenor, -bass) that voice's only; "
                        "none: the draw by --spread again")
    m.add_argument("--with", dest="need", nargs="+", metavar="DEGREE",
                   help="degrees every melody has, each of them, in any octave (--with b3 7), by --spread or from --tunes; none: no such")
    m.add_argument("--hearings", type=int, help="times a melody is played before the answer")
    m.add_argument("--think", type=int, metavar="BEATS", help="beats of clicks between the last hearing and the answer")
    m.add_argument("--minutes", type=float)
    m.add_argument("--key", dest="key_pool", nargs="+", metavar="KEY", help=KEY_HELP)
    m.add_argument("--bpm", type=float)
    m.add_argument("--answer", help="sung: the melody sung back on its own pitches; spoken: its degrees said, a beat each, then the melody played once more "
                                    "(as a melody nobody can sing always is); visual: no voice, the melody played once more as its degrees show")
    m.add_argument("--singer", help=" | ".join(SINGERS) + ": who sings whatever they have samples near; the other sings the rest")
    m.add_argument("--shape", help=" | ".join(melody.SHAPES) + ": under the sung melody, a mark under each note as high as "
                                   "the note is above the melody's lowest (slabs: 8 heights a row, in terminals that "
                                   "draw them; braille: 4)")
    session_flags(m)

    c = sub.add_parser("chords", help="chord qualities with no key under them, the answer spoken or shown after each")
    c.add_argument("qualities", nargs="*", metavar="CHORD",
                   help=f"the chords to ask, from {' '.join(chords.LABELS)}; "
                        + ", ".join(f"{w} = {' '.join(l)}" for w, l in chords.SHORTHANDS.items()))
    chord_flags(c)
    c.add_argument("--root", nargs="?", const="", help="yes: the chord's root alone for a beat before the chord, and on under the chord and its arpeggio until the answer; no")
    c.add_argument("--minutes", type=float)
    c.add_argument("--bpm", type=float)
    c.add_argument("--voice", help="a `say -v ?` voice; 'default' = system voice")
    c.add_argument("--answer", help="spoken: the chord named, then heard again; visual: no voice, the chord again as its name shows")
    session_flags(c)

    n = sub.add_parser("numerals", help="chords in a key over a drone, one at a time: which chord of the key, as a Roman numeral")
    n.add_argument("numerals", nargs="*", metavar="NUMERAL",
                   help="the chords to ask: I to VII (lower case: minor), b before it, and after it ° (or o), +, 7, maj7, ø7 (or m7b5), °7, "
                        "then a figure for the note in the bass (I6, I64; V65, V43, V42); "
                        "V7/ii for the V7 of ii; " + ", ".join(f"{w} = {' '.join(l)}" for w, l in numerals.SHORTHANDS.items()))
    ask_flag(n)
    chord_flags(n)
    n.add_argument("--hearings", type=int, help="times a chord is played before the answer, one after the other (each with its arpeggio, when --arpeggio has one before)")
    n.add_argument("--drone", help="yes: the tonic held under everything; no: the cadence is all that says the key")
    n.add_argument("--cadence", type=int, metavar="N", help="the key's cadence again before every N questions; 0: at the start alone")
    n.add_argument("--minutes", type=float)
    n.add_argument("--key", dest="key_pool", nargs="+", metavar="KEY", help=KEY_HELP)
    n.add_argument("--bpm", type=float)
    n.add_argument("--voice", help="a `say -v ?` voice; 'default' = system voice")
    n.add_argument("--answer", help="spoken: the numeral said, then the chord again; visual: no voice, the chord again as its numeral shows")
    session_flags(n)

    g = sub.add_parser("progressions", help="short chord progressions in a key over a drone, answered a numeral a chord")
    g.add_argument("numerals", nargs="*", metavar="NUMERAL", help="the chords a progression may use, as for `numerals`")
    g.add_argument("--length", type=int, help="chords in a progression")
    g.add_argument("--hearings", type=int, help="times a progression is played before the answer")
    g.add_argument("--think", type=int, metavar="BEATS", help="beats of clicks between the last hearing and the answer")
    g.add_argument("--from", dest="source", metavar="CORPUS",
                   help="deal progressions a composer wrote instead of drawing them: every run of --length chords of a Bach chorale's analysis (bach) "
                        "that stays in one key, ends no later than its fermata and has only chords of the list, as often as the chorales have it; none: the draw again")
    ask_flag(g)
    chord_flags(g, "one of " + ", ".join(progressions.VOICINGS) + ". root: every chord close, in root position (close: the same, for a list whose figures say the inversions); any: every chord drawn by itself, in any position and any "
                   "spread; smooth: the chords lead into one another, each one of the two close chords nearest the chord before, and a bass note moves the nearest way")
    g.add_argument("--drone", help="yes: the tonic held under everything; no: the cadence is all that says the key")
    g.add_argument("--cadence", type=int, metavar="N", help="the key's cadence again before every N questions; 0: at the start alone")
    g.add_argument("--minutes", type=float)
    g.add_argument("--key", dest="key_pool", nargs="+", metavar="KEY", help=KEY_HELP)
    g.add_argument("--bpm", type=float)
    g.add_argument("--voice", help="a `say -v ?` voice; 'default' = system voice")
    g.add_argument("--answer", help="spoken: each numeral said over its chord as the progression comes again; visual: no voice, the numerals shown")
    session_flags(g)

    w = sub.add_parser("changes", help="progressions songs have, a whole one a question: which of the list is it, a digit each")
    w.add_argument("progressions", nargs="*", metavar="PROGRESSION",
                   help="the progressions to ask, each its numerals with a dash between (I-V-vi-IV; a numeral as for `numerals`), "
                        f"{changes.MOST} at most; all = {' '.join(changes.TEN)}. One shorter than the longest says one of its chords twice")
    w.add_argument("--hearings", type=int, help="times a progression is played before the answer")
    chord_flags(w, "one of " + ", ".join(changes.VOICINGS) + ". root: every chord close, in root position; any: every chord drawn by itself, in any position and any "
                   "spread a piano or guitar would give it; smooth: the first chord of a progression in any position, each one after it one of the two close chords nearest the chord before")
    w.add_argument("--drone", help="yes: the tonic held under everything; no: the cadence is all that says the key")
    w.add_argument("--cadence", type=int, metavar="N", help="the key's cadence again before every N questions; 0: at the start alone")
    w.add_argument("--minutes", type=float)
    w.add_argument("--key", dest="key_pool", nargs="+", metavar="KEY", help=KEY_HELP)
    w.add_argument("--bpm", type=float)
    w.add_argument("--voice", help="a `say -v ?` voice; 'default' = system voice")
    w.add_argument("--answer", help="spoken: each numeral said over its chord as the progression comes again; visual: no voice, the progression's name shown")
    session_flags(w)

    s = sub.add_parser("stats", help="the last exercise played: right%% as a moving average, degree and chord confusions")
    s.add_argument("--mode", default="all", help=" | ".join(DRILLS) + " | all (default: every mode in turn)")
    s.add_argument("--degrees", nargs="*", metavar="DEGREE", help="the degrees drill, the sessions that asked exactly this list (none: the last list played); with --mode focus, focus sessions")
    s.add_argument("--key")
    s.add_argument("--tag")
    s.add_argument("--bars", type=int, metavar="N", help=f"at most N bars in the moving average, in the same width: fewer are fatter (default: one a column)")
    s.add_argument("--full", action="store_true", help="the whole record: every drill in one table, each mode's and drill's last 100 questions against the 100 before and the 100 before those, then the degrees by mix-up, speed, key, register and hour, the melodies note by note, by the pairs of notes missed most and by runs of two and three notes, the chords, records")

    h = sub.add_parser("history", help="the settings a drill has been played with, and how long each")
    h.add_argument("mode", nargs="?", help=" | ".join(DRILLS) + " (default: the drill played last)")
    r = sub.add_parser("review", help="a listening track for degrees you mix up: scales, the tonic, pairs, triples, named; not recorded")
    r.add_argument("degrees", nargs="*", metavar="DEGREE", help="the degrees to hear (default: b3 4 b7)")
    r.add_argument("--key", dest="key_pool", nargs="+", metavar="KEY", help="drawn from these (default: all 12)")
    r.add_argument("--bpm", type=float, default=60)
    r.add_argument("--minutes", type=float, default=2.0, help="each part after the scales (default 2)")
    r.add_argument("--repeat", type=int, default=2, help="times each group is played, named and played again (default 2)")
    r.add_argument("--voice", default="default", help="a `say -v ?` voice for the names")
    r.add_argument("--seed", type=int)
    sub.add_parser("journal", help="the practice wall: a column per week, a cell per day shaded by minutes")
    sub.add_parser("rescore", help="rebuild every session's answers from its key presses")
    x = sub.add_parser("deprecate", help="leave sessions out of every analysis (stats, focus), with the reason; nothing is deleted. Alone: the ones left out")
    x.add_argument("ids", nargs="*", metavar="ID", help="session ids, or ranges of them: 18 40-46")
    x.add_argument("--mode", help="of those ids, only this drill's sessions: " + " | ".join(DRILLS))
    x.add_argument("--because", metavar="REASON", help="why (needed, unless --undo)")
    x.add_argument("--undo", action="store_true", help="read them again")
    sub.add_parser("tags", help="show the sticky tags")
    sub.add_parser("data", help="where the database lives")

    if not (sys.argv[1:] if argv is None else argv):
        # bare: the drill played last, at its settings (the help, before there is one). Since 2026-11-14; the help before.
        last = store.connect().execute("SELECT mode FROM sessions WHERE outcome IN ('completed', 'stopped') ORDER BY id DESC LIMIT 1").fetchone()
        if not last:
            return p.print_help()
        argv = [last[0]]
    a, extra = p.parse_known_args(argv)
    if extra:       # argparse would blame the top-level usage, and print all of it
        parser = sub.choices[a.cmd]
        flags = {o: x for x in parser._actions for o in x.option_strings if x.help != argparse.SUPPRESS}
        wrong = [x for x in extra if x.startswith("-") and not re.fullmatch(r"-[\d.]+", x)]
        if wrong:       # a flag it does not have: the nearest one it has, and what that one takes
            lines = []
            for w in wrong:
                near = difflib.get_close_matches(w.split("=")[0], flags, n=1, cutoff=0.75)
                lines.append(f"no flag {w}" + (f": did you mean {near[0]}?\n  {near[0]}  {flags[near[0]].help}" if near else ""))
            print(f"cordelia {a.cmd}: " + "\n".join(lines) + f"\ncordelia {a.cmd} --help lists the flags", file=sys.stderr)
            sys.exit(2)
        listed = [x.metavar for x in parser._actions if not x.option_strings and x.nargs == "*" and x.metavar]
        how = f"the {listed[0].lower()}s are typed by themselves, no flag before them: cordelia {a.cmd} {EXAMPLES.get(a.cmd, '...')}; " if listed else ""
        parser.error(f"unrecognized arguments: {' '.join(extra)}  ({how}--help lists the flags)")
    if a.cmd in MODES:
        return cmd_session(MODES[a.cmd], a)
    if a.cmd == "focus":
        return cmd_session(degrees, a, focused=True)
    if a.cmd == "stats":
        if a.full:
            return full.report(store.connect(), a.key, a.tag)
        if a.bars is not None and a.bars < 1:
            sub.choices["stats"].error("--bars must be 1 or more")
        return stats.report(store.connect(), a.mode, a.degrees, a.key, a.tag, a.bars)
    if a.cmd == "history":
        return history.show(store.connect(), a.mode)
    if a.cmd == "review":
        return cmd_review(a)
    if a.cmd == "journal":
        return journal.show(store.connect())
    if a.cmd == "rescore":
        return cmd_rescore()
    if a.cmd == "deprecate":
        return cmd_deprecate(a)
    if a.cmd == "tags":
        print(", ".join(tags(store.connect())) or "no tags")
    if a.cmd == "data":
        print(store.data_dir())


def commit():
    """The checkout's commit, or None when the tree has uncommitted changes (or git is
    missing). The code at that commit is what every rule the config leaves implicit meant;
    with edits on top of it, the record can't say what ran."""
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        if subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=here, capture_output=True, text=True, check=True).stdout:
            return None
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=here, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def range_flag(p, what):
    p.add_argument("--range", nargs="+", metavar="N",
                   help="how many semitones under and over the tonic the notes go (0 12: the tonic up to its octave), and "
                        f"before them the lowest the tonic may be (E1 0 12: the tonic E1 to Eb2; else {degrees.TONIC}): " + what + "; "
                        + ", ".join(f"{w} = {' '.join(map(str, r))}" for w, r in degrees.RANGES.items()))


def degree_flags(p):
    p.add_argument("degrees", nargs="*", metavar="DEGREE",
                   help=f"the degrees to ask, from {' '.join(degrees.SEMITONES)}; "
                        + ", ".join(f"{w} = {' '.join(l)}" for w, l in degrees.SHORTHANDS.items()))
    range_flag(p, "every note of the list within it is asked (before the first, " + " ".join(map(str, degrees.RANGE)) + ")")
    p.add_argument("--minutes", type=float)
    p.add_argument("--key", dest="key_pool", nargs="+", metavar="KEY", help=KEY_HELP)
    p.add_argument("--bpm", type=float)
    p.add_argument("--voice", help="a `say -v ?` voice; 'default' = system voice")
    p.add_argument("--answer", help="spoken: the degree said, then the note again; sung: its syllable sung on the note; visual: no voice, the note again as the degree shows")


def ask_flag(p):
    p.add_argument("--ask", dest="ask_inversion", metavar="WORD",
                   help="what of a chord is the answer (a space between a progression's chords). root: the number of its root, 5 for V, V7 and V65; "
                        "chord: the numeral written out, capitals and all (V7, ii, viio), right as the chord it is, with any figure or none (I for I64, V7 for V65), "
                        "and how often the figure was right too is counted beside it; inversion: right only figure and all (V65)")
    p.add_argument("--ask-inversion", nargs="?", const="", help=argparse.SUPPRESS)      # until 2026-12-28: no | yes, now --ask chord | inversion


def chord_flags(p, voicing=None):
    """How the chords of a drill sound (harmony.py), the same flags for every drill that asks chords.
    One with nothing after it is read as an empty word, so the drill's own message names what it may be.
    `voicing`: the help for a drill whose --voicing has words of its own."""
    p.add_argument("--voicing", nargs="*", metavar="WORD",
                   help=voicing or "all of how a chord's notes are laid out, as words; what is not said is close, in root position. "
                        "close: the notes within an octave; open: the lowest an octave under the rest; spread: each chord one of the ways a piano or guitar would lay it (README). "
                        "inverted: each chord in any of its positions, the root no longer the lowest. any: spread inverted. root: close, in root position. "
                        "--voicing open inverted")
    p.add_argument("--inversions", nargs="?", const="", help=argparse.SUPPRESS)      # until 2026-12-14; now says where it went
    p.set_defaults(smooth=None)
    p.add_argument("--bass", nargs="?", const="", help="yes: the chord's root once more under it, in the bass register (E1 to Eb2: for headphones), as a band's bass is, or for a numeral with a figure (I6) the note the figure says; no")
    p.add_argument("--arpeggio", nargs="?", const="", help="the chord a note at a time from the lowest up. before: after the chord, before the answer; "
                                      "only: and no chord, until the answer is given; after: once the answer is given; none")
    p.add_argument("--range", nargs="+", metavar="NOTE",
                   help="the lowest and the highest root (C3 B4); "
                        + ", ".join(f"{w} = {' '.join(r)}" for w, r in harmony.RANGES.items()))


def last_config(con, mode, focused):
    """The settings a session starts from: the last session's of the drill; for degrees the
    last one without a focus, and for `focus` the last one with (before the first, degrees')."""
    sid = (focused and store.last_session_id(con, "focus")) or store.last_session_id(con, mode.NAME)
    s = store.session(con, sid or 0)
    return s and getattr(mode, "read", lambda config: config)(s["config"])      # a mode whose settings changed shape reads its old ones


def session_flags(p):
    p.epilog = "Every setting left out is the last session's of this drill, the --key list too."
    p.add_argument("--tag", help="tag this and every later session (sticky); 'none' clears")
    p.add_argument("--keep-wav", action="store_true", help="keep the session's WAV in data/sessions/")
    p.add_argument("--midi", metavar="FILE", help="also write the score as a MIDI file")
    p.add_argument("--seed", type=int, help="draw the same questions again")
    p.add_argument("--run", type=float, metavar="MINUTES",
                   help="rounds of --minutes each, back to back, until about this long; "
                        "between rounds the mix-ups so far (and with --focus auto a new focus)")
    p.add_argument("--ambient", action="store_true",
                   help="just play: the same audio, no keys read, nothing recorded (Esc stops)")


def tags(con, flag=None):
    if flag is not None:
        store.set_setting(con, "tags", json.dumps([] if flag == "none" else [t.strip() for t in flag.split(",")]))
    return json.loads(store.setting(con, "tags", "[]"))


def remember(a, defaults, last_config):
    """Every setting left off the command line is the last session's of the mode (the mode's
    default before there is one). The key is drawn from the remembered `--key` list."""
    for name, default in defaults.items():
        if getattr(a, name) in (None, []):
            setattr(a, name, (last_config or {}).get(name, default))


def cmd_session(mode, a, focused=False):
    """One session, or with --run rounds of them, each ordinary and recorded on its own, the
    settings worked out afresh before each (a new key, with an auto focus a new focus).
    A focus session remembers its --run too; `--run 0` is one session."""
    a.focused = focused
    if hasattr(a, "voicing"):
        a.voicing_said = [w.lower() for w in a.voicing] if isinstance(a.voicing, list) else []      # the words as typed, for a drill that minds one
        harmony.read_voicing(a, getattr(mode, "VOICINGS", None) if isinstance(getattr(mode, "VOICINGS", None), dict) else None)
    con = store.connect()
    last = last_config(con, mode, focused)
    if focused and a.run is None:
        a.run = ((last or {}).get("focus") and (last.get("run") or {}).get("minutes"))
    if not a.run or a.ambient:
        return play(mode, a)
    remember(a, mode.DEFAULTS, last)          # --minutes, so the rounds can be counted
    run = dict(id=round(time.time() * 1000), minutes=a.run, round=0, rounds=max(1, round(a.run / a.minutes)))
    seed, played = a.seed, []
    while True:
        run["round"] += 1
        a.seed = None if seed is None else seed + run["round"] - 1
        sid, outcome = play(mode, a, run)
        played.append(sid)
        if run["round"] >= run["rounds"] or outcome != "completed":
            n, right = store.connect().execute(
                f"SELECT count(*), sum(correct = 1) FROM answers WHERE session_id IN ({','.join('?' * len(played))})",
                played).fetchone()
            print(f"\nrun: {right or 0} / {n} right" + (f" ({100 * (right or 0) / n:.0f}%)" if n else "")
                  + f", {len(played)} round{'s' if len(played) > 1 else ''}")
            return


def play(mode, a, run=None):
    """One session: set up, rendered, played, scored, saved. Returns (session id, outcome)."""
    con = store.connect()
    last = last_config(con, mode, a.focused)
    remember(a, mode.DEFAULTS, last)
    a.recent = lambda degs: stats.load(con, ("degrees", "focus"), degs)   # pooled on purpose: the list's questions, focused or not
    config = mode.configure(a, last, random.Random(a.seed))
    if run:
        config["run"] = dict(run)
    if not tonal.MIN_BPM <= config["bpm"] <= tonal.MAX_BPM:
        raise SystemExit(f"--bpm must be between {tonal.MIN_BPM} and {tonal.MAX_BPM}")
    bank = mode.bank(config, store.data_dir())
    score, items, keymap = mode.build_session(config, bank, random.Random(a.seed))
    config["keymap"] = keymap
    config["seed"] = a.seed
    config["commit"] = commit()
    if a.ambient:
        return ambient(a, mode, config, score, items, bank)

    tg = tags(con, a.tag)
    name = "focus" if config.get("focus") else mode.NAME      # the session's mode as stored
    sid = store.new_session(con, name, config, tg)
    sdir = store.sessions_dir()
    score.to_json(sdir / f"{sid}.score.json")
    write_key(sdir / f"{sid}.key.jsonl", mode, config, items)
    if a.midi:
        score.to_midi(a.midi)
    tmpdir = None
    if a.keep_wav:
        wav = str(sdir / f"{sid}.wav")
    else:
        tmpdir = tempfile.mkdtemp(prefix="cordelia_")
        wav = os.path.join(tmpdir, "session.wav")
    try:
        render(score, wav, bank, progress)       # under the last round's box, which stays up meanwhile
        store.add_items(con, sid, items)
        title = " · ".join([f"session {sid}", name,
                            *([f"round {run['round']} / {run['rounds']}"] if run else [])])
        width = shutil.get_terminal_size().columns - 2 - 2 * stats.PAD
        rows = sorted(mode.settings(config), key=lambda row: row[0] not in LISTS)      # minutes, the list, then the rest
        rows = [("minutes", f"{score.seconds / 60:.0f}"), *rows, ("tags", ", ".join(tg) or "none")]
        counts = [scorer.count(config["keys"], it) for it in items]      # the keys each question takes
        read = reader(mode, config)
        status = lambda cur, n, keys, revealed: mode.status(  # noqa: E731
            cur, n, scorer.words(keys, counts[max(cur, 1) - 1]) if read else scorer.typed(keys, keymap, counts[max(cur, 1) - 1], config.get("erase")), dict(config, keys=counts[max(cur, 1) - 1]),
            items[cur - 1] if revealed else None)
        widest = [mode.status(len(items), len(items), [label] * max(counts), dict(config, keys=max(counts)), item).split("\n")
                  for label in set(keymap.values()) for item in (None, dict(truth=label, meta={}))]
        text_width = max(len(l) for text in widest for l in text)
        text_height = max(len(text) for text in widest)
        hint = [textwrap.fill(l, width) for l in mode.hint(config, width).split("\n")]
        hint_width = max(len(l) for h in hint for l in h.split("\n"))
        lines = with_panel(settings_table(rows, width).split("\n"), text_width, text_height, hint_width, width)
        if getattr(mode, "HINT_CENTRED", False):      # the keys as a block in the middle of the box, their columns kept
            indent = " " * ((max(len(l) for l in lines) - hint_width) // 2)
            hint = ["\n".join(indent + l for l in h.split("\n")) for h in hint]
        body = "\n".join(lines + [""] + hint)
        session = stats.box(title, body)
        inner = len(session.split("\n")[0]) - 2 - 2 * stats.PAD      # the warning matches the session box's width
        warning = stats.box("UNCOMMITTED CHANGES", "\n".join(
            l.ljust(inner) for l in textwrap.wrap("this session is recorded with `commit: null`, "
                                                  "nothing says what code produced it", inner))) + "\n" if config["commit"] is None else ""
        screen = stats.centred(warning + session)
        show = panel_writer(screen, text_width)
        shown = screen.replace(PANEL, " ")
        if run and run.get("height"):    # the last round's box, rewritten in place: up from the line under it
            sys.stdout.write(f"\r\x1b[{run['height'] + 1}A" + "".join(l + "\x1b[K\n" for l in shown.split("\n"))
                             + "\x1b[J\n")
            sys.stdout.flush()
        else:
            print("\r\x1b[K\n" + shown + "\n")
        if run:
            run["height"] = shown.count("\n") + 1
        ask_ms = [round(it["ask_s"] * 1000) for it in items]
        keystrokes, outcome, stopped_at = collect(wav, ask_ms, status=status, show=show,
                                                    reveal_ms=[round(it["window_end_s"] * 1000) for it in items])
        interrupted = outcome == "interrupted"
        outcome = "stopped" if interrupted else outcome
        store.add_keystrokes(con, sid, keystrokes)
        store.replace_answers(con, sid, scorer.score(store.items(con, sid), keystrokes, keymap, config["keys"], config.get("erase"), read))
        store.finish_session(con, sid, outcome, stopped_at)
        saved = f"saved session {sid} ({outcome}, {stopped_at / 60000:.0f} min)"
        if run:     # on the line under the box, where the next round's rendering and then the box itself go
            sys.stdout.write("\r\x1b[K" + saved)
            sys.stdout.flush()
        else:
            print(saved)
    except BaseException:
        store.finish_session(con, sid, "aborted", None)
        raise
    finally:
        if tmpdir:
            if os.path.exists(wav):
                os.remove(wav)
            os.rmdir(tmpdir)
    if interrupted:
        if run:
            print()         # off the line under the box, for the shell's prompt
        die_of_interrupt()
    return sid, outcome


def reader(mode, config):
    """What reads a written answer's words, for a session answered in writing (`written`); None for one answered by keys."""
    return mode.reader(config) if config.get("written") else None


LISTS = ("degrees", "chords", "progressions")      # the settings row that is the exercise's list, whatever the drill calls it
PANEL = "\ue000"   # marks where the question panel's text starts, until the screen is printed


def with_panel(rows, text_width, text_height, right, room):
    """The settings rows with a small box at the right of the first few, for the question
    and the keys typed (`text_height` lines of it), its right edge at `right` (or just past the
    rows) and not past `room`; the rows unchanged when there is no room for it beside them."""
    inner = text_width + 4
    panel = ["╭─ question " + "─" * (inner - 11) + "╮",
             *["│  " + PANEL + " " * (text_width - 1) + "  │"] * text_height, "╰" + "─" * inner + "╯"]
    if len(rows) < len(panel):
        return rows
    at = max(max(len(r) for r in rows[:len(panel)]) + 4, right - len(panel[0]))
    if at + len(panel[0]) > room:
        return rows
    return [r.ljust(at) + panel[i] if i < len(panel) else r for i, r in enumerate(rows)]


def panel_writer(screen, text_width):
    """A function that writes the question panel's text, a line of it on each of the panel's
    lines, into the printed screen (the cursor two lines under it), or None when the screen has
    no panel."""
    lines = screen.split("\n")
    at = [(len(lines) + 1 - j, line.find(PANEL)) for j, line in enumerate(lines) if PANEL in line]
    if not at:
        return None
    def show(text):
        for (up, col), line in zip(at, text.split("\n") + [""] * len(at)):
            sys.stdout.write(f"\x1b[{up}A\r" + (f"\x1b[{col}C" if col else "") + line[:text_width].ljust(text_width)
                             + f"\x1b[{up}B\r")
    return show


def settings_table(rows, width):
    """(name, value) rows as two columns, a long value wrapped under its own column."""
    pad = max(len(name) for name, _ in rows) + 3
    return "\n".join(textwrap.fill(value, width, initial_indent=name.ljust(pad), subsequent_indent=" " * pad)
                     for name, value in rows)


def die_of_interrupt():
    """Ctrl+C was caught to save the session; now end the way an uncaught one would, killed by
    SIGINT, so the shell stops a `a; b` chain or a loop instead of going on to the next command."""
    sys.stdout.flush()
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    os.kill(os.getpid(), signal.SIGINT)


def ambient(a, mode, config, score, items, bank):
    """The session's audio and nothing else: no session row, no keys, no answers."""
    if a.tag:
        print("--tag ignored: an ambient session is not recorded")
    if a.midi:
        score.to_midi(a.midi)
    tmpdir = None
    if a.keep_wav:
        wav = str(store.sessions_dir() / "ambient.wav")
    else:
        tmpdir = tempfile.mkdtemp(prefix="cordelia_")
        wav = os.path.join(tmpdir, "session.wav")
    try:
        render(score, wav, bank, progress)
        title = f"ambient · {mode.NAME} · not recorded"
        width = shutil.get_terminal_size().columns - 2 - 2 * stats.PAD
        rows = [("minutes", f"{score.seconds / 60:.0f}"), *sorted(mode.settings(config), key=lambda row: row[0] not in LISTS)]
        print("\r\x1b[K\n" + stats.centred(stats.box(title, settings_table(rows, width) + "\n\nEsc stops.")) + "\n")
        _, outcome, _ = collect(wav, [round(it["ask_s"] * 1000) for it in items])
    finally:
        if tmpdir:
            if os.path.exists(wav):
                os.remove(wav)
            os.rmdir(tmpdir)
    if outcome == "interrupted":
        die_of_interrupt()


def cmd_review(a):
    """The review track, rendered to a temporary file, played, deleted; the box redrawn in place
    with the part on now and, where the terminal is tall enough, the notes on a staff."""
    rng = random.Random(a.seed)
    degs = list(degrees.parse_degrees(a.degrees)) if a.degrees else list(review.DEFAULT)
    key = rng.choice(tonal.key_pool(a.key_pool) if a.key_pool else tonal.NOTE_NAMES)
    track, bank, parts = review.build(degs, key, a.bpm, a.minutes, rng, store.data_dir(), max(1, a.repeat), a.voice)
    title = f"review · {' '.join(degs)} · {key} {'minor' if review.minor(degs) else 'major'} · {a.bpm:g} bpm · {track.score.seconds / 60:.0f} min"
    top, bottom = staff.rows(key, [c for x in track.excerpts for c in x])
    cells = max(1, min(review.CELLS, max(len(x) for x in track.excerpts),
                       (shutil.get_terminal_size().columns - 2 - 2 * stats.PAD - staff.MARGIN - 1) // staff.CELL))
    tall = shutil.get_terminal_size().lines >= top - bottom + 12
    starts = [t for _, t in parts]

    def frame(i):
        t, x, lit, named = track.events[i - 1] if i else (0, 0, None, True)
        on = sum(1 for s in starts if s <= t) - 1
        body = "  ".join(("▸" if j == on else " ") + name for j, (name, _) in enumerate(parts))
        if tall:
            body += "\n\n" + "\n".join(staff.draw(key, track.excerpts[x], top, bottom, lit, named, cells, review.minor(degs)))
        return staff.colour(stats.centred(stats.box(title, body + "\n\nEsc stops.")))

    height = [0]
    def show(text):
        up = f"\x1b[{height[0]}A\r" if height[0] else ""
        sys.stdout.write(up + "".join(l + "\x1b[K\n" for l in text.split("\n")))
        height[0] = text.count("\n") + 1

    tmpdir = tempfile.mkdtemp(prefix="cordelia_")
    wav = os.path.join(tmpdir, "review.wav")
    try:
        render(track.score, wav, bank, progress)
        sys.stdout.write("\r\x1b[K\n")
        if not tall:
            print(f"(a terminal {top - bottom + 12} lines tall shows the notes on a staff)")
        _, outcome, _ = collect(wav, [round(e[0] * 1000) for e in track.events],
                                lambda i, n, typed, revealed: frame(i), show)
    finally:
        if os.path.exists(wav):
            os.remove(wav)
        os.rmdir(tmpdir)
    if outcome == "interrupted":
        die_of_interrupt()


def cmd_rescore():
    con = store.connect()
    n = 0
    for (sid,) in con.execute("SELECT id FROM sessions WHERE outcome IN ('completed','stopped')").fetchall():
        sess = store.session(con, sid)
        cfg = sess["config"]
        rows = scorer.score(store.items(con, sid), store.keystrokes(con, sid), cfg["keymap"], cfg.get("keys", 1), cfg.get("erase"), reader(DRILLS[sess["mode"]], cfg))
        store.replace_answers(con, sid, rows)
        n += 1
    print(f"rescored {n} sessions")


def cmd_deprecate(a):
    con = store.connect()
    if not a.ids:
        marked = con.execute("SELECT deprecated, mode, count(*), min(id), max(id), min(started_at_ms), max(started_at_ms) FROM sessions "
                             "WHERE deprecated IS NOT NULL GROUP BY deprecated, mode ORDER BY min(id)").fetchall()
        day = lambda ms: time.strftime("%Y-%m-%d", time.localtime(ms / 1000))
        for reason, mode, n, low, high, first, last in marked:
            print(f"{n} {mode} session{'s' if n != 1 else ''}, ids {low}-{high}, {day(first)} to {day(last)}: {reason}")
        return print("no session is deprecated") if not marked else None
    if not a.undo and not a.because:
        raise SystemExit("--because \"the reason\" is needed: it is kept with the sessions")
    wanted = set()
    for word in a.ids:
        low, _, high = word.partition("-")
        if not (low.isdigit() and (high or low).isdigit()):
            raise SystemExit(f"{word!r} is not a session id or a range of them (18, 40-46)")
        wanted |= set(range(int(low), int(high or low) + 1))
    ids = [i for i, mode in con.execute("SELECT id, mode FROM sessions ORDER BY id") if i in wanted and a.mode in (None, mode)]
    store.deprecate(con, ids, None if a.undo else a.because)
    print(f"{len(ids)} session{'s' if len(ids) != 1 else ''} {'read again' if a.undo else 'deprecated'}")


def write_key(path, mode, config, items):
    with open(path, "w") as f:
        f.write(json.dumps(dict(mode="focus" if config.get("focus") else mode.NAME, config=config)) + "\n")
        for it in items:
            f.write(json.dumps(it) + "\n")


def progress(p):
    print(f"\r\x1b[Krendering {p:4.0%}", end="", flush=True)
