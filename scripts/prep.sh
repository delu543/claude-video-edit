#!/bin/zsh
# Stage 1: raw camera file -> trimmed, loudness-normalised talking-head track + transcript + face track.
# usage: [RECIPE=vlog] [ASR_PROMPT="..."] prep.sh <raw_video | folder of clips | clip1 clip2 ...> <project_dir>
#   one file  -> proxy 1080x1920@30 (talking head)
#   folder / several files -> clips sorted by name (DJI names carry the shoot time), each fitted into 9:16
#   (landscape clips sit on a blurred fill of themselves), then joined into one timeline
# Writes <project>/src/{main.mp4,audio16k.wav,audio48k.wav,asr.json,silences.txt,keeps.json,face.json,segs.tsv}
# and <project>/hf/assets/talk.mp4 (HyperFrames project scaffolded if missing).
set -e
P="${@[-1]:A}"; PROMPT="$ASR_PROMPT"; set -- "${@[1,-2]}"
SKILL="${0:A:h:h}"; source "$SKILL/scripts/env.sh"
mkdir -p "$P/src"
CLIPS=()
for a in "$@"; do
  if [[ -d "$a" ]]; then CLIPS+=("${(@f)$(ls "$a"/*.(MP4|mp4|MOV|mov) 2>/dev/null | grep -v '/\._' | sort)}"); else CLIPS+=("${a:A}"); fi
done
cd "$P"
echo "== ${#CLIPS} clip(s)"; for c in $CLIPS; do ffprobe -v error -show_entries stream=codec_type,width,height:format=duration -of compact "$c" | tr '\n' ' '; echo; done
if [[ ! -f src/main.mp4 ]]; then
  if (( ${#CLIPS} == 1 )); then
    ffmpeg -hide_banner -loglevel error -y -hwaccel videotoolbox -i "$CLIPS[1]" -map 0:v:0 -map 0:a:0 \
      -vf "scale=1080:1920:flags=lanczos,fps=30,format=yuv420p" -c:v h264_videotoolbox -b:v 14M -c:a aac -b:a 256k -movflags +faststart src/main.mp4
  else
    mkdir -p src/clips; : > src/clips/list.txt; i=0
    for c in $CLIPS; do
      i=$((i+1)); o="src/clips/c$(printf %03d $i).mp4"
      # portrait fills; landscape with a person is reframed to a true 9:16 crop that follows the face;
      # landscape scenery sits in a window over a near-black blurred version (fit_clip.py decides)
      G=$(python3 -I "$SKILL/scripts/fit_clip.py" "$c")
      ffmpeg -hide_banner -loglevel error -y -i "$c" -f lavfi -i anullsrc=r=48000:cl=stereo -filter_complex "$G" \
        -map "[v]" -map "0:a:0?" -map 1:a -shortest -c:v h264_videotoolbox -b:v 14M -c:a aac -b:a 256k -ar 48000 "$o"
      echo "file '${o:t}'" >> src/clips/list.txt
    done
    ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i src/clips/list.txt -c copy -movflags +faststart src/main.mp4
  fi
fi
ffmpeg -hide_banner -loglevel error -y -i src/main.mp4 -map 0:a:0 -ac 1 -ar 16000 src/audio16k.wav -map 0:a:0 -c:a pcm_s16le -ar 48000 src/audio48k.wav

echo "== ASR (large-v3-turbo, word timestamps)"
[[ -f src/asr.json ]] || HF_HUB_OFFLINE=$([[ -d "$WHISPER_MODEL" ]] && echo 1 || echo 0) "$ASR_PY" -I "$SKILL/scripts/asr.py" src/audio16k.wav src/asr.json "$PROMPT" | tail -5

echo "== silence map + keep ranges"
SD=$([[ "$RECIPE" == vlog ]] && echo "noise=-42dB:d=1.0" || echo "noise=-36dB:d=0.28")
ffmpeg -hide_banner -i src/audio48k.wav -af silencedetect=$SD -f null - 2>&1 | grep -E "silence_(start|end)" \
  | sed -E 's/.*silence_start: ([0-9.]+).*/S \1/; s/.*silence_end: ([0-9.]+) \| silence_duration: ([0-9.]+).*/E \1 \2/' > src/silences.txt
python3 -I "$SKILL/scripts/cuts.py"

echo "== cut talking head + voice chain"
python3 -I "$SKILL/scripts/render_talk.py"
ffmpeg -hide_banner -i src/talk_raw.mov -af loudnorm=I=-15:TP=-1.5:LRA=9:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p' > src/ln.json
LN=$(python3 -c "import json;d=json.load(open('src/ln.json'));print(f\"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}\")")
[[ -d hf ]] || npx hyperframes init hf --example blank --resolution portrait --non-interactive --skip-transcribe --skill hyperframes >/dev/null
mkdir -p hf/assets hf/compositions
ffmpeg -hide_banner -loglevel error -y -i src/talk_raw.mov -c:v copy -af "loudnorm=I=-15:TP=-1.5:LRA=9:$LN,aresample=48000" -c:a aac -b:a 256k -movflags +faststart hf/assets/talk.mp4

echo "== face track (Vision, 5 fps)"
"$THAE_BIN/face" hf/assets/talk.mp4 0.2 src/face.json

echo "== segments on the cut timeline"
python3 -I -c "
import sys,json; sys.path.insert(0,'$SKILL/scripts'); from tmap import m
r=json.load(open('src/asr.json'))
with open('src/segs.tsv','w') as f:
  for i,s in enumerate(r['segments']):
    ws=s.get('words') or []
    if not ws: continue
    f.write(f\"{i}\t{ws[0]['start']:.2f}\t{m(ws[0]['start']):.2f}\t{s['text'].strip()}\n\")
"
ffprobe -v error -show_entries format=duration -of csv=p=0 hf/assets/talk.mp4
echo "prep done -> $P (read src/segs.tsv: id / source t / cut t / text)"
