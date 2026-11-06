"""Concatenate keep ranges from src/main.mp4 + src/audio48k.wav into src/talk_raw.mov
with click-free 6-8 ms audio fades and a light voice chain. Run inside the project dir."""
import json, os, subprocess, shutil

FF = shutil.which("ffmpeg") or os.path.join(os.environ.get("FFBIN", ""), "ffmpeg")
_k = json.load(open("src/keeps.json")); k, FPS = _k["keeps"], _k.get("fps", 30)
SPF = 48000 // FPS
parts = []
for i, (a, b) in enumerate(k):
    d = round(b * FPS) / FPS - round(a * FPS) / FPS
    # cut on whole frames and the matching sample count (1600 per frame at 48 kHz / 30 fps): float trim points
    # picked up stray frames and concat padded the audio to match, so the track drifted ~0.5 s longer than
    # keeps.json by the end and the film (timed from keeps.json) stopped before the last word did
    f0, f1 = round(a * FPS), round(b * FPS)
    parts.append(f"[0:v]trim=start_frame={f0}:end_frame={f1},setpts=N/{FPS}/TB[v{i}];")
    fo = 0.3 if i == len(k) - 1 else 0.014   # last keep ends on room tone after the final word: fade it, don't click
    parts.append(f"[1:a]atrim=start_sample={f0 * SPF}:end_sample={f1 * SPF},asetpts=PTS-STARTPTS,afade=t=in:d=0.012:curve=qsin,afade=t=out:st={max(0, d - fo):.4f}:d={fo}:curve=qsin[a{i}];")
cat = "".join(f"[v{i}][a{i}]" for i in range(len(k))) + f"concat=n={len(k)}:v=1:a=1[vo][ao0];"
chain = "[ao0]highpass=f=75,lowpass=f=15000,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,alimiter=limit=0.89[ao]"
open("src/fc.txt", "w").write("".join(parts) + cat + chain)
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", "src/main.mp4", "-i", "src/audio48k.wav",
                "-filter_complex_script", "src/fc.txt", "-map", "[vo]", "-map", "[ao]", "-c:v", "h264_videotoolbox",
                "-b:v", "14M", "-g", "30", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-ar", "48000", "src/talk_raw.mov"], check=True)
print("talk_raw.mov ok,", len(k), "segments")
