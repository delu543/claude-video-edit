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
    # v2.13: Vision's box for part of a line can sit a few letters off ("tha[t about … peop]le"): snap each
    # edge to the nearest word boundary found in the pixels (columns with no ink between words)
    def snap(q):
        x, y, w, h = q
        y0, y1 = max(0, int(y)), min(a.shape[0], int(y + h))
        band = a[y0:y1]
        if band.size == 0 or h < 6: return q
        ink = (np.abs(band - np.median(band)) > 40).any(0)
        gmin = max(4, int(h * 0.2))
        starts, ends, run = [], [], 0
        for i, v in enumerate(ink):
            if not v: run += 1; continue
            if run >= gmin or i == run: starts.append(i)      # a word starts after a gap (or at the left edge)
            run = 0
        run = 0
        for i in range(len(ink) - 1, -1, -1):
            if not ink[i]: run += 1; continue
            if run >= gmin or i == len(ink) - 1 - run: ends.append(i + 1)
            run = 0
        lim = h * 1.5
        nx0 = min(starts, key=lambda s_: abs(s_ - x), default=x); nx0 = nx0 if abs(nx0 - x) <= lim else x
        nx1 = min(ends, key=lambda e_: abs(e_ - (x + w)), default=x + w); nx1 = nx1 if abs(nx1 - (x + w)) <= lim else x + w
        return [nx0, y, nx1 - nx0, h] if nx1 - nx0 > h else q
    boxes = [[snap(q) for q in b] for b in boxes]
    d[k]["hl"] = [{"phrase": ph, "missing": not b, "rects": [{"x": q[0] / 3, "y": q[1] / 3, "w": q[2] / 3, "h": q[3] / 3} for q in b]}
                  for ph, b in zip(phrases, boxes)]
    print(k, [("MISSING " + h["phrase"]) if h["missing"] else len(h["rects"]) for h in d[k]["hl"]])
json.dump(d, open(p, "w"), ensure_ascii=False, indent=1)
