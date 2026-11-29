"""Put a song's lip-sync clips on the song timeline and lay the mix under them: the video without lyrics.

Usage: python assemble_lipsync.py <song_dir> <video_dir> <mix.mp3> <out.mp4> [--until=<seconds>]
Reads  <video_dir>/sources.json: "audio_parts" (where each sung block starts and ends in the song) and
       the downloaded clips <video_dir>/clips/part<N>.mp4 (the lip sync of each block).
Writes <out.mp4>: 1920x1080, 30 fps, H.264 + AAC; scene files go to <video_dir>/work/.

Scenes, each its own file (joined without re-encoding, then the sound added):
  intro      clips/intro.mp4 if it exists (generated between clip 1's first frame and itself: the band plays,
             the singer waits), its end kept so it lands on clip 1's first frame; else that frame as a still
             with a slow pull-back. Fades in from black
  part N     the lip-sync clip, scaled to 1920x1080, placed at its block's start in the song
  interlude  the last frame of clip N dissolving into the first frame of clip N+1, so nothing jumps
  ending     the last clip's last frame with a slow push-in, fading to black with the band's ring-out
A part whose clip is missing ends the video there (fading out), so one block can be watched before the
others are paid for; --until cuts the sound and picture at that song time.
"""
import json
import os
import subprocess
import sys

song_dir, vdir, mix, out = sys.argv[1:5]
until = next((float(a.split("=")[1]) for a in sys.argv[5:] if a.startswith("--until=")), None)
W, H, FPS = 1920, 1080, 30
ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]
work = os.path.join(vdir, "work")
os.makedirs(work, exist_ok=True)
src = json.load(open(os.path.join(vdir, "sources.json")))
parts = [p for p in src["audio_parts"] if os.path.exists(os.path.join(vdir, "clips", f"part{p['part']}.mp4"))]
if not parts:
    sys.exit("no clips in " + os.path.join(vdir, "clips"))
song_len = json.load(open(os.path.join(song_dir, "build", "song.json")))["total"] + 2.0   # + ring-out
end_t = until or (song_len if len(parts) == len(src["audio_parts"]) else parts[-1]["song_time"][1] + 3.0)
FIT = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1"


def run(args, name):
    """Run ffmpeg into a temporary .mp4 and rename it only when ffmpeg succeeds."""
    tmp = os.path.join(work, name.replace(".mp4", ".part.mp4"))
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args, tmp])
    if r.returncode:
        sys.exit(f"ffmpeg failed on {name}")
    os.replace(tmp, os.path.join(work, name))
    return os.path.join(work, name)


def frame(clip, which, name):
    """First or last frame of a clip, at 1920x1080."""
    p = os.path.join(work, name)
    if which == "last":   # decode the last second and keep overwriting: the picture left is the last frame
        args = ["-sseof", "-1", "-i", clip, "-vf", FIT, "-update", "1", p]
    else:
        args = ["-i", clip, "-vf", FIT, "-frames:v", "1", p]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)
    if not os.path.exists(p):
        sys.exit(f"could not take the {which} frame of {clip}")
    return p


def nframes(a, b):
    return round(b * FPS) - round(a * FPS)


def still(img, n, name, zoom_from, zoom_to, fade_in=0.0, fade_out=0.0):
    """A held picture with a slow, smooth zoom (centre), n frames."""
    z = f"{zoom_from}+({zoom_to}-{zoom_from})*on/{max(n - 1, 1)}"
    vf = (f"scale={W * 2}:{H * 2},zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS}"
          f",format=yuv420p")
    if fade_in:
        vf += f",fade=t=in:st=0:d={fade_in}"
    if fade_out:
        vf += f",fade=t=out:st={n / FPS - fade_out}:d={fade_out}"
    return run(["-i", img, "-vf", vf, "-frames:v", str(n), *ENC], name)


def dissolve(img_a, img_b, n, name):
    """Picture a dissolving into picture b over n frames."""
    d = n / FPS
    return run(["-loop", "1", "-t", str(d), "-i", img_a, "-loop", "1", "-t", str(d), "-i", img_b, "-filter_complex",
                f"[0][1]xfade=transition=fade:duration={d * 0.8:.3f}:offset={d * 0.1:.3f},format=yuv420p",
                "-frames:v", str(n), *ENC], name)


# generated instrumental clips (video model between given first and last frames) are rendered at a higher
# resolution than the lip sync; bring them to the lip sync's sharpness so the cuts don't jump in detail
SOFT = f"scale=832:464:flags=bicubic,{FIT}"


def instrumental(clip, n, name, fade_in=0.0, fade_out=0.0, keep="end"):
    """A generated instrumental clip fitted to n frames: keep its end (it ends on the next singing frame),
    or its start (it begins on the last singing frame)."""
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip],
                                 capture_output=True, text=True).stdout)
    skip = max(0.0, total - n / FPS) if keep == "end" else 0.0
    vf = f"{SOFT},fps={FPS},tpad=stop_mode=clone:stop_duration=2"
    if fade_in:
        vf += f",fade=t=in:st=0:d={fade_in}"
    if fade_out:
        vf += f",fade=t=out:st={n / FPS - fade_out}:d={fade_out}"
    return run(["-ss", f"{skip:.3f}", "-i", clip, "-vf", vf, "-frames:v", str(n), "-an", *ENC], name)


scenes = []
clips = [os.path.join(vdir, "clips", f"part{p['part']}.mp4") for p in parts]
intro_clip = os.path.join(vdir, "clips", "intro.mp4")
if os.path.exists(intro_clip):
    scenes.append(instrumental(intro_clip, nframes(0, parts[0]["song_time"][0]), "s00_intro.mp4", fade_in=1.5))
else:
    first = frame(clips[0], "first", "first1.png")
    scenes.append(still(first, nframes(0, parts[0]["song_time"][0]), "s00_intro.mp4", 1.06, 1.0, fade_in=1.5))
for i, (p, clip) in enumerate(zip(parts, clips)):
    a, b = p["song_time"]
    last_part = i == len(parts) - 1
    b_cut = min(b, end_t)
    n = nframes(a, b_cut)
    # the model's clip can be a few frames shorter than its audio: hold the last frame so the timeline stays exact
    vf = FIT + ",tpad=stop_mode=clone:stop_duration=2" + (f",fade=t=out:st={n / FPS - 1.0}:d=1.0" if (until and b_cut < b) else "")
    scenes.append(run(["-i", clip, "-vf", vf, "-frames:v", str(n), "-an", *ENC], f"s{i + 1:02d}a_part{p['part']}.mp4"))
    if b_cut >= end_t:
        break
    last = frame(clip, "last", f"last{p['part']}.png")
    if not last_part:
        nxt = frame(clips[i + 1], "first", f"first{parts[i + 1]['part']}.png")
        scenes.append(dissolve(last, nxt, nframes(b, parts[i + 1]["song_time"][0]), f"s{i + 1:02d}b_interlude.mp4"))
    else:
        scenes.append(still(last, nframes(b, end_t), f"s{i + 1:02d}b_ending.mp4", 1.0, 1.05, fade_out=2.5))

lst = os.path.join(work, "scenes.txt")
with open(lst, "w") as f:
    f.writelines(f"file '{os.path.abspath(s)}'\n" for s in scenes)
silent = run(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy"], "picture.mp4")
tmp = out.replace(".mp4", ".part.mp4")
r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", silent, "-i", mix, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", f"afade=t=out:st={end_t - 2.5}:d=2.5",
                    "-t", str(end_t), tmp])
if r.returncode:
    sys.exit("ffmpeg failed adding the sound")
os.replace(tmp, out)
print(f"{len(scenes)} scenes, {end_t:.2f} s; written {out}")
