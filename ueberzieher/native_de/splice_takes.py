"""Best-of-N per lyric line: for each line, keep the take whose vocal stem Whisper understands
best, then splice the chosen stems together (all takes share the score's timeline).

Usage: python splice_takes.py <part: verse|chorus> <song.json> <out.wav> <stem.wav>:<offset_s> [...]
offset_s = song time of the stem's sample 0. Line lengths (syllables) follow lyrics_de.
Output: one 44.1 kHz mono stem on the song timeline from the part's first line to its last.
"""
import difflib
import json
import re
import sys

import librosa
import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel

part, song_p, out = sys.argv[1], sys.argv[2], sys.argv[3]
specs = [(s.rsplit(":", 1)[0], float(s.rsplit(":", 1)[1])) for s in sys.argv[4:]]
src = open("/home/claude/ueberzieher/native_de/run_vocal_de.py").read()
lines = [ln.strip() for ln in src.split("[" + part + "]")[1].split("[")[0].strip().splitlines() if ln.strip()]
SYL = {"verse": [15, 15, 15, 15, 14], "chorus": [13, 13, 13, 13]}[part]
notes = json.load(open(song_p))["notes"]
notes = notes[:74] if part == "verse" else notes[74:]
assert sum(SYL) == len(notes) and len(SYL) == len(lines)
norm = lambda s: re.sub(r"[^a-zäöüß ]", " ", s.lower().replace("'", "")).split()

win, k = [], 0
for n in SYL:
    a, b = notes[k]["t"], notes[k + n - 1]["t"] + notes[k + n - 1]["dur"]
    win.append((a, b))
    k += n
# cut points: halfway through the rest between lines
cuts = [win[0][0] - 0.4] + [(win[i][1] + win[i + 1][0]) / 2 for i in range(len(win) - 1)] + [win[-1][1] + 0.5]

SR = 44100
wm = WhisperModel("small", device="cpu", compute_type="int8")
scores, audio = [], []
for path, off in specs:
    y16, _ = librosa.load(path, sr=16000)
    segs, _ = wm.transcribe(y16, language="de", word_timestamps=True)
    words = [(w.word, (w.start + w.end) / 2 + off) for s in segs for w in s.words]
    row = []
    for i, ln in enumerate(lines):
        hyp = norm(" ".join(w for w, t in words if cuts[i] <= t < cuts[i + 1]))
        ref = norm(ln)
        m = difflib.SequenceMatcher(None, ref, hyp)
        row.append(sum(bl.size for bl in m.get_matching_blocks()) / len(ref))
    scores.append(row)
    y, _ = librosa.load(path, sr=SR)
    audio.append((y, off))
    print(f"{path}: " + " ".join(f"{r * 100:3.0f}%" for r in row))

scores = np.array(scores)
pick = scores.argmax(0)
t0, t1 = cuts[0], cuts[-1]
outbuf = np.zeros(int((t1 - t0) * SR))
fade = int(0.04 * SR)
for i in range(len(lines)):
    y, off = audio[pick[i]]
    a, b = int((cuts[i] - t0) * SR), int((cuts[i + 1] - t0) * SR)
    sa = int((cuts[i] - off) * SR)
    seg = np.zeros(b - a)
    lo, hi = max(sa, 0), min(sa + (b - a), len(y))
    if hi > lo:
        seg[lo - sa:hi - sa] = y[lo:hi]
    ramp = np.ones(len(seg))
    ramp[:fade] = np.linspace(0, 1, fade)
    ramp[-fade:] = np.linspace(1, 0, fade)
    outbuf[a:b] += seg * ramp
sf.write(out, outbuf, SR)
best = scores.max(0)
print("picked:", " ".join(f"line{i + 1}<-{specs[p][0].split('/')[-1]} ({best[i] * 100:.0f}%)" for i, p in enumerate(pick)))
print(f"overall {np.mean(best) * 100:.0f}% of lyric words understood; stem starts at song time {t0:.3f} s")
json.dump({"start": t0}, open(out + ".json", "w"))
