"""Concatenate keep ranges from src/main.mp4 + src/audio48k.wav into src/talk_raw.mov
with click-free 6-8 ms audio fades and a light voice chain. Run inside the project dir."""
import json, os, subprocess, shutil

FF = shutil.which("ffmpeg") or os.path.join(os.environ.get("FFBIN", ""), "ffmpeg")
_k = json.load(open("src/keeps.json")); k, FPS = _k["keeps"], _k.get("fps", 30)
INS = {round(a, 4): d for a, d in _k.get("inserts", [])}   # v2.14: a held, silent gap after these keeps (a real clip plays there)
SPF = 48000 // FPS
FP = shutil.which("ffprobe") or os.path.join(os.environ.get("FFBIN", ""), "ffprobe")
_pr = json.loads(subprocess.run([FP, "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channel_layout,channels", "-of", "json",
                                 "src/audio48k.wav"], capture_output=True, text=True).stdout or "{}").get("streams", [{}])[0]
CL = _pr.get("channel_layout") if _pr.get("channel_layout") not in (None, "", "unknown") else ("mono" if _pr.get("channels") == 1 else "stereo")
parts, seq = [], []
for i, (a, b) in enumerate(k):
    d = round(b * FPS) / FPS - round(a * FPS) / FPS
    # cut on whole frames and the matching sample count (1600 per frame at 48 kHz / 30 fps): float trim points
    # picked up stray frames and concat padded the audio to match, so the track drifted ~0.5 s longer than
    # keeps.json by the end and the film (timed from keeps.json) stopped before the last word did
    f0, f1 = round(a * FPS), round(b * FPS)
    parts.append(f"[0:v]trim=start_frame={f0}:end_frame={f1},setpts=N/{FPS}/TB[v{i}];")
    fo = 0.3 if i == len(k) - 1 else 0.014   # last keep ends on room tone after the final word: fade it, don't click
    parts.append(f"[1:a]atrim=start_sample={f0 * SPF}:end_sample={f1 * SPF},asetpts=PTS-STARTPTS,afade=t=in:d=0.012:curve=qsin,afade=t=out:st={max(0, d - fo):.4f}:d={fo}:curve=qsin[a{i}];")
    seq.append(f"[v{i}][a{i}]")
    gd = INS.get(round(b, 4))
    if gd:   # hold the last frame (the clip covers it) over silence for exactly gd seconds
        nf = round(gd * FPS)
        parts.append(f"[0:v]trim=start_frame={f1 - 1}:end_frame={f1},setpts=N/{FPS}/TB,tpad=stop_mode=clone:stop={nf - 1}[g{i}];")
        parts.append(f"anullsrc=r=48000:cl={CL},atrim=end_sample={nf * SPF}[s{i}];")
        seq.append(f"[g{i}][s{i}]")
cat = "".join(seq) + f"concat=n={len(seq)}:v=1:a=1[vo][ao0];"
chain = "[ao0]highpass=f=75,lowpass=f=15000,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,alimiter=limit=0.89[ao]"
if "voice_end" in _k and _k["voice_end"] is None:
    chain = "[ao0]anull[ao]"
open("src/fc.txt", "w").write("".join(parts) + cat + chain)
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", "src/main.mp4", "-i", "src/audio48k.wav",
                "-filter_complex_script", "src/fc.txt", "-map", "[vo]", "-map", "[ao]", "-c:v", "h264_videotoolbox",
                "-b:v", "14M", "-g", "30", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-ar", "48000", "src/talk_raw.mov"], check=True)
print("talk_raw.mov ok,", len(k), "segments")
