"""Check every rendered Daisy segment: first-note timing (energy onset vs the 0.5 s lead-in), per-note
pitch (pYIN; melisma and tied notes included) and the words Whisper hears.
Usage: python check_all.py <build_dir> [seg ...]"""
import json
import sys

import librosa
import numpy as np
from faster_whisper import WhisperModel

bd = sys.argv[1]
segs = sys.argv[2:] or ["ca", "cb", "v1a", "v1b", "v2a", "v2b", "v3a", "v3b"]
wm = WhisperModel("small.en", device="cpu", compute_type="int8")
tot_ok = tot_n = 0
for s in segs:
    m = json.load(open(f"{bd}/target_{s}.json"))[0]
    dur = [float(x) for x in m["duration"].split()]
    pit = [int(x) for x in m["note_pitch"].split()]
    txt = m["text"].split()
    y, sr = librosa.load(f"{bd}/sx_{s}/generated.wav", sr=24000)
    rms = librosa.feature.rms(y=y, frame_length=480, hop_length=120)[0]
    first = librosa.times_like(rms, sr=sr, hop_length=120)[np.argmax(rms > rms.max() * 0.05)]
    f0, vf, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=240, frame_length=1920)
    tm = librosa.times_like(f0, sr=sr, hop_length=240)
    midi = librosa.hz_to_midi(f0)
    t, ok, n, bad = 0.0, 0, 0, []
    for d, p, w in zip(dur, pit, txt):
        if p > 0:
            sel = (tm >= t + d * 0.3) & (tm < t + d * 0.85) & ~np.isnan(midi)
            if sel.sum() >= 2:
                n += 1
                med = float(np.median(midi[sel]))
                if abs(med - p) < 0.6:
                    ok += 1
                else:
                    bad.append(f"{w}:{p}->{med:.1f}")
        t += d
    tot_ok += ok
    tot_n += n
    y16 = librosa.resample(y, orig_sr=sr, target_sr=16000)
    heard = " ".join(x.text.strip() for x in wm.transcribe(y16, language="en")[0])
    print(f"{s}: first sound {first:.2f} s (target 0.50); pitch {ok}/{n} exact; off: {' '.join(bad) or '-'}")
    print(f"   heard: {heard}")
print(f"ALL: {tot_ok}/{tot_n} measurable notes on the exact score pitch")
