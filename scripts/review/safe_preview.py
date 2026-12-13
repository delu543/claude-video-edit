"""Show stills the way a phone app shows them: the app's own UI zones drawn over each frame.
  "$FT_PY" -I safe_preview.py <still.png> [...] [--out sheet.jpg]      (stills from snap.py, 1080x1920)

Zones (v2.5/2.6, measured on a published film in 视频号 / 抖音 on a 19.5:9 iPhone, 2026-11-06; third-party guides agree in
shape, not in numbers): the app fills the screen height and crops ~50-60 px off each side; top bar (status, back,
search) y < 260; button column x > 890 from y 930 to 1620; author / description / progress y > 1600 (rises with long
descriptions). Red = covered by the app; amber = the margin we keep (v2.6 safe area x 150..930, y 300..1440: any
fill-crop trims only the presenter or the background, never text or drawings).
Anything a viewer must read or see -- faces, text, numbers, the avatar circle -- should sit in the clear area."""
import sys
from PIL import Image, ImageDraw

args = sys.argv[1:]
out = args[args.index("--out") + 1] if "--out" in args else "safe_preview.jpg"
files = [a for a in args if a.endswith(".png") and a != out]
APP = [(0, 0, 1080, 260), (0, 0, 55, 1920), (1025, 0, 1080, 1920), (890, 930, 1080, 1620), (0, 1600, 1080, 1920)]
MARGIN = [(0, 260, 1080, 300), (55, 300, 150, 1600), (930, 300, 1025, 930), (0, 1440, 1080, 1600)]
tiles = []
for f in files:
    im = Image.open(f).convert("RGBA").resize((1080, 1920))
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for r in MARGIN: d.rectangle(r, fill=(255, 176, 0, 70))
    for r in APP: d.rectangle(r, fill=(255, 40, 40, 110))
    d.rectangle((150, 300, 930, 1440), outline=(80, 255, 140, 255), width=4)
    tiles.append(Image.alpha_composite(im, ov).convert("RGB").resize((360, 640)))
cols = 4; rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (cols * 370, rows * 650), "white")
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * 370 + 5, (i // cols) * 650 + 5))
sheet.save(out); print(out, len(tiles), "frames")
