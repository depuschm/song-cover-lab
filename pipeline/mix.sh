#!/bin/bash
# Mix a song's finished vocal and band into the delivered MP3s (seconds, no model).
# Usage: pipeline/mix.sh <variant_dir> <version>   e.g. pipeline/mix.sh songs/daisy-bell/variants/v13-crooner v13
# Reads  <variant_dir>/vocal/vocal_track.wav and <variant_dir>/band/band_room_final.wav (both start at song time 0).
# Writes <variant_dir>/mix/<name>_<version>_clean.mp3 and _vintage.mp3 (192 kbit/s), name = the song's folder name
# with "_" for "-". mix_song.py sets the levels (vocal -17 dB, band -22 dB); "vintage" sounds like an
# acoustic gramophone (narrow band, soft saturation, crackle and hiss).
. "$(dirname "$0")/env.sh"
variant_dirs "$1" || { echo "usage: $0 <variant_dir> <version>"; exit 2; }
[ -n "$2" ] || { echo "usage: $0 <variant_dir> <version>"; exit 2; }
frozen_guard "$V/mix" || exit 3
N=$(basename $S | tr - _)_$2
mkdir -p $V/mix/work
$HEAVY $PY $PIPE/band/mix_song.py $V/vocal/vocal_track.wav 0 $V/band/band_room_final.wav 0 $V/mix/work/$N || exit 1
for v in clean vintage; do
  ffmpeg -loglevel error -y -i $V/mix/work/${N}_$v.wav -b:a 192k $V/mix/${N}_$v.mp3 || exit 1
  echo "written $V/mix/${N}_$v.mp3"
done
