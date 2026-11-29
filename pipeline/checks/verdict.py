"""Pass/fail verdict of a vocal rebuild report (pipeline/rebuild_vocal.sh writes the report, then runs this).

Usage: python verdict.py <report.txt> <number_of_parts>
Prints "== verdict" followed by every failure, then PASS or FAIL; exit code 0 = PASS, 1 = FAIL.

A song passes only when every step and every check passed (docs/rules.md, "Checks before delivery"):
  - per part: no early entry left unfixed, no word start cut by a rest gate, no early word left unfixed
  - whole track: no word start cut at the seams, no pause missing, no hissing consonant missing, no sound
    and no word failing by two measures, no held note clipped, no word after a held note more than
    120 ms early, no break between words lost
  - every step's summary line is present: a step that crashed or was killed prints none, and that is a
    failure too, never a pass by silence
"""
import re
import sys

report, n_parts = open(sys.argv[1]).read(), int(sys.argv[2])
fails = []

# lines that are failures wherever they appear
for line in report.splitlines():
    if re.search(r"NOT FIXED|WORD START CUT", line):
        fails.append(line.strip())
    m = re.search(r"EARLY WORD .*starts (\d+) ms before its lead-in", line)
    if m and int(m.group(1)) > 120:
        fails.append(line.strip() + "  (limit 120 ms)")

# every step must have printed its summary, with a zero count where it counts failures
STEPS = [  # (what, summary pattern, group holding the failure count or None, how many summaries expected)
    ("phrases and rests per part", r"phrases moved as a whole", None, n_parts),
    ("early words per part", r"early words after held notes: \d+ fixed", None, n_parts),
    ("rests on the whole track", r"rests enforced, (\d+) word starts cut", 1, 1),
    ("pauses", r"rests checked, (\d+) with the pause missing", 1, 1),
    ("hissing consonants", r"hissing consonants checked .*; (\d+) missing", 1, 1),
    ("every sound", r"sounds checked, (\d+) flagged by two measures", 1, 1),
    ("every word", r"lyric words checked, (\d+) failing by two measures", 1, 1),
    ("held notes", r"held notes checked .*, (\d+) clipped", 1, 1),
    ("words after held notes", r"word starts after held notes measured", None, 1),
    ("breaks between words", r"breaks in the raw take, (\d+) lost", 1, 1),
]
for what, pat, grp, want in STEPS:
    found = re.findall(pat, report)
    if len(found) != want:
        fails.append(f"{what}: {len(found)} of {want} summary lines found (a step crashed or was killed)")
    elif grp is not None:
        bad = sum(int(x) for x in found)
        if bad:
            fails.append(f"{what}: {bad} failing")

print("== verdict")
for f in fails:
    print(f"  FAIL  {f}")
print("PASS: every step and check passed" if not fails else f"FAIL: {len(fails)} problem(s) above")
sys.exit(1 if fails else 0)
