"""Measure one result of the Daisy Bell model study the same way as every other.

Usage: python measure.py <audio> <name> <out.json>        (run through pipeline/heavy.sh)

1. The voice: Demucs (htdemucs) separates the vocal from the band.
2. The words: faster-whisper small.en transcribes the vocal; the reference words (inputs.json) are aligned
   to the transcription with an edit distance that lets the song start late and run on (extra intro,
   a repeated chorus). Word accuracy = 1 - edits / reference words. The matched span gives the times
   where verse 1 and the chorus are sung.
3. The melody: pYIN pitch of the vocal inside that span, against the printed melody (the score's notes for
   verse 1 and chorus 1 in songs/daisy-bell/build/song.json), both sampled every 20 ms with rests left
   out. DTW (band-limited) lines the two up whatever the tempo; the key is the median difference along
   the path, and octave jumps are folded. Melody match = share of the score's frames whose sung pitch
   lies within 1 semitone (and within 0.5); also the median deviation in semitones.
Writes <out.json> and prints one summary line.
"""
import json
import os
import re
import sys

import librosa
import numpy as np
import torch
from demucs.apply import apply_model
from demucs.pretrained import get_model
from faster_whisper import WhisperModel

audio_p, name, out_p = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
inp = json.load(open(os.path.join(HERE, "inputs.json")))
STEP = 0.02

# 1. the voice -----------------------------------------------------------------------------------
model = get_model("htdemucs")
model.eval()
y, sr = librosa.load(audio_p, sr=model.samplerate, mono=False)
if y.ndim == 1:
    y = np.stack([y, y])
dur = y.shape[1] / sr
wav = torch.tensor(y, dtype=torch.float32)[None]
ref = wav.mean(1, keepdim=True)
m, s = ref.mean(), ref.std()
with torch.no_grad():
    out = apply_model(model, (wav - m) / s, device="cpu", progress=False)[0] * s + m
voc = out[model.sources.index("vocals")].numpy().mean(0)
del out, wav, model

# 2. the words -----------------------------------------------------------------------------------
def norm(w):
    return re.sub(r"[^a-z']", "", w.lower())


ref_words = [norm(w) for w in re.sub(r"\[[^\]]*\]", " ", inp["lyrics"]).split() if norm(w)]
v16 = librosa.resample(voc, orig_sr=sr, target_sr=16000)
asr = WhisperModel("small.en", device="cpu", compute_type="int8")
segs, _ = asr.transcribe(v16, beam_size=5, word_timestamps=True, condition_on_previous_text=False)
hyp = [(norm(w.word), w.start, w.end) for sg in segs for w in sg.words if norm(w.word)]
H = [h[0] for h in hyp]
# semi-global edit distance: the reference must be matched whole, the transcription may run on
n, k = len(ref_words), len(H)
D = np.zeros((n + 1, k + 1))
D[1:, 0] = np.arange(1, n + 1)
for i in range(1, n + 1):
    for j in range(1, k + 1):
        D[i, j] = min(D[i - 1, j] + 1, D[i, j - 1] + 1, D[i - 1, j - 1] + (ref_words[i - 1] != H[j - 1]))
j_end = int(np.argmin(D[n])) if k else 0
edits = float(D[n, j_end]) if k else float(n)
# walk back for the start of the matched span
i, j = n, j_end
while i > 0 and j > 0:
    if D[i, j] == D[i - 1, j - 1] + (ref_words[i - 1] != H[j - 1]):
        i, j = i - 1, j - 1
    elif D[i, j] == D[i - 1, j] + 1:
        i -= 1
    else:
        j -= 1
j_start = j
word_acc = max(0.0, 1 - edits / n)
t0 = hyp[j_start][1] if k else 0.0
t1 = hyp[j_end - 1][2] if k and j_end > 0 else dur
heard = " ".join(H[j_start:j_end])

# 3. the melody ----------------------------------------------------------------------------------
song = json.load(open(os.path.join(ROOT, "songs/daisy-bell/build/song.json")))
notes = [x for x in song["notes"] if x["sec"] in ("verse1", "chorus1")]
ref_mel = np.concatenate([np.full(max(1, int(round(x["dur"] / STEP))), float(x["pitch"])) for x in notes])
a, b = max(0.0, t0 - 0.5), min(dur, t1 + 1.0)
seg = librosa.resample(voc[int(a * sr):int(b * sr)], orig_sr=sr, target_sr=22050)
hop = int(22050 * STEP)
f0, vf, _ = librosa.pyin(seg, fmin=70, fmax=800, sr=22050, frame_length=2048, hop_length=hop)
sung = librosa.hz_to_midi(f0[vf & ~np.isnan(f0)])
res = {"name": name, "file": os.path.relpath(audio_p, HERE), "length_s": round(dur, 1),
       "word_accuracy": round(word_acc, 3), "sung_span_s": [round(t0, 1), round(t1, 1)], "heard": heard}
if len(sung) < 50:
    res.update({"melody_within_1st": None, "melody_within_half_st": None, "median_dev_st": None})
else:
    def match(x, y):
        """DTW of the score contour x against the sung contour y, both centred; key = median difference."""
        xc, yc = x - np.median(x), y - np.median(y)
        C = np.abs(xc[:, None] - yc[None, :])
        C = np.minimum(C % 12, 12 - C % 12)                      # octave jumps folded
        _, wp = librosa.sequence.dtw(C=C, global_constraints=True, band_rad=0.2)
        d = yc[wp[:, 1]] - xc[wp[:, 0]]
        d = d - np.median(d)
        d = np.abs((d + 6) % 12 - 6)
        per = {}
        for ri, dv in zip(wp[:, 0], d):                          # one value per score frame
            per.setdefault(ri, []).append(dv)
        dd = np.array([min(v) for v in per.values()])
        return float((dd <= 1).mean()), float((dd <= 0.5).mean()), float(np.median(dd))

    w1, wh, md = match(ref_mel, sung)
    rev = match(ref_mel[::-1].copy(), sung)[0]                  # a wrong tune of the same notes: the floor
    res.update({"melody_within_1st": round(w1, 3), "melody_within_half_st": round(wh, 3),
                "median_dev_st": round(md, 2), "reversed_score_floor": round(rev, 3)})
json.dump(res, open(out_p, "w"), indent=1)
print(f"{name}: words {word_acc:.0%}, melody within 1 st {res['melody_within_1st']}, within 0.5 st "
      f"{res['melody_within_half_st']}, median dev {res['median_dev_st']} st (reversed-score floor "
      f"{res.get('reversed_score_floor')}), sung {t0:.1f}-{t1:.1f} s of {dur:.1f} s")
