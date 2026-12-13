"""Lay two or three real stills out as one designed frame (v2.14; the user, 2026-11-12: "截出你觉得比较好的剧照做个拼接").

  "$FT_PY" -I collage.py out.jpg a.jpg b.jpg [c.jpg] [--size 1600x900] [--tilt 3]

Each still becomes a print with a warm off-white border and a soft shadow, slightly turned, overlapping a little, on the
channel's near-black ground -- "then and now", "him and her", "the mug and the face" in one frame. Real photos are
never redrawn or retouched; only placed. Two prints sit left / right; three sit left / centre / right."""
import sys
from PIL import Image, ImageDraw, ImageFilter

args, _skip = [], False
for a in sys.argv[1:]:
    if _skip: _skip = False; continue
    if a.startswith("--"): _skip = True; continue
    args.append(a)
out, srcs = args[0], args[1:]
opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
W, H = (int(v) for v in opt("--size", "1600x900").split("x"))
tilt = float(opt("--tilt", "3"))
n = len(srcs)
if n not in (2, 3): sys.exit(__doc__)

canvas = Image.new("RGB", (W, H), (20, 20, 22))
glow = Image.new("L", (W, H), 0)
ImageDraw.Draw(glow).ellipse((W * .15, H * .1, W * .85, H * .95), fill=60)
canvas.paste((70, 52, 30), (0, 0), glow.filter(ImageFilter.GaussianBlur(160)))   # a faint warm pool behind the prints

box_w = W * (0.50 if n == 2 else 0.345)
centres = [W * .285, W * .715] if n == 2 else [W * .19, W * .5, W * .81]
rows = [H * .45, H * .56] if n == 2 else [H * .40, H * .58, H * .42]   # staggered, so prints overlap only at their edges
angles = [-tilt, tilt * .8] if n == 2 else [-tilt, tilt * .4, tilt]
order = list(range(n)) if n == 2 else [0, 2, 1]          # the middle print of three lies on top
for i in order:
    im = Image.open(srcs[i]).convert("RGB")
    s = box_w / im.width
    if im.height * s > H * .78: s = H * .78 / im.height
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    bd = max(8, int(min(im.size) * .025))
    pr = Image.new("RGB", (im.width + 2 * bd, im.height + 2 * bd), (237, 233, 225)); pr.paste(im, (bd, bd))
    pr = pr.convert("RGBA").rotate(angles[i], resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", pr.size, (0, 0, 0, 0)); sh.putalpha(pr.split()[3].point(lambda a: int(a * .55)))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    x = int(centres[i] - pr.width / 2); y = int(rows[i] - pr.height / 2)
    base = canvas.convert("RGBA")
    base.alpha_composite(sh, (max(0, x + 10), max(0, y + 16)))
    base.alpha_composite(pr, (max(0, x), max(0, y)))
    canvas = base.convert("RGB")
canvas.save(out, quality=94)
print(out, canvas.size)
