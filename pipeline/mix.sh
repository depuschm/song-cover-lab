#!/bin/bash
# Mix a song's finished vocal and band into the delivered MP3s (seconds, no model).
# Usage: pipeline/mix.sh <song_dir> <version>          e.g. pipeline/mix.sh songs/daisy-bell v11
# Reads  <song_dir>/vocal/vocal_track.wav and <song_dir>/band/band_room_final.wav (both start at song time 0).
# Writes <song_dir>/mix/<name>_<version>_clean.mp3 and _vintage.mp3 (192 kbit/s), name = folder name
# with "_" for "-". mix_song.py sets the levels (vocal -17 dB, band -22 dB); "vintage" sounds like an
# acoustic gramophone (narrow band, soft saturation, crackle and hiss).
. "$(dirname "$0")/env.sh"
S=$(cd "$1" && pwd) || { echo "usage: $0 <song_dir> <version>"; exit 2; }
[ -n "$2" ] || { echo "usage: $0 <song_dir> <version>"; exit 2; }
N=$(basename $S | tr - _)_$2
mkdir -p $S/mix/work
$HEAVY $PY $PIPE/band/mix_song.py $S/vocal/vocal_track.wav 0 $S/band/band_room_final.wav 0 $S/mix/work/$N || exit 1
for v in clean vintage; do
  ffmpeg -loglevel error -y -i $S/mix/work/${N}_$v.wav -b:a 192k $S/mix/${N}_$v.mp3 || exit 1
  echo "written $S/mix/${N}_$v.mp3"
done
