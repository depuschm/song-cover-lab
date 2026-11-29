"""Transcribe sung words in vocal stems with faster-whisper (small, CPU). Usage: python transcribe.py a.wav [b.wav ...]"""
import sys
import librosa
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8")
for p in sys.argv[1:]:
    audio, _ = librosa.load(p, sr=16000, mono=True)
    segs, _ = m.transcribe(audio, beam_size=5, vad_filter=False, condition_on_previous_text=False)
    print(f"{p}: " + " ".join(s.text.strip() for s in segs))
