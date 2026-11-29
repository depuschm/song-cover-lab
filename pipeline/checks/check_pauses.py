"""Check every rest of the score in a (dry) vocal track: the singer must actually be silent there.

For each gap between two sung notes of at least 0.15 s, the core of the rest must be quiet
(25 dB under the singing level around it). The core leaves room for the previous note's release
(80 ms) and for the next word's leading consonants (30 ms + 50 ms per consonant, at most 150 ms),
which a singer places just before the beat. Reports, per failing rest, how far the previous word
runs into it and how early the next word starts.

Usage: python check_pauses.py <vocal.wav> <song.json> [offset_s] [t_from t_to]
offset_s: song time of the file's sample 0 (0 for a whole vocal track).
Exit code = number of failing rests.
"""
import json
import sys

import librosa
import numpy as np

wav, song_p = sys.argv[1], sys.argv[2]
off = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
t_from = float(sys.argv[4]) if len(sys.argv) > 4 else -1
t_to = float(sys.argv[5]) if len(sys.argv) > 5 else 1e9
notes = json.load(open(song_p))["notes"]
y, sr = librosa.load(wav, sr=16000)
hop = 80
db = 20 * np.log10(librosa.feature.rms(y=y, frame_length=320, hop_length=hop)[0] + 1e-6)
t = np.arange(len(db)) * hop / sr + off


def level_of(a, b):
    sel = (t >= a) & (t < b)
    return np.percentile(db[sel], 80) if sel.sum() else -80


fails, checked = [], 0
for i in range(len(notes) - 1):
    a = notes[i]["t"] + notes[i]["dur"]            # rest starts
    b = notes[i + 1]["t"]                           # next note starts
    if b - a < 0.15 or not (t_from <= a < t_to) or a < off or b > t[-1]:
        continue
    n_cons = next((j for j, p in enumerate(notes[i + 1]["ph"]) if p[-1].isdigit()), 0)
    lead = min(0.03 + 0.05 * n_cons, 0.15)
    core_a, core_b = a + 0.08, b - lead
    if core_b - core_a < 0.06:
        continue
    checked += 1
    ref = max(level_of(notes[i]["t"], a), level_of(b, b + notes[i + 1]["dur"]))
    thr = ref - 25
    sel = (t >= core_a) & (t < core_b)
    quiet = np.mean(db[sel] < thr)
    if quiet < 0.7:
        # how far the previous word runs on, how early the next one starts
        after = np.where((t >= a) & (t < b + 0.2) & (db < thr))[0]
        run_on = (t[after[0]] - a) if len(after) else (b - a)
        before = np.where((t >= a - 0.2) & (t < b) & (db < thr))[0]
        early = (b - t[before[-1]]) if len(before) else (b - a)
        fails.append((a, b, notes[i]["syl"], notes[i + 1]["syl"], quiet, run_on, early))

for a, b, w1, w2, q, ro, ea in fails:
    print(f"  PAUSE MISSING {int(a // 60)}:{a % 60:05.2f}-{b % 60:05.2f} ({(b - a) * 1000:.0f} ms rest) "
          f"'{w1}' -> '{w2}': only {q * 100:.0f}% silent; '{w1}' runs on {ro * 1000:.0f} ms, "
          f"'{w2}' starts {ea * 1000:.0f} ms before its note")
print(f"{wav}: {checked} rests checked, {len(fails)} with the pause missing")
sys.exit(min(len(fails), 100))
