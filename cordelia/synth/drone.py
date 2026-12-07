"""The breathing drone that holds for the whole score."""

import itertools
import math
import operator

from .base import SAMPLE_RATE, midi_to_freq

DRONE_LEVEL = 0.317          # down from 0.40 with the root an octave up: the
                             # same energy sits where the ear is more sensitive;
                             # then a further dB off, the ears felt pressed after a session (0.24);
                             # then up with the sub-octave and the core (2026-11-12, 0.288, and
                             # again 0.317 with the core) so the other partials stay exactly as loud

# Drone partials as harmonics of the root, which sits two octaves under the
# middle-register tonic (C2 for C, 65 Hz: the old C1 root was mostly below
# what laptop speakers reproduce, and a weight on the ears in headphones).
# (harmonic, level, floor, slowest breath, quickest breath): each partial
# swells on its own LFO, a cosine between floor and 1, with a period drawn
# once from that range. The core (2 and 4) and the sub-octave breathe over
# tens of seconds and never drop below their floor, so the key never
# wavers; the fifths and the shimmer above move a little quicker, for some
# colour, but still over several seconds: faster than that, and with more
# partials, the drone stopped sounding like one thing. No 5th harmonic (a
# major third would fight the minor scales) and no 7th.
PARTIALS = (
    (1, 0.65, 0.50, 22.0, 45.0),    # sub-octave (0.55 until 2026-11-12: +1.4 dB, a touch more bass)
    (2, 1.70, 0.60, 18.0, 40.0),    # core (1.00 until 2026-11-12, then 1.40, then 1.70: +4.6 dB in all, the octave clearer)
    (3, 0.24, 0.15, 11.0, 22.0),    # fifth
    (4, 0.35, 0.35, 18.0, 40.0),    # core, octave up: the mid-register tonic
    (6, 0.14, 0.05, 9.0, 18.0),     # fifth
    (8, 0.14, 0.05, 9.0, 18.0),     # two octaves up
    (12, 0.06, 0.00, 7.0, 15.0),    # shimmer
    (16, 0.03, 0.00, 7.0, 15.0),    # shimmer, octave up
)


# Above this the partials are turned down 12 dB an octave, so the top of the drone sits at the
# same place whatever the root. Since 2026-11-14: with the root an octave up (melody's low
# register, B3 for B) the shimmer was at 3 and 4 kHz, where the ear is keenest, and stood out as
# a whistle of its own on small speakers. Under the knee (every partial for a root up to C2,
# all but the shimmer for the middle register's other keys) nothing changes.
ROLLOFF_HZ = 1050.0


# The root is G1 to F#2, and the higher it is the louder the same drone is heard (and the nearer
# the low notes over it): TILT_DB less for each octave the root is over G1, an octave at most, so
# 0.1 dB off in Ab and 1.3 in F. Since 2026-12-07, by ear: 1.5 dB off was right in F and far too
# quiet in Ab.
TILT_FROM = 49.0             # G1
TILT_DB = 1.6


def tilt(root):
    return 10 ** (-TILT_DB * min(1.0, max(0.0, math.log2(root / TILT_FROM))) / 20)


def rolloff(freq):
    return min(1.0, (ROLLOFF_HZ / freq) ** 2)


# The table is a whole number of samples, and so the drone's pitch is the sample rate over a
# whole number: with one cycle in it the root was up to 4 cents off the notes over it (3 in
# Eb, E, F and F#, where the tonic beat against the drone every two seconds; none in G). Since
# 2026-12-07 it is as many cycles as put the root nearest its pitch in at most this long,
# which is within a twentieth of a cent in every key.
TABLE_SECONDS = 0.5
BREATH_SAMPLES = 256         # the partials' levels are set again this often (12 ms), as they were once a cycle


def tuned(freq):
    """(samples, cycles) of the table for a root at freq: the pair nearest it in pitch, the shorter of two as near."""
    longest = max(2, int(SAMPLE_RATE * TABLE_SECONDS))
    pairs = [(max(2, round(SAMPLE_RATE * k / freq)), k) for k in range(1, max(1, int(longest * freq / SAMPLE_RATE)) + 1)]
    return min((p for p in pairs if p[0] <= longest or p[1] == 1), key=lambda p: (round(abs(math.log2(SAMPLE_RATE * p[1] / p[0] / freq)), 7), p[0]))


class Drone:
    """A few cycles of each partial, tabulated once, and an LFO per partial."""

    def __init__(self, midi, rng):
        self.period, cycles = tuned(midi_to_freq(midi))
        p = self.period
        self.tables = [[math.sin(2 * math.pi * h * cycles * i / p) for i in range(p)] for h, *_ in PARTIALS]
        root = SAMPLE_RATE * cycles / p
        self.lfos = [(level * rolloff(h * root), floor, rng.uniform(slow, quick), rng.uniform(0, 2 * math.pi))
                     for h, level, floor, slow, quick in PARTIALS]
        self.scale = DRONE_LEVEL * tilt(root) / sum(level for _, level, *_ in PARTIALS)

    def amps(self, seconds):
        out = []
        for level, floor, period, phase in self.lfos:
            breath = 0.5 - 0.5 * math.cos(2 * math.pi * seconds / period + phase)
            out.append(self.scale * level * (floor + (1.0 - floor) * breath))
        return out

    def block(self, start, n):
        """n samples from sample `start`, which must be a multiple of the period."""
        out = []
        pos = 0
        while pos < n:
            # the amplitudes hold for BREATH_SAMPLES, then that much of each table
            # is scaled and summed at C speed: no per-sample Python
            at = pos % self.period
            size = min(BREATH_SAMPLES, self.period - at, n - pos)
            some = [0.0] * size
            for a, table in zip(self.amps((start + pos) / SAMPLE_RATE), self.tables):
                some = list(map(operator.add, some, map(operator.mul, itertools.islice(table, at, at + size), itertools.repeat(a))))
            out.extend(some)
            pos += size
        return out
