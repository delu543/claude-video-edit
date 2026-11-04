import glob, sys
from PIL import Image, ImageDraw
tag, a, b, every, cols, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
fs = [f for f in sorted(glob.glob(f"{tag}/f*.jpg")) if a <= float(f.split('_')[-1][:-4]) <= b][::every]
im0 = Image.open(fs[0]); w, h = im0.size; tw = 400 if w > h else 220; th = int(h * tw / w)
rows = (len(fs) + cols - 1) // cols
W = Image.new('RGB', (cols * tw, rows * (th + 16)), (15, 15, 15)); d = ImageDraw.Draw(W)
for i, f in enumerate(fs):
    x, y = (i % cols) * tw, (i // cols) * (th + 16)
    W.paste(Image.open(f).convert('RGB').resize((tw, th)), (x, y + 16)); d.text((x + 3, y + 2), f.split('_')[-1][:-4], fill=(255, 255, 0))
W.save(out); print(out, len(fs))
