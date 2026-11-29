"""Second opinion on a consonant the recognizer did not hear, from the sound itself (Praat).

Around the place the consonant was lined up (+-0.12 s):
- "y" (Y): the second resonance jumps up at the word's start (to 1900 Hz or more, or 300 Hz over the
  vowel that follows);
- "w" (W): the second resonance dips (to 800 Hz or less, or 150 Hz under the vowel that follows),
  with the level dropping by at least 3 dB;
- every other consonant (v, the voiced th, m, n, l, r...): the voice narrows or closes, so the
  level dips by at least 6 dB against the sound on both sides.

Usage: python verify_consonants.py <vocal.wav> [--offset=s] <time:PHONEME> ...   (time = song time)
Prints one line per query ending in "-> present" or "-> missing".
"""
import sys

import numpy as np
import parselmouth

wav = sys.argv[1]
OFF = next((float(a.split("=")[1]) for a in sys.argv[2:] if a.startswith("--offset=")), 0.0)
qs = [a.split(":") for a in sys.argv[2:] if not a.startswith("--")]
snd = parselmouth.Sound(wav)
if snd.n_channels > 1:
    snd = snd.convert_to_mono()
F = snd.to_formant_burg(time_step=0.01, max_number_of_formants=5, maximum_formant=5000, window_length=0.025)
I = snd.to_intensity(time_step=0.01)


def series(get, a, b):
    v = [get(t) for t in np.arange(a, b, 0.01)]
    return np.array([x for x in v if x == x])


for tq, ph in qs:
    t = float(tq) - OFF
    lv = lambda a, b: series(I.get_value, t + a, t + b)
    f2 = lambda a, b: series(lambda x: F.get_value_at_time(2, x), t + a, t + b)
    edges = [np.median(x) for x in (lv(-0.12, -0.06), lv(0.06, 0.12)) if len(x)]
    mid = lv(-0.06, 0.06)
    dip = (min(edges) - mid.min()) if edges and len(mid) else 0.0
    after = f2(0.08, 0.16)
    ref = np.median(after) if len(after) else np.nan
    near = f2(-0.08, 0.08)
    if ph == "Y":
        ok = len(near) and (near.max() >= 1900 or near.max() >= ref + 300)
        why = f"F2 peak {near.max():.0f} Hz, vowel after {ref:.0f} Hz" if len(near) else "no F2"
    elif ph == "W":
        ok = len(near) and (near.min() <= 800 or near.min() <= ref - 150) and dip >= 3
        why = (f"F2 low {near.min():.0f} Hz, vowel after {ref:.0f} Hz, level dip {dip:.0f} dB" if len(near) else "no F2")
    else:
        ok = dip >= 6
        why = f"level dip {dip:.0f} dB"
    print(f"  {float(tq):.3f} {ph}: {why} -> {'present' if ok else 'missing'}")
