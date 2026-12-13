#!/bin/zsh
# Stage 1: raw camera file -> trimmed, loudness-normalised talking-head track + transcript + face track.
# usage: [RECIPE=vlog] [ASR_PROMPT="..."] prep.sh <raw_video | folder of clips | clip1 clip2 ...> <project_dir>
#   one file  -> proxy 1080x1920@30 (talking head)
#   folder / several files -> clips sorted by name (DJI names carry the shoot time), each fitted into 9:16
#   (landscape clips sit on a blurred fill of themselves), then joined into one timeline
# Writes <project>/src/{main.mp4,audio16k.wav,audio48k.wav,asr.json,silences.txt,keeps.json,face.json,segs.tsv}
# and <project>/hf/assets/talk.mp4 (HyperFrames project scaffolded if missing).
set -e
if (( $# < 2 )); then print -u2 'usage: prep.sh <clip or folder> [more clips...] <project_dir>'; exit 2; fi
P="${@[-1]:A}"; PROMPT="$ASR_PROMPT"; set -- "${@[1,-2]}"
SKILL="${0:A:h:h}"; source "$SKILL/scripts/env.sh"
mkdir -p "$P/src"
CLIPS=()
for a in "$@"; do
  if [[ -d "$a" ]]; then
    CLIPS+=("${a:A}"/*.(MP4|mp4|MOV|mov)(N.))
  elif [[ -f "$a" ]]; then CLIPS+=("${a:A}")
  else print -u2 "clip not found: $a"; exit 1; fi
done
(( ${#CLIPS} )) || { print -u2 "no input clips"; exit 1; }
cd "$P"
echo "== ${#CLIPS} clip(s)"
typeset -A SOURCE_AUDIO
for c in $CLIPS; do
  stream=$(ffprobe -v error -select_streams a:0 -show_entries stream=index -of csv=p=0 "$c")
  [[ -z "$stream" ]] || SOURCE_AUDIO[$c]=1
done
audio_input() {
  extra_audio=(); audio_map=(-map 0:a:0); fit_args=()
  if [[ -z "${SOURCE_AUDIO[$1]:-}" ]]; then
    extra_audio=(-f lavfi -i anullsrc=r=48000:cl=stereo)
    audio_map=(-map 1:a:0 -shortest)
    fit_args=(--silent)
  fi
}
if [[ ! -f src/main.mp4 ]]; then
  if (( ${#CLIPS} == 1 )); then
    audio_input "$CLIPS[1]"
    G=$(python3 -I "$SKILL/scripts/footage/fit_clip.py" "$CLIPS[1]" --single "${fit_args[@]}")
    ffmpeg -hide_banner -loglevel error -y -hwaccel videotoolbox -i "$CLIPS[1]" "${extra_audio[@]}" -filter_complex "$G" \
      -map "[v]" "${audio_map[@]}" -c:v h264_videotoolbox -b:v 14M -c:a aac -b:a 256k -movflags +faststart src/main.mp4
  else
    mkdir -p src/clips; : > src/clips/list.txt; i=0
    for c in $CLIPS; do
      i=$((i+1)); o="src/clips/c$(printf %03d $i).mp4"
      # portrait fills; landscape with a person is reframed to a true 9:16 crop that follows the face;
      # landscape scenery sits in a window over a near-black blurred version (fit_clip.py decides)
      audio_input "$c"
      G=$(python3 -I "$SKILL/scripts/footage/fit_clip.py" "$c" "${fit_args[@]}")
      ffmpeg -hide_banner -loglevel error -y -i "$c" "${extra_audio[@]}" -filter_complex "$G" \
        -map "[v]" "${audio_map[@]}" -c:v h264_videotoolbox -b:v 14M -c:a aac -b:a 256k -ar 48000 -ac 2 "$o"
      echo "file '${o:t}'" >> src/clips/list.txt
    done
    ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i src/clips/list.txt -c copy -movflags +faststart src/main.mp4
  fi
fi
ffmpeg -hide_banner -loglevel error -y -i src/main.mp4 -map 0:a:0 -ac 1 -ar 16000 src/audio16k.wav -map 0:a:0 -c:a pcm_s16le -ar 48000 src/audio48k.wav

echo "== ASR (large-v3-turbo, word timestamps)"
if [[ ! -f src/asr.json ]]; then
  if (( ${#SOURCE_AUDIO} == 0 )) || [[ "${ASR_MODE:-}" == off ]]; then
    print '{"text":"","segments":[]}' > src/asr.json
  else
    (setopt pipefail; HF_HUB_OFFLINE=$([[ -d "$WHISPER_MODEL" ]] && echo 1 || echo 0) "$ASR_PY" -I "$SKILL/scripts/asr.py" src/audio16k.wav src/asr.json "$PROMPT" | tail -5)
  fi
fi

echo "== silence map + keep ranges"
SD=$([[ "$RECIPE" == vlog ]] && echo "noise=-42dB:d=1.0" || echo "noise=-36dB:d=0.28")
ffmpeg -hide_banner -i src/audio48k.wav -af silencedetect=$SD -f null - 2>&1 | grep -E "silence_(start|end)" \
  | sed -E 's/.*silence_start: ([0-9.]+).*/S \1/; s/.*silence_end: ([0-9.]+) \| silence_duration: ([0-9.]+).*/E \1 \2/' > src/silences.txt
python3 -I "$SKILL/scripts/cuts.py"

echo "== cut talking head + voice chain"
python3 -I "$SKILL/scripts/editing/render_talk.py"
AUDIO_FILTER="aresample=48000"
if python3 -c "import json,sys;sys.exit(json.load(open('src/keeps.json'))['voice_end'] is None)"; then
  ffmpeg -hide_banner -i src/talk_raw.mov -af loudnorm=I=-15:TP=-1.5:LRA=9:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p' > src/ln.json
  AUDIO_FILTER=$(python3 -I "$SKILL/scripts/audio/loudnorm_filter.py" -15 -1.5 9 < src/ln.json)
fi
[[ -d hf ]] || npx hyperframes init hf --example blank --resolution portrait --non-interactive --skip-transcribe --skip-skills --skill hyperframes >/dev/null
mkdir -p hf/assets hf/compositions
ffmpeg -hide_banner -loglevel error -y -i src/talk_raw.mov -c:v copy -af "$AUDIO_FILTER" -c:a aac -b:a 256k -movflags +faststart hf/assets/talk.mp4

echo "== face track (Vision, 5 fps)"
"$THAE_BIN/face" hf/assets/talk.mp4 0.2 src/face.json

echo "== segments on the cut timeline"
python3 -I -c "
import sys,json; sys.path.insert(0,sys.argv[1]); from tmap import m
r=json.load(open('src/asr.json'))
with open('src/segs.tsv','w') as f:
  for i,s in enumerate(r['segments']):
    ws=s.get('words') or []
    if not ws: continue
    f.write(f\"{i}\t{ws[0]['start']:.2f}\t{m(ws[0]['start']):.2f}\t{s['text'].strip()}\n\")
" "$SKILL/scripts"
ffprobe -v error -show_entries format=duration -of csv=p=0 hf/assets/talk.mp4
echo "prep done -> $P (read src/segs.tsv: id / source t / cut t / text)"
