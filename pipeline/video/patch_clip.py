"""Put a re-rendered piece (a patch) into a lip-sync clip, so one bad spot is fixed without rendering the
whole block again. Optional edit step; listed per song in sources.json "patches".

Usage: python patch_clip.py <clip.mp4> <patch.mp4> <start_frame> <out.mp4>
  clip.mp4     the lip-sync clip with the fault
  patch.mp4    the lip sync of the same vocal from <start_frame> on, rendered with the clip's own frame
               <start_frame> as its picture (so the patch starts exactly where the clip is)
  start_frame  the clip's frame the patch starts on (at the clip's frame rate)
Writes out.mp4: the clip up to start_frame, then the patch, then the clip again from the frame where the
two look most alike (searched in the patch's last 60%, face region, after the patch's first 1.5 s), with a
3-frame crossfade there. Prints the join frame and how alike the two frames are (mean difference, 0-255);
over 6 it warns that the join may show. Video only: the song's mix is laid under the whole video later.
"""
import subprocess
import sys

import cv2
import numpy as np

clip_p, patch_p, start, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]


def frames(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    fr = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        fr.append(f)
    return fr, fps


clip, fps = frames(clip_p)
patch, pfps = frames(patch_p)
if abs(fps - pfps) > 0.01:
    sys.exit(f"frame rates differ: clip {fps}, patch {pfps}")
h, w = clip[0].shape[:2]
patch = [cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA) if f.shape[:2] != (h, w) else f for f in patch]
# the face and shoulders: where a jump would show
y0, y1, x0, x1 = int(0.02 * h), int(0.75 * h), int(0.30 * w), int(0.70 * w)
lo = max(int(1.5 * fps), int(0.4 * len(patch)))
best, best_k = 1e9, None
for k in range(lo, len(patch) - 3):
    c = start + k
    if c + 3 >= len(clip):
        break
    d = np.abs(patch[k][y0:y1, x0:x1].astype(np.float32) - clip[c][y0:y1, x0:x1].astype(np.float32)).mean()
    if d < best:
        best, best_k = d, k
if best_k is None:
    sys.exit("the patch is too short to join back")
X = 3
outf = clip[:start] + patch[:best_k]
for i in range(X):                       # crossfade patch -> clip over X frames
    a = (i + 1) / (X + 1)
    outf.append(cv2.addWeighted(patch[best_k + i], 1 - a, clip[start + best_k + i], a, 0))
outf += clip[start + best_k + X:]
proc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                         "-r", f"{fps}", "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "veryfast",
                         "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for f in outf:
    proc.stdin.write(f.tobytes())
proc.stdin.close()
if proc.wait():
    sys.exit("ffmpeg failed")
t = (start + best_k) / fps
print(f"patch from frame {start} ({start / fps:.2f} s), joins back at frame {start + best_k} ({t:.2f} s in the clip): "
      f"mean difference {best:.1f}{' - WARNING: the join may show' if best > 6 else ''}; {len(outf)} frames written to {out}")
