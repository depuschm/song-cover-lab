"""F0 files (50 fps, Hz, 0 = unvoiced) for SoulX-Singer SVC.

prompt mode:  python build_f0.py prompt <prompt.wav> <out.npy>
    pYIN of the voice prompt.
target mode:  python build_f0.py target <vocal_stem.wav> <song.json> <offset_s> <out.npy> [report.txt]
    The stem's own voicing and micro-pitch (vibrato, scoops), but each sung frame is pinned to the
    score note sounding at that time: target = note pitch + 0.7 * (stem pitch - stem median over
    that note), deviation clipped to +-0.4 semitones. offset_s = song time of the stem's sample 0.
"""
import json
import sys

import librosa
import numpy as np

SR, HOP = 24000, 480


def pyin(path):
    y, _ = librosa.load(path, sr=SR, mono=True)
    f0, vf, vp = librosa.pyin(y, fmin=60, fmax=700, sr=SR, hop_length=HOP, frame_length=1920)
    return y, f0, vf


mode = sys.argv[1]
if mode == "prompt":
    _, f0, vf = pyin(sys.argv[2])
    out = np.where(vf & ~np.isnan(f0), f0, 0.0)
    np.save(sys.argv[3], out.astype(np.float64))
    print(f"prompt f0: {len(out)} frames, voiced {np.mean(out > 0) * 100:.0f}%, median {np.median(out[out > 0]):.1f} Hz")
    sys.exit()

stem, song_path, offset, out_path = sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5]
song = json.load(open(song_path))
notes = song["notes"]
y, f0, vf = pyin(stem)
t = np.arange(len(f0)) * HOP / SR + offset
midi = librosa.hz_to_midi(np.where(np.isnan(f0), 1.0, f0))
voiced = vf & ~np.isnan(f0)

starts = np.array([n["t"] for n in notes])
ends = np.array([n["t"] + n["dur"] for n in notes])
assign = np.full(len(f0), -1)
for i in np.where(voiced)[0]:
    inside = np.where((starts - 0.06 <= t[i]) & (t[i] < ends + 0.06))[0]
    if len(inside):
        assign[i] = inside[np.argmin(np.abs(starts[inside] - t[i]))] if len(inside) > 1 else inside[0]
        if len(inside) > 1:  # overlap at a boundary: the note that has started
            started = inside[starts[inside] <= t[i]]
            assign[i] = started[-1] if len(started) else inside[0]
    else:
        d = np.minimum(np.abs(starts - t[i]), np.abs(ends - t[i]))
        if d.min() < 0.3:
            assign[i] = int(np.argmin(d))

target = np.zeros(len(f0))
lost = 0
for k in range(len(notes)):
    idx = np.where(assign == k)[0]
    if not len(idx):
        lost += 1
        continue
    dev = np.clip(midi[idx] - np.median(midi[idx]), -0.4, 0.4) * 0.7
    target[idx] = librosa.midi_to_hz(notes[k]["pitch"] + dev)
free = voiced & (assign < 0)
target[free] = librosa.midi_to_hz(np.round(midi[free]))   # voiced but far from any note: nearest semitone
np.save(out_path, target.astype(np.float64))

# report: how well the stem's own pitch already followed the score, and its timing
src_ok = np.mean([abs(np.median(midi[assign == k]) - notes[k]["pitch"]) < 0.6
                  for k in range(len(notes)) if np.any(assign == k)])
lags = []
for k, n in enumerate(notes):
    idx = np.where(assign == k)[0]
    if len(idx):
        lags.append(t[idx[0]] - n["t"])
rep = (f"target f0: {len(target)} frames; notes with voiced audio {len(notes) - lost}/{len(notes)}; "
       f"stem already on the score pitch for {src_ok * 100:.0f}% of them; voiced frames far from any note "
       f"{free.sum()}; note-start lag median {np.median(lags) * 1000:+.0f} ms, "
       f"90% within {np.percentile(np.abs(lags), 90) * 1000:.0f} ms")
print(rep)
if len(sys.argv) > 6:
    open(sys.argv[6], "w").write(rep + "\n")
