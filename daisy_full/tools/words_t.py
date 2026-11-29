import sys, librosa
from faster_whisper import WhisperModel
a, b = float(sys.argv[2]), float(sys.argv[3])
audio, _ = librosa.load(sys.argv[1], sr=16000)
wm = WhisperModel("small.en", device="cpu", compute_type="int8")
segs, _ = wm.transcribe(audio, beam_size=5, word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
for s in segs:
    for w in (s.words or []):
        if a <= w.start <= b: print(f"  {w.start:7.2f}-{w.end:7.2f} {w.word}")
