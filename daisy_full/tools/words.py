import sys
from faster_whisper import WhisperModel
wm = WhisperModel("small.en", device="cpu", compute_type="int8")
import librosa
audio, _ = librosa.load(sys.argv[1], sr=16000)
segs, _ = wm.transcribe(audio, beam_size=5, vad_filter=False, condition_on_previous_text=False)
for s in segs:
    print(f"{int(s.start//60)}:{s.start%60:05.2f}  {s.text.strip()}")
