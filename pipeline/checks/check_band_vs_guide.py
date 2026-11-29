"""Compare a generated band with its chords-only guide, bar by bar.

Usage: python check_band_vs_guide.py <band.wav> <guide.wav> <song.json>
(the band and the guide must cover the same bars, e.g. the generated block and its block guide)
For each bar: chroma cosine similarity between band and guide, and whether the best-fitting
chord (24 triads + 12 dominant sevenths) is the same. Also: tempo, and onset alignment of the band
to the guide's beat grid.
"""
import json
import sys

import librosa
import numpy as np

band_p, guide_p, song_p = sys.argv[1:4]
song = json.load(open(song_p))
SR = 22050
band, _ = librosa.load(band_p, sr=SR, mono=True)
guide, _ = librosa.load(guide_p, sr=SR, mono=True)
if "bar_starts" in song:                 # a song whose bars have their own start times
    starts, total = song["bar_starts"] + [song["total"]], song["total"]
else:                                    # one tempo throughout: equal bars, as many as the guide holds
    nb = int((len(guide) / SR - 0.5) / song["bar"])
    starts = [i * song["bar"] for i in range(nb + 1)]
    total = starts[-1]
names = "C C# D Eb E F F# G Ab A Bb B".split()
T = []
for r in range(12):
    for kind, iv in (("", (0, 4, 7)), ("m", (0, 3, 7)), ("7", (0, 4, 7, 10))):
        v = np.zeros(12)
        v[[(r + i) % 12 for i in iv]] = 1
        T.append((names[r] + kind, v / np.linalg.norm(v)))


def chroma_bar(y, a, b):
    seg = y[int(a * SR):int(b * SR)]
    if len(seg) < SR * 0.2:
        return None
    c = librosa.feature.chroma_cqt(y=seg, sr=SR, bass_octaves=0).mean(1) if False else \
        librosa.feature.chroma_cqt(y=seg, sr=SR).mean(1)
    return c / (np.linalg.norm(c) + 1e-9)


def best(c):
    return max(T, key=lambda t: float(t[1] @ c))[0]


sims, same, rows = [], 0, []
for b in range(1, len(starts) - 1):
    cb, cg = chroma_bar(band, starts[b], starts[b + 1]), chroma_bar(guide, starts[b], starts[b + 1])
    if cb is None or cg is None:
        continue
    s = float(cb @ cg)
    sims.append(s)
    bb, bg = best(cb), best(cg)
    same += bb == bg
    rows.append(f"{b}:{bg}{'' if bb == bg else '->' + bb}({s:.2f})")
print(f"bars {len(sims)}: same chord {same}, median similarity {np.median(sims):.2f}, min {min(sims):.2f}")
print(" ".join(rows))

beat = 60.0 / song["bpm"]
tempo = librosa.beat.beat_track(y=band, sr=SR)[0]
on = librosa.onset.onset_detect(y=band, sr=SR, units="time")
grid = np.arange(0, total, beat / 2)
best_shift, best_hit = 0, 0
for sh in np.arange(-0.2, 0.2001, 0.005):
    hit = np.mean([np.min(np.abs(grid - (o - sh))) < 0.06 for o in on if o < total])
    if hit > best_hit:
        best_hit, best_shift = hit, sh
print(f"band tempo {float(np.atleast_1d(tempo)[0]):.1f} bpm (score {song['bpm']}), onsets on the eighth grid "
      f"{best_hit * 100:.0f}% at shift {best_shift * 1000:+.0f} ms, length {len(band) / SR:.1f} s")
