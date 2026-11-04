"""After crop.cjs: trim blank (lazy-image) bands at the top of each news PNG, then
locate every highlight phrase with Vision OCR on the PNG itself (DOM rects drift).
usage (in project dir): $FT_PY -I news_ocr.py <news_cfg.json>
cfg items: {"id","url","source","date","title","hl":[phrases...]}  (PNG is 3x CSS px)"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image

cfg = json.load(open(sys.argv[1]))
p = "hf/assets/news/news.json"
d = json.load(open(p))
for c in cfg:
    k = c["id"]
    f = f"hf/assets/news/{k}.png"
    if not os.path.exists(f) or k not in d: print("skip", k); continue
    a = np.asarray(Image.open(f).convert("L"), np.float32)
    busy = np.where(a.std(1) > 6)[0]
    cut = max(0, int(busy[0]) - 60) if len(busy) else 0
    if cut > 90:  # a blank band above the headline (lazy image that never painted)
        Image.open(f).crop((0, cut, a.shape[1], a.shape[0])).save(f)
        d[k]["h"] -= cut / 3
        print(k, "trimmed top", cut, "px")
    phrases = c.get("hl", [])
    boxes = json.loads(subprocess.check_output([os.path.join(os.environ["THAE_BIN"], "ocr"), f] + phrases)) if phrases else []
    d[k]["hl"] = [{"phrase": ph, "missing": not b, "rects": [{"x": q[0] / 3, "y": q[1] / 3, "w": q[2] / 3, "h": q[3] / 3} for q in b]}
                  for ph, b in zip(phrases, boxes)]
    print(k, [("MISSING " + h["phrase"]) if h["missing"] else len(h["rects"]) for h in d[k]["hl"]])
json.dump(d, open(p, "w"), ensure_ascii=False, indent=1)
