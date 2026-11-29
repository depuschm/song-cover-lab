"""Check a SoulX score-mode vocal against its target metadata: per-note pitch (pYIN, pitch class
and exact semitone), note-onset lag, and the words Whisper hears.
Usage: python check_vocal.py <generated.wav> <target.json> [en|de]"""
import json, sys
import numpy as np, librosa
from faster_whisper import WhisperModel
wav, tj = sys.argv[1], sys.argv[2]
lang = sys.argv[3] if len(sys.argv) > 3 else "en"
m = json.load(open(tj))[0]
dur = [float(x) for x in m["duration"].split()]; pit = [int(x) for x in m["note_pitch"].split()]
txt = m["text"].split()
y, sr = librosa.load(wav, sr=24000, mono=True)
f0, vf, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=240, frame_length=1920)
times = librosa.times_like(f0, sr=sr, hop_length=240)
midi = librosa.hz_to_midi(f0)
t = 0.0; ok_pc = ok_ex = n = 0; bad = []; lags = []
for d, p, w in zip(dur, pit, txt):
    if p > 0:
        sel = (times >= t + d * 0.3) & (times < t + d * 0.85) & ~np.isnan(midi)
        n += 1
        if sel.sum() >= 2:
            med = float(np.median(midi[sel]))
            if round(med) % 12 == p % 12: ok_pc += 1
            if abs(med - p) < 0.6: ok_ex += 1
            else: bad.append(f"{w}:{p}->{med:.1f}")
            # onset lag: first frame within +-0.5 st of target pitch after t-0.25
            win = (times >= t - 0.25) & (times < t + d)
            hit = np.where(win & (np.abs(midi - p) < 0.6))[0]
            if len(hit): lags.append(times[hit[0]] - t)
        else:
            bad.append(f"{w}:{p}->unvoiced")
    t += d
print(f"notes {n}: exact {ok_ex}, pitch class {ok_pc}; median onset lag {np.median(lags)*1000:.0f} ms")
print("off:", " ".join(bad))
y16 = librosa.resample(y, orig_sr=sr, target_sr=16000)
segs, _ = WhisperModel("small.en" if lang == "en" else "small", device="cpu", compute_type="int8").transcribe(y16, language=lang, word_timestamps=True)
heard = " ".join(s.text.strip() for s in segs)
print("heard:", heard)
