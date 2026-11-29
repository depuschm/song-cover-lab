"""Give the band a room: the generated band stops dead (digital silence) at the score's stop-time
bars, which sounds like an edit. A short hall reverb lets every chord ring out naturally.

Usage: python band_room.py <band.wav> <out.wav> [rt60_s] [wet]
"""
import sys

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

src, out = sys.argv[1], sys.argv[2]
RT60 = float(sys.argv[3]) if len(sys.argv) > 3 else 1.4
WET = float(sys.argv[4]) if len(sys.argv) > 4 else 0.35
y, SR = librosa.load(src, sr=44100, mono=True)
n = int(RT60 * 1.2 * SR)
rng = np.random.default_rng(3)
t = np.arange(n) / SR
ir = rng.standard_normal(n) * np.exp(-6.91 * t / RT60)          # -60 dB at RT60
ir[: int(0.012 * SR)] = 0                                         # 12 ms pre-delay
for d, g in [(0.017, 0.5), (0.029, 0.35), (0.041, 0.25)]:         # a few early reflections
    ir[int(d * SR)] += g * 8
ir = sosfilt(butter(2, [150, 5000], "bandpass", fs=SR, output="sos"), ir)
ir /= np.sqrt(np.sum(ir ** 2))
wet = fftconvolve(y, ir)[: len(y)]
mix = y + WET * wet * (np.sqrt(np.mean(y ** 2)) / (np.sqrt(np.mean(wet ** 2)) + 1e-12))
mix = mix / np.abs(mix).max() * np.abs(y).max()
sf.write(out, mix, SR)
print(f"wrote {out}: RT60 {RT60} s, wet {WET}")
