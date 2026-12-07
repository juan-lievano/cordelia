"""The sustained additive tone of the degrees and melody drills."""

import math

from .base import SAMPLE_RATE, cached

# The note's harmonics, as in play_ambient_drone.py: no 5th (a major third
# would fight the minor scales), each rolled off the higher it sits so a low
# note keeps its warmth and a high one thins towards a sine.
HARMONICS = ((1, 1.00), (2, 0.30), (3, 0.12), (4, 0.06))
# The bass voice: the ear hears 50 Hz some 20 dB fainter than the same level at 200 Hz, and
# small speakers give little of it, so a low note is heard mostly from its overtones: there
# are more of them (still no 5th or 7th), under a fundamental that stays the strongest so
# the note is not heard an octave up, and the whole note is BASS_GAIN louder, about what the
# mix has room for over the drone. (2026-11-14: fundamental strongest and no gain was "quite
# faint" on closed headphones; the octave at 1.00 over a fundamental at 0.60 was too strong.)
BASS_HARMONICS = ((1, 1.00), (2, 0.55), (3, 0.45), (4, 0.25), (6, 0.12), (8, 0.06))
BASS_GAIN = 1.9
# Under BASS_KNEE the bass voice falls off again, as (f / BASS_KNEE) ** BASS_TILT: 1.8 dB less at
# E1, 0.8 at B1, nothing from E2 up. Since 2026-11-14: the lowest notes were a little much
# on desk speakers (and shook the desk); at first a tilt of 0.5 (3 dB at E1), which left the
# very lowest too soft.
BASS_KNEE = 82.41            # E2
BASS_TILT = 0.3
# Under RICH_FROM the tone takes on the bass voice's overtones, the lower the more, and all of
# them from RICH_TO down. Since 2026-12-07: with four harmonics and the first far the strongest,
# a note under the middle-register tonic (the wide range's lowest octave, the chord under an
# opening scale) was a bare hum by the drone's loudest partials, hard to tell from them.
RICH_FROM, RICH_TO = 220.0, 110.0      # A3, A2
TONE_DAMPING = 1000.0        # Hz: a partial here is at half strength
TONE_TILT = 0.6              # level falls as (TONE_ANCHOR / f) ** TILT, ~3.6 dB an octave
TONE_ANCHOR = 196.0          # G3: the lowest question note keeps full level
ATTACK = 0.08                # seconds, raised cosine
RELEASE_SHARE = 0.35         # of the note, spent fading out


def partials(freq, harmonics=HARMONICS):
    out = [(h, level / (1.0 + (h * freq / TONE_DAMPING) ** 2)) for h, level in harmonics]
    total = sum(level for _, level in out)
    return [(h, level / total) for h, level in out]


def harmonics_at(freq):
    """The tone's harmonics for a note at freq."""
    w = min(1.0, max(0.0, math.log2(RICH_FROM / freq) / math.log2(RICH_FROM / RICH_TO)))
    if not w:
        return HARMONICS
    plain = dict(HARMONICS)
    return tuple((h, (1 - w) * plain.get(h, 0.0) + w * level) for h, level in BASS_HARMONICS)


def tone(t, f, parts):
    return sum(level * math.sin(2 * math.pi * h * f * t) for h, level in parts)


def segment(freq, n, level, bass=False, fade=None):
    """A whole note of n samples as a list, its last `fade` samples the fade-out (None: RELEASE_SHARE of it)."""
    def make():
        attack = max(1, int(SAMPLE_RATE * ATTACK))
        release = max(1, int(n * RELEASE_SHARE) if fade is None else min(n, fade))
        parts = partials(freq, BASS_HARMONICS if bass else harmonics_at(freq))
        gain = level * min(1.0, (TONE_ANCHOR / freq) ** TONE_TILT) * (BASS_GAIN * min(1.0, (freq / BASS_KNEE) ** BASS_TILT) if bass else 1.0)
        seg = []
        for i in range(n):
            t = i / SAMPLE_RATE
            env = 1.0 if i >= attack else 0.5 - 0.5 * math.cos(math.pi * i / attack)
            remaining = n - i
            if remaining < release:
                env *= 0.5 - 0.5 * math.cos(math.pi * remaining / release)
            seg.append(gain * env * tone(t, freq, parts))
        return seg
    return cached(("bass" if bass else "tone", round(freq, 2), n, round(level, 4), fade), make)
