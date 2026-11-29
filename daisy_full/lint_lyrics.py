"""Check the lyrics and their pronunciations before anything is rendered.

Reads a song builder (daisy_full/build_daisy.py; Der Ueberzieher's builder is in the git history): its lyrics, its PRON
overrides, PRON_OK (words whose dictionary pick was checked by hand) and its syllable splitter.

Errors (exit code 1, fix before rendering):
- a syllable that starts with a sound English never starts a syllable with ("ng": "lo-nging"), or
  with a consonant cluster that is not a legal English onset, inside a word;
- a word with more than one real pronunciation in the dictionary (a consonant, a full vowel or the
  stressed syllable apart: "lead" = led / leed, "use" = yoos / yooz, "permit" = PERmit / perMIT) that is neither set in PRON nor listed in
  PRON_OK, since the dictionary's first entry may be the wrong word for the song.
Notes (decide, no error):
- an ending consonant right before a word that starts with a vowel ("marriage, I"): the singer may
  end the held note early and jump in; carry the consonant onto that word if a take does so.

Usage: python lint_lyrics.py <builder.py>
"""
import re
import sys

src = open(sys.argv[1]).read()
CMU = "/home/claude/acestep_src/venv/lib/python3.12/site-packages/cmudict/data/cmudict.dict"
cmu = {}
for line in open(CMU, encoding="latin-1"):
    w, *ph = line.split("#")[0].split()
    cmu.setdefault(re.sub(r"\(\d+\)$", "", w), []).append(ph)

ns = {"cmu": cmu}
a = src.index("PRON = {")
b = src.index("\ndef ", src.index("def word_syllables") + 5)
exec(src[a:b], ns)
PRON, word_syllables = ns["PRON"], ns["word_syllables"]
ONSETS, NO_ONSET = ns["ONSETS"], ns.get("NO_ONSET", set())
PRON_OK = ns.get("PRON_OK", set())
start = src.index("VERSES = [") if "VERSES = [" in src else src.index("LYRICS = {")
lyr = " ".join(re.findall(r'"((?:[^"\\]|\\.)*)"', src[start:src.index("cmu = cmudict")]))
raw = [t for t in lyr.replace("\\\"", "").split() if t not in ("~", "_")]


def clean(t):
    return re.sub(r"[^a-z']", "", t.lower().replace("-", "").replace("_", "")).strip("'")


VOWEL = re.compile(r"\d$")


def _base(ph):
    """Drop the optional "h" of "wh" (HH W)."""
    return [p for i, p in enumerate(ph) if not (p == "HH" and i + 1 < len(ph) and ph[i + 1] == "W")]


def _stress(ph):
    vs = [p for p in ph if VOWEL.search(p)]
    return [i for i, p in enumerate(vs) if p.endswith("1")]


def same_word(a, b):
    """Two dictionary entries are the same word unless a consonant, a full vowel or the stressed
    syllable differs. Reduced vowels (stress 0), stress-only changes in a one-syllable word, the
    "h" of "wh" and a dropped final t/d ("don't") do not count."""
    a, b = _base(a), _base(b)
    if len(a) != len(b):
        sh, lo = (a, b) if len(a) < len(b) else (b, a)
        return len(lo) == len(sh) + 1 and lo[:-1] == sh and lo[-1] in ("T", "D")
    for p, q in zip(a, b):
        pv, qv = bool(VOWEL.search(p)), bool(VOWEL.search(q))
        if pv != qv:
            return False
        if not pv and p != q:
            return False
        if pv and p.rstrip("012") != q.rstrip("012") and not (p.endswith("0") or q.endswith("0")):
            return False
    if sum(1 for p in a if VOWEL.search(p)) > 1 and _stress(a) != _stress(b):
        return False
    return True


errors, notes = [], []
seen = set()
for t in raw:
    w = clean(t)
    if not w or w in seen:
        continue
    seen.add(w)
    if w not in PRON and w not in cmu:
        errors.append(f"'{w}': not in the dictionary and not in PRON")
        continue
    # 1. dictionary pick
    if w not in PRON and w not in PRON_OK:
        first = cmu[w][0]
        other = [v for v in cmu[w][1:] if not same_word(first, v)]
        if other:
            errors.append(f"'{w}': the dictionary's first entry '{' '.join(first)}' has other real pronunciations ("
                          + " | ".join(" ".join(v) for v in other)
                          + "); set the right one in PRON, or list the word in PRON_OK once the first is checked")
    # 2. syllable onsets inside the word
    try:
        syls = word_syllables(w)
    except Exception as e:
        errors.append(f"'{w}': syllable split failed ({e})")
        continue
    for s in syls[1:]:
        on = []
        for p in s:
            if VOWEL.search(p):
                break
            on.append(p)
        if on and (on[0] in NO_ONSET or on[0] == "NG"):
            errors.append(f"'{w}': syllable '{'-'.join(s)}' starts with '{on[0]}', which never starts an English syllable")
        elif len(on) >= 2 and tuple(on[-2:]) not in ONSETS and not (len(on) == 3 and on[0] == "S" and tuple(on[1:]) in ONSETS):
            errors.append(f"'{w}': syllable '{'-'.join(s)}' starts with the cluster '{'-'.join(on)}', not a legal onset")

# 3. ending consonant before a vowel-initial word (no punctuation between)
for t1, t2 in zip(raw, raw[1:]):
    w1, w2 = clean(t1), clean(t2)
    if not w1 or not w2 or re.search(r"[,;:!?.]$", t1.replace('"', "")):
        continue
    p1 = PRON.get(w1) or cmu.get(w1, [[]])[0]
    p2 = PRON.get(w2) or cmu.get(w2, [[]])[0]
    if p1 and p2 and not VOWEL.search(p1[-1]) and VOWEL.search(p2[0]):
        notes.append(f"'{w1} {w2}': '{p1[-1]}' before a vowel")

for e in errors:
    print(f"  ERROR {e}")
for n in sorted(set(notes)):
    print(f"  note  {n} (carry it onto the next word if a take ends the note early and jumps in)")
print(f"{sys.argv[1]}: {len(seen)} words checked, {len(errors)} errors, {len(set(notes))} notes")
sys.exit(1 if errors else 0)
