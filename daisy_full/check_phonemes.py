"""Listen for every speech sound of the lyrics with a phoneme recognizer.

Model: facebook/wav2vec2-lv-60-espeak-cv-ft (Hugging Face), which hears speech sounds (IPA, 20 ms
frames). For each phrase (the notes between rests of >= 0.15 s) the expected sounds from song.json
are lined up with what the model hears (CTC forced alignment). Then, per sound:
- presence: the strongest probability of that sound (or an accepted variant, e.g. a flapped t)
  within 40 ms around where it was lined up. A sound the singer left out gets almost none.
- for vowels, identity: over the vowel's frames, the share of the expected vowel among all vowels
  the model hears, and the strongest other vowel ("ih" heard as "ee").
Limits are set per kind of sound, relative to the same kind in the whole track (median-based), so
sung (not spoken) audio is judged against itself; see the --all listing to tune them.

Usage: python check_phonemes.py <vocal.wav> <song.json> [offset_s] [t_from t_to] [--all] [--json out]
       [--from-json saved.json]   re-judge saved results without running the model
Exit code = number of flagged sounds.
"""
import json
import os
import re
import subprocess
import sys

import librosa
import numpy as np
import torch
import torchaudio.functional as AF
from transformers import Wav2Vec2ForCTC

MODEL = ("/root/.cache/huggingface/hub/models--facebook--wav2vec2-lv-60-espeak-cv-ft/snapshots/"
         "ae45363bf3413b374fecd9dc8bc1df0e24c3b7f4")
vocab = json.load(open(MODEL + "/vocab.json"))

IPA = {"AA": "ɑː", "AE": "æ", "AH1": "ʌ", "AH0": "ə", "AO": "ɔː", "AW": "aʊ", "AY": "aɪ", "EH": "ɛ",
       "ER": "ɚ", "EY": "eɪ", "IH": "ɪ", "IY": "iː", "OW": "oʊ", "OY": "ɔɪ", "UH": "ʊ", "UW": "uː",
       "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f", "G": "ɡ", "HH": "h", "JH": "dʒ", "K": "k",
       "L": "l", "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "ɹ", "S": "s", "SH": "ʃ", "T": "t",
       "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ"}
# accepted variants of each sound (what a singer, or the model, may reasonably produce for it)
VARIANTS = {"s": ["s", "z"], "ɑː": ["ɑː", "ɑ", "a", "aː", "ɑːɹ"], "æ": ["æ", "a", "ɛ"], "ʌ": ["ʌ", "ə", "ɐ"],
            "ə": ["ə", "ɐ", "ʌ", "ɪ", "ᵻ", "əl"], "ɔː": ["ɔː", "ɔ", "ɑː", "ɔːɹ"], "aʊ": ["aʊ", "a"],
            "aɪ": ["aɪ", "a", "aɪə", "aɪɚ"], "ɛ": ["ɛ", "e", "ɛɹ", "eɪ"], "ɚ": ["ɚ", "ɜː", "ə", "ɹ"],
            "eɪ": ["eɪ", "e", "eː", "ɛ"], "ɪ": ["ɪ", "ᵻ", "ɪɹ"], "iː": ["iː", "i"], "oʊ": ["oʊ", "o", "oː"],
            "ɔɪ": ["ɔɪ"], "ʊ": ["ʊ", "ʊɹ"], "uː": ["uː", "u"], "t": ["t", "ɾ", "ʔ", "th"], "d": ["d", "ɾ"],
            "ð": ["ð", "d"], "θ": ["θ", "t"], "ɹ": ["ɹ", "ɚ", "r", "ɾ"], "l": ["l", "əl", "ɫ"], "n": ["n", "n̩"],
            "k": ["k", "kh"], "p": ["p", "ph"], "z": ["z", "s"], "dʒ": ["dʒ", "ʒ", "tʃ"], "tʃ": ["tʃ", "ʃ"]}
# vowel classes for the identity check
VCLASS = {"IH": ["ɪ", "ᵻ", "ɪɹ"], "IY": ["iː", "i"], "EH": ["ɛ", "e", "ɛɹ"], "AE": ["æ"],
          "AH": ["ʌ", "ə", "ɐ"], "AA": ["ɑː", "ɑ", "a", "aː"], "AO": ["ɔː", "ɔ"], "UH": ["ʊ"],
          "UW": ["uː", "u"], "EY": ["eɪ", "eː"], "AY": ["aɪ"], "OW": ["oʊ", "o", "oː"], "AW": ["aʊ"],
          "OY": ["ɔɪ"], "ER": ["ɚ", "ɜː"]}
VOWEL_IDS = {c: [vocab[x] for x in xs if x in vocab] for c, xs in VCLASS.items()}
ALL_VOWEL_IDS = sorted({i for ids in VOWEL_IDS.values() for i in ids})


def ipa_of(p):
    base = p.rstrip("012")
    if base == "AH":
        return IPA["AH1"] if p.endswith("1") else IPA["AH0"]
    return IPA[base]


args = [a for a in sys.argv[1:] if not a.startswith("--")]
show_all = "--all" in sys.argv
json_out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
json_in = sys.argv[sys.argv.index("--from-json") + 1] if "--from-json" in sys.argv else None
for a in (json_out, json_in):
    if a in args:
        args.remove(a)
wav, song_p = args[0], args[1]
off = float(args[2]) if len(args) > 2 else 0.0
t_from = float(args[3]) if len(args) > 3 else -1
t_to = float(args[4]) if len(args) > 4 else 1e9
notes = json.load(open(song_p))["notes"]
if not json_in:
    y, sr = librosa.load(wav, sr=16000)
    dur_total = len(y) / sr + off
    torch.set_num_threads(4)
    model = Wav2Vec2ForCTC.from_pretrained(MODEL).eval()

phrases, cur = [], [notes[0]]
for a, b in zip(notes, notes[1:]):
    if b["t"] - (a["t"] + a["dur"]) >= 0.15:
        phrases.append(cur)
        cur = []
    cur.append(b)
phrases.append(cur)

res = json.load(open(json_in)) if json_in else []
if json_in:   # older saved results: work out which consonants end their syllable
    by_t = {round(n["t"], 3): n for n in notes}
    for r in res:
        n = by_t.get(round(r["note_t"], 3))
        if n is not None and "coda" not in r:
            v_at = next((j for j, q in enumerate(n["ph"]) if q[-1].isdigit()), len(n["ph"]))
            r["coda"] = r["arpa"] in n["ph"][v_at + 1:]
for k, ph in enumerate([] if json_in else phrases):
    a0, b0 = ph[0]["t"], ph[-1]["t"] + ph[-1]["dur"]
    if not (t_from <= a0 < t_to) or a0 < off or a0 > dur_total - 0.5:
        continue
    gap_before = a0 - (phrases[k - 1][-1]["t"] + phrases[k - 1][-1]["dur"]) if k else 1.0
    gap_after = (phrases[k + 1][0]["t"] - b0) if k + 1 < len(phrases) else 1.0
    ca, cb = a0 - min(0.35, gap_before / 2), min(b0 + min(0.35, gap_after / 2), dur_total)   # a take may end inside its last note
    seg = y[int((ca - off) * sr):int((cb - off) * sr)]
    # expected sounds, skipping melisma continuations (type 3: the vowel just goes on)
    toks = []
    for n in ph:
        if n.get("type") == 3:
            continue
        v_at = next((j for j, q in enumerate(n["ph"]) if q[-1].isdigit()), len(n["ph"]))
        for j, p in enumerate(n["ph"]):
            ipa = ipa_of(p)
            if ipa in vocab:
                toks.append({"ipa": ipa, "arpa": p, "syl": n["syl"], "t": n["t"], "vowel": p[-1].isdigit(),
                             "coda": j > v_at})
    with torch.no_grad():
        x = torch.tensor(seg, dtype=torch.float32)[None]
        x = (x - x.mean()) / (x.std() + 1e-7)
        logits = model(x).logits[0]
    lp = torch.log_softmax(logits, -1)
    P = lp.exp().numpy()
    T = lp.shape[0]
    ids = torch.tensor([vocab[t["ipa"]] for t in toks], dtype=torch.int32)
    if len(ids) == 0 or len(ids) > T:
        continue
    ali, _ = AF.forced_align(lp[None], ids[None], blank=vocab["<pad>"])
    spans = AF.merge_tokens(ali[0], torch.zeros(T))
    if len(spans) != len(toks):
        continue
    fr = 0.02
    for tk, sp in zip(toks, spans):
        s0, s1 = sp.start, sp.end
        var = [vocab[v] for v in VARIANTS.get(tk["ipa"], [tk["ipa"]]) if v in vocab]
        w0, w1 = max(0, s0 - 2), min(T, s1 + 2)
        pres = float(P[w0:w1][:, var].sum(1).max())
        item = {"time": ca + s0 * fr, "end": ca + s1 * fr, "syl": tk["syl"], "note_t": tk["t"], "arpa": tk["arpa"], "ipa": tk["ipa"],
                "presence": pres, "vowel": tk["vowel"], "coda": tk["coda"]}
        if tk["vowel"]:
            # identity over the frames where the model hears some vowel
            fw = np.arange(w0, max(w1, s0 + 1))
            vm = P[fw][:, ALL_VOWEL_IDS].sum(1)
            fw = fw[vm > 0.2]
            cls = tk["arpa"].rstrip("012")
            if len(fw):
                mass = {c: float(P[fw][:, ids_].sum(1).mean()) if ids_ else 0.0 for c, ids_ in VOWEL_IDS.items()}
                tot = sum(mass.values()) + 1e-9
                other = max((c for c in mass if c != cls), key=lambda c: mass[c])
                item.update({"share": mass.get(cls, 0) / tot, "other": other, "other_share": mass[other] / tot})
        res.append(item)

# ---- judging, with singing in mind (word-final stops: compared with the same word elsewhere) -------------------------------------------------------------
STOPS = {"p", "b", "t", "d", "k", "ɡ"}
NOT_JUDGED = {"l", "ɹ"}            # a sung final l / r melts into the vowel; the model cannot tell
# vowel changes singers make on held notes, which are not wrong words
OPENINGS = {"EY": {"EH"}, "EH": {"AE", "EY"}, "AH": {"AA", "AO", "UH"}, "AO": {"AA", "OW"}, "AY": {"AA"},
            "UW": {"UH", "OW"}, "UH": {"AH", "UW"}, "ER": {"AH"}, "AA": {"AO", "AH"}, "OW": {"AO", "UW"},
            "AW": {"AA"}, "AE": {"EH", "AA"}, "IY": set(), "IH": set(), "OY": set()}
# reduced vowels have several normal pronunciations ("beautiful" = "-tih-", "little" = dark "-tl")
REDUCED_OK = {"AH": {"IH", "UH", "OW", "ER"}, "IH": {"AH", "IY"}, "IY": {"IH"}, "ER": {"AH"}}
flags, notes_ = [], []
_sung = [n for n in notes if n.get("type") != 3]
NEXT = {round(a["t"], 3): b["syl"].lower() for a, b in zip(_sung, _sung[1:])}
by_syl = {}
for r in res:
    if r["vowel"] and "share" in r:
        by_syl.setdefault((r["syl"].lower(), r["ipa"]), []).append(r["share"])
for r in res:
    if r["vowel"]:
        if "share" not in r:
            continue
        cls = r["arpa"].rstrip("012")
        med = float(np.median(by_syl[(r["syl"].lower(), r["ipa"])]))
        n_same = len(by_syl[(r["syl"].lower(), r["ipa"])])
        ok = OPENINGS.get(cls, set()) | (REDUCED_OK.get(cls, set()) if r["arpa"].endswith("0") else set())
        changed = r["other"] not in ok and r["other_share"] > r["share"]
        if changed and ((n_same >= 2 and r["share"] < med - 0.35) or (r["share"] < 0.15 and r["other_share"] > 0.8)):
            flags.append((r, f"vowel '{r['ipa']}' heard as {r['other']} ({r['other_share'] * 100:.0f}% vs "
                             f"{r['share'] * 100:.0f}%; same syllable elsewhere {med * 100:.0f}%)"))
        continue
    if r["ipa"] in NOT_JUDGED:
        continue
    if r["ipa"] in STOPS and r.get("coda"):
        # final stops are often unreleased in singing and speech alike, so a final stop is judged
        # against the same word sung elsewhere: missing here but clear there = flagged
        nxt = NEXT.get(round(r["note_t"], 3))
        same = [x["presence"] for x in res if x is not r and x["syl"].lower() == r["syl"].lower()
                and x["ipa"] == r["ipa"] and NEXT.get(round(x["note_t"], 3)) == nxt]   # same word, same next word
        if r["presence"] < 0.15 and same and max(same) >= 0.8:
            flags.append((r, f"final '{r['ipa']}' not heard (strongest {r['presence']:.2f}) though the same word "
                             f"elsewhere has it clearly ({max(same):.2f})"))
        continue
    if r["presence"] < 0.15:
        flags.append((r, f"'{r['ipa']}' not heard (strongest {r['presence']:.2f})"))
    elif r["presence"] < 0.3:
        notes_.append((r, f"'{r['ipa']}' weak ({r['presence']:.2f})"))

# ---- second opinions: a flag fails only when an independent measure agrees ---------------------
HERE = os.path.dirname(os.path.abspath(__file__))
HISS = {"S", "Z", "SH", "ZH", "CH", "JH", "F", "TH"}
hiss_flags = [(r, w) for r, w in flags if not r["vowel"] and r["arpa"] in HISS]
vowel_flags = [(r, w) for r, w in flags if r["vowel"]]
# a word-final stop is already judged by two measures: the model, and the same word in the same line elsewhere
final_stop = [(r, w) for r, w in flags if w.startswith("final ")]
other_flags = [(r, w) for r, w in flags if (r, w) not in hiss_flags and (r, w) not in vowel_flags and (r, w) not in final_stop]
confirmed = list(final_stop)
if other_flags:
    qs = [f"{r['time']:.3f}:{r['arpa']}" for r, w in other_flags]
    out = subprocess.run([sys.executable, os.path.join(HERE, "verify_consonants.py"), wav, f"--offset={off}", *qs],
                         capture_output=True, text=True).stdout
    verdict = {round(float(a), 2): (b, c) for a, b, c in re.findall(r"^\s+([\d.]+) \w+: (.*) -> (present|missing)", out, re.M)}
    for r, w in other_flags:
        why, v = verdict.get(round(r["time"], 2), ("not measurable", "missing"))
        if v == "present":
            notes_.append((r, w + f" by the model only; the sound itself shows it ({why})"))
        else:
            confirmed.append((r, w + f"; the sound itself agrees ({why})"))
lim_args = [a for a in sys.argv[1:] if a.startswith(("--strong=", "--weak="))]
rng = [str(t_from), str(t_to)] if len(args) > 3 else []
if hiss_flags:
    out = subprocess.run([sys.executable, os.path.join(HERE, "check_consonants.py"), wav, song_p, str(off), *rng,
                          *lim_args], capture_output=True, text=True).stdout
    missing = set()
    for m_, s_, ph_ in re.findall(r"CONSONANT MISSING (\d+):(\d+\.\d+) '[^']*': the '(\w+)'", out):
        missing.add((round(int(m_) * 60 + float(s_), 1), ph_))
    for r, w in hiss_flags:
        if (round(r["note_t"], 1), r["arpa"]) in missing:
            confirmed.append((r, w + "; the hiss check agrees"))
        else:
            notes_.append((r, w + " by the model only; the hiss check hears it"))
if vowel_flags:
    qs = [f"{r['note_t']:.3f}:{r['arpa'].rstrip('012')}:{r['other']}" + (f"@{r['time']:.3f}-{r['end']:.3f}" if "end" in r else "")
          for r, w in vowel_flags]
    out = subprocess.run([sys.executable, os.path.join(HERE, "verify_vowels.py"), wav, song_p, f"--offset={off}", *qs],
                         capture_output=True, text=True).stdout
    closest = {}
    for m_, s_, c_ in re.findall(r"^\s+(\d+):(\d+\.\d+) '.*-> closest (\w+)", out, re.M):
        closest[round(int(m_) * 60 + float(s_), 1)] = c_
    for r, w in vowel_flags:
        c_ = closest.get(round(r["note_t"], 1))
        if c_ == r["other"]:
            confirmed.append((r, w + f"; its resonances agree ({c_})"))
        else:
            notes_.append((r, w + f" by the model only; its resonances say {c_ or 'nothing measurable'}"))
flags = confirmed

if show_all:
    for r in sorted(res, key=lambda r: r["presence"]):
        v = f"  share {r['share']:.2f} other {r['other']} {r['other_share']:.2f}" if "share" in r else ""
        print(f"  {int(r['note_t'] // 60)}:{r['note_t'] % 60:05.2f} '{r['syl']}' {r['ipa']:>3} presence {r['presence']:.2f}{v}")
for r, why in notes_:
    print(f"  note {int(r['note_t'] // 60)}:{r['note_t'] % 60:05.2f} '{r['syl']}' ({r['arpa']}): {why}")
for r, why in flags:
    print(f"  SOUND {int(r['note_t'] // 60)}:{r['note_t'] % 60:05.2f} '{r['syl']}' ({r['arpa']}): {why} at "
          f"{int(r['time'] // 60)}:{r['time'] % 60:05.2f}")
if json_out:
    json.dump(res, open(json_out, "w"), ensure_ascii=False, indent=0)
print(f"{wav}: {len(res)} sounds checked, {len(flags)} flagged by two measures, {len(notes_)} notes")
sys.exit(min(len(flags), 100))
