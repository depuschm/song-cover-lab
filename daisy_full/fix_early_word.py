"""Move a word that starts much too early after a held note (no rest between them in the score).

Rule: after a held note (>= 0.6 s), the next word may start at most 120 ms before its lead-in
(30 ms + 50 ms per leading consonant before the note). Beyond that, the held note is lengthened by
repeating a piece of its own steady vowel, and the same amount is taken from the steady vowel of the
early word. The held note's ending consonant, the singer's break and the early word's start all move
later together; everything after the early word's vowel stays where it was. Both splices are aligned
to the voice's pitch period (30 ms crossfades) and placed where the two sides match best.

Usage: python fix_early_word.py <in.wav> <target.json> <out.wav>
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
x, SR = sf.read(src, dtype="float64")
if x.ndim > 1:
    x = x.mean(1)
HOP = 80
FR = HOP / 16000
s16 = librosa.resample(x, orig_sr=SR, target_sr=16000)
db = 20 * np.log10(librosa.feature.rms(y=s16, frame_length=320, hop_length=HOP)[0] + 1e-6)
f0, _, vp = librosa.pyin(s16, fmin=60, fmax=500, sr=16000, hop_length=HOP, frame_length=1024)
n = min(len(db), len(f0))
db, vp, mid = db[:n], vp[:n], librosa.hz_to_midi(f0[:n])
t = np.arange(n) * FR
X = int(0.03 * SR)

notes, s = [], 0.0
for d, p, ph in zip(dur, pit, phs):
    if p > 0:
        k = next((j for j, q in enumerate(ph[3:].split("-")) if q[-1].isdigit()), 0)
        notes.append({"t": s, "dur": d, "lead": min(0.03 + 0.05 * k, 0.15), "ph": ph[3:]})
    s += d


def steady_run(a, b):
    """Longest voiced stretch in [a, b) with stable pitch (+-0.5 st) and level (+-4 dB)."""
    sel = np.where((t >= a) & (t < b))[0]
    vo = sel[(vp[sel] > 0.3) & np.isfinite(mid[sel])]
    if len(vo) < 5:
        return None
    pm, dm = np.median(mid[vo]), np.median(db[vo])
    ok = (vp[sel] > 0.3) & (np.abs(np.nan_to_num(mid[sel], nan=0) - pm) < 0.5) & (np.abs(db[sel] - dm) < 4)
    best, i = (0, -1), 0
    while i < len(sel):
        if ok[i]:
            k = i
            while k + 1 < len(sel) and ok[k + 1]:
                k += 1
            if k - i > best[1] - best[0]:
                best = (i, k)
            i = k + 1
        else:
            i += 1
    if best[1] <= best[0]:
        return None
    return t[sel[best[0]]], t[sel[best[1]]] + FR


def best_splice(ra, rb, e0, sig):
    """Place S in [ra, rb] and amount e near e0 (+-6 ms) so that sig around S matches sig around S+e."""
    best = (None, e0, -2.0)
    for S in range(int((ra + 0.02) * SR), int((rb - 0.02) * SR) - e0 - X // 2, int(0.005 * SR)):
        ref = sig[S - X // 2:S + X // 2]
        for e in range(max(int(0.01 * SR), e0 - int(0.006 * SR)), e0 + int(0.006 * SR) + 1, 2):
            if S + e + X // 2 > int((rb - 0.005) * SR):
                continue
            c = sig[S + e - X // 2:S + e + X // 2]
            r = float(np.dot(ref, c) / (np.linalg.norm(ref) * np.linalg.norm(c) + 1e-12))
            if r > best[2]:
                best = (S, e, r)
    return best


fixes = []
y = x.copy()
for n1, n2 in zip(notes, notes[1:]):
    if n2["t"] - (n1["t"] + n1["dur"]) >= 0.15 or n1["dur"] < 0.6:
        continue
    sel = (t >= n2["t"]) & (t < n2["t"] + n2["dur"])
    thr = np.percentile(db[sel], 80) - 20
    w = np.where((t >= n2["t"] - 0.5) & (t < n2["t"] + 0.05))[0]
    q = w[db[w] < thr]
    runs = []
    if len(q):
        s0 = q[0]
        for a, b in zip(q, q[1:]):
            if b != a + 1:
                runs.append((s0, a)); s0 = b
        runs.append((s0, q[-1]))
    runs = [r for r in runs if r[1] - r[0] + 1 >= 5]
    if not runs:
        continue
    brk_a, onset = t[runs[-1][0]], t[runs[-1][1]] + 0.005
    early = (n2["t"] - n2["lead"]) - onset
    if early <= 0.12:
        continue
    E = min(early - 0.02, 0.30)
    r1 = steady_run(n1["t"] + 0.08, brk_a - 0.04)                    # held vowel before the break
    r2 = steady_run(onset + 0.04, onset + n2["dur"] + 0.15)           # the early word's vowel
    L1 = r1[1] - r1[0] if r1 else 0
    L2 = r2[1] - r2[0] if r2 else 0
    E = min(E, L1 - 0.06, L2 - 0.06)
    if E < 0.03:
        print(f"   EARLY WORD NOT FIXED: '{n2['ph']}' at {n2['t']:.2f} s, {early * 1000:.0f} ms early; "
              f"steady vowels {L1 * 1000:.0f} / {L2 * 1000:.0f} ms")
        continue
    e0 = int(E * SR)
    S1, e1, c1 = best_splice(r1[0], r1[1], e0, y)
    S2, e2, c2 = best_splice(r2[0], r2[1], e1, y)
    if S1 is None or S2 is None:
        print(f"   EARLY WORD NOT FIXED: '{n2['ph']}' at {n2['t']:.2f} s (no splice place)")
        continue
    # A = y[:S1+e1] | B = y[S1:S2] | C = y[S2+e2:], 30 ms crossfades at both joins
    wv = np.linspace(0, 1, X)
    A = y[:S1 + e1 - X // 2]
    j1 = (1 - wv) * y[S1 + e1 - X // 2:S1 + e1 + X // 2] + wv * y[S1 - X // 2:S1 + X // 2]
    B = y[S1 + X // 2:S2 - X // 2]
    j2 = (1 - wv) * y[S2 - X // 2:S2 + X // 2] + wv * y[S2 + e2 - X // 2:S2 + e2 + X // 2]
    C = y[S2 + e2 + X // 2:]
    z = np.concatenate([A, j1, B, j2, C])
    z = z[:len(y)] if len(z) >= len(y) else np.concatenate([z, np.zeros(len(y) - len(z))])
    y = z
    fixes.append((n2["t"], n1["ph"], n2["ph"], early, e1 / SR, c1, c2, (e1 - e2) / SR))

sf.write(out, y.astype(np.float32), SR)
for b, w1, w2, early, e, c1, c2, d in fixes:
    print(f"   early word fixed: '{w1}' -> '{w2}' at {b:.2f} s was {early * 1000:.0f} ms early; held note "
          f"{e * 1000:.0f} ms longer (match {c1:.2f}), word's vowel {e * 1000:.0f} ms shorter (match {c2:.2f}); "
          f"rest of the part moved {d * 1000:+.1f} ms")
print(f"   early words after held notes: {len(fixes)} fixed; written {out}")
