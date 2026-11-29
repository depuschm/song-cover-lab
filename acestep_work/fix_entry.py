"""Move a vocal's first note later without touching the rest: cut time out of the middle of
the (long, steady) first note and add the same amount of silence before it.

Usage: python fix_entry.py <vocal.wav> <target_onset_s> <note1_end_s> <out.wav>
target_onset_s = where the first note should start (score time in this file),
note1_end_s   = where the second note starts; nothing after it moves.
The cut is a pitch-synchronous splice (best-matching point within 12 ms) with a 60 ms crossfade.
"""
import sys

import librosa
import numpy as np
import soundfile as sf

path, target, note1_end, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
y, sr = sf.read(path, dtype="float32")
if y.ndim > 1:
    y = y.mean(1)

rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=120)[0]
t = librosa.times_like(rms, sr=sr, hop_length=120)
onset = float(t[np.argmax(rms > 0.1 * rms.max())])
d = target - onset
if d <= 0.01:
    sys.exit(f"onset {onset:.3f}s is not early (target {target:.3f}s); nothing to do")
n = int(round(d * sr))

# splice inside the steady middle of the first note
mid = int(((onset + note1_end) / 2) * sr)
fade = int(0.06 * sr)
a = mid - n // 2                       # cut [a, a + n)
search = int(0.012 * sr)
ref = y[a - fade:a]
best, best_k = -np.inf, 0
for k in range(-search, search + 1):   # find the restart point that best continues the waveform
    seg = y[a + n + k - fade:a + n + k]
    c = float(np.dot(ref, seg) / (np.linalg.norm(ref) * np.linalg.norm(seg) + 1e-9))
    if c > best:
        best, best_k = c, k
b = a + n + best_k
ramp = np.sin(np.linspace(0, np.pi / 2, fade)) ** 2
joined = y[a - fade:a] * (1 - ramp) + y[b - fade:b] * ramp
cut = np.concatenate([y[:a - fade], joined, y[b:]])
removed = len(y) - len(cut)

# put the same amount of silence just before the onset (in the lead-in)
ins = max(0, int((onset - 0.05) * sr))
fixed = np.concatenate([cut[:ins], np.zeros(removed, dtype=cut.dtype), cut[ins:]])
sf.write(out, fixed, sr)
print(f"onset was {onset:.3f}s, target {target:.3f}s: cut {removed / sr * 1000:.0f} ms at {a / sr:.2f}s "
      f"(match {best:.2f}), inserted it before the onset; length unchanged ({len(fixed) == len(y)})")
