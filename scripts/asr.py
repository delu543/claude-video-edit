"""Word-timestamped Chinese ASR with mlx-whisper large-v3-turbo.
usage: $ASR_PY -I asr.py <audio16k.wav> <out.json> [initial_prompt]"""
import json, os, sys
import mlx_whisper

src, out = sys.argv[1], sys.argv[2]
prompt = sys.argv[3] if len(sys.argv) > 3 else "以下是普通话口播，内容关于AI、认知、金钱与创业，使用简体中文和标点符号。"
r = mlx_whisper.transcribe(src, path_or_hf_repo=os.environ["WHISPER_MODEL"], language="zh",
                           word_timestamps=True, condition_on_previous_text=False, initial_prompt=prompt)
json.dump(r, open(out, "w"), ensure_ascii=False, indent=1)
for s in r["segments"]:
    print(f'{s["start"]:7.2f}-{s["end"]:7.2f} {s["text"]}')
