"""Check rhythm: where each sung word starts (Whisper word timestamps) and where the
s/z consonant of each two-note word lands, compared with the score.

Usage: python check_timing.py <vocals.wav> <lead_in_s>
Words more than 0.25 s off the score are flagged.
"""
import sys

import librosa
import numpy as np
from faster_whisper import WhisperModel

sys.path.insert(0, "/home/claude/acestep_work")
from make_guide import BEAT  # noqa: E402

path, lead = sys.argv[1], float(sys.argv[2])
b = lambda beats: lead + beats * BEAT

WORDS = [("Daisy", 0), ("Daisy", 6), ("give", 12), ("me", 13), ("your", 14), ("answer", 15),
         ("do", 18), ("I'm", 24), ("half", 27), ("crazy", 30), ("all", 36), ("for", 37),
         ("the", 38), ("love", 39), ("of", 41), ("you", 42)]
CONSONANTS = [("Dai|sy (z)", 3), ("Dai|sy (z)", 9), ("an|swer (s)", 17), ("cra|zy (z)", 33)]

y16, _ = librosa.load(path, sr=16000)
m = WhisperModel("small.en", device="cpu", compute_type="int8")
segs, _ = m.transcribe(y16, beam_size=5, word_timestamps=True, condition_on_previous_text=False)
sung = [w for s in segs for w in s.words]
print("heard:", " ".join(w.word.strip() for w in sung))

off = 0
for (name, beat), w in zip(WORDS, sung):
    d = w.start - b(beat)
    flag = "  <-- off" if abs(d) > 0.25 else ""
    off += bool(flag)
    print(f"{name:8s} score {b(beat):5.2f}s  sung '{w.word.strip()}' {w.start:5.2f}s ({d:+.2f}s){flag}")

y, sr = librosa.load(path, sr=24000)
S = np.abs(librosa.stft(y, n_fft=1024, hop_length=120))
f = librosa.fft_frequencies(sr=sr, n_fft=1024)
t = librosa.frames_to_time(np.arange(S.shape[1]), sr=sr, hop_length=120)
fric = S[(f > 4000) & (f < 10000)].sum(0) / (S[(f > 80) & (f < 1500)].sum(0) + 1e-6)
for name, beat in CONSONANTS:
    te = b(beat)
    win = (t > te - 1.4) & (t < te + 1.4)
    tp = t[win][np.argmax(fric[win])]
    flag = "  <-- off" if abs(tp - te) > 0.25 else ""
    off += bool(flag)
    print(f"{name:12s} score {te:5.2f}s  consonant {tp:5.2f}s ({tp - te:+.2f}s){flag}")
print(f"\noff by more than 0.25 s: {off}")
