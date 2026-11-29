"""Compare the sung pitch in a vocal stem with the guide melody, note by note.

Usage: python check_melody.py <vocals.wav>
Prints, for each guide note, the expected note, the median sung note (pYIN) and whether
the pitch class matches (octave ignored, +/-1 semitone tolerance reported separately).
"""
import sys
import numpy as np
import librosa

sys.path.insert(0, "/home/claude/acestep_work")
from make_guide import MELODY, BEAT  # noqa: E402

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
name = lambda m: f"{NAMES[int(round(m)) % 12]}{int(round(m)) // 12 - 1}"

y, sr = librosa.load(sys.argv[1], sr=22050, mono=True)
f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, frame_length=2048, hop_length=256)
times = librosa.times_like(f0, sr=sr, hop_length=256)
midi = librosa.hz_to_midi(f0)

exact = near = total = 0
pos = 0.0
rows = []
for pitch, beats in MELODY:
    start, end = pos * BEAT, (pos + beats) * BEAT
    pos += beats
    if pitch is None:
        continue
    total += 1
    sel = (times >= start + 0.05) & (times < end - 0.05) & voiced & ~np.isnan(midi)
    if sel.sum() < 3:
        rows.append(f"{start:5.2f}s  expect {name(pitch):4s}  sung  --   (no voiced pitch)")
        continue
    sung = float(np.median(midi[sel]))
    diff = (sung - pitch + 6) % 12 - 6  # pitch-class distance in semitones, octave ignored
    ok = abs(diff) <= 0.5
    ok1 = abs(diff) <= 1.5
    exact += ok
    near += ok1
    rows.append(f"{start:5.2f}s  expect {name(pitch):4s}  sung {name(sung):4s} ({diff:+.1f} st)  {'OK' if ok else ('~' if ok1 else 'X')}")

print("\n".join(rows))
print(f"\nmatch: {exact}/{total} notes exact pitch class, {near}/{total} within 1 semitone")
print(f"voiced frames: {int(np.sum(voiced))}/{len(voiced)}")
