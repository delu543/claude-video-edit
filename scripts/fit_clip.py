"""How to place one source clip on the 1080x1920 canvas. Prints an ffmpeg -filter_complex graph ending in [v].
usage: python3 -I fit_clip.py <clip>          (after `source env.sh`)
  portrait clip                -> scale to fill
  landscape with a person      -> reframe: a true 9:16 crop that follows the face (median position, eased)
  landscape scene, no person   -> 'window': the full frame in the middle over a near-black, heavily blurred,
                                  vignetted version of itself (never a recognisable blown-up blur)
User 2026-11-03: a bright, zoomed blur fill around a landscape clip looks cheap; benchmark-grade edits reframe."""
import json, os, subprocess, sys, statistics

clip = sys.argv[1]
FF = os.environ.get("FFBIN", "")
ff = lambda n: os.path.join(FF, n) if FF else n
def q(entries, stream=True):
    args = [ff("ffprobe"), "-v", "error"] + (["-select_streams", "v:0"] if stream else []) + ["-show_entries", entries, "-of", "csv=p=0:s=x", clip]
    return subprocess.run(args, capture_output=True, text=True).stdout.strip().splitlines()
w, h = (int(v) for v in q("stream=width,height")[0].split("x")[:2])
dur = float((q("format=duration", False) or ["0"])[0] or 0)
# rotation metadata: phones store portrait as landscape + rotate
rot = subprocess.run([ff("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries", "stream_side_data=rotation",
                      "-of", "csv=p=0", clip], capture_output=True, text=True).stdout.strip()
if rot and abs(int(float(rot.split(",")[0] or 0))) in (90, 270):
    w, h = h, w
TAIL = "fps=30,format=yuv420p"
if h >= w:
    print(f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{TAIL}[v]")
    sys.exit()

faces = []
tool = os.path.join(os.environ.get("THAE_BIN", ""), "face")
if os.path.exists(tool):
    out = f"/tmp/_fit_{os.getpid()}.json"
    subprocess.run([tool, clip, "0.5", out], capture_output=True)
    try: faces = json.load(open(out))
    except Exception: faces = []
coverage = len(faces) / max(1, int(dur / 0.5))
if coverage >= 0.4:
    cx = statistics.median(f["cx"] for f in faces)            # normalised, 0..1 across the landscape frame
    cw = h * 9 / 16                                           # crop width in source pixels
    x = min(max(cx * w - cw / 2, 0), w - cw)
    print(f"[0:v]crop={int(cw)}:{h}:{int(x)}:0,scale=1080:1920:flags=lanczos,{TAIL}[v]")
else:
    print("[0:v]split[a][b];"
          "[a]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,boxblur=24:3,eq=brightness=-0.32:saturation=0.55,"
          "scale=1080:1920,vignette=PI/3.2[bg];"
          f"[b]scale=1080:-2:flags=lanczos[fg];[bg][fg]overlay=0:(H-h)/2,{TAIL}[v]")
