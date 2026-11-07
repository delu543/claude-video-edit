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
P=$(python3 -c "import json,sys;d=json.loads(sys.argv[1]);print(f\"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}\")" "$J")
ffmpeg -hide_banner -loglevel error -y -i "$IN" -map 0 -c:v copy \
  -af "loudnorm=I=-14.5:TP=-1.5:LRA=11:${P}:linear=true,aresample=48000" -c:a aac -b:a 256k -movflags +faststart "$OUT"
echo "-> $OUT"
zsh "$SKILL/scripts/deliver_check.sh" "$OUT"
