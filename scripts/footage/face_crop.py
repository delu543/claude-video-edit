"""Crop a photo or still so the person sits in the centre (v2.14; the user, 2026-11-12: "截图质感要再好一些，人物居中").

  "$FT_PY" -I face_crop.py <in.jpg> <out.jpg> [--aspect 16:9] [--eye 0.42] [--zoom 0.8]

Finds the face with the Vision helper (bin/face, run on a one-second clip of the still), then cuts the largest box of
the given aspect with the face centred horizontally and its centre at --eye of the height (a little above the middle,
the way portraits are framed). Keeps the full resolution; nothing is scaled up. Prints the face box it used.
For two or more people, crop by hand around the pair."""
import json, os, subprocess, sys, tempfile, shutil
from PIL import Image

args, _skip = [], False
for a in sys.argv[1:]:
    if _skip: _skip = False; continue
    if a.startswith("--"): _skip = True; continue
    args.append(a)
src, dst = args[0], args[1]
opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
aw, ah = (float(x) for x in opt("--aspect", "16:9").split(":"))
eye = float(opt("--eye", "0.42"))
zoom = float(opt("--zoom", "1.0"))   # < 1 cuts tighter, so a still that is already 16:9 can still be centred on the face
FF = shutil.which("ffmpeg") or os.path.join(os.environ.get("FFBIN", ""), "ffmpeg")
FACE = os.path.join(os.environ.get("THAE_BIN", os.path.expanduser("~/.cache/talking-head-autoedit/bin")), "face")

im = Image.open(src).convert("RGB")
W, H = im.size
with tempfile.TemporaryDirectory() as td:
    mp4, js = os.path.join(td, "s.mp4"), os.path.join(td, "f.json")
    subprocess.run([FF, "-v", "error", "-y", "-loop", "1", "-t", "1", "-i", src, "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,fps=5",
                    "-pix_fmt", "yuv420p", mp4], check=True)
    subprocess.run([FACE, mp4, "0.2", js], check=True, capture_output=True)
    faces = [f for f in json.load(open(js)) if f.get("w")]
if not faces: sys.exit(f"!! no face found in {src}: crop by hand")
f = faces[len(faces) // 2]
cx, cy = f["cx"] * W, f["cy"] * H
cw = min(W, H * aw / ah) * zoom; ch = cw * ah / aw
x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch * eye), H - ch)
im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).save(dst, quality=95)
print(dst, f"{int(cw)}x{int(ch)}", f"face at {f['cx']:.2f},{f['cy']:.2f} w {f['w']:.2f}")
