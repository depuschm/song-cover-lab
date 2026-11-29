"""Vowel timing of one part: when each note's vowel reaches its pitch, relative to the score.
Usage: python measure_timing.py <wav> <target.json>"""
import json, sys
import librosa, numpy as np
m = json.load(open(sys.argv[2]))[0]
dur = [float(x) for x in m["duration"].split()]; pit = [int(x) for x in m["note_pitch"].split()]
y, sr = librosa.load(sys.argv[1], sr=16000)
f0, _, vp = librosa.pyin(y, fmin=70, fmax=500, sr=sr, hop_length=80, frame_length=1024)
mid = librosa.hz_to_midi(f0); t = np.arange(len(mid)) * 80 / sr
lags, ok, n, start, prev_p, prev_end = [], 0, 0, 0.0, 0, -1
for d, p in zip(dur, pit):
    if p > 0:
        if not (p == prev_p and abs(prev_end - start) < 0.02):
            w = np.where((t >= start - 0.2) & (t < start + min(d, 0.35)) & (np.abs(mid - p) < 0.6) & (vp > 0.3))[0]
            if len(w): lags.append(t[w[0]] - start)
        sel = (t >= start + d * 0.3) & (t < start + d * 0.85) & ~np.isnan(mid)
        if sel.sum() >= 2:
            n += 1; ok += abs(np.median(mid[sel]) - p) < 0.6
        prev_p, prev_end = p, start + d
    else:
        prev_p = 0
    start += d
lags = np.array(lags)
print(f"{sys.argv[1]}: vowel lag median {np.median(lags)*1000:+.0f} ms, 90% within {np.percentile(np.abs(lags),90)*1000:.0f} ms, "
      f"worst {lags[np.argmax(np.abs(lags))]*1000:+.0f} ms; pitch {ok}/{n}")
