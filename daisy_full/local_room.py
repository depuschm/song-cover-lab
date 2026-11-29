"""Add a longer reverb tail only inside given time windows (e.g. stop-time stabs in the interludes),
crossfaded in and out, so the chords ring across the gaps. Everything else is untouched.
Usage: python local_room.py <in.wav> <out.wav> <start-end> [<start-end> ...]   (seconds)"""
import sys
import librosa, numpy as np, soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt
y, SR = librosa.load(sys.argv[1], sr=44100, mono=True)
rng = np.random.default_rng(5)
n = int(3.0 * SR); t = np.arange(n) / SR
ir = sosfilt(butter(2, [150, 4500], "bandpass", fs=SR, output="sos"), rng.standard_normal(n) * np.exp(-6.91 * t / 2.6))
ir /= np.sqrt(np.sum(ir ** 2))
wet = fftconvolve(y, ir)[: len(y)]
wet *= np.sqrt(np.mean(y ** 2)) / (np.sqrt(np.mean(wet ** 2)) + 1e-12) * 0.6
env = np.zeros(len(y)); f = int(0.15 * SR)
for spec in sys.argv[3:]:
    a, b = (int(float(x) * SR) for x in spec.split("-"))
    env[a:b] = 1
    env[a - f:a] = np.maximum(env[a - f:a], np.linspace(0, 1, f)); env[b:b + f] = np.maximum(env[b:b + f], np.linspace(1, 0, f))
out = y + wet * env
sf.write(sys.argv[2], out / max(1.0, np.abs(out).max() / max(np.abs(y).max(), 1e-9)), SR)
print("added a 2.6 s tail in", ", ".join(sys.argv[3:]))
