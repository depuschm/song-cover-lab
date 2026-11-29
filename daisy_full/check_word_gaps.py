"""Check that processing kept every break the singer made between words: each silence of at least
40 ms in the raw take must still be there (a quiet stretch of at least 25 ms within 160 ms of it).

Usage: python check_word_gaps.py <raw.wav> <processed.wav> [song_offset_s]
Exit code = number of breaks that were smeared away.
"""
import sys

import librosa
import numpy as np

raw, proc = sys.argv[1], sys.argv[2]
off = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0


def silences(path, min_len):
    y, sr = librosa.load(path, sr=16000)
    hop = 80
    db = 20 * np.log10(librosa.feature.rms(y=y, frame_length=320, hop_length=hop)[0] + 1e-6)
    t = np.arange(len(db)) * hop / sr
    loud = np.percentile(db[db > -70], 90)
    q = db < loud - 30
    out, k = [], 0
    while k < len(q):
        if q[k]:
            j = k
            while j < len(q) and q[j]:
                j += 1
            if (j - k) * hop / sr >= min_len and j < len(q):
                out.append((t[k], t[j - 1]))
            k = j
        k += 1
    return out


r = silences(raw, 0.04)
p = silences(proc, 0.025)
lost = []
for a, b in r:
    # kept = a quiet stretch of >= 25 ms in the processed take overlapping [a - 160 ms, b + 160 ms]
    if not any(pb >= a - 0.16 and pa <= b + 0.16 for pa, pb in p):
        lost.append((a, b))
for a, b in lost:
    tt = a + off
    print(f"  BREAK LOST {int(tt // 60)}:{tt % 60:05.2f} ({(b - a) * 1000:.0f} ms in the raw take)")
print(f"{proc}: {len(r)} breaks in the raw take, {len(lost)} lost")
sys.exit(min(len(lost), 100))
