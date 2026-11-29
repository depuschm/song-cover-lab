"""Timed lyrics for a song's video, as separate files: subtitles to upload (SRT) and a karaoke script to
burn in later (ASS, each word lights up as it is sung). Nothing is drawn into the video here, so one
video can get different lyric styles per platform.

Usage: python make_subtitles.py <song_dir> <out_prefix>
Reads  <song_dir>/build/song.json (every note: time, length), <song_dir>/build_song.py (VERSES and
       CHORUS_TEXT: which notes belong to which word) and <song_dir>/lyrics.txt (the words as displayed,
       one subtitle line per line, in [verse1] .. [chorus] blocks).
Writes <out_prefix>.srt and <out_prefix>.ass. Stops if a displayed line's words don't match the
       builder's words one for one (only spelling and punctuation may differ).
"""
import json
import os
import re
import sys

song_dir, out = sys.argv[1], sys.argv[2]
song = json.load(open(os.path.join(song_dir, "build", "song.json")))
src = open(os.path.join(song_dir, "build_song.py")).read()
ns = {}
exec(src[src.index("VERSES = ["):src.index("cmu = cmudict")], ns)

# displayed lines per section
display, cur = {}, None
for line in open(os.path.join(song_dir, "lyrics.txt"), encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    if line.startswith("[") and line.endswith("]"):
        cur = line[1:-1]
        display[cur] = []
    else:
        display[cur].append(line)

LEAD, HOLD = 0.25, 0.4          # a line shows 0.25 s before its first note, stays 0.4 s after its last


def key(w):
    return re.sub(r"[^a-z]", "", w.lower())


lines = []                       # (start, end, text, [(word, start, end)])
for sec in song["sections"]:
    name = sec["name"]
    if name.startswith("verse"):
        text, disp = ns["VERSES"][int(name[5:]) - 1], display[name]
    elif name.startswith("chorus"):
        text, disp = ns["CHORUS_TEXT"], display["chorus"]
    else:
        continue
    notes = [n for n in song["notes"] if n["sec"] == name]
    words, i = [], 0
    for tok in text.split():
        if tok == "~":
            continue
        k = len(tok.split("-"))  # each syllable or "_" (a melisma note) is one note
        words.append((tok, notes[i:i + k]))
        i += k
    if i != len(notes):
        sys.exit(f"{name}: the lyrics have {i} notes, song.json {len(notes)}")
    w = 0
    for dl in disp:
        dw = dl.split()
        seg = words[w:w + len(dw)]
        for a, (b, _) in zip(dw, seg):
            if key(a) != key(b.replace("-", "").replace("_", "")):
                sys.exit(f"{name}: displayed word '{a}' does not match the builder's '{b}' in line '{dl}'")
        if len(seg) != len(dw):
            sys.exit(f"{name}: line '{dl}' runs past the end of the section's words")
        timed = [(a, n[0]["t"], n[-1]["t"] + n[-1]["dur"]) for a, (_, n) in zip(dw, seg)]
        lines.append([timed[0][1] - LEAD, timed[-1][2] + HOLD, dl, timed])
        w += len(dw)
    if w != len(words):
        sys.exit(f"{name}: lyrics.txt has {w} words, the builder {len(words)}")
for a, b in zip(lines, lines[1:]):       # never overlap the next line
    a[1] = min(a[1], b[0] - 0.05)


def ts(t, sep=","):
    t = max(t, 0)
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h:02d}:{m:02d}:{int(s):02d}{sep}{int(round(s % 1 * 1000)):03d}"


with open(out + ".srt", "w", encoding="utf-8") as f:
    for i, (a, b, text, _) in enumerate(lines, 1):
        f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{text}\n\n")


def ass_t(t):
    t = max(t, 0)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


with open(out + ".ass", "w", encoding="utf-8") as f:
    f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
            "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, "
            "Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            # sung words turn warm gold (Primary), words still to come are cream (Secondary)
            "Style: Lyrics,DejaVu Serif,64,&H0040C8F0,&H00D8EEF5,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,"
            "3,2,2,80,80,70,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, "
            "Effect, Text\n")
    for a, b, text, timed in lines:
        parts, t = [], a
        for word, ws, we in timed:     # \k = centiseconds until this word lights up, then its own length
            gap = int(round((ws - t) * 100))
            if gap > 0:
                parts.append(f"{{\\k{gap}}}")
            parts.append(f"{{\\kf{max(1, int(round((we - ws) * 100)))}}}{word} ")
            t = we
        f.write(f"Dialogue: 0,{ass_t(a)},{ass_t(b)},Lyrics,,0,0,0,,{''.join(parts).rstrip()}\n")
print(f"{len(lines)} lines, {sum(len(x[3]) for x in lines)} words; written {out}.srt and {out}.ass")
