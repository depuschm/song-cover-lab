"""Correct the pitch of one sung note that is off (Praat PSOLA: the timing and the voice stay as
sung, only that note's pitch moves), then crossfade only that stretch back into the take.

The note is given by its song time; the stretch corrected is where the voice holds that note's
(wrong) pitch around the note's middle, with 30 ms ramps in and out, so the glides into and out of
the neighbouring notes are untouched. Use only for a note off by about a semitone or less, when no
take sings the line right otherwise; check the result with every check afterwards.

Usage: python fix_note_pitch.py <in.wav> <song.json> <offset_s> <note_song_time> <out.wav>
"""
import json
import sys

import numpy as np
import parselmouth
import soundfile as sf
from parselmouth.praat import call

src, song_p, off, t_note, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
notes = json.load(open(song_p))["notes"]
n = min(notes, key=lambda n: abs(n["t"] - t_note))
target = n["pitch"]
snd = parselmouth.Sound(src)
P = snd.to_pitch(time_step=0.005, pitch_floor=70, pitch_ceiling=600)
ts = np.arange(0, snd.duration, 0.005)
hz = np.array([P.get_value_at_time(t) for t in ts])
midi = 69 + 12 * np.log2(np.where(hz > 0, hz, np.nan) / 440)
a0, b0 = n["t"] - off, n["t"] - off + n["dur"]
mid = (ts >= a0 + 0.25 * n["dur"]) & (ts < a0 + 0.75 * n["dur"]) & np.isfinite(midi)
dev = float(np.median(midi[mid] - target))
if abs(dev) < 0.3 or abs(dev) > 1.5:
    sys.exit(f"'{n['syl']}' is off by {dev:+.2f} semitones: nothing to correct here (only 0.3 to 1.5)")
# the stretch holding the wrong pitch, grown out from the note's middle
on = np.isfinite(midi) & (np.abs(midi - (target + dev)) < 0.6)
i = int(np.argmin(np.abs(ts - (a0 + b0) / 2)))
lo = hi = i
while lo > 0 and on[lo - 1]:
    lo -= 1
while hi < len(on) - 1 and on[hi + 1]:
    hi += 1
a, b = ts[lo], ts[hi]
cents = -dev * 100
manip = call(snd, "To Manipulation", 0.01, 70, 600)
pt = call(manip, "Extract pitch tier")
ramp = 0.03
call(pt, "Formula", f"if x < {a} or x > {b} then self else self * 2^(({cents})/1200 * "
                    f"min(1, min((x - {a}) / {ramp}, ({b} - x) / {ramp}))) fi")
call([pt, manip], "Replace pitch tier")
re = call(manip, "Get resynthesis (overlap-add)")
x, sr = sf.read(src, dtype="float64")
x = x.mean(1) if x.ndim > 1 else x
y = re.values[0]
y = np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]
# put only the corrected stretch back, 20 ms crossfades just outside it
f = int(0.02 * sr)
A, B = int((a - 0.01) * sr) - f, int((b + 0.01) * sr) + f
w = np.ones(B - A)
w[:f] = np.linspace(0, 1, f)
w[-f:] = np.linspace(1, 0, f)
z = x.copy()
z[A:B] = (1 - w) * x[A:B] + w * y[A:B]
sf.write(out, z.astype(np.float32), sr)
print(f"'{n['syl']}' at {int(n['t'] // 60)}:{n['t'] % 60:05.2f} was {dev:+.2f} semitones off; corrected "
      f"{(a + off) % 60:.2f}-{(b + off) % 60:.2f} s by {cents:+.0f} cents; written {out}")
