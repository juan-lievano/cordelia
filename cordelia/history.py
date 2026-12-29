"""The settings a drill has been played with: one row for each combination, how many
sessions and minutes it got, how right, and when it was last played, newest first. What
is drawn afresh each session (the key, the seed) and what the code fills in (the
keymap, the commit) are left out, and a setting that never changed goes in the title
(unless none ever has).
"""

import json
from datetime import datetime

from .modes import DRILLS, changes, chords, harmony, melody, numerals
from .modes.degrees import degrees_of, range_name, short
from .stats import box, centred, table

ROWS = 25             # the most recent combinations shown

# The settings shown, per drill, in this order: (name, function of the config -> text).
LIST = ("degrees", lambda c: short(degrees_of(c)))
KEYS = ("keys", lambda c: "all" if len(c.get("key_pool") or []) == 12 else " ".join(c["key_pool"]) if c.get("key_pool") else "")
BPM = ("bpm", lambda c: f"{c['bpm']:g}")
MINUTES = ("minutes", lambda c: f"{c['minutes']:g}")
RANGE = ("range", range_name)       # empty for the sessions from before there were ranges
SETTINGS = {
    "degrees": [LIST, RANGE, BPM, MINUTES, ("answer", lambda c: c.get("answer", "spoken")), ("voice", lambda c: c.get("voice", "")), KEYS],
    "focus": [LIST, ("focus", lambda c: f"on {' '.join(c['focus']['degrees'])}" if c["focus"]["how"] == "manual"
                     else f"auto by {c['focus'].get('by', 'recall')}"),
              RANGE, BPM, MINUTES, ("run", lambda c: f"{c['run']['minutes']:g}" if c.get("run") else ""),
              ("answer", lambda c: c.get("answer", "spoken")), ("voice", lambda c: c.get("voice", "")), KEYS],
    "melody": [("degrees", lambda c: short(c["degrees"]) if c.get("degrees") else ""),
               ("range", lambda c: range_name(c) or f"{c.get('register', 'middle')}, {c.get('octaves', 1)} oct"),
               ("length", lambda c: melody.length_text(c) if "length" in c else ""), ("spread", lambda c: f"{c['spread']:g}" if "spread" in c else ""), ("tunes", lambda c: c.get("tunes", "")), ("with", lambda c: " ".join(c.get("need", ()))),
               ("hearings", lambda c: str(c.get("hearings", ""))), ("think", lambda c: str(melody.think(c))), BPM, MINUTES, ("answer", lambda c: c.get("answer", "sung")), ("singer", lambda c: c.get("singer", "")), KEYS],
    "chords": [("chords", lambda c: chords.short(chords.read(c)["qualities"])), ("range", lambda c: harmony.range_name(chords.read(c))),
               ("voicing", lambda c: harmony.voicing_words(chords.read(c))), *[(name, lambda c, name=name: chords.read(c).get(name, "no")) for name in ("bass", "arpeggio", "root")],
               BPM, MINUTES, ("answer", lambda c: chords.read(c)["answer"]), ("voice", lambda c: c.get("voice", ""))],
    "numerals": [("chords", lambda c: numerals.short(c["numerals"])), ("inversion asked", lambda c: c.get("ask_inversion", "no")), ("range", harmony.range_name), ("voicing", harmony.voicing_words),
                 *[(name, lambda c, name=name: c.get(name, "no")) for name in ("bass", "arpeggio", "drone")], ("hearings", lambda c: str(c.get("hearings", 1))),
                 ("cadence", lambda c: str(c.get("cadence", 0))), BPM, MINUTES, ("answer", lambda c: c["answer"]), ("voice", lambda c: c.get("voice", "")), KEYS],
    "progressions": [("chords", lambda c: numerals.short(c["numerals"])), ("length", lambda c: str(c["length"])), ("from", lambda c: c.get("source") or ""), ("inversion asked", lambda c: c.get("ask_inversion", "no")),
                     ("range", harmony.range_name), ("voicing", changes.voicing_word),
                     *[(name, lambda c, name=name: str(c.get(name, "no"))) for name in ("bass", "arpeggio", "drone", "hearings", "think")],
                     ("cadence", lambda c: str(c.get("cadence", 0))), BPM, MINUTES, ("answer", lambda c: c["answer"]), ("voice", lambda c: c.get("voice", "")), KEYS],
    "changes": [("progressions", lambda c: changes.short(c["progressions"])), ("range", harmony.range_name), ("voicing", changes.voicing_word),
                *[(name, lambda c, name=name: str(c.get(name, "no"))) for name in ("bass", "arpeggio", "drone", "hearings", "think")],
                ("in bars", lambda c: "yes" if c.get("bars") else "no"),
                ("cadence", lambda c: str(c.get("cadence", 0))), BPM, MINUTES, ("answer", lambda c: c["answer"]), ("voice", lambda c: c.get("voice", "")), KEYS],
}


def show(con, mode=None):
    """The combinations `mode` (default: the drill played last) has been played with."""
    if mode is None:
        row = con.execute("SELECT mode FROM sessions WHERE outcome IN ('completed','stopped') ORDER BY id DESC LIMIT 1").fetchone()
        if not row:
            return print("no sessions recorded yet")
        mode = row[0]
    if mode not in SETTINGS:
        raise SystemExit(f"no such drill: {mode}. Use {' | '.join(DRILLS)}.")
    sql = """SELECT s.config, s.started_at_ms, s.stopped_at_ms,
                    (SELECT count(*) FROM answers a WHERE a.session_id = s.id),
                    (SELECT count(*) FROM answers a WHERE a.session_id = s.id AND a.correct = 1)
             FROM sessions s WHERE s.mode = ? AND s.outcome IN ('completed', 'stopped') ORDER BY s.id"""
    groups = {}
    for config, started, stopped, asked, right in con.execute(sql, (mode,)):
        cfg = json.loads(config)
        combo = tuple(f(cfg) for _, f in SETTINGS[mode])
        g = groups.setdefault(combo, dict(sessions=0, ms=0, asked=0, right=0))
        g["sessions"] += 1
        g["ms"] += stopped or 0
        g["asked"] += asked
        g["right"] += right
        g["last"] = started
    if not groups:
        return print(f"no {mode} sessions recorded yet")
    names = [n for n, _ in SETTINGS[mode]]
    varied = [i for i in range(len(names)) if len({c[i] for c in groups}) > 1]
    if not varied:          # one way of playing it so far: every setting a column
        varied = [i for i in range(len(names)) if next(iter(groups))[i]]
    fixed = [f"{names[i]} {next(iter(groups))[i]}" for i in range(len(names)) if i not in varied and next(iter(groups))[i]]
    recent = sorted(groups.items(), key=lambda kv: -kv[1]["last"])
    rows = [[combo[i] for i in varied]
            + [g["sessions"], f"{g['ms'] / 6e4:.0f}", f"{100 * g['right'] / g['asked']:.0f}%" if g["asked"] else "",
               datetime.fromtimestamp(g["last"] / 1000).strftime("%b %d %H:%M")]
            for combo, g in recent[:ROWS]]
    body = table([names[i] for i in varied] + ["sessions", "played", "right", "last"], rows, dividers=(len(varied) - 1,))
    more = len(recent) - ROWS
    title = " · ".join([f"{mode} history", *fixed, f"{len(recent)} settings"] + ([f"the latest {ROWS} shown"] if more > 0 else []))
    print("\n" + centred(box(title, body)) + "\n")
