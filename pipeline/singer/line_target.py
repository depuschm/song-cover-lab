"""Make a singer part (target) for one line of a part: the notes between two rests, with 0.5 s of
silence before and after, so only that line is rendered (about a third of the time of a part).

The line is given by the rests around it, as indexes among the part's rests of >= 0.15 s
("start" = from the part's first note, "end" = to its last note).
Prints the shift to use with place_line.py: where the line's render starts in the part's time.

Context: the rest after the line and the first 2 notes of the next line (and the last 2 notes of
the line before, with its rest) are rendered too and thrown away when the line is placed. Without
them the singer treats the line's end as the end of the song and sings its last consonant late, into
the silence, where the rest gate removes it ("despise" lost its "z").

Usage: python line_target.py <part_target.json> <rest_before|start> <rest_after|end> <out.json> [context_notes=2]
"""
import json
import sys

src, ra, rb, out = sys.argv[1:5]
m = json.load(open(src))
t = m[0]
keys = ["text", "phoneme", "note_pitch", "note_type", "duration"]
cols = {k: t[k].split() for k in keys}
dur = [float(x) for x in cols["duration"]]
pit = [int(x) for x in cols["note_pitch"]]
rests, s = [], 0.0
for i, (d, p) in enumerate(zip(dur, pit)):
    if p == 0 and d >= 0.15 and 0 < i < len(dur) - 1:
        rests.append(i)
    s += d
ctx = int(sys.argv[5]) if len(sys.argv) > 5 else 2
if ctx < 1:
    sys.exit("a line needs at least 1 note of context on each side: without it the singer sings the line's "
             "last consonant late, into the silence, where the rest gate removes it")
first = next(i for i, p in enumerate(pit) if p > 0) if ra == "start" else rests[int(ra)] + 1
last = max(i for i, p in enumerate(pit) if p > 0) if rb == "end" else rests[int(rb)] - 1
# context: back to ctx notes before the rest in front of the line, on to ctx notes after the rest behind it
c0 = first
if ra != "start":
    c0, n = rests[int(ra)], 0
    while c0 > 0 and n < ctx and pit[c0 - 1] > 0:
        c0 -= 1; n += 1
c1 = last
if rb != "end":
    c1, n = rests[int(rb)], 0
    while c1 + 1 < len(pit) and n < ctx and pit[c1 + 1] > 0:
        c1 += 1; n += 1
start_t = sum(dur[:c0])
first_t = sum(dur[:first])
new = {k: [] for k in keys}
for k in keys:
    sp = "0.500" if k == "duration" else ("<SP>" if k in ("text", "phoneme") else ("0" if k == "note_pitch" else "1"))
    new[k] = [sp] + cols[k][c0:c1 + 1] + [sp]
t2 = dict(t)
for k in keys:
    t2[k] = " ".join(new[k])
total_ms = int(round(sum(float(x) for x in new["duration"]) * 1000))
t2["time"] = [0, total_ms]
t2["index"] = f"{t.get('index', 'line').split('_')[0]}_line_{total_ms}"
json.dump([t2], open(out, "w"), ensure_ascii=False)
print(f"line {cols['text'][first]} ... {cols['text'][last]}: {last - first + 1} notes, {sum(dur[first:last + 1]):.2f} s, "
      f"with context {cols['text'][c0]} ... {cols['text'][c1]} ({sum(dur[c0:c1 + 1]):.2f} s); "
      f"shift {start_t - 0.5:.3f} s (the render's 0 s is the part's {start_t - 0.5:.3f} s)")
