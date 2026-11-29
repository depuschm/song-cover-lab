"""Finalize the chosen Daisy vocal takes: repair remaining stutters, fix early entries, re-check
stutters and pitch, then place every part on the song timeline and mix with the band.

Usage: python finalize.py <build_dir> <out_prefix>
Edit CHOICE below to pick the take per part (path, target json, song start of its first note).
"""
import json
import os
import subprocess
import sys

import librosa
import numpy as np

bd, prefix = sys.argv[1], sys.argv[2]
os.chdir(bd)
PY = sys.executable
ROOT = "/home/claude/daisy_full"
# part: (take wav, target json, song time of the first note)
CHOICE = {
    "v1a": ("r2_v1a/repaired.wav", "t2/target_v1a.json", 10.0),
    "v1b": ("r2_v1b/generated.wav", "t2/target_v1b.json", 30.0),
    "ca1": ("sx_ca/generated.wav", "target_ca.json", 50.0),
    "cb1": ("r2_cb1/generated.wav", "t2/target_cb.json", 69.583),
    "v2a": ("r2_v2a/generated.wav", "t2/target_v2a.json", 95.0),
    "v2b": ("r2_v2b/generated.wav", "t2/target_v2b.json", 115.0),
    "ca2": ("r2_ca2/generated.wav", "t2/target_ca.json", 135.0),
    "cb2": ("r3_cb2/generated.wav", "t2/target_cb.json", 154.583),
    "v3a": ("sx_v3a/generated.wav", "target_v3a.json", 180.0),
    "v3b": ("r2_v3b/generated.wav", "t2/target_v3b.json", 200.0),
    "ca3": ("r3_ca3/generated.wav", "t2/target_ca.json", 220.0),
    "cb3": ("r2_cb1/generated.wav", "t2/target_cb.json", 239.583),   # r3_cb3 broke for 650 ms; cb1 needs less repair
}
os.makedirs("final", exist_ok=True)
specs, total_ok, total_n = [], 0, 0
for part, (wav, tj, start) in CHOICE.items():
    m = json.load(open(tj))[0]
    dur = [float(x) for x in m["duration"].split()]
    lead = dur[0]
    out = f"final/{part}.wav"
    # 1. repair stutters inside sustained notes
    r = subprocess.run([PY, f"{ROOT}/repair_stutter.py", wav, tj, out], capture_output=True, text=True)
    rep = [ln.strip() for ln in r.stdout.splitlines() if "repaired" in ln]
    # 2. early first note -> move it to the beat (cut from the middle of the first note)
    y, sr = librosa.load(out, sr=24000)
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=120)[0]
    onset = librosa.times_like(rms, sr=sr, hop_length=120)[np.argmax(rms > 0.1 * rms.max())]
    entry = ""
    if onset < lead - 0.08:
        r2 = subprocess.run([PY, "/home/claude/acestep_work/fix_entry.py", out, str(lead), str(lead + dur[1]), out],
                            capture_output=True, text=True)
        entry = (r2.stdout.strip().splitlines() or [r2.stderr.strip()])[-1]
    # 3. re-check stutters and pitch
    s = subprocess.run([PY, f"{ROOT}/find_stutters.py", out, tj, str(start - lead)], capture_output=True, text=True)
    st = [ln.strip() for ln in s.stdout.splitlines() if ln.strip().startswith("stutter")]
    y, sr = librosa.load(out, sr=24000)
    f0, _, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=240, frame_length=1920)
    mid = librosa.hz_to_midi(f0)
    tm = np.arange(len(mid)) * 240 / sr
    pit = [int(x) for x in m["note_pitch"].split()]
    t, ok, n = 0.0, 0, 0
    for d, p in zip(dur, pit):
        if p > 0:
            sel = (tm >= t + d * 0.3) & (tm < t + d * 0.85) & ~np.isnan(mid)
            if sel.sum() >= 2:
                n += 1
                ok += abs(np.median(mid[sel]) - p) < 0.6
        t += d
    total_ok += ok
    total_n += n
    print(f"{part}: {wav} | pitch {ok}/{n} | repaired: {'; '.join(rep) or '-'} | entry: {entry or 'on time'} | "
          f"left: {' / '.join(st) or 'none'}")
    specs.append(f"{out}:{start}:{lead}")
print(f"ALL PARTS: {total_ok}/{total_n} measurable notes on the exact score pitch")

subprocess.run([PY, "/home/claude/ueberzieher/assemble_vocal.py", "265", "final/vocal_track.wav"] + specs, check=True,
               capture_output=True)
subprocess.run([PY, "/home/claude/acestep_work/mix_song.py", "final/vocal_track.wav", "0", "band_full.wav", "0",
                prefix], check=True, capture_output=True)
for v in ("clean", "vintage"):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{prefix}_{v}.wav", "-b:a", "192k",
                    f"{prefix}_{v}.mp3"], check=True)
print("mixed:", f"{prefix}_clean.mp3", f"{prefix}_vintage.mp3")
