"""Check an assembled song video: no talking while the band plays alone, lips closed until the voice starts,
no color jump and no picture jump at any cut.

Usage: python check_video.py <video.mp4> <scenes.json> [--plot]
Reads  the video and the scene list assemble_lipsync.py writes (work/scenes.json: name, kind, start, end;
       kind = "instrumental" for the band-only scenes, "singing" for the lip-sync clips; stretches with the
       same "shot" are one continuous render, so there is no cut between them to check).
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
3. Lips closed until the voice. Where the band plays alone into a singing scene, the lips (as in 1) must
   stay together (under 0.035, smoothed over 0.1 s) from the last 0.5 s of the band-only scene until 0.2 s
   before the voice starts (scenes.json "voice_start"; a singer parts his lips just before the first
   word). MOUTH OPEN EARLY otherwise: the lip-sync clip of part 1 opened with the mouth already open,
   0.43 s before "There", and the join from the closed-lips intro looked like a snap. Within one continuous
   shot (a one-shot video) there is no such first frame: one breath in the 1.2 s before the voice is natural
   (the one-shot parts his lips once, 0.6 s before "There"); MOUTH MOVES BEFORE THE VOICE when the lips
   open and close more than once there.
4. No picture jump at a cut: the last frame before a cut is the first frame after it, near enough. The two
   frames are compared in 16 x 9 blocks (grey, 480 x 270, mean absolute difference); PICTURE JUMP when the
   most changed block differs by more than 3 times the most changed block between neighbouring frames
   next to the cut, and by more than 6 grey levels.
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
MOUTH_LIMIT, PROM, WINDOW_S, LEAD_S, EARLY_S, BREATH_S = 0.035, 0.015, 2.5, 0.5, 0.2, 1.2
JUMP_RATIO, JUMP_MIN = 3.0, 6.0
DE_LIMIT, L_LIMIT = 2.5, 2.0

cap = cv2.VideoCapture(video)
fps = cap.get(cv2.CAP_PROP_FPS)


def frame_at(t):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps)))
    ok, f = cap.read()
    return f if ok else None


fails = []
# ---------------------------------------------------------------- 2. color at every cut
def same_shot(a, b):
    """Two stretches of one continuous render (a one-shot video) meet without a cut."""
    return a.get("shot") is not None and a.get("shot") == b.get("shot")


for a, b in zip(scenes, scenes[1:]):
    if same_shot(a, b):
        continue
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


# ---------------------------------------------------------------- 4. picture at every cut
def grey(n):
    cap.set(cv2.CAP_PROP_POS_FRAMES, n)
    ok, f = cap.read()
    return cv2.cvtColor(cv2.resize(f, (480, 270), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32) if ok else None


def block_change(a, b):
    """The mean absolute difference of the most changed of 16 x 9 blocks (30 x 30 pixels each)."""
    return float(np.abs(a - b).reshape(9, 30, 16, 30).mean((1, 3)).max())


for a, b in zip(scenes, scenes[1:]):
    if same_shot(a, b):
        continue
    n = int(round(b["start"] * fps))
    g = [grey(k) for k in range(n - 4, n + 4)]
    if any(x is None for x in g):
        continue
    steps = [block_change(g[k], g[k + 1]) for k in range(7)]
    cut, near = steps[3], max(steps[:3] + steps[4:])
    tag = f"{int(b['start'] // 60)}:{b['start'] % 60:05.2f} {a['name']} -> {b['name']}"
    if cut > JUMP_RATIO * near and cut > JUMP_MIN:
        fails.append(f"PICTURE JUMP {tag}: the most changed part of the picture changes by {cut:.1f} at the cut, "
                     f"at most {near:.1f} between neighbouring frames")
    else:
        print(f"  cut {tag}: picture change {cut:.1f} (neighbouring frames up to {near:.1f})")

import mediapipe as mp  # noqa: E402
from mediapipe.tasks.python import vision  # noqa: E402

lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=FACE_MODEL), running_mode=vision.RunningMode.IMAGE,
    num_faces=1))


def lips(n0, n1):
    """The lips' opening on frames n0..n1-1, smoothed over 0.1 s; and the share of frames a face was found in."""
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
    if not len(o) or np.isnan(o).all():
        return o, 0.0
    seen = float(np.isfinite(o).mean())
    o = np.where(np.isnan(o), np.nanmedian(o), o)
    return np.convolve(o, np.ones(3) / 3, mode="same"), seen    # 0.1 s smoothing against landmark jitter


# ---------------------------------------------------------------- 3. lips closed until the voice
for i, sc in enumerate(scenes):
    if sc["kind"] != "singing" or i == 0 or scenes[i - 1]["kind"] != "instrumental" or "voice_start" not in sc:
        continue
    t0, t1 = sc["start"] - LEAD_S, sc["voice_start"] - EARLY_S
    if same_shot(scenes[i - 1], sc):
        # one continuous shot: no first frame of a new part, so one breath before the voice is natural;
        # opening and closing more than once there reads as talking
        t0 = sc["voice_start"] - BREATH_S
        o, _ = lips(int(round(t0 * fps)), int(round(t1 * fps)))
        pk, _ = find_peaks(o, prominence=PROM)
        if len(pk) > 1:
            fails.append(f"MOUTH MOVES BEFORE THE VOICE {int(t0 // 60)}:{t0 % 60:05.2f} into {sc['name']}: {len(pk)} "
                         f"open-close cycles in the {BREATH_S - EARLY_S:.1f} s before the voice (one breath allowed)")
        else:
            print(f"  {sc['name']}: {len(pk)} breath before the voice (one shot, at most {o.max() if len(o) else 0:.3f})")
        continue
    o, _ = lips(int(round(t0 * fps)), int(round(t1 * fps)))
    t = t0 + np.arange(len(o)) / fps
    early = t[o > MOUTH_LIMIT]
    if len(early):
        fails.append(f"MOUTH OPEN EARLY {int(early[0] // 60)}:{early[0] % 60:05.2f} into {sc['name']}: the lips are apart "
                     f"{sc['voice_start'] - early[0]:.2f} s before the voice starts (allowed {EARLY_S} s)")
    else:
        print(f"  {sc['name']}: lips closed from {LEAD_S} s before the cut until {EARLY_S} s before the voice "
              f"(at most {o.max() if len(o) else 0:.3f})")

# ---------------------------------------------------------------- 1. mouth in band-only scenes
for i, sc in enumerate(scenes):
    if sc["kind"] != "instrumental":
        continue
    sings_next = i + 1 < len(scenes) and scenes[i + 1]["kind"] == "singing"
    o, seen = lips(int(round(sc["start"] * fps)), int(round(sc["end"] * fps)))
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
print(f"{video}: {sum(not same_shot(a, b) for a, b in zip(scenes, scenes[1:]))} cuts, {sum(s['kind'] == 'instrumental' for s in scenes)} band-only scenes and "
      f"{sum('voice_start' in s for s in scenes)} voice starts checked, {len(fails)} failing")
sys.exit(min(len(fails), 100))
