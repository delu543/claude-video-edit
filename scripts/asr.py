"""Word-timestamped ASR with mlx-whisper large-v3-turbo (default: Mandarin).
usage: $ASR_PY -I asr.py <audio16k.wav> <out.json> [initial_prompt]"""
import json, os, sys, tempfile
import mlx_whisper

src, out = sys.argv[1], sys.argv[2]
# an empty prompt (prep.sh passes "" when ASR_PROMPT is unset) makes Whisper hallucinate on a cold start
# ("ней有说…" for 25 s, 2026-11-07), so empty means: use the default
language = os.environ.get("ASR_LANGUAGE") or "zh"
default_prompt = "以下是普通话口播，内容关于AI、认知、职场、金钱与创业，使用简体中文和标点符号。" if language == "zh" else None
prompt = (sys.argv[3].strip() if len(sys.argv) > 3 else "") or default_prompt
r = mlx_whisper.transcribe(src, path_or_hf_repo=os.environ["WHISPER_MODEL"], language=None if language == "auto" else language,
                           word_timestamps=True, condition_on_previous_text=False, initial_prompt=prompt)
with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=os.path.dirname(os.path.abspath(out)), delete=False) as pending:
    json.dump(r, pending, ensure_ascii=False, indent=1)
os.replace(pending.name, out)
for s in r["segments"]:
    print(f'{s["start"]:7.2f}-{s["end"]:7.2f} {s["text"]}')
