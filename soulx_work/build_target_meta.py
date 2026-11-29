"""Build SoulX-Singer target metadata (score mode) from the verified Daisy Bell notes.

Usage: python build_target_meta.py <out.json> <semitone_shift> [lead_in_seconds] [--syllables]
Notes come from make_guide.MELODY (D major, 144 bpm). A word sung over two notes is
repeated with note_type 3 (continuation), as in SoulX-Singer's own metadata.
"""
import json
import sys

import cmudict

sys.path.insert(0, "/home/claude/acestep_work")
from make_guide import MELODY, BEAT  # noqa: E402

out, shift = sys.argv[1], int(sys.argv[2])
lead = float(sys.argv[3]) if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else 0.5

# one entry per MELODY note: (word, note_type); None = rest
WORDS = [
    ("daisy", 2), ("daisy", 3), ("daisy", 2), ("daisy", 3),
    ("give", 2), ("me", 2), ("your", 2), ("answer", 2), ("answer", 3),
    ("do", 2), None,
    ("i'm", 2), ("half", 2), ("crazy", 2), ("crazy", 3),
    ("all", 2), ("for", 2), ("the", 2), ("love", 2), ("of", 2),
    ("you", 2), None,
]
# --syllables: one syllable per note, each starting on its own note (type 2), so the
# model cannot squeeze a two-note word into its first note.
SYLLABLES = {("daisy", 2): ("dai", ["D", "EY1"]), ("daisy", 3): ("sy", ["Z", "IY0"]),
             ("answer", 2): ("an", ["AE1", "N"]), ("answer", 3): ("swer", ["S", "ER0"]),
             ("crazy", 2): ("cra", ["K", "R", "EY1"]), ("crazy", 3): ("zy", ["Z", "IY0"])}
if "--syllables" in sys.argv:
    WORDS = [(SYLLABLES[wt][0], 2) if wt in SYLLABLES else wt for wt in WORDS]
    PRON_SYL = {v[0]: v[1] for v in SYLLABLES.values()}
else:
    PRON_SYL = {}
assert len(WORDS) == len(MELODY)

cmu = cmudict.dict()
PRON = {"the": ["DH", "AH0"], "for": ["F", "AO1", "R"], "your": ["Y", "AO1", "R"], "of": ["AH1", "V"]}


def phon(w):
    return "en_" + "-".join(PRON_SYL.get(w) or PRON.get(w) or cmu[w][0])


dur, text, ph, pitch, ntype = [lead], ["<SP>"], ["<SP>"], [0], [1]
for (p, beats), wt in zip(MELODY, WORDS):
    d = beats * BEAT
    if p is None:
        dur.append(d); text.append("<SP>"); ph.append("<SP>"); pitch.append(0); ntype.append(1)
    else:
        w, t = wt
        dur.append(d); text.append(w); ph.append(phon(w)); pitch.append(p + shift); ntype.append(t)

total_ms = int(round(sum(dur) * 1000))
meta = [{
    "index": f"daisy_0_{total_ms}",
    "language": "English",
    "time": [0, total_ms],
    "duration": " ".join(f"{d:.3f}" for d in dur),
    "text": " ".join(text),
    "phoneme": " ".join(ph),
    "note_pitch": " ".join(str(x) for x in pitch),
    "note_type": " ".join(str(x) for x in ntype),
}]
json.dump(meta, open(out, "w"), indent=1)
print(f"target {sum(dur):.2f} s ({lead} s lead-in), {len(dur)} notes, pitches {min(x for x in pitch if x)}-{max(pitch)}")
print(meta[0]["text"])
print(meta[0]["phoneme"])
