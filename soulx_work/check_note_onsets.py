"""Rhythm check from pitch: when does the voice actually arrive on each new note?
Usage: python check_note_onsets.py <vocals.wav> <lead_in_s> <semitone_shift>"""
import sys, numpy as np, librosa
sys.path.insert(0, "/home/claude/acestep_work")
from make_guide import MELODY, BEAT
path, lead, shift = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
y, sr = librosa.load(path, sr=24000)
f0, v, _ = librosa.pyin(y, fmin=65, fmax=600, sr=sr, frame_length=2048, hop_length=240)
t = librosa.times_like(f0, sr=sr, hop_length=240); m = librosa.hz_to_midi(f0)
pos, prev, errs = 0.0, None, []
for p, beats in MELODY:
    start = lead + pos * BEAT; pos += beats
    if p is None: prev = None; continue
    p += shift
    if prev is not None and p != prev:
        win = (t > start - 0.8) & (t < start + 0.8) & v & ~np.isnan(m)
        hit = t[win][np.abs(m[win] - p) < 0.6]
        if len(hit):
            d = hit[0] - start; errs.append(abs(d))
            print(f"{start:5.2f}s  to {p}  arrives {hit[0]:5.2f}s ({d:+.2f}s){'  <-- off' if abs(d) > 0.15 else ''}")
    prev = p
print(f"median |offset| {np.median(errs):.2f}s, worst {max(errs):.2f}s, >0.15s: {sum(e > 0.15 for e in errs)}/{len(errs)}")
