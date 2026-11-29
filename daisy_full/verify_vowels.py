"""Second opinion on a vowel: compare its resonances (formants F1, F2, from Praat's Burg tracker) with the same voice's
own examples of each vowel elsewhere in the song.

References: for every vowel class, the median F1/F2 over that class's stressed notes of at least
0.4 s (middle 25-75% of each note, voiced frames only). The questioned note is placed against the
references of the vowels given (expected first); the nearest one, in log-frequency distance, wins.
Glides decide between a gliding vowel and a plain one: over the whole voiced note, F2 at the end
minus F2 at the start. An "aɪ"/"eɪ"/"ɔɪ" rises by well over 250 Hz (this voice's "I": +400-560 Hz);
a plain vowel between two tongue-tip consonants ("not") is raised at both ends and barely rises.

Usage: python verify_vowels.py <vocal.wav> <song.json> [--offset=s] <time:EXPECTED:OTHER[:OTHER][@start-end]> ...
  @start-end: measure that stretch (where the recognizer found the vowel) instead of the note's window
  --offset: song time of the file's start (for a single take); references then come from that take
  e.g. 33.75:AA:AY   (the note starting at 33.75 s, expected AA, heard as AY)
"""
import json
import sys

import numpy as np
import parselmouth

wav, song_p = sys.argv[1], sys.argv[2]
OFF = next((float(a.split("=")[1]) for a in sys.argv[3:] if a.startswith("--offset=")), 0.0)
qs = [a.split("@")[0].split(":") + ([a.split("@")[1]] if "@" in a else []) for a in sys.argv[3:] if not a.startswith("--")]
notes = json.load(open(song_p))["notes"]
snd = parselmouth.Sound(wav)
if snd.n_channels > 1:
    snd = snd.convert_to_mono()
FMT = snd.to_formant_burg(time_step=0.01, max_number_of_formants=5, maximum_formant=5000, window_length=0.025)
PIT = snd.to_pitch(time_step=0.01, pitch_floor=70, pitch_ceiling=500)


def formants(a, b):
    out = []
    for t in np.arange(a, b, 0.01):
        if PIT.get_value_at_time(t) != PIT.get_value_at_time(t):   # unvoiced (nan)
            continue
        f1, f2 = FMT.get_value_at_time(1, t), FMT.get_value_at_time(2, t)
        if f1 == f1 and f2 == f2:
            out.append([f1, f2])
    return np.array(out)


def glide(n):
    a, b = n["t"] - OFF - 0.1, n["t"] - OFF + n["dur"] + 0.05
    f = formants(max(a, 0), min(b, snd.duration))
    if len(f) < 6:
        return None
    k = len(f)
    return float(np.median(f[int(0.8 * k):, 1]) - np.median(f[int(0.1 * k):max(int(0.3 * k), int(0.1 * k) + 1), 1]))


RISING = {"AY", "EY", "OY"}


def note_f(n):
    a, d = n["t"] - OFF, n["dur"]
    if a < 0 or a + d > snd.duration:
        return None
    f = formants(a + 0.25 * d, a + 0.75 * d)
    if len(f) < 3:
        return None
    half = len(f) // 2
    return np.median(f[:, 0]), np.median(f[:, 1]), np.median(f[half:, 1]) - np.median(f[:half, 1])


refs = {}
for n in notes:
    v = next((p for p in n["ph"] if p[-1].isdigit()), None)
    if v and v.endswith("1") and n["dur"] >= 0.4 and n.get("type") != 3:
        r = note_f(n)
        if r:
            refs.setdefault(v[:-1], []).append(r)
ref = {c: (np.median([x[0] for x in v]), np.median([x[1] for x in v]), len(v)) for c, v in refs.items()}
print("voice's own vowels (F1, F2, notes): " + ", ".join(f"{c} {f1:.0f}/{f2:.0f} ({k})" for c, (f1, f2, k) in sorted(ref.items())))
for q in qs:
    span = q[-1] if "-" in q[-1] and q[-1][0].isdigit() else None
    t0, cands = float(q[0]), [c for c in q[1:] if c != span]
    n = min(notes, key=lambda n: abs(n["t"] - t0))
    if span:   # measure where the recognizer found the vowel (the singer's timing), not the score's window
        a_, b_ = map(float, span.split("-"))
        n = dict(n, t=a_, dur=max(b_ - a_, 0.06))
    r = note_f(n)
    if r is None:
        print(f"  {t0:.2f} '{n['syl']}': too little voiced sound to measure")
        continue
    d = {c: np.hypot(np.log(r[0] / ref[c][0]), np.log(r[1] / ref[c][1])) for c in cands if c in ref}
    best = min(d, key=d.get)
    g = glide(n)
    exp = cands[0]
    if g is not None and best in RISING and exp not in RISING and g < 250:
        best = exp          # no rise: not the gliding vowel
    elif g is not None and exp in RISING and best not in RISING and g >= 250:
        best = exp          # it rises: the expected gliding vowel
    print(f"  {int(n['t'] // 60)}:{n['t'] % 60:05.2f} '{n['syl']}' F1 {r[0]:.0f} F2 {r[1]:.0f} (F2 moves {r[2]:+.0f} Hz): "
          + ", ".join(f"{c} {d[c]:.2f}" for c in cands if c in d) + (f", glide {g:+.0f} Hz" if g is not None else "") + f" -> closest {best}")
