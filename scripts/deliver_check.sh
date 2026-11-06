#!/bin/zsh
# Measure the rendered film (not "listened"): streams, loudness, true peak, plus an 8-frame sheet.
# usage: deliver_check.sh <rendered.mp4> [sheet.jpg]
set -e
V="${1:A}"; OUT="${2:-${V:r}_sheet.jpg}"
SKILL="${0:A:h:h}"; source "$SKILL/scripts/env.sh" >/dev/null
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate:format=duration,size -of compact "$V"
ffmpeg -hide_banner -i "$V" -vn -af ebur128=peak=true -f null - 2>&1 | grep -E "^[[:space:]]+(I:|LRA:|Peak:)" || true
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
TMP=$(mktemp -d)
for i in 0 1 2 3 4 5 6 7; do
  t=$(python3 -c "print(round($D*($i+0.5)/8,2))")
  ffmpeg -v error -y -ss $t -i "$V" -frames:v 1 -vf scale=270:480 "$TMP/f$i.jpg"
done
ffmpeg -v error -y -i $TMP/f0.jpg -i $TMP/f1.jpg -i $TMP/f2.jpg -i $TMP/f3.jpg -i $TMP/f4.jpg -i $TMP/f5.jpg -i $TMP/f6.jpg -i $TMP/f7.jpg \
  -filter_complex "[0][1][2][3]hstack=4[a];[4][5][6][7]hstack=4[b];[a][b]vstack" "$OUT"
rm -rf "$TMP"
echo "sheet -> $OUT   (targets: I -16..-14 LUFS, Peak <= -1 dB)"
