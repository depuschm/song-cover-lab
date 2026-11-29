"""Put a rendered line into its part: the line's render replaces the part between two cut points
in the rests around the line (10 ms crossfades). The cuts are the middles of those rests (or the
part's start / end); each must lie where both are quiet (40 dB under their peak) or inside the part
of the rest that the rest gate silences anyway, else nothing is written.

Usage: python place_line.py <part.wav> <line.wav> <part_target.json> <rest_before|start> <rest_after|end> <shift_s> <out.wav>
"""
import json
import sys

import numpy as np
import soundfile as sf

part_p, line_p, tj, ra, rb, shift, out = sys.argv[1:8]
shift = float(shift)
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
P, sr = sf.read(part_p, dtype="float64")
L, sr2 = sf.read(line_p, dtype="float64")
assert sr == sr2
P = P.mean(1) if P.ndim > 1 else P
L = L.mean(1) if L.ndim > 1 else L


def cut_at(r):
    if r in ("start", "end"):
        return None, False
    a, b, lead = rests[int(r)]
    c = (a + b) / 2
    return c, a + 0.13 <= c <= b - lead - 0.04


f = int(0.01 * sr)
ca, ga = cut_at(ra)
cb, gb = cut_at(rb)
A = 0 if ca is None else int(ca * sr)
B = len(P) if cb is None else int(cb * sr)
out_sig = P.copy()
for c, g, name in ((ca, ga, "before"), (cb, gb, "after")):
    if c is None:
        continue
    i = int(c * sr)
    for nm, x, j in (("part", P, i), ("line", L, i - int(shift * sr))):
        if j - 2 * f < 0 or j + 2 * f > len(x):
            sys.exit(f"cut {name} at {c:.2f} s lies outside the {nm}")
        peak = 20 * np.log10(np.abs(x).max() + 1e-9)
        lvl = 20 * np.log10(np.sqrt((x[j - 2 * f:j + 2 * f] ** 2).mean()) + 1e-9)
        if lvl > peak - 40 and not g:
            sys.exit(f"the {nm} is not quiet at the cut {name} ({c:.2f} s: {lvl:.0f} dB, peak {peak:.0f} dB)")
seg = np.zeros(B - A)
src0 = A - int(shift * sr)
lo, hi = max(src0, 0), min(src0 + (B - A), len(L))
seg[lo - src0:hi - src0] = L[lo:hi]
w = np.linspace(0, 1, f)
out_sig[A:B] = seg
if ca is not None:
    out_sig[A:A + f] = (1 - w) * P[A:A + f] + w * seg[:f]
if cb is not None:
    out_sig[B - f:B] = (1 - w) * seg[-f:] + w * P[B - f:B]
sf.write(out, out_sig.astype(np.float32), sr)
print(f"line placed from {A / sr:.2f} s to {B / sr:.2f} s of the part (shift {shift:.3f} s); written {out}")
