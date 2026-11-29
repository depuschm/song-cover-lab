"""Per part, keep the vocal-aligned version only if it is at least as accurate in pitch as before;
otherwise move the whole part earlier by its median vowel lag (keeps every note's shape).

Usage: python choose_alignment.py <final.wav> <aligned.wav> <target.json> <out.wav>
"""
import json
import sys

import librosa
import numpy as np
import soundfile as sf

fin, ali, tj, out = sys.argv[1:5]
m = json.load(open(tj))[0]
dur = [float(x) for x in m["duration"].split()]
pit = [int(x) for x in m["note_pitch"].split()]


def stats(path):
    y, sr = librosa.load(path, sr=16000)
    f0, _, vp = librosa.pyin(y, fmin=70, fmax=500, sr=sr, hop_length=80, frame_length=1024)
    mid = librosa.hz_to_midi(f0)
    t = np.arange(len(mid)) * 80 / sr
    lags, ok, start, prev_p, prev_end = [], 0, 0.0, 0, -1.0
    for d, p in zip(dur, pit):
        if p > 0:
            if not (p == prev_p and abs(prev_end - start) < 0.02):
                on = (np.abs(mid - p) < 0.6) & (vp > 0.3)
                st = np.array([on[i:i + 8].all() for i in range(len(on))])
                w = np.where((t >= start - 0.15) & (t < start + min(d, 0.35)) & st)[0]
                if len(w):
                    lags.append(t[w[0]] - start)
            sel = (t >= start + d * 0.3) & (t < start + d * 0.85) & ~np.isnan(mid)
            ok += sel.sum() >= 2 and abs(np.median(mid[sel]) - p) < 0.6
            prev_p, prev_end = p, start + d
        else:
            prev_p = 0
        start += d
    lags = np.array(lags)
    return ok, np.median(lags), np.percentile(np.abs(lags - 0.015), 90)


pb, lb, sb = stats(fin)
pa, la, sa = stats(ali)
if pa >= pb:
    y, sr = sf.read(ali)
    how = f"aligned (pitch {pa} vs {pb}; vowel spread 90% {sa * 1000:.0f} ms vs {sb * 1000:.0f} ms)"
else:
    y, sr = sf.read(fin)
    shift = int(round(min(max(lb - 0.015, 0), 0.08) * sr))
    y = np.concatenate([y[shift:], np.zeros(shift)])
    how = f"shifted earlier by {shift / sr * 1000:.0f} ms (alignment would cost pitch: {pa} vs {pb})"
sf.write(out, y, sr)
print(f"{out}: {how}")
