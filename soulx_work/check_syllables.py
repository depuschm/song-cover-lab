"""Find where the hissing consonants (s/z) land vs. where the score puts the syllable change.
Usage: python check_syllables.py <vocals.wav> <lead_in_s>"""
import sys, numpy as np, librosa
sys.path.insert(0, "/home/claude/acestep_work")
from make_guide import BEAT
y, sr = librosa.load(sys.argv[1], sr=24000); lead = float(sys.argv[2])
S = np.abs(librosa.stft(y, n_fft=1024, hop_length=120))
f = librosa.fft_frequencies(sr=sr, n_fft=1024); t = librosa.frames_to_time(np.arange(S.shape[1]), sr=sr, hop_length=120)
hf = S[(f > 4000) & (f < 10000)].sum(0); lf = S[(f > 80) & (f < 1500)].sum(0) + 1e-6
fric = hf / lf  # fricatives: lots of high band, little low band
b = lambda beats: lead + beats * BEAT
# syllable change expected at the start of the 2nd note of each two-note word
expect = {"Dai|sy #1 (z)": b(3), "Dai|sy #2 (z)": b(9), "an|swer (s)": b(12 + 2 + 3 - 3 + 2) , "cra|zy (z)": b(24 + 6 + 3)}
expect["an|swer (s)"] = b(12 + 3 + 2)       # an-swer: B3(2 beats) starts at beat 15, 'swer' at 17
for name, te in expect.items():
    win = (t > te - 1.4) & (t < te + 1.4)
    tp = t[win][np.argmax(fric[win])]
    print(f"{name:16s} score {te:5.2f}s  consonant at {tp:5.2f}s  ({tp - te:+.2f}s)")
