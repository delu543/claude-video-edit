#!/bin/zsh
# Final loudness + true-peak pass on a rendered film (video stream copied untouched).
# usage: finish_audio.sh <render_raw.mp4> <final.mp4>
# Why (v2.4, 2026-11-06): the renderer sums voice + bed + effects with no master limiter; a title-card boom landing
# on a word reached 0 dBFS in the offline mix. Two-pass loudnorm in linear mode (a plain gain when the target is
# reachable, so nothing pumps) to -14.5 LUFS with a -1.5 dBTP ceiling, the usual delivery spec for phone platforms.
set -e
IN="${1:A}"; OUT="${2:A}"
SKILL="${0:A:h:h}"; source "$SKILL/scripts/env.sh" >/dev/null
J=$(ffmpeg -hide_banner -nostats -i "$IN" -vn -af loudnorm=I=-14.5:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p')
AUDIO_FILTER=$(python3 -I "$SKILL/scripts/audio/loudnorm_filter.py" -14.5 -1.5 11 <<< "$J")
ffmpeg -hide_banner -loglevel error -y -i "$IN" -map 0 -c:v copy \
  -af "$AUDIO_FILTER" -c:a aac -b:a 256k -movflags +faststart "$OUT"
echo "-> $OUT"
zsh "$SKILL/scripts/deliver_check.sh" "$OUT"
