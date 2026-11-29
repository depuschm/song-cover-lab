"""Build SoulX-Singer prompt metadata (score mode) from a clean a cappella vocal.

Usage: python build_prompt_meta.py <vocals.wav> <out_prefix> <max_seconds>
Writes <out_prefix>.wav (24 kHz mono, cropped at a pause) and <out_prefix>.json.
Word timing: faster-whisper word timestamps. Notes: pYIN pitch runs inside each word.
Phonemes: CMU dictionary (ARPAbet), joined per word as SoulX expects ("en_D-EY1-Z-IY0").
"""
import json
import re
import sys

import cmudict
import librosa
import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel

SR, HOP = 24000, 480          # SoulX config: 24 kHz, hop 480 -> 50 frames/s
FPS = SR / HOP

src, prefix, max_sec = sys.argv[1], sys.argv[2], float(sys.argv[3])
y, _ = librosa.load(src, sr=SR, mono=True)

# 1. words with timestamps
asr = WhisperModel("small.en", device="cpu", compute_type="int8")
y16 = librosa.resample(y, orig_sr=SR, target_sr=16000)
segs, _ = asr.transcribe(y16, beam_size=5, word_timestamps=True, condition_on_previous_text=False)
words = []
for s in segs:
    for w in s.words:
        clean = re.sub(r"[^A-Za-z']", "", w.word).lower()
        if clean:
            words.append([clean, float(w.start), float(w.end)])

# 2. crop at the last pause before max_sec
cut = max_sec
for i in range(len(words) - 1):
    gap_start, gap_end = words[i][2], words[i + 1][1]
    if gap_end <= max_sec and gap_end - gap_start > 0.15:
        cut = (gap_start + gap_end) / 2
words = [w for w in words if w[2] <= cut]
cut = min(cut, words[-1][2] + 0.3)
y = y[: int(cut * SR)]
sf.write(prefix + ".wav", y, SR)

# 3. pitch per frame
f0, voiced, _ = librosa.pyin(y, fmin=65, fmax=600, sr=SR, frame_length=2048, hop_length=HOP)
midi = np.where(voiced & ~np.isnan(f0), librosa.hz_to_midi(np.nan_to_num(f0, nan=1.0)), np.nan)

cmu = cmudict.dict()


def phon(word):
    w = {"belle": "bell"}.get(word, word)
    pr = cmu.get(w)
    if not pr:
        raise SystemExit(f"no pronunciation for {word!r}")
    return "en_" + "-".join(pr[0])


def notes_in(t0, t1):
    """Split a word span into stable-pitch notes: [(dur, midi)]."""
    a, b = int(round(t0 * FPS)), max(int(round(t1 * FPS)), int(round(t0 * FPS)) + 1)
    seg = midi[a:b]
    if np.all(np.isnan(seg)):
        near = midi[max(0, a - 10): b + 10]
        p = int(round(np.nanmedian(near))) if not np.all(np.isnan(near)) else 0
        return [(t1 - t0, p)]
    vals = np.where(np.isnan(seg), np.nan, np.round(seg))
    # fill unvoiced frames with neighbours, then smooth single-frame jitter
    idx = np.where(~np.isnan(vals))[0]
    vals = np.interp(np.arange(len(vals)), idx, vals[idx])
    vals = np.round(vals)
    runs = []
    for v in vals:
        if runs and runs[-1][1] == v:
            runs[-1][0] += 1
        else:
            runs.append([1, v])
    # merge runs shorter than 0.1 s into the previous (or next) run
    merged = []
    for n, v in runs:
        if merged and n < 0.1 * FPS:
            merged[-1][0] += n
        else:
            merged.append([n, v])
    if len(merged) > 1 and merged[0][0] < 0.1 * FPS:
        merged[1][0] += merged[0][0]
        merged = merged[1:]
    total = sum(n for n, _ in merged)
    span = t1 - t0
    return [(span * n / total, int(v)) for n, v in merged]


dur, text, ph, pitch, ntype = [], [], [], [], []
t = 0.0
for w, ws, we in words:
    if ws - t > 0.02:
        dur.append(ws - t); text.append("<SP>"); ph.append("<SP>"); pitch.append(0); ntype.append(1)
    p = phon(w)
    for k, (d, m) in enumerate(notes_in(ws, we)):
        dur.append(d); text.append(w); ph.append(p); pitch.append(m); ntype.append(2 if k == 0 else 3)
    t = we
if cut - t > 0.02:
    dur.append(cut - t); text.append("<SP>"); ph.append("<SP>"); pitch.append(0); ntype.append(1)

meta = [{
    "index": f"prompt_0_{int(cut * 1000)}",
    "language": "English",
    "time": [0, int(cut * 1000)],
    "duration": " ".join(f"{d:.2f}" for d in dur),
    "text": " ".join(text),
    "phoneme": " ".join(ph),
    "note_pitch": " ".join(str(p) for p in pitch),
    "note_type": " ".join(str(n) for n in ntype),
}]
json.dump(meta, open(prefix + ".json", "w"), indent=1)
sung = [p for p in pitch if p > 0]
print(f"prompt {cut:.2f} s, {len(words)} words, {len(dur)} notes, pitch median {np.median(sung):.0f} "
      f"(range {min(sung)}-{max(sung)})")
print(" ".join(text))
