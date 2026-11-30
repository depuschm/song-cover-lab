"""Put a song's lip-sync clips on the song timeline and lay the mix under them: the video without lyrics.

Usage: python assemble_lipsync.py <variant_dir> <video_dir> <mix.mp3> <out.mp4> [--until=<seconds>]
  variant_dir  songs/<song>/variants/<name> (its vocal/vocal_track.wav gives the voice starts; the song's
               build/song.json the length); video_dir is usually <variant_dir>/video/<pipeline>
Reads  <video_dir>/sources.json: "audio_parts" (where each sung block starts and ends in the song) and
       the downloaded clips <video_dir>/clips/part<N>.mp4 (the lip sync of each block).
Writes <out.mp4>: 1920x1080, 30 fps, H.264 + AAC; scene files go to <video_dir>/work/.

One shot (sources.json "one_shot", the clip of the whole song there): one scene, fading in from black and out
with the band's ring-out; the scene list names the band-only and sung stretches by song time for the checks.
Otherwise the separate blocks (the older way; each join between two video models morphs the face):
Scenes, each its own file (joined without re-encoding, then the sound added):
  intro      clips/intro.mp4 if it exists (generated between clip 1's first frame and itself: the band plays,
             the singer waits), its end kept so it lands on clip 1's first frame; else that frame as a still
             with a slow pull-back. Fades in from black
  part N     the lip-sync clip, scaled to 1920x1080, placed at its block's start in the song
  interlude  the last frame of clip N dissolving into the first frame of clip N+1, so nothing jumps
  ending     the last clip's last frame with a slow push-in, fading to black with the band's ring-out
Optional edit steps from sources.json, applied to the singing clips first: "patches" (patch_clip.py) and
"closed_lips_lead_in" (close_mouth_lead_in.py: lips closed until the voice starts, so a band-only clip
can end on the singing clip's very first frame).
Then check_video.py runs on the result (no talking in band-only scenes, lips closed until the voice, no
color jump and no picture jump at any cut); the exit code is 0 only when it passes. Generated clips get the
singing clips' colors (color_lut) first, and blend into the joining frame in their last blend_into_singing_s.
A part whose clip is missing ends the video there (fading out), so one block can be watched before the
others are paid for; --until cuts the sound and picture at that song time.
"""
import json
import os
import subprocess
import sys
from fractions import Fraction

import numpy as np

variant, vdir, mix, out = sys.argv[1:5]
song_dir = os.path.dirname(os.path.dirname(os.path.abspath(variant)))   # songs/<song>
until = next((float(a.split("=")[1]) for a in sys.argv[5:] if a.startswith("--until=")), None)
W, H, FPS = 1920, 1080, 30
ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]
work = os.path.join(vdir, "work")
os.makedirs(work, exist_ok=True)
src = json.load(open(os.path.join(vdir, "sources.json")))
one_clip = os.path.join(vdir, src["one_shot"]["file"]) if "one_shot" in src else None
ONE_SHOT = bool(one_clip and os.path.exists(one_clip))   # one lip-sync render of the whole song: no joins at all
parts = src["audio_parts"] if ONE_SHOT else \
    [p for p in src["audio_parts"] if os.path.exists(os.path.join(vdir, "clips", f"part{p['part']}.mp4"))]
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


def grab(clip, vf, which, name):
    """One frame of a clip (first or last) through a filter chain, as an RGB array."""
    import cv2
    p = os.path.join(work, name)
    args = ["-sseof", "-1", "-i", clip, "-vf", vf, "-update", "1", p] if which == "last" else \
        ["-i", clip, "-vf", vf, "-frames:v", "1", p]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)
    return cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)


def color_lut(sources, references, name):
    """A 1D LUT (.cube) that gives the generated clip the singing clips' colors: per channel, the source
    frames' histogram mapped onto the reference frames' histogram. Generated video models grade colors
    their own way; without this the cut into the singing shows a color jump (Delta E 3.0 on the first intro)."""
    src = np.concatenate([f.reshape(-1, 3) for f in sources])
    ref = np.concatenate([f.reshape(-1, 3) for f in references])
    lut = np.zeros((256, 3))
    for c in range(3):
        cs = np.cumsum(np.bincount(src[:, c], minlength=256)) / len(src)
        cr = np.cumsum(np.bincount(ref[:, c], minlength=256)) / len(ref)
        lut[:, c] = np.interp(cs, cr, np.arange(256)) / 255.0
    p = os.path.join(work, name)
    with open(p, "w") as f:
        f.write(f'TITLE "{name}"\nLUT_1D_SIZE 256\n')
        f.writelines(f"{r:.6f} {g:.6f} {b:.6f}\n" for r, g, b in lut)
    return p


def instrumental(clip, n, name, joins, fade_in=0.0, fade_out=0.0, keep="end"):
    """A generated instrumental clip fitted to n frames: keep its end (it ends on the next singing frame),
    or its start (it begins on the last singing frame). joins = [(which frame of this clip, singing clip,
    which frame of it)]: the frames that meet at the cuts, used to match the colors."""
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip],
                                 capture_output=True, text=True).stdout)
    skip = max(0.0, total - n / FPS) if keep == "end" else 0.0
    srcs = [grab(clip, SOFT, w, f"{name}_{w}_src.png") for w, _, _ in joins]
    refs = [grab(c, FIT, w2, f"{name}_{w2}_ref.png") for _, c, w2 in joins]
    lut = color_lut(srcs, refs, name.replace(".mp4", ".cube"))
    vf = f"{SOFT},lut1d=file='{lut}',fps={FPS},tpad=stop_mode=clone:stop_duration=2"
    props = src.get("still_props", [])
    blend = float(src.get("blend_into_singing_s", 0)) if keep == "end" else 0.0
    if props or blend:
        import cv2
        ref_png = os.path.join(work, f"{name}_{joins[0][2]}_ref.png")   # the singing frame this clip joins
        fc, last = f"[0:v]{vf}[v0]", "v0"
        inputs = ["-ss", f"{skip:.3f}", "-i", clip, "-loop", "1", "-framerate", str(FPS), "-i", ref_png]
        if props:
            # rigid props (the microphone) wobble and shimmer in generated video: paste the still prop from
            # the singing frame through a soft-edged mask, so it cannot move at all
            mask = np.zeros((H, W), np.float32)
            for pr in props:
                x0, y0, x1, y1 = pr["box"]
                mask[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 1.0
            mask = cv2.GaussianBlur(mask, (0, 0), 6)
            mask_png = os.path.join(work, f"{name}_mask.png")
            cv2.imwrite(mask_png, (mask * 255).astype(np.uint8))
            inputs += ["-loop", "1", "-i", mask_png]
            fc += f";[1:v]format=rgba[r];[2:v]format=gray[a];[r][a]alphamerge[ra];[{last}][ra]overlay=shortest=1[v1]"
            last = "v1"
        if blend:
            # the generated clip lands only near its target frame: in its last moment it blends into the
            # singing clip's first frame itself, fully by its last two frames, so the cut shows no change at all
            fc += (f";[1:v]format=rgba,fade=t=in:st={n / FPS - blend - 2 / FPS:.3f}:d={blend:.3f}:alpha=1[rb];"
                   f"[{last}][rb]overlay=shortest=1[v2]")
            last = "v2"
        fade = ""
        if fade_in:
            fade += f",fade=t=in:st=0:d={fade_in}"
        if fade_out:
            fade += f",fade=t=out:st={n / FPS - fade_out}:d={fade_out}"
        fc += f";[{last}]format=yuv420p{fade}[out]"
        return run([*inputs, "-filter_complex", fc, "-map", "[out]", "-frames:v", str(n), "-an", *ENC], name)
    if fade_in:
        vf += f",fade=t=in:st=0:d={fade_in}"
    if fade_out:
        vf += f",fade=t=out:st={n / FPS - fade_out}:d={fade_out}"
    return run(["-ss", f"{skip:.3f}", "-i", clip, "-vf", vf, "-frames:v", str(n), "-an", *ENC], name)


_vocal = []


def voice_start(a, b):
    """Song time the voice starts in the block a-b: the first 10 ms over the vocal track's peak - 40 dB."""
    if not _vocal:
        import soundfile as sf
        y, sr = sf.read(os.path.join(variant, "vocal", "vocal_track.wav"), always_2d=True)
        _vocal.extend([y.mean(1), sr])
    y, sr = _vocal
    hop = int(sr * 0.01)
    seg = y[int(a * sr):int(b * sr)]
    m = len(seg) // hop
    rms = np.sqrt((seg[:m * hop].reshape(m, hop) ** 2).mean(1))
    return a + int(np.argmax(rms > np.abs(y).max() * 10 ** (-40 / 20))) * 0.01



def split_scenes():
    """Separate clips per sung block, band-only scenes between them (generated clips or pictures);
    every scene its own shot, cut together."""
    scenes = []
    clips = [os.path.join(vdir, "clips", f"part{p['part']}.mp4") for p in parts]
    # optional edit step: patches (a re-rendered spot put into its singing block, see patch_clip.py)
    for pt in src.get("patches", []):
        pc = os.path.join(vdir, pt["clip"])
        if not os.path.exists(pc):
            print(f"patch {pt['clip']} not there yet: part {pt['part']} is used without it")
            continue
        k = next(i for i, p in enumerate(parts) if p["part"] == pt["part"])
        patched = os.path.join(work, f"part{pt['part']}_patched.mp4")
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "patch_clip.py"),
                            clips[k], pc, str(pt["start_frame"]), patched])
        if r.returncode:
            sys.exit(f"patching part {pt['part']} failed")
        clips[k] = patched


    # optional edit step: closed lips in a singing clip's silent lead-in (see close_mouth_lead_in.py), so the
    # band-only clip before it can end on the very same frame without an open mouth. By default the lips are
    # closed until 3 frames before the voice starts and the clip's own mouth is back on the voice
    for cl in src.get("closed_lips_lead_in", []):
        k = next(i for i, p in enumerate(parts) if p["part"] == cl["part"])
        a = parts[k]["song_time"][0]
        clip_fps = float(Fraction(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                                  "stream=r_frame_rate", "-of", "csv=p=0", clips[k]],
                                                 capture_output=True, text=True).stdout.strip()))
        fade_f = int(cl.get("fade_frames", 3))
        hold_f = int(cl.get("hold_frames", int((voice_start(a, a + 5) - a) * clip_fps) - fade_f))
        closed_out = os.path.join(work, f"part{cl['part']}_lead_in.mp4")
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "close_mouth_lead_in.py"),
                            clips[k], os.path.join(vdir, cl["frame"]), str(hold_f), str(fade_f), closed_out])
        if r.returncode or not os.path.exists(closed_out):
            sys.exit(f"closing the lips in part {cl['part']}'s lead-in failed")
        clips[k] = closed_out
    intro_clip = os.path.join(vdir, "clips", "intro.mp4")
    if os.path.exists(intro_clip):
        scenes.append(instrumental(intro_clip, nframes(0, parts[0]["song_time"][0]), "s00_intro.mp4",
                                   [("last", clips[0], "first")], fade_in=1.5))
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

    kinds = []
    t = 0.0
    for sc in scenes:
        n = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                                "stream=nb_read_frames", "-of", "csv=p=0", sc], capture_output=True, text=True).stdout)
        name = os.path.basename(sc)[:-4]
        kinds.append({"name": name, "kind": "singing" if "_part" in name else "instrumental", "start": round(t, 3),
                      "end": round(t + n / FPS, 3), "source": "generated clip" if name.endswith(("intro", "interlude", "ending"))
                      and os.path.exists(os.path.join(vdir, "clips", name.split("_")[-1] + ".mp4")) else "picture"})
        if "_part" in name:   # where the voice starts in this scene (the video checks keep the lips closed until then)
            p = next(q for q in parts if q["part"] == int(name.split("_part")[1]))
            kinds[-1]["voice_start"] = round(t + voice_start(*p["song_time"]) - p["song_time"][0], 3)
        t += n / FPS
    return scenes, kinds


def one_shot_scenes():
    """One lip-sync render of the whole song (sources.json "one_shot"): one scene, fading in from black and
    out with the band's ring-out. The scene list still names the band-only and sung stretches by song time,
    all in one shot, so the checks judge the lips in each of them and skip the cut checks."""
    clip = one_clip
    for pt in src.get("patches", []):
        if pt.get("part") != "full":
            continue
        pc = os.path.join(vdir, pt["clip"])
        if not os.path.exists(pc):
            print(f"patch {pt['clip']} not there yet: the video is made without it")
            continue
        patched = os.path.join(work, "full_patched.mp4")
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "patch_clip.py"),
                            clip, pc, str(pt["start_frame"]), patched])
        if r.returncode or not os.path.exists(patched):
            sys.exit(f"patching {pt['clip']} into the whole-song clip failed")
        clip = patched
    n = nframes(0, end_t)
    fade_out = 1.0 if until else 2.5
    # the model's clip can be a few frames shorter than its audio: hold the last frame so the timeline stays exact
    vf = (FIT + ",tpad=stop_mode=clone:stop_duration=3,fade=t=in:st=0:d=1.5"
          f",fade=t=out:st={n / FPS - fade_out:.3f}:d={fade_out}")
    scenes = [run(["-i", clip, "-vf", vf, "-frames:v", str(n), "-an", *ENC], "s00_full.mp4")]
    kinds, t = [], 0.0
    for i, p in enumerate(parts):
        a, b = p["song_time"]
        if a > t:
            kinds.append({"name": "intro" if i == 0 else f"interlude{i}", "kind": "instrumental", "start": t, "end": a})
        kinds.append({"name": f"part{p['part']}", "kind": "singing", "start": a, "end": b,
                      "voice_start": round(voice_start(a, b), 3)})
        t = b
    kinds.append({"name": "ending", "kind": "instrumental", "start": t, "end": round(end_t, 3)})
    kinds = [k for k in kinds if k["start"] < end_t]
    kinds[-1]["end"] = round(min(kinds[-1]["end"], end_t), 3)
    for k in kinds:
        k.update(shot="full", source="lip sync, whole song")
    return scenes, kinds


scenes, kinds = one_shot_scenes() if ONE_SHOT else split_scenes()
json.dump(kinds, open(os.path.join(work, "scenes.json"), "w"), indent=1)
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
# the gate: no talking while the band plays alone, no color jump at any cut
rc = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_video.py"), out,
                     os.path.join(work, "scenes.json")]).returncode
print("PASS: every video check passed" if rc == 0 else f"FAIL: {rc} video check(s) failed; see above")
sys.exit(1 if rc else 0)
