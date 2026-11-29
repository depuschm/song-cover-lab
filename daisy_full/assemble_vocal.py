"""Place SoulX vocal segments on the song timeline.

Usage: python assemble_vocal.py <song_total_s> <out.wav> <seg.wav>:<song_start_s>:<lead_s> [...]
Each segment's first note (at lead_s inside its file) lands on song_start_s. Output 44.1 kHz mono,
long enough for the whole song, silence elsewhere.
"""
import sys

import librosa
import numpy as np
import soundfile as sf

SR = 44100
total, out = float(sys.argv[1]), sys.argv[2]
track = np.zeros(int((total + 3) * SR))
for spec in sys.argv[3:]:
    path, start, lead = spec.rsplit(":", 2)
    y, _ = librosa.load(path, sr=SR, mono=True)
    i = int(round((float(start) - float(lead)) * SR))
    if i < 0:
        y, i = y[-i:], 0
    y = y[: len(track) - i]
    fade = int(0.02 * SR)
    y[:fade] *= np.linspace(0, 1, fade)
    y[-fade:] *= np.linspace(1, 0, fade)
    track[i:i + len(y)] += y
    print(f"{path}: placed at {i / SR:.3f} s ({len(y) / SR:.2f} s)")
sf.write(out, track, SR)
