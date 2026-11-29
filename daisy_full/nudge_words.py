"""Put a take on the beat without stretching it, and enforce every rest of the score.

1. Cut the take into blocks at its own silences (>= 25 ms, 30 dB under its loud level): a block is a
   word or a few legato syllables, exactly as the singer sang them.
2. Move each block, unchanged, so its vowels land on their beats (median vowel lag of its notes,
   at most 150 ms). A block that starts a phrase after a rest is placed by its first sound instead:
   that sound may begin at most `lead` before the note (30 ms + 50 ms per leading consonant, cap 150 ms).
   Blocks never move closer than 40 ms to each other, so every break the singer made survives.
3. Rests: the voice fades out 60-120 ms after the rest begins (the written end of the note) and stays
   silent until the next phrase's lead-in.
No time-stretching anywhere, so words, consonants and pauses keep their natural shape.

Usage: python nudge_words.py <in.wav> <target.json> <out.wav>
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
FR = hop / 16000
db = 20 * np.log10(librosa.feature.rms(y=y16, frame_length=320, hop_length=hop)[0] + 1e-6)
f0, _, vp = librosa.pyin(y16, fmin=60, fmax=500, sr=16000, hop_length=hop, frame_length=1024)
mid = librosa.hz_to_midi(f0)
n = min(len(db), len(vp))
db, vp, mid = db[:n], vp[:n], mid[:n]
t = np.arange(n) * FR
loud = np.percentile(db[db > -70], 90) if np.any(db > -70) else -20
quiet = db < loud - 30

# notes in file time
notes, s = [], 0.0
for d, p, ph in zip(dur, pit, phs):
    if p > 0:
        k = next((j for j, q in enumerate(ph[3:].split("-")) if q[-1].isdigit()), 0)
        notes.append({"t": s, "dur": d, "p": p, "cons": k})
    s += d
for i, nt in enumerate(notes):
    prev_end = notes[i - 1]["t"] + notes[i - 1]["dur"] if i else -1
    nt["after_rest"] = nt["t"] - prev_end >= 0.15
    nt["lead"] = min(0.03 + 0.05 * nt["cons"], 0.15)

# 1. blocks between silences
blocks, k = [], 0
while k < n:
    if not quiet[k]:
        j = k
        while j < n:
            if quiet[j]:
                e = j
                while e < n and quiet[e]:
                    e += 1
                if (e - j) * FR >= 0.025:
                    break
                j = e
            else:
                j += 1
        blocks.append([t[k], t[min(j, n - 1)]])
        k = j
    k += 1
blocks = [b for b in blocks if b[1] - b[0] >= 0.03]


def vowel_lag(nt):
    on = (np.abs(mid - nt["p"]) < 0.6) & (vp > 0.3)
    w = [i for i in np.where((t >= nt["t"] - 0.3) & (t < nt["t"] + min(nt["dur"], 0.35)))[0] if on[i:i + 8].all()]
    return t[w[0]] - nt["t"] - 0.015 if w else None


# 2. shift per block
shifts = []
for a, b in blocks:
    inside = [nt for nt in notes if a - 0.15 <= nt["t"] < b]
    shift = 0.0
    if inside:
        first = inside[0]
        if first["after_rest"] and first["t"] - a <= 0.4:
            shift = (first["t"] - first["lead"]) - a                 # first sound -> just before its note
        else:
            lags = [x for x in (vowel_lag(nt) for nt in inside) if x is not None]
            if lags:
                shift = -float(np.median(lags))
    shifts.append(float(np.clip(shift, -0.15, 0.15)))
# keep >= 40 ms between blocks (resolve by letting the later block move less)
new = [[a + sh, b + sh] for (a, b), sh in zip(blocks, shifts)]
for i in range(1, len(new)):
    gap = new[i][0] - new[i - 1][1]
    if gap < 0.04:
        d = 0.04 - gap
        new[i][0] += d
        new[i][1] += d
        shifts[i] += d

yo = np.zeros_like(y)
fade = int(0.005 * SR)
for (a, b), sh in zip(blocks, shifts):
    ia, ib = int(a * SR), int(b * SR)
    seg = y[ia:ib].copy()
    seg[:fade] *= np.linspace(0, 1, fade)
    seg[-fade:] *= np.linspace(1, 0, fade)
    ja = int((a + sh) * SR)
    if ja < 0:
        seg, ja = seg[-ja:], 0
    seg = seg[: len(yo) - ja]
    yo[ja:ja + len(seg)] += seg

# 3. enforce rests
env = np.ones(len(yo))
for i in range(len(notes) - 1):
    a = notes[i]["t"] + notes[i]["dur"]
    b = notes[i + 1]["t"]
    if b - a < 0.15:
        continue
    off_a = int((a + 0.06) * SR)                        # release ends by +120 ms
    off_b = int((a + 0.12) * SR)
    on_a = int((b - notes[i + 1]["lead"] - 0.03) * SR)  # 30 ms fade-in before the lead-in
    on_b = int((b - notes[i + 1]["lead"]) * SR)
    if on_a <= off_b:
        continue
    env[off_a:off_b] = np.minimum(env[off_a:off_b], np.linspace(1, 0, off_b - off_a))
    env[off_b:on_a] = 0
    env[on_a:on_b] = np.minimum(env[on_a:on_b], np.linspace(0, 1, on_b - on_a))
yo *= env
sf.write(out, yo.astype(np.float32), SR)
print(f"{len(blocks)} blocks moved (median {np.median(shifts) * 1000:+.0f} ms, range "
      f"{min(shifts) * 1000:+.0f}..{max(shifts) * 1000:+.0f} ms); rests enforced; written {out}")
