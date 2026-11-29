"""Vowel timing with a wide search window, so vowels that come far too EARLY are caught too
("as well" 0.4 s early). A vowel counts as arrived when its pitch holds for 40 ms.
Usage: python timing_wide.py <wav> <target.json> [song_offset_s]
Prints the worst early/late vowels and a summary line: n, median, 90th pct |lag|, worst."""
import json
import sys

import librosa
import numpy as np

wav, tj = sys.argv[1], sys.argv[2]
off = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
m = json.load(open(tj))[0]
dur = [float(x) for x in m["duration"].split()]
pit = [int(x) for x in m["note_pitch"].split()]
txt = m["text"].split()
y, sr = librosa.load(wav, sr=16000)
f0, _, vp = librosa.pyin(y, fmin=70, fmax=500, sr=sr, hop_length=80, frame_length=1024)
mid = librosa.hz_to_midi(f0)
t = np.arange(len(mid)) * 80 / sr
rows, start, prev_p, prev_end, last = [], 0.0, 0, -1.0, -1.0
for d, p, w in zip(dur, pit, txt):
    if p > 0:
        if not (p == prev_p and abs(prev_end - start) < 0.02):
            on = (np.abs(mid - p) < 0.6) & (vp > 0.3)
            st = np.array([on[i:i + 8].all() for i in range(len(on))])
            idx = np.where((t >= max(start - 0.5, last + 0.06)) & (t < start + min(d, 0.35)) & st)[0]
            if len(idx):
                last = t[idx[0]]
                rows.append((w, start, last - start))
        prev_p, prev_end = p, start + d
    else:
        prev_p = 0
    start += d
lags = np.array([r[2] for r in rows])
bad = [r for r in rows if abs(r[2]) > 0.12]
for w, s, lag in bad:
    tt = s + off
    print(f"   {int(tt // 60)}:{tt % 60:05.2f} '{w}' {lag * 1000:+.0f} ms")
print(f"{wav}: {len(rows)} vowels, median {np.median(lags) * 1000:+.0f} ms, 90% within "
      f"{np.percentile(np.abs(lags), 90) * 1000:.0f} ms, worst {lags[np.argmax(np.abs(lags))] * 1000:+.0f} ms, "
      f"{len(bad)} off by more than 120 ms")
