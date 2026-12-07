"""Pitch-shift a sung note without changing its speed or its vowel.

TD-PSOLA: the note is cut into one-period grains, each a Hann window two
periods wide centred on a pitch mark, and the grains are laid down again
spaced by the new period. The grains keep the vocal tract's shape, so the
voice stays the same singer; only the spacing, the pitch, changes. Plain
resampling, by contrast, speeds the whole recording up and shifts the
vowel with it, which six semitones up turns into a cartoon.

Made for the solfege samples: one sustained sung note each, so a single
pitch anchors the tracking. Standard library only, about half a second a
note.
"""

import math
import operator

FMIN, FMAX = 120.0, 900.0     # the pitch is looked for in this range
WOBBLE = 0.15                 # a sung note's pitch strays this far from its own, at most
VOICED = 0.7                  # correlation a frame needs for its period to be trusted


def _dot(a, b):
    return sum(map(operator.mul, a, b))


def global_period(x, sr, fmin=FMIN, fmax=FMAX):
    """Autocorrelation over the loudest half second: the note's own period."""
    peak_i = max(range(len(x)), key=lambda i: abs(x[i]))
    a, b = max(0, peak_i - sr // 4), min(len(x), peak_i + sr // 4)
    seg = x[a:b]
    best, best_r = int(sr / fmax), -1.0
    for lag in range(int(sr / fmax), int(sr / fmin)):
        r = _dot(seg[:-lag], seg[lag:])
        if r > best_r:
            best, best_r = lag, r
    return best


def _period_at(x, pos, anchor, width, sr, fmin=FMIN, fmax=FMAX):
    """The lag near `anchor` that best repeats x at `pos`, and how well (0-1)."""
    lo = max(int(sr / fmax), int(anchor * (1 - WOBBLE)))
    hi = min(int(sr / fmin), int(anchor * (1 + WOBBLE)))
    seg = x[pos:pos + width]
    if len(seg) < width or pos + hi + width > len(x):
        return anchor, 0.0
    e0 = _dot(seg, seg) + 1e-9
    best, best_r = anchor, -1.0
    for lag in range(lo, hi + 1):
        other = x[pos + lag:pos + lag + width]
        r = _dot(seg, other) / math.sqrt(e0 * (_dot(other, other) + 1e-9))
        if r > best_r:
            best, best_r = lag, r
    return best, best_r


def pitch_marks(x, sr, fmin=FMIN, fmax=FMAX):
    """Marks one period apart through the note, following its pitch. The
    search stays anchored on the note's own period: a run of noisy frames
    would otherwise walk the estimate to the octave below, where the signal
    repeats just as well."""
    anchor = global_period(x, sr, fmin, fmax)
    width = 2 * anchor
    marks, periods = [], []
    pos, period = 0, anchor
    while pos + width < len(x):
        lag, r = _period_at(x, pos, anchor, width, sr, fmin, fmax)
        if r > VOICED:
            period = lag
        marks.append(pos)
        periods.append(period)
        pos += period
    return marks, periods


# Where a sung note's pitch is read: these long after the vowel lands (half the peak), a
# window of HELD_WINDOW each; the note's pitch is the median of them.
HELD = (0.10, 0.25, 0.40, 0.55, 0.70)
HELD_WINDOW = 0.12
NEAR = 1.25                   # a note named `near` is looked for this far either side of it (under 4 semitones)


def _peak_lag(x, pos, width, centre, spread):
    """The lag around `centre` that best repeats x at `pos`, to a fraction of a sample."""
    lags = range(max(2, int(centre * (1 - spread))), int(centre * (1 + spread)) + 2)
    seg = x[pos:pos + width]
    e0 = _dot(seg, seg) + 1e-9
    r = []
    for lag in lags:
        other = x[pos + lag:pos + lag + width]
        r.append(_dot(seg, other) / math.sqrt(e0 * (_dot(other, other) + 1e-9)))
    i = max(range(len(r)), key=r.__getitem__)
    bend = r[i - 1] - 2 * r[i] + r[i + 1] if 0 < i < len(r) - 1 else 0.0
    return lags[i] + (0.5 * (r[i - 1] - r[i + 1]) / bend if bend else 0.0)


def measure(x, sr, near):
    """The pitch in Hz a sung note is held at, looked for around `near`: the median over the
    held vowel of the period read one period out, then four and twelve (a twelfth of a
    sample's error, so well under a cent). None where the note is too short to read."""
    peak = max(abs(v) for v in x)
    onset = next(i for i, v in enumerate(x) if abs(v) >= 0.5 * peak)
    width = int(sr * HELD_WINDOW)
    found = []
    for after in HELD:
        pos, period = onset + int(sr * after), sr / near
        if pos + int(12 * period * NEAR) + width + 2 > len(x):
            continue
        for out, spread in ((1, NEAR - 1), (4, 0.02), (12, 0.006)):
            period = _peak_lag(x, pos, width, period * out, spread) / out
        found.append(period)
    return sr / sorted(found)[len(found) // 2] if found else None


def _laid(x, marks, periods, ratio):
    """The grains of x laid down again `ratio` times closer."""
    out = [0.0] * len(x)
    windows = {}
    t, k = float(marks[0]), 0
    while t < len(x):
        while k + 1 < len(marks) and abs(marks[k + 1] - t) < abs(marks[k] - t):
            k += 1                               # the grain nearest in time
        m, T = marks[k], periods[k]
        if T not in windows:
            windows[T] = [0.5 - 0.5 * math.cos(math.pi * i / T) for i in range(2 * T)]
        w = windows[T]
        start, src = int(round(t)) - T, m - T
        lo = max(0, -start, -src)
        hi = min(2 * T, len(out) - start, len(x) - src)
        for i in range(lo, hi):
            out[start + i] += x[src + i] * w[i]
        t += T / ratio
    gain = 1.0 / ratio            # grains overlap more when the pitch goes up
    return [v * gain for v in out]


IN_TUNE = 1.0                 # cents: a note this near its pitch is left as it is
TRIES = 4


def shift(x, semitones, sr, near=None):
    """x with its pitch moved by `semitones`, the same length and timbre.

    With `near`, the pitch in Hz the sample is named for, the result is held at the note
    itself, `semitones` from `near`, whatever the singer held: a sample is some cents off its
    name (jennifer's re 16 sharp), the periods are whole samples (half a sample is 12 cents at
    A5), and under FMIN nothing was followed at all (chengu's G2 to B2 came out up to a whole
    tone flat). So the pitch that comes out is measured, and the grains laid again that much
    closer or wider until it is within IN_TUNE of the note. Since 2026-12-07; `near` None is
    the shift as it was."""
    if near is None:
        if semitones == 0:
            return list(x)
        return _laid(x, *pitch_marks(x, sr), 2.0 ** (semitones / 12.0))
    target = near * 2.0 ** (semitones / 12.0)
    held = measure(x, sr, near)
    if held is None:              # too short to read: the shift by name
        return list(x) if semitones == 0 else _laid(x, *pitch_marks(x, sr, near / NEAR, near * NEAR), 2.0 ** (semitones / 12.0))
    if abs(1200 * math.log2(target / held)) <= IN_TUNE:
        return list(x)
    marks, periods = pitch_marks(x, sr, near / NEAR, near * NEAR)
    ratio = target / held
    for _ in range(TRIES):
        out = _laid(x, marks, periods, ratio)
        got = measure(out, sr, target)
        if got is None or abs(1200 * math.log2(target / got)) <= IN_TUNE:
            break
        ratio *= target / got
    return out
