"""Repair stutters in a SoulX render: where the voice stops inside a sustained note and restarts
the syllable, replace the gap (and the restart's attack) by stretching the steady vowel that came
just before it. Total length and everything else stay unchanged.

Usage: python repair_stutter.py <in.wav> <target.json> <out.wav>
Uses the same detection as find_stutters.py. Prints what it repaired.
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
txt = m["text"].split()
phs = m["phoneme"].split()
UNVOICED_END = {"P", "T", "K", "F", "S", "SH", "TH", "CH", "HH"}
y, SR = sf.read(src, dtype="float32")
if y.ndim > 1:
    y = y.mean(1)
y16 = librosa.resample(y, orig_sr=SR, target_sr=16000)
hop = 80
FR = hop / 16000
db = 20 * np.log10(librosa.feature.rms(y=y16, frame_length=400, hop_length=hop)[0] + 1e-6)
f0, _, vp = librosa.pyin(y16, fmin=70, fmax=500, sr=16000, hop_length=hop, frame_length=1024)
n = min(len(db), len(vp))
db, vp, midi = db[:n], vp[:n], librosa.hz_to_midi(f0[:n])
t = np.arange(n) * FR

fixes, start = [], 0.0
for d, p, w, ph in zip(dur, pit, txt, phs):
    a, b = start + 0.06, start + d - 0.03
    note_start = start
    start += d
    if p == 0 or b - a < 0.15 or d < 0.6:      # only sustained notes; short-note gaps are consonants
        continue
    if ph.split("-")[-1] in UNVOICED_END:      # 'lamps': the gap is its own p/s, not a stutter
        continue
    idx = np.where((t >= a) & (t < b))[0]
    peak = db[idx].max()
    v = (vp[idx] >= 0.25) & (db[idx] >= peak - 18)
    for k in range(1, len(v) - 1):
        if not v[k] and v[k - 1] and v[k + 1:k + 4].any():
            v[k] = True
    rs, k = [], 0
    while k < len(v):
        if v[k]:
            j = k
            while j < len(v) and v[j]:
                j += 1
            if (j - k) * FR >= 0.03:
                rs.append((k, j))
            k = j
        k += 1
    for (i1, j1), (i2, j2) in zip(rs, rs[1:]):
        gap = (idx[i2] - idx[j1 - 1]) * FR
        mp = np.nanmedian(midi[idx[i2]:idx[min(j2, len(idx) - 1)] + 1])
        before = np.median(db[idx[max(i1, j1 - 20)]:idx[j1 - 1] + 1])
        if gap >= 0.04 and db[idx[j1]:idx[i2]].min() <= before - 15 and (j1 - i1) * FR >= 0.05 \
                and not np.isnan(mp) and abs(mp - p) <= 0.5:
            stop, restart = t[idx[j1 - 1]], t[idx[i2]]
            fixes.append((w, note_start, stop, restart))
            break

for w, ns, stop, restart in fixes:
    s0 = stop - 0.02                       # end of the clean vowel
    r1 = restart + 0.06                    # past the restart's attack
    L = min(0.35, s0 - ns - 0.05)          # steady vowel used as material
    if L < 0.08:
        print(f"  '{w}' at {stop:.2f}s: too little vowel before the gap, left as is")
        continue
    a, b, c = int((s0 - L) * SR), int(s0 * SR), int(r1 * SR)
    seg = y[a:b]
    target_len = c - a
    stretched = librosa.effects.time_stretch(seg, rate=len(seg) / target_len)
    stretched = librosa.util.fix_length(stretched, size=target_len)
    xf = int(0.012 * SR)
    ramp = np.linspace(0, 1, xf)
    stretched[:xf] = y[a:a + xf] * (1 - ramp) + stretched[:xf] * ramp
    stretched[-xf:] = stretched[-xf:] * (1 - ramp) + y[c - xf:c] * ramp
    y[a:c] = stretched
    print(f"  repaired '{w}': gap {stop:.2f}-{restart:.2f}s filled from the {L * 1000:.0f} ms of vowel before it")
sf.write(out, y, SR)
print(f"{len(fixes)} stutter(s) found, written {out}")
