"""Guide for ACE-Step's German vocal: the score melody as a vowel-like 'aah' voice at the exact
song times (from song.json), over the quiet chords-only band guide.
Usage: python make_vocal_guide.py <song.json> <band_guide.wav> <out.wav> [melody_gain]"""
import json
import sys

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, "/home/claude/acestep_work")
from make_guide import SR, hz, voice_ah  # noqa: E402

song = json.load(open(sys.argv[1]))
sr, band = wavfile.read(sys.argv[2])
band = band.astype(np.float64) / 32768
gain = float(sys.argv[4]) if len(sys.argv) > 4 else 0.6
mel = np.zeros(len(band))
for n in song["notes"]:
    s = voice_ah(hz(n["pitch"]), n["dur"] * 0.97)
    i = int(n["t"] * SR)
    mel[i:i + len(s)] += s[: len(mel) - i]
mel = mel / np.abs(mel).max()
mix = band / np.abs(band).max() * 0.35 + mel * gain
mix = mix / np.abs(mix).max() * 0.9
wavfile.write(sys.argv[3], SR, (mix * 32767).astype(np.int16))
print(f"wrote {sys.argv[3]}: {len(mix) / SR:.1f} s, {len(song['notes'])} melody notes")
