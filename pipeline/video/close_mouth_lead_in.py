"""Keep the singer's lips closed in a singing clip's silent lead-in, until he starts the first word.

A lip-sync clip starts from the singer picture, so when that picture shows an open mouth, the clip opens
with the mouth already open half a second before the first word. A band-only clip before it must end on
the very same frame, and an open mouth there looks like talking. This closes the lips in the lead-in:
the closed-lips frame (mouth_from_edit.py) is moved along with the head frame by frame (MediaPipe face
landmarks, similarity transform from eyes and nose) and its mouth area blended in; the blend fades out
over the frames before the first word, where the clip's own mouth starts to open for it.
Optional edit step (sources.json "closed_lips_lead_in").

Usage: python close_mouth_lead_in.py <clip.mp4> <closed_lips_frame.png> <hold_frames> <fade_frames> <out.mp4>
  hold_frames  frames from the start with the lips fully closed
  fade_frames  frames after that in which the clip's own mouth takes over
Writes out.mp4 at the clip's size and frame rate; frame 0 of out.mp4 is the closed-lips frame itself, so a
band-only clip ending on that frame joins it exactly.
"""
import os
import subprocess
import sys

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import vision

clip_p, closed_p, hold, fade, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
cap = cv2.VideoCapture(clip_p)
fps = cap.get(cv2.CAP_PROP_FPS)
frames = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    frames.append(f)
h, w = frames[0].shape[:2]
closed = cv2.resize(cv2.imread(closed_p), (w, h), interpolation=cv2.INTER_AREA)
lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=os.environ.get("FACE_MODEL", "/home/claude/models/face_landmarker.task")),
    running_mode=vision.RunningMode.IMAGE, num_faces=1))


def landmarks(img):
    r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))
    if not r.face_landmarks:
        return None
    return np.array([(p.x * w, p.y * h) for p in r.face_landmarks[0]], np.float32)


STABLE = [33, 133, 362, 263, 1, 4, 168, 6, 197, 195]     # eye corners and the nose ridge: they don't move with the lips
ref = landmarks(closed)
if ref is None:
    sys.exit("no face in the closed-lips frame")
out_frames = []
for k, f in enumerate(frames):
    if k >= hold + fade:
        out_frames.append(f)
        continue
    a = 1.0 if k < hold else 1.0 - (k - hold + 1) / (fade + 1)
    if k == 0:
        out_frames.append(closed.copy())          # frame 0 is the closed-lips frame itself
        continue
    cur = landmarks(f)
    if cur is None:
        out_frames.append(f)
        continue
    M, _ = cv2.estimateAffinePartial2D(ref[STABLE], cur[STABLE])
    moved = cv2.warpAffine(closed, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    mw = abs(cur[291, 0] - cur[61, 0])
    cx, cy = cur[[0, 13, 14, 17, 61, 291], 0].mean(), cur[[0, 13, 14, 17, 61, 291], 1].mean()
    mask = np.zeros((h, w), np.float32)
    cv2.ellipse(mask, (int(cx), int(cy)), (int(mw * 1.0), int(mw * 0.75)), 0, 0, 360, 1.0, -1)
    mask = (cv2.GaussianBlur(mask, (0, 0), mw * 0.18) * a)[..., None]
    out_frames.append((moved.astype(np.float32) * mask + f.astype(np.float32) * (1 - mask)).astype(np.uint8))
proc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                         "-r", f"{fps}", "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "veryfast",
                         "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for f in out_frames:
    proc.stdin.write(f.tobytes())
proc.stdin.close()
if proc.wait():
    sys.exit("ffmpeg failed")
print(f"lips closed in frames 0-{hold - 1}, the clip's own mouth back by frame {hold + fade} "
      f"({(hold + fade) / fps:.2f} s); written {out}")
