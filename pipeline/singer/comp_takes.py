"""Join two takes of the same part at a rest: take A before the cut, take B after it.
The cut is the middle of the rest given by its index among the target's rests (>= 0.15 s); both
takes must be quiet there (40 dB under their peak), or the cut must lie where the rest gates silence
the track anyway (120 ms after the rest begins until 30 ms before the next word's lead-in), else
nothing is written. 10 ms crossfade.

Usage: python comp_takes.py <takeA.wav> <takeB.wav> <target.json> <rest_index> <out.wav>
"""
import json
import sys

import numpy as np
import soundfile as sf

a_p, b_p, tj, ri, out = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
m = json.load(open(tj))[0]
dur = [float(x) for x in m["duration"].split()]
pit = [int(x) for x in m["note_pitch"].split()]
phs = m["phoneme"].split()
rests, s = [], 0.0
for i, (d, p) in enumerate(zip(dur, pit)):
    if p == 0 and d >= 0.15 and 0 < i < len(dur) - 1:
        k = next((j for j, q in enumerate(phs[i + 1][3:].split("-")) if q[-1].isdigit()), 0)
        rests.append((s, s + d, min(0.03 + 0.05 * k, 0.15)))
    s += d
ra, rb, lead = rests[ri]
gated = ra + 0.12 + 0.01 <= (ra + rb) / 2 <= rb - lead - 0.03 - 0.01
cut = (ra + rb) / 2
A, sr = sf.read(a_p, dtype="float64")
B, sr2 = sf.read(b_p, dtype="float64")
assert sr == sr2
A = A.mean(1) if A.ndim > 1 else A
B = B.mean(1) if B.ndim > 1 else B
n = min(len(A), len(B))
A, B = A[:n], B[:n]
c, f = int(cut * sr), int(0.01 * sr)
for name, x in (("A", A), ("B", B)):
    peak = 20 * np.log10(np.abs(x).max() + 1e-9)
    lvl = 20 * np.log10(np.sqrt((x[c - 2 * f:c + 2 * f] ** 2).mean()) + 1e-9)
    if lvl > peak - 40 and not gated:
        sys.exit(f"take {name} is not quiet at the cut {cut:.2f} s ({lvl:.0f} dB, peak {peak:.0f} dB)")
w = np.linspace(0, 1, f)
y = np.concatenate([A[:c - f // 2], (1 - w) * A[c - f // 2:c - f // 2 + f] + w * B[c - f // 2:c - f // 2 + f],
                    B[c - f // 2 + f:]])
sf.write(out, y.astype(np.float32), sr)
print(f"joined at {cut:.2f} s (rest {ra:.2f}-{rb:.2f} s{', inside the silenced part' if gated else ''}): {a_p} before, {b_p} after; written {out}")
