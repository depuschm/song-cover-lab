"""Enforce every rest of the score on the assembled vocal track (covers the seams between parts,
which no single part's gate sees).

For each gap of >= 0.15 s between two sung notes in song.json: the voice fades out 60-120 ms after
the rest begins and is silent until the next word's lead-in (30 ms + 50 ms per leading consonant,
at most 150 ms, before the note), with a 30 ms fade-in. The song's last note is left to ring.
Before a word that starts with a vowel, unvoiced noise in the lead-in is a breath, not the word: the
gate then stays closed until the voice itself starts (15 ms fade-in), so no snippet of breath is left
starting abruptly out of the silence.
Reports any word whose start this gate cuts by more than 20 ms (that must be fixed in the part,
by phrase_shift2's early-entry fix, not here).

Usage: python enforce_rests.py <in.wav> <song.json> <out.wav>
"""
import json
import sys

import librosa
import numpy as np
import soundfile as sf

src, song_p, out = sys.argv[1:4]
notes = json.load(open(song_p))["notes"]
y, SR = sf.read(src, dtype="float64")
mono = y.mean(1) if y.ndim > 1 else y
s16 = librosa.resample(mono, orig_sr=SR, target_sr=16000)
db = 20 * np.log10(librosa.feature.rms(y=s16, frame_length=320, hop_length=80)[0] + 1e-6)
zc = librosa.feature.zero_crossing_rate(s16, frame_length=320, hop_length=80)[0]
tt = np.arange(len(db)) * 80 / 16000

env = np.ones(len(mono))
n_rests, cut, breaths = 0, [], []
for n1, n2 in zip(notes, notes[1:]):
    a, b = n1["t"] + n1["dur"], n2["t"]
    if b - a < 0.15:
        continue
    k = next((j for j, p in enumerate(n2["ph"]) if p[-1].isdigit()), 0)
    lead = min(0.03 + 0.05 * k, 0.15)
    off_a, off_b = int((a + 0.06) * SR), int((a + 0.12) * SR)
    on_b = int((b - lead) * SR)
    on_a = on_b - int(0.03 * SR)
    if on_a <= off_b:
        continue
    if k == 0:
        # vowel-initial word: is the sound in its lead-in only breath (unvoiced noise)?
        sel = (tt >= b) & (tt < b + n2["dur"])
        ref = np.percentile(db[sel], 80) if sel.sum() else -80
        w = np.where((tt >= b - lead - 0.03) & (tt < b + 0.10))[0]
        voiced = w[(zc[w] < 0.25) & (db[w] > ref - 30)]
        noisy = w[(zc[w] >= 0.25) & (db[w] > ref - 40)]
        if len(voiced) and len(noisy) and tt[noisy[0]] < tt[voiced[0]] and tt[voiced[0]] - 0.005 > (on_b / SR):
            v_on = tt[voiced[0]] - 0.005
            on_b = int(v_on * SR)
            on_a = on_b - int(0.015 * SR)
            breaths.append((b, n2["syl"], v_on - (b - lead - 0.03)))
    n_rests += 1
    env[off_a:off_b] = np.minimum(env[off_a:off_b], np.linspace(1, 0, off_b - off_a))
    env[off_b:on_a] = 0
    env[on_a:on_b] = np.minimum(env[on_a:on_b], np.linspace(0, 1, on_b - on_a))
    # does the next word already sound before the gate opens?
    sel = (tt >= b) & (tt < b + n2["dur"])
    thr = (np.percentile(db[sel], 80) if sel.sum() else -80) - 25
    q = np.where((tt >= max(a + 0.12, b - 0.4)) & (tt < b + 0.05) & (db < thr))[0]
    on = tt[q[-1]] + 0.005 if len(q) else a + 0.12
    lost = (b - lead - 0.03) - on
    if lost > 0.02:
        cut.append((b, n2["syl"], lost))

yo = y * (env[:, None] if y.ndim > 1 else env)
sf.write(out, yo.astype(np.float32), SR)
for b, w, d in breaths:
    print(f"  breath before '{w}' at {int(b // 60)}:{b % 60:05.2f} kept out of the lead-in ({d * 1000:.0f} ms)")
for b, w, lost in cut:
    print(f"  WORD START CUT {int(b // 60)}:{b % 60:05.2f} '{w}' loses {lost * 1000:.0f} ms to the rest before it")
print(f"{out}: {n_rests} rests enforced, {len(cut)} word starts cut")
sys.exit(min(len(cut), 100))
