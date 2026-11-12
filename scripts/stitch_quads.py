"""Stitch four browser-pane captures of one paused video frame into one still (v2.14).

The built-in browser pane captures at most 800x450 per screenshot (saved at the screenshot's scale, so use scale 1).
For a near-1080p still of an official video: play it at 1080p, pause on the moment, enlarge the <video> to 200 % of the
viewport and capture the four quadrants in this order -- top-left, top-right, bottom-left, bottom-right -- then:

  python3 -I stitch_quads.py hf/assets/media/<name>.jpg q00.png q10.png q01.png q11.png [--crop x0,y0,x1,y1]

--crop trims the stitched frame (programme subtitles, sponsor stickers) before saving. Record the source in
hf/assets/media/CREDITS.json (programme, episode, timestamp, channel, licence note)."""
import sys
from PIL import Image

args = [a for a in sys.argv[1:] if not a.startswith("--")]
out, quads = args[0], args[1:5]
if len(quads) != 4: sys.exit(__doc__)
ims = [Image.open(p).convert("RGB") for p in quads]
w, h = ims[0].size
canvas = Image.new("RGB", (w * 2, h * 2))
for i, im in enumerate(ims):
    canvas.paste(im.resize((w, h)), ((i % 2) * w, (i // 2) * h))
if "--crop" in sys.argv:
    x0, y0, x1, y1 = (int(v) for v in sys.argv[sys.argv.index("--crop") + 1].split(","))
    canvas = canvas.crop((x0, y0, x1, y1))
canvas.save(out, quality=94)
print(out, canvas.size)
