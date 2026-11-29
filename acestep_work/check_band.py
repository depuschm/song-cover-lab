"""Check an instrumental band track against the band guide's chords and beat grid.

Usage: python check_band.py <band.wav>
1. Chords: chroma per bar vs. the expected chord; the expected chord must beat all
   24 major/minor triads and the guide's other chords.
2. Beat grid: how far the onsets sit from the 144 bpm grid (best global shift, and
   the share of grid beats that have an onset within 60 ms after that shift).
"""
import sys

import librosa
import numpy as np

sys.path.insert(0, "/home/claude/acestep_work")
from make_band_guide import BARS  # noqa: E402
from make_guide import A7, BEAT, Bm, D, E7, G  # noqa: E402

NAMES = {id(D): "D", id(G): "G", id(A7): "A7", id(Bm): "Bm", id(E7): "E7"}
PC = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def template(pcs):
    v = np.zeros(12)
    v[list(pcs)] = 1
    return v / np.linalg.norm(v)


chord_pcs = {"D": {2, 6, 9}, "G": {7, 11, 2}, "A7": {9, 1, 4, 7}, "Bm": {11, 2, 6}, "E7": {4, 8, 11, 2}}
cands = {n: template(p) for n, p in chord_pcs.items()}
for r in range(12):
    cands.setdefault(PC[r], template({r, (r + 4) % 12, (r + 7) % 12}))
    cands.setdefault(PC[r] + "m", template({r, (r + 3) % 12, (r + 7) % 12}))

y, sr = librosa.load(sys.argv[1], sr=22050, mono=True)
hop = 512
chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop)
t = librosa.times_like(chroma, sr=sr, hop_length=hop)

ok = 0
rows = []
for i, ch in enumerate(BARS):
    want = NAMES[id(ch)]
    a, b = i * 3 * BEAT, (i + 1) * 3 * BEAT
    c = chroma[:, (t >= a) & (t < b)].mean(1)
    c = c / (np.linalg.norm(c) + 1e-9)
    scores = {n: float(c @ v) for n, v in cands.items()}
    best = max(scores, key=scores.get)
    hit = best == want or (want == "A7" and best == "A") or (want == "E7" and best == "E")
    ok += hit
    rows.append(f"bar {i + 1:2d} {a:5.2f}s  want {want:3s} heard {best:3s} {'OK' if hit else 'X'}")
print("\n".join(rows))
print(f"chords: {ok}/{len(BARS)} bars match")

env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
te = librosa.times_like(env, sr=sr, hop_length=hop)
on = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=hop, units="time")
grid = np.arange(0, len(BARS) * 3) * BEAT
best = (0, -1)
for shift in np.arange(-0.2, 0.2001, 0.005):
    s = np.interp(grid + shift, te, env).sum()
    if s > best[1]:
        best = (shift, s)
shift = best[0]
near = [np.min(np.abs(on - (g + shift))) < 0.06 for g in grid if g + shift < te[-1]]
tempo = float(np.atleast_1d(librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=hop)[0])[0])
print(f"beat grid: best shift {shift * 1000:+.0f} ms, {sum(near)}/{len(near)} beats have an onset within 60 ms, "
      f"librosa tempo estimate {tempo:.0f} bpm (target 144)")
