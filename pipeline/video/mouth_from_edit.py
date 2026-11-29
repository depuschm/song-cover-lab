"""Take only the mouth from an edited picture: an image-edit model ("close his lips") also shifts and
redraws the rest of the picture a little, which would show as a jump at a cut. This aligns the edited
picture to the original and blends in just the mouth area, so the result is the original frame with
closed lips. Optional edit step (sources.json "closed_lips").

Usage: python mouth_from_edit.py <original.png> <edited.png> <out.png>
Alignment: ORB features on both pictures, a similarity transform (shift, scale, small rotation) by RANSAC.
Mouth area: MediaPipe face landmarks of the original (lips 0, 13, 14, 17, 61, 291 and the chin), widened
by half the mouth width, with a soft edge. Prints the transform and how well the pictures line up.
"""
import os
import sys

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import vision

orig_p, edit_p, out_p = sys.argv[1:4]
orig = cv2.imread(orig_p)
h, w = orig.shape[:2]
edit = cv2.resize(cv2.imread(edit_p), (w, h), interpolation=cv2.INTER_AREA)

# align the edited picture to the original
orb = cv2.ORB_create(4000)
g1, g2 = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY), cv2.cvtColor(edit, cv2.COLOR_BGR2GRAY)
k1, d1 = orb.detectAndCompute(g1, None)
k2, d2 = orb.detectAndCompute(g2, None)
matches = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d2, d1), key=lambda m: m.distance)[:800]
src = np.float32([k2[m.queryIdx].pt for m in matches])
dst = np.float32([k1[m.trainIdx].pt for m in matches])
M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=3.0)
aligned = cv2.warpAffine(edit, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
scale = float(np.hypot(M[0, 0], M[1, 0]))
before = np.abs(g1.astype(np.float32) - g2.astype(np.float32)).mean()
after = np.abs(g1.astype(np.float32) - cv2.cvtColor(aligned, cv2.COLOR_BGR2GRAY).astype(np.float32)).mean()

# the mouth area of the original
lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=os.environ.get("FACE_MODEL", "/home/claude/models/face_landmarker.task")),
    running_mode=vision.RunningMode.IMAGE, num_faces=1))
r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(orig, cv2.COLOR_BGR2RGB)))
if not r.face_landmarks:
    sys.exit("no face found in the original")
p = r.face_landmarks[0]
pts = np.array([(p[i].x * w, p[i].y * h) for i in (0, 13, 14, 17, 61, 291, 78, 308, 152)])
cx, cy = pts[:, 0].mean(), pts[:, 1].mean()
mw = abs(p[291].x - p[61].x) * w
ax, ay = mw * 1.0, mw * 0.75                      # an ellipse around the lips, half a mouth wider each side
mask = np.zeros((h, w), np.float32)
cv2.ellipse(mask, (int(cx), int(cy)), (int(ax), int(ay)), 0, 0, 360, 1.0, -1)
mask = cv2.GaussianBlur(mask, (0, 0), mw * 0.18)[..., None]
out = (aligned.astype(np.float32) * mask + orig.astype(np.float32) * (1 - mask)).astype(np.uint8)
cv2.imwrite(out_p, out)
print(f"aligned the edit: scale {scale:.3f}, shift {M[0, 2]:+.1f}, {M[1, 2]:+.1f} px, {int(inl.sum())} matching points; "
      f"difference to the original {before:.1f} -> {after:.1f}; mouth area {2 * ax:.0f}x{2 * ay:.0f} px blended in; written {out_p}")
