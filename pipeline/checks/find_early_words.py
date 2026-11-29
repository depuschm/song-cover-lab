"""Find words that start early right after a held note (no rest between them in the score).

For each pair (held note >= 0.6 s, next note) with no rest between: look for the singer's break
(>= 25 ms at 20 dB under the next note's level) in the 0.5 s before the next note; the next word's
onset is the end of that break. Reports onsets more than 60 ms before the word's lead-in
(30 ms + 50 ms per leading consonant). Words sung legato (no break) are not measured.

Usage: python find_early_words.py <vocal.wav> <song.json> [offset_s]
"""
import json
import sys

import librosa
import numpy as np

wav, song_p = sys.argv[1], sys.argv[2]
off = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
notes = json.load(open(song_p))["notes"]
y, sr = librosa.load(wav, sr=16000)
db = 20 * np.log10(librosa.feature.rms(y=y, frame_length=320, hop_length=80)[0] + 1e-6)
t = np.arange(len(db)) * 80 / sr + off
found, n_checked = [], 0
for n1, n2 in zip(notes, notes[1:]):
    if n2["t"] - (n1["t"] + n1["dur"]) >= 0.15 or n1["dur"] < 0.6 or n2["t"] < off + 0.6 or n2["t"] > t[-1] - 0.5:
        continue
    k = next((j for j, p in enumerate(n2["ph"]) if p[-1].isdigit()), 0)
    lead = min(0.03 + 0.05 * k, 0.15)
    sel = (t >= n2["t"]) & (t < n2["t"] + n2["dur"])
    thr = np.percentile(db[sel], 80) - 20
    w = np.where((t >= n2["t"] - 0.5) & (t < n2["t"] + 0.05))[0]
    q = w[db[w] < thr]
    if len(q) < 5:
        continue
    n_checked += 1
    # the last break of >= 25 ms
    runs, s = [], q[0]
    for a, b in zip(q, q[1:]):
        if b != a + 1:
            runs.append((s, a)); s = b
    runs.append((s, q[-1]))
    runs = [r for r in runs if r[1] - r[0] + 1 >= 5]
    if not runs:
        continue
    onset = t[runs[-1][1]] + 0.005
    early = (n2["t"] - lead) - onset
    if early > 0.06:
        found.append((n2["t"], n1["syl"], n2["syl"], early, (runs[-1][1] - runs[-1][0] + 1) * 0.005))
for b, w1, w2, e, g in found:
    print(f"  EARLY WORD {int(b // 60)}:{b % 60:05.2f} '{w1}' -> '{w2}': starts {e * 1000:.0f} ms before its lead-in "
          f"(break before it {g * 1000:.0f} ms)")
print(f"{wav}: {n_checked} word starts after held notes measured, {len(found)} early by more than 60 ms")
