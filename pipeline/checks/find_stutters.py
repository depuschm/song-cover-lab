"""Find stutters in a SoulX score-mode render: inside one sung note the voice stops and then sings
again on the same pitch ("sy...sy", "ti-ti"). A consonant closure at the end of a word (built,
trip) is not flagged: nothing voiced on the note's pitch follows it inside the note.

Usage: python find_stutters.py <generated.wav> <target.json> [song_offset_s]
Prints one line per stutter and a final count; exit code = number of stutters (0 = clean).
"""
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
hop = 80                                     # 5 ms frames
FR = hop / sr
db = 20 * np.log10(librosa.feature.rms(y=y, frame_length=400, hop_length=hop)[0] + 1e-6)
f0, _, vp = librosa.pyin(y, fmin=70, fmax=500, sr=sr, hop_length=hop, frame_length=1024)
n = min(len(db), len(vp))
db, vp, midi = db[:n], vp[:n], librosa.hz_to_midi(f0[:n])
t = np.arange(n) * FR


def runs(mask):
    out, k = [], 0
    while k < len(mask):
        if mask[k]:
            j = k
            while j < len(mask) and mask[j]:
                j += 1
            out.append((k, j))
            k = j
        k += 1
    return out


found, start = [], 0.0
for d, p, w in zip(dur, pit, txt):
    a, b = start + 0.06, start + d - 0.03
    start += d
    if p == 0 or b - a < 0.15:
        continue
    idx = np.where((t >= a) & (t < b))[0]
    peak = db[idx].max()
    voiced = (vp[idx] >= 0.25) & (db[idx] >= peak - 18)
    # close holes of up to 15 ms
    v = voiced.copy()
    for k in range(1, len(v) - 1):
        if not v[k] and v[k - 1] and v[k + 1:k + 4].any():
            v[k] = True
    rs = [(i, j) for i, j in runs(v) if (j - i) * FR >= 0.03]
    for (i1, j1), (i2, j2) in zip(rs, rs[1:]):
        gap = idx[i2] - idx[j1 - 1]
        before = np.median(db[idx[max(i1, j1 - 20)]:idx[j1 - 1] + 1])     # level of the last 100 ms sung
        quiet = db[idx[j1]:idx[i2]].min() <= before - 15
        first_long = (j1 - i1) * FR >= 0.05
        mp = np.nanmedian(midi[idx[i2]:idx[min(j2, len(idx) - 1)] + 1])
        same_pitch = (not np.isnan(mp)) and abs(mp - p) <= 0.5
        if gap * FR >= 0.04 and quiet and first_long and same_pitch:
            found.append((off + t[idx[j1]], w, gap * FR))
            break

for tt, w, g in found:
    print(f"  stutter {int(tt // 60)}:{tt % 60:05.2f}  '{w}': stops {g * 1000:.0f} ms, then sings the same note again")
print(f"{wav}: {len(found)} stutter(s)")
sys.exit(min(len(found), 100))
