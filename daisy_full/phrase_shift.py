"""Minimal, safe timing edit: inside a phrase nothing is touched; each phrase (the notes between two
rests of the score) moves as one piece, and every rest is made silent.

1. Phrases = notes between rests of >= 0.15 s. Each phrase is cut at the middle of the rests around
   it and moved as a whole by minus its median vowel lag (at most 100 ms), so the singer's words,
   breaks and phrasing inside it stay exactly as sung.
2. Rests: the voice fades out 60-120 ms after the rest begins (the written end of the note) and is
   silent until the next phrase's lead-in (30 ms + 50 ms per leading consonant, at most 150 ms,
   before the note), with a 30 ms fade-in.
No stretching, no cuts inside a phrase.

Usage: python phrase_shift.py <in.wav> <target.json> <out.wav>
"""
import json
import sys

import librosa
import numpy as np
import soundfile as sf

src, tj, out = sys.argv[1:4]
m = json.load(open(tj))[0]
dur = [float(x) for x in m["duration"].split()]
pit = [int(x) for x in m["note_pitch"].split()]
phs = m["phoneme"].split()
y, SR = sf.read(src, dtype="float64")
if y.ndim > 1:
    y = y.mean(1)
y16 = librosa.resample(y, orig_sr=SR, target_sr=16000)
hop = 80
f0, _, vp = librosa.pyin(y16, fmin=60, fmax=500, sr=16000, hop_length=hop, frame_length=1024)
mid = librosa.hz_to_midi(f0)
t = np.arange(len(mid)) * hop / 16000

notes, s = [], 0.0
for d, p, ph in zip(dur, pit, phs):
    if p > 0:
        k = next((j for j, q in enumerate(ph[3:].split("-")) if q[-1].isdigit()), 0)
        notes.append({"t": s, "dur": d, "p": p, "lead": min(0.03 + 0.05 * k, 0.15)})
    s += d
total = len(y) / SR

# phrases and their cut points (middle of each rest)
phrases, cur = [], [notes[0]]
for a, b in zip(notes, notes[1:]):
    if b["t"] - (a["t"] + a["dur"]) >= 0.15:
        phrases.append(cur)
        cur = []
    cur.append(b)
phrases.append(cur)
cuts = [0.0]
for p1, p2 in zip(phrases, phrases[1:]):
    end = p1[-1]["t"] + p1[-1]["dur"]
    cuts.append((end + p2[0]["t"]) / 2)
cuts.append(total)


def vowel_lag(nt):
    on = (np.abs(mid - nt["p"]) < 0.6) & (vp > 0.3)
    w = [i for i in np.where((t >= nt["t"] - 0.2) & (t < nt["t"] + min(nt["dur"], 0.35)))[0] if on[i:i + 8].all()]
    return t[w[0]] - nt["t"] - 0.015 if w else None


yo = np.zeros_like(y)
fade = int(0.01 * SR)
shifts = []
for i, ph in enumerate(phrases):
    lags = [x for x in (vowel_lag(nt) for nt in ph) if x is not None]
    sh = float(np.clip(-np.median(lags), -0.10, 0.10)) if lags else 0.0
    shifts.append(sh)
    a, b = int(cuts[i] * SR), int(cuts[i + 1] * SR)
    seg = y[a:b].copy()
    if i:
        seg[:fade] *= np.linspace(0, 1, fade)
    seg[-fade:] *= np.linspace(1, 0, fade)
    ja = a + int(sh * SR)
    if ja < 0:
        seg, ja = seg[-ja:], 0
    seg = seg[: len(yo) - ja]
    yo[ja:ja + len(seg)] += seg

env = np.ones(len(yo))
for p1, p2 in zip(phrases, phrases[1:]):
    a = p1[-1]["t"] + p1[-1]["dur"]
    b = p2[0]["t"]
    off_a, off_b = int((a + 0.06) * SR), int((a + 0.12) * SR)
    on_b = int((b - p2[0]["lead"]) * SR)
    on_a = on_b - int(0.03 * SR)
    if on_a <= off_b:
        continue
    env[off_a:off_b] = np.minimum(env[off_a:off_b], np.linspace(1, 0, off_b - off_a))
    env[off_b:on_a] = 0
    env[on_a:on_b] = np.minimum(env[on_a:on_b], np.linspace(0, 1, on_b - on_a))
yo *= env
sf.write(out, yo.astype(np.float32), SR)
print(f"{len(phrases)} phrases moved as a whole ({', '.join(f'{x * 1000:+.0f}' for x in shifts)} ms); "
      f"rests enforced; written {out}")
