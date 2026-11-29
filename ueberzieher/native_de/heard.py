"""Whisper (German) on a vocal stem; prints words with song times. Usage: heard.py <wav> <offset_s> [lang]"""
import sys, librosa
from faster_whisper import WhisperModel
v, _ = librosa.load(sys.argv[1], sr=16000)
off = float(sys.argv[2]); lang = sys.argv[3] if len(sys.argv) > 3 else "de"
segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(v, language=lang, word_timestamps=True)
ws = [w for s in segs for w in s.words]
print("heard:", " ".join(w.word.strip() for w in ws))
print("times:", " ".join(f"{w.word.strip()}@{w.start + off:.2f}" for w in ws[:12]))
