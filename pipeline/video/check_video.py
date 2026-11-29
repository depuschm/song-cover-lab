"""Check an assembled song video: no mouth movement while the band plays alone, no color jump at any cut.

Usage: python check_video.py <video.mp4> <scenes.json> [--plot]
Reads  the video and the scene list assemble_lipsync.py writes (work/scenes.json: name, kind, start, end;
       kind = "instrumental" for the band-only scenes, "singing" for the lip-sync clips).
Prints every failure in capitals, then a summary line; exit code = number of failures.

1. No talking while the band plays alone; acting natural is fine. In every instrumental scene the lips'
   opening (inner upper to inner lower lip, MediaPipe face landmarks 13/14, divided by the face height
   10-152) is measured on every frame, outside the last 0.5 s before a singing scene (where the singer
   may part his lips to start). TALKING when the lips open and close like words: at least 2 open-close
   cycles (prominence 0.015) within 2.5 s (singing measures 1.0-1.4 cycles per second), or the lips stay
   apart (over 0.035) for more than half of the scene while moving at all (an open mouth that moves reads
   as talking: the first generated intro, lips apart all 9.5 s). A closed-mouth smile, blinking, swaying,
   nodding and a breath before the singing pass.
2. No color jump at a cut. At every join the last frame before and the first frame after are compared in
   CIELAB: COLOR JUMP when the mean color differs by more than 2.5 (Delta E, about the smallest
   difference people notice side by side) or the brightness by more than 2.0.
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from scipy.signal import find_peaks

video, scenes_p = sys.argv[1], sys.argv[2]
scenes = json.load(open(scenes_p))
FACE_MODEL = os.environ.get("FACE_MODEL", "/home/claude/models/face_landmarker.task")
MOUTH_LIMIT, PROM, WINDOW_S, LEAD_S = 0.035, 0.015, 2.5, 0.5
DE_LIMIT, L_LIMIT = 2.5, 2.0

cap = cv2.VideoCapture(video)
fps = cap.get(cv2.CAP_PROP_FPS)


def frame_at(t):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps)))
    ok, f = cap.read()
    return f if ok else None


fails = []
# ---------------------------------------------------------------- 2. color at every cut
for a, b in zip(scenes, scenes[1:]):
    t = b["start"]
    fa, fb = frame_at(t - 1 / fps), frame_at(t)
    if fa is None or fb is None:
        continue
    la = cv2.cvtColor(fa, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    lb = cv2.cvtColor(fb, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    # OpenCV 8-bit Lab: L scaled to 0-255, a/b offset by 128
    ma = la.mean(0) * [100 / 255, 1, 1]
    mb = lb.mean(0) * [100 / 255, 1, 1]
    de = float(np.linalg.norm(ma - mb))
    dl = float(abs(ma[0] - mb[0]))
    tag = f"{int(t // 60)}:{t % 60:05.2f} {a['name']} -> {b['name']}"
    if de > DE_LIMIT or dl > L_LIMIT:
        fails.append(f"COLOR JUMP {tag}: Delta E {de:.1f}, brightness {dl:.1f} "
                     f"(limits {DE_LIMIT}, {L_LIMIT})")
    else:
        print(f"  cut {tag}: Delta E {de:.1f}, brightness {dl:.1f}")

# ---------------------------------------------------------------- 1. mouth in band-only scenes
import mediapipe as mp  # noqa: E402
from mediapipe.tasks.python import vision  # noqa: E402

lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=FACE_MODEL), running_mode=vision.RunningMode.IMAGE,
    num_faces=1))
for i, sc in enumerate(scenes):
    if sc["kind"] != "instrumental":
        continue
    sings_next = i + 1 < len(scenes) and scenes[i + 1]["kind"] == "singing"
    n0, n1 = int(round(sc["start"] * fps)), int(round(sc["end"] * fps))
    cap.set(cv2.CAP_PROP_POS_FRAMES, n0)
    opening = []
    for n in range(n0, n1):
        ok, f = cap.read()
        if not ok:
            break
        r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(f, cv2.COLOR_BGR2RGB)))
        if not r.face_landmarks:
            opening.append(np.nan)
            continue
        p = r.face_landmarks[0]
        face_h = abs(p[152].y - p[10].y)
        opening.append(abs(p[14].y - p[13].y) / face_h if face_h else np.nan)
    o = np.array(opening)
    seen = np.isfinite(o).mean() if len(o) else 0
    o = np.where(np.isnan(o), np.nanmedian(o), o)
    o = np.convolve(o, np.ones(3) / 3, mode="same")            # 0.1 s smoothing against landmark jitter
    allowed_from = (sc["end"] - LEAD_S) if sings_next else sc["end"]
    t = sc["start"] + np.arange(len(o)) / fps
    judged = o[t < allowed_from]
    pk, _ = find_peaks(judged, prominence=PROM)
    pt = t[pk]
    bursts = [(pt[k], pt[k + 1]) for k in range(len(pt) - 1) if pt[k + 1] - pt[k] <= WINDOW_S]
    if bursts:
        a, b = bursts[0]
        fails.append(f"TALKING {int(a // 60)}:{a % 60:05.2f} in {sc['name']}: the lips open and close like words "
                     f"({len(bursts) + 1} cycles close together, first two {b - a:.1f} s apart) while the band plays alone")
    apart = float((judged > MOUTH_LIMIT).mean()) if len(judged) else 0.0
    if apart > 0.5 and len(pk) >= 1:
        fails.append(f"TALKING {int(sc['start'] // 60)}:{sc['start'] % 60:05.2f} in {sc['name']}: lips apart in "
                     f"{apart * 100:.0f}% of the frames and moving ({len(pk)} open-close cycles) while the band plays alone")
    print(f"  {sc['name']}: lips apart in {apart * 100:.0f}% of frames, {len(pk)} open-close cycles in "
          f"{len(judged) / fps:.1f} s; face found in {seen * 100:.0f}% of frames")
    if "--plot" in sys.argv:
        print("   " + " ".join(f"{x:.2f}" for x in o[::int(fps // 4) or 1]))

for f in fails:
    print("  " + f)
print(f"{video}: {len(scenes) - 1} cuts and {sum(s['kind'] == 'instrumental' for s in scenes)} band-only scenes "
      f"checked, {len(fails)} failing")
sys.exit(min(len(fails), 100))
