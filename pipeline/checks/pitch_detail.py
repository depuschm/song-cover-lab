"""Every note of a take sung 0.6 semitone or more off the score, with its time and the deviation.

Usage: python pitch_detail.py <take.wav> <singer_part.json> <song_offset_s>
Pitch: librosa pYIN, median over the middle of each note (30-85% of its length).
Prints one "OFF m:ss.ss 'word' (length): +x.xx st" line per note (song time); nothing = every note in tune.
"""
import json, sys
import librosa, numpy as np
m = json.load(open(sys.argv[2]))[0]; off = float(sys.argv[3])
dur = [float(x) for x in m["duration"].split()]; pit = [int(x) for x in m["note_pitch"].split()]; txt = m["text"].split()
y, sr = librosa.load(sys.argv[1], sr=16000)
f0, _, vp = librosa.pyin(y, fmin=70, fmax=500, sr=sr, hop_length=80, frame_length=1024)
mid = librosa.hz_to_midi(f0); t = np.arange(len(mid)) * 80 / sr
start = 0.0
for d, p, w in zip(dur, pit, txt):
    if p > 0:
        sel = (t >= start + d * 0.3) & (t < start + d * 0.85) & ~np.isnan(mid)
        if sel.sum() >= 2:
            dev = np.median(mid[sel]) - p
            if abs(dev) >= 0.6:
                s = start + off
                print(f"  OFF {int(s//60)}:{s%60:05.2f} '{w}' ({d:.2f} s): {dev:+.2f} st")
    start += d
