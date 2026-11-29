#!/bin/bash
# Fetch the printed score of "Der Überzieher" and read it with homr (open-source OMR).
# Source: "Otto Reutter – Alles wegen de Leut'" (Henschelverlag 1975) on the Internet Archive;
# the song (Reutter, d. 1931) is public domain. Score = printed pages 112-117 = PDF pages 62-64,
# scanned two printed pages per PDF page.
# Usage: get_score.sh <score_dir>      (needs pdftoppm and the homr venv at /home/claude/omr_venv)
set -e
out=${1:-/home/claude/ueberzieher/score}
mkdir -p "$out/dl"
cd "$out"
[ -f dl/book.pdf ] || curl -sS -L -m 280 -o dl/book.pdf \
  "https://archive.org/download/otto-reutter-alles-wegen-de-leut/Otto%20Reutter%20-%20Alles%20wegen%20de%20Leut%27.pdf"
pdftoppm -f 62 -l 64 -r 300 -png dl/book.pdf pg
/home/claude/omr_venv/bin/python - <<'EOF'
from PIL import Image
import glob
for f in sorted(glob.glob("pg-*.png")):
    n = int(f.split("-")[1].split(".")[0])
    left = 112 + (n - 62) * 2                      # PDF page 62 -> printed 112/113, 63 -> 114/115 ...
    im = Image.open(f).convert("L"); w, h = im.size
    im.crop((0, 0, w // 2, h)).save(f"page{left}.png")
    im.crop((w // 2, 0, w, h)).save(f"page{left + 1}.png")
EOF
for p in 112 113 114 115 116 117; do
  /home/claude/omr_venv/bin/homr page$p.png > homr_$p.log 2>&1
  echo "page $p: $(tail -1 homr_$p.log)"
done
ls "$out"/page*.musicxml
