"""What the transcriber hears in a vocal: one line per phrase with its start time (from the file's start).

Usage: python words.py <vocal.wav>
Model: faster-whisper small.en on the CPU (int8), no voice-activity filter, no context between phrases.
"""
import sys
from faster_whisper import WhisperModel
wm = WhisperModel("small.en", device="cpu", compute_type="int8")
import librosa
audio, _ = librosa.load(sys.argv[1], sr=16000)
segs, _ = wm.transcribe(audio, beam_size=5, vad_filter=False, condition_on_previous_text=False)
for s in segs:
    print(f"{int(s.start//60)}:{s.start%60:05.2f}  {s.text.strip()}")
