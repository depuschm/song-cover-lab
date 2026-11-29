"""Mix the SoulX vocal over the ACE-Step band and make a clean and a gramophone version.

Usage: python mix_song.py <vocal.wav> <vocal_lead_s> <band.wav> <band_vocal_entry_s> <out_prefix>
The vocal is shifted so its first note (at vocal_lead_s) lands on band_vocal_entry_s.
Writes <out_prefix>_clean.wav, <out_prefix>_vintage.wav (both 44.1 kHz mono) and prints levels.
"""
import sys

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
voc_path, voc_lead, band_path, entry, prefix = sys.argv[1], float(sys.argv[2]), sys.argv[3], float(sys.argv[4]), sys.argv[5]

vocal, _ = librosa.load(voc_path, sr=SR, mono=True)
band, _ = librosa.load(band_path, sr=SR, mono=True)

# place the vocal
offset = int(round((entry - voc_lead) * SR))
v = np.zeros_like(band)
v[offset:offset + len(vocal)] = vocal[: max(0, len(band) - offset)]


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x[np.abs(x) > 1e-4] ** 2)) + 1e-12)


def gain_to(x, target_db):
    return x * 10 ** ((target_db - rms_db(x)) / 20)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "highpass", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "lowpass", fs=SR, output="sos"), x)


def small_room(x, wet=0.12):
    """Short, dark reverb tail from decaying filtered noise."""
    n = int(0.6 * SR)
    rng = np.random.default_rng(1)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.12 * SR))
    ir = lp(ir, 3500)
    ir /= np.sqrt(np.sum(ir ** 2))
    return x + wet * fftconvolve(x, ir)[: len(x)]


# clean mix: vocal about 5 dB above the band, gentle room on the vocal
v = small_room(hp(v, 90))
mix = gain_to(v, -17) + gain_to(band, -22)
fade = int(1.5 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)
clean = mix / np.abs(mix).max() * 0.89

# vintage: narrow band like an acoustic gramophone, soft saturation, crackle and hiss
x = lp(hp(clean, 280, 4), 4200, 4)
x = np.tanh(2.2 * x) / np.tanh(2.2)
rng = np.random.default_rng(7)
crackle = np.zeros_like(x)
clicks = rng.random(len(x)) < 6 / SR                      # about 6 clicks per second
crackle[clicks] = rng.standard_normal(clicks.sum()) * 0.5
crackle = fftconvolve(crackle, np.exp(-np.arange(60) / 8))[: len(x)]
hiss = lp(hp(rng.standard_normal(len(x)), 2000), 6000) * 0.006
wobble = 1 + 0.015 * np.sin(2 * np.pi * 0.55 * np.arange(len(x)) / SR)   # slight turntable flutter in level
x = x * wobble + 0.08 * hp(crackle, 1500) + hiss
vintage = x / np.abs(x).max() * 0.89

sf.write(prefix + "_clean.wav", clean, SR)
sf.write(prefix + "_vintage.wav", vintage, SR)
print(f"vocal offset {offset / SR:.2f} s; length {len(band) / SR:.1f} s; "
      f"vocal {rms_db(gain_to(v, -17)):.1f} dB, band {rms_db(gain_to(band, -22)):.1f} dB")
