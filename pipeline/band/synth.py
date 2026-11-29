"""Plain piano tones for the chords-only band guide (a song builder renders the guide with these).

The guide is only a map of harmony and timing for ACE-Step, so a simple additive piano is enough:
three decaying harmonics, 5 ms attack, 30 ms release.
"""
import numpy as np

SR = 44100


def hz(m):
    """MIDI note number -> frequency in Hz (A4 = 69 = 440 Hz)."""
    return 440.0 * 2 ** ((m - 69) / 12)


def piano(freq, dur):
    """One piano-like note of `dur` seconds at `freq` Hz."""
    t = np.arange(int(dur * SR)) / SR
    sig = sum(a * np.sin(2 * np.pi * k * freq * t) * np.exp(-t * (2.5 + k)) for k, a in [(1, 1.0), (2, 0.5), (3, 0.2)])
    env = np.minimum(1, t / 0.005) * np.minimum(1, (dur - t) / 0.03)
    return sig * np.clip(env, 0, 1)
