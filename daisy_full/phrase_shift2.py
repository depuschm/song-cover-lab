"""Phrase-level timing edit with early-entry fix and enforced rests (v7).

1. Phrases = notes between rests of >= 0.15 s. Each phrase is moved as a whole by minus its median
   vowel lag (at most 100 ms); inside a phrase nothing is touched.
2. Early entry: if the first word of a phrase still starts earlier than its lead-in allows
   (30 ms + 50 ms per leading consonant before the note), the start of that word is moved later by
   removing the same amount from the steady middle of its own first vowel (one splice, aligned to the
   voice's pitch period, 30 ms crossfade). Everything after the splice stays where it was, so no
   break between words moves and no word is split. Without a steady stretch long enough, nothing is
   trimmed and the entry is reported.
3. Rests: the voice fades out 60-120 ms after the rest begins and is silent until the next phrase's
   lead-in, with a 30 ms fade-in; the lead-in before the part's first note is enforced too.
4. Report: every fix, and every word whose start the rest gate still cuts by more than 20 ms.

Usage: python phrase_shift2.py <in.wav> <target.json> <out.wav>
"""
import json
import sys

import librosa
import numpy as np
import soundfile as sf

src, tj, out = sys.argv[1:4]
m = json.load(open(tj))[0]
dur = [float(x) for x in m["duration"].split()]
pit = [int(x) for x in m["note_pitch"].split()]
phs = m["phoneme"].split()
y, SR = sf.read(src, dtype="float64")
if y.ndim > 1:
    y = y.mean(1)
HOP = 80


def analyse(sig, pitch=True):
    s16 = librosa.resample(sig, orig_sr=SR, target_sr=16000)
    db = 20 * np.log10(librosa.feature.rms(y=s16, frame_length=320, hop_length=HOP)[0] + 1e-6)
    if not pitch:
        return None, None, db, np.arange(len(db)) * HOP / 16000
    f0, _, vp = librosa.pyin(s16, fmin=60, fmax=500, sr=16000, hop_length=HOP, frame_length=1024)
    n = min(len(f0), len(db))
    return librosa.hz_to_midi(f0)[:n], vp[:n], db[:n], np.arange(n) * HOP / 16000


notes, s = [], 0.0
for d, p, ph in zip(dur, pit, phs):
    if p > 0:
        k = next((j for j, q in enumerate(ph[3:].split("-")) if q[-1].isdigit()), 0)
        notes.append({"t": s, "dur": d, "p": p, "lead": min(0.03 + 0.05 * k, 0.15), "ph": ph[3:]})
    s += d
total = len(y) / SR

phrases, cur = [], [notes[0]]
for a, b in zip(notes, notes[1:]):
    if b["t"] - (a["t"] + a["dur"]) >= 0.15:
        phrases.append(cur)
        cur = []
    cur.append(b)
phrases.append(cur)
cuts = [0.0]
for p1, p2 in zip(phrases, phrases[1:]):
    cuts.append((p1[-1]["t"] + p1[-1]["dur"] + p2[0]["t"]) / 2)
cuts.append(total)

# ---- 1. phrase moves -------------------------------------------------------------------------
mid, vp, _, t = analyse(y)


def vowel_lag(nt):
    on = (np.abs(mid - nt["p"]) < 0.6) & (vp > 0.3)
    w = [i for i in np.where((t >= nt["t"] - 0.2) & (t < nt["t"] + min(nt["dur"], 0.35)))[0] if on[i:i + 8].all()]
    return t[w[0]] - nt["t"] - 0.015 if w else None


yo = np.zeros_like(y)
fade = int(0.01 * SR)
shifts = []
for i, ph in enumerate(phrases):
    lags = [x for x in (vowel_lag(nt) for nt in ph) if x is not None]
    sh = float(np.clip(-np.median(lags), -0.10, 0.10)) if lags else 0.0
    shifts.append(sh)
    a, b = int(cuts[i] * SR), int(cuts[i + 1] * SR)
    seg = y[a:b].copy()
    if i:
        seg[:fade] *= np.linspace(0, 1, fade)
    seg[-fade:] *= np.linspace(1, 0, fade)
    ja = a + int(sh * SR)
    if ja < 0:
        seg, ja = seg[-ja:], 0
    seg = seg[: len(yo) - ja]
    yo[ja:ja + len(seg)] += seg


# ---- 2. early entries --------------------------------------------------------------------------
mid2, vp2, db2, t2 = analyse(yo)


def pct80(db, tt, a, b):
    sel = (tt >= a) & (tt < b)
    return np.percentile(db[sel], 80) if sel.sum() else -80.0


def onset_of(db, tt, lo, b, thr):
    """Start of the word sung at note time b: the frame after the last quiet frame in [lo, b+0.05]."""
    q = np.where((tt >= lo) & (tt < b + 0.05) & (db < thr))[0]
    return (tt[q[-1]] + HOP / 16000) if len(q) else lo


z = yo.copy()
fixes, unfixed = [], []
for j, ph in enumerate(phrases):
    n0 = ph[0]
    b, lead = n0["t"], n0["lead"]
    prev_a = phrases[j - 1][-1]["t"] + phrases[j - 1][-1]["dur"] if j else 0.0
    thr = pct80(db2, t2, b, b + n0["dur"]) - 25
    on = onset_of(db2, t2, prev_a, b, thr)
    goal = b - lead - 0.02
    if on >= goal - 0.015:
        continue
    want = min(goal - on, 0.30, 0.35 * n0["dur"])
    # steady stretch of the first vowel: voiced, stable pitch and level, before the next break
    w_hi = on + n0["dur"] + 0.1
    brk = np.where((t2 > on + 0.04) & (t2 < w_hi) & (db2 < thr))[0]
    if len(brk):
        w_hi = t2[brk[0]]
    sel = np.where((t2 >= on + 0.04) & (t2 < w_hi))[0]
    vo = sel[(vp2[sel] > 0.3) & np.isfinite(mid2[sel])]
    best = (0, 0)
    if len(vo) > 4:
        pm, dm = np.median(mid2[vo]), np.median(db2[vo])
        ok = np.zeros(len(t2), bool)
        ok[sel] = (vp2[sel] > 0.3) & (np.abs(np.nan_to_num(mid2[sel], nan=0) - pm) < 0.5) & (np.abs(db2[sel] - dm) < 4)
        i = sel[0]
        while i <= sel[-1]:
            if ok[i]:
                k = i
                while k + 1 <= sel[-1] and ok[k + 1]:
                    k += 1
                if k - i > best[1] - best[0]:
                    best = (i, k)
                i = k + 1
            else:
                i += 1
    run_a, run_b = t2[best[0]], t2[best[1]] + HOP / 16000
    L = run_b - run_a if best[1] > best[0] else 0.0
    E = min(want, L - 0.04)
    if E < 0.02:
        unfixed.append((b, n0["ph"], want, L))
        continue
    X = int(0.03 * SR)
    e0 = int(E * SR)
    # splice point slides along the steady stretch; the amount is aligned to the pitch period
    # (within +-6 ms); the place where both sides of the splice match best wins
    bestS, bestE, bestc = None, e0, -2
    for S in range(int((run_a + 0.02) * SR), int((run_b - 0.02) * SR) - e0 - X // 2, int(0.005 * SR)):
        ref = yo[S - X // 2:S + X // 2]
        for e in range(max(int(0.01 * SR), e0 - int(0.006 * SR)), e0 + int(0.006 * SR) + 1, 2):
            if S + e + X // 2 > int((run_b - 0.005) * SR):
                continue
            cand = yo[S + e - X // 2:S + e + X // 2]
            c = float(np.dot(ref, cand) / (np.linalg.norm(ref) * np.linalg.norm(cand) + 1e-12))
            if c > bestc:
                bestS, bestE, bestc = S, e, c
    if bestS is None:
        unfixed.append((b, n0["ph"], want, L))
        continue
    S, e = bestS, bestE
    mm = int(max(prev_a + 0.12 if j else 0.0, on - 0.04) * SR)
    if mm > int((on - 0.01) * SR):
        mm = int((on - 0.02) * SR)
    mm = max(mm, 0)
    moved = yo[mm:S + X // 2].copy()
    f5 = min(int(0.005 * SR), len(moved))
    moved[:f5] *= np.linspace(0, 1, f5)
    z[mm:mm + e] = 0.0
    a0 = mm + e
    xa = S + e - X // 2           # crossfade window in output time
    w = np.linspace(0, 1, X)
    z[a0:xa] = moved[:xa - a0]
    z[xa:xa + X] = (1 - w) * moved[xa - a0:xa - a0 + X] + w * yo[xa:xa + X]
    fixes.append((b, n0["ph"], e / SR, bestc))

# ---- 3. rests ----------------------------------------------------------------------------------
env = np.ones(len(z))
gates = []
for j, ph in enumerate(phrases):
    b, lead = ph[0]["t"], ph[0]["lead"]
    on_b = int((b - lead) * SR)
    on_a = on_b - int(0.03 * SR)
    if j:
        a = phrases[j - 1][-1]["t"] + phrases[j - 1][-1]["dur"]
        off_a, off_b = int((a + 0.06) * SR), int((a + 0.12) * SR)
        if on_a <= off_b:
            continue
        env[off_a:off_b] = np.minimum(env[off_a:off_b], np.linspace(1, 0, off_b - off_a))
    else:
        off_b = 0
    env[off_b:on_a] = 0
    env[on_a:on_b] = np.minimum(env[on_a:on_b], np.linspace(0, 1, on_b - on_a))
    gates.append((j, b, lead))
zg = z * env
sf.write(out, zg.astype(np.float32), SR)

# ---- 4. report ---------------------------------------------------------------------------------
_, _, dbz, tz = analyse(z, pitch=False)
cut_words = []
for j, b, lead in gates:
    ph = phrases[j]
    prev_a = phrases[j - 1][-1]["t"] + phrases[j - 1][-1]["dur"] if j else 0.0
    thr = pct80(dbz, tz, b, b + ph[0]["dur"]) - 25
    on = onset_of(dbz, tz, max(prev_a + 0.12, b - 0.4) if j else 0.0, b, thr)
    lost = (b - lead - 0.03) - on
    if lost > 0.02:
        cut_words.append((b, ph[0]["ph"], lost))

print(f"{len(phrases)} phrases moved as a whole ({', '.join(f'{x * 1000:+.0f}' for x in shifts)} ms); written {out}")
for b, w, e, c in fixes:
    print(f"   early entry fixed: '{w}' at {b:.2f} s starts {e * 1000:.0f} ms later "
          f"({e * 1000:.0f} ms taken from its held vowel, match {c:.2f})")
for b, w, want, L in unfixed:
    print(f"   EARLY ENTRY NOT FIXED: '{w}' at {b:.2f} s is {want * 1000:.0f} ms early, steady vowel only {L * 1000:.0f} ms")
for b, w, lost in cut_words:
    print(f"   WORD START CUT: '{w}' at {b:.2f} s loses {lost * 1000:.0f} ms to the rest before it")
print(f"   entries: {len(fixes)} fixed, {len(unfixed)} not fixable, {len(cut_words)} word starts cut by a rest")
