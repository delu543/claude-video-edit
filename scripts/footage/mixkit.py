"""Real moving footage (b-roll) from Mixkit, commercial-use clips only. Run inside the project dir.

  python3 -I mixkit.py search "pottery wheel" ["basketball shot" ...] [--n 12]
      lists clips under the "Mixkit Stock Video Free License" (commercial or personal use) and writes a
      contact sheet per query to src/mixkit/<query>.jpg. Clips under the "Restricted License" are personal
      use only and are skipped: the user's videos are published on monetised accounts.
  python3 -I mixkit.py get <id> <name> [--from 2.0] [--dur 6] [--vertical]
      downloads the best size, trims, re-encodes for seeking (H.264, keyframe every 0.5 s, no audio) to
      hf/assets/clips/<name>.mp4 and records the licence in hf/assets/clips/CREDITS.json.
      --vertical crops a centred 9:16 window (for full-frame shots); default keeps the source aspect.
"""
import json, os, re, shutil, subprocess, sys, time, urllib.request

UA = {"User-Agent": "Mozilla/5.0"}
FF = shutil.which("ffmpeg") or "ffmpeg"

def get(url, tries=3):
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read()
        except Exception:
            if k == tries - 1: raise
            time.sleep(1.5 * (k + 1))

def licence(item_html):
    m = re.search(r'data-license="(video\w+)">Mixkit ([^<]+License)', item_html)
    return (m.group(1), m.group(2)) if m else (None, None)

def search(queries, n):
    os.makedirs("src/mixkit", exist_ok=True)
    for q in queries:
        slug = re.sub(r"[^a-z0-9]+", "-", q.lower()).strip("-")
        page = get(f"https://mixkit.co/free-stock-video/{slug}/").decode()
        items = re.findall(r'href="(/free-stock-video/[^"]+-(\d+)/)" class="item-grid-video-player__overlay-link">\s*([^<]+?)\s*<', page)
        ok = []
        for href, iid, title in items:
            if len(ok) >= n: break
            h = get("https://mixkit.co" + href).decode()
            key, name = licence(h)
            if key != "videoFree": continue
            sizes = sorted({int(s) for s in re.findall(rf"/videos/{iid}/{iid}-(\d+)\.mp4", h)})
            if not sizes: continue                     # no direct mp4 on the page (newer 4K items): skip
            dur = re.search(r'"duration":"PT(?:(\d+)M)?(\d+)S"', h)
            secs = (int(dur.group(1) or 0) * 60 + int(dur.group(2))) if dur else None
            ok.append(dict(id=iid, title=title, url="https://mixkit.co" + href, sizes=sizes, dur=secs))
            thumb = f"src/mixkit/{iid}.jpg"
            if not os.path.exists(thumb):   # the item's own thumbnail (older clips use other file names)
                tu = re.search(r'"thumbnailUrl":"([^"]+)"', h)
                try: data = get(tu.group(1) if tu else f"https://assets.mixkit.co/videos/{iid}/{iid}-thumb-720-0.jpg")
                except Exception: data = b""
                if not data.startswith(b"\xff\xd8"): ok.pop(); continue   # not a JPEG
                open(thumb, "wb").write(data)
        print(f"== {q}: {len(ok)} commercial-use clips")
        for k, it in enumerate(ok):
            print(f"  [{k}] {it['id']:>6}  {it['dur'] or '?':>3}s  max {max(it['sizes'] or [0])}p  {it['title']}")
        json.dump(ok, open(f"src/mixkit/{slug}.json", "w"), ensure_ascii=False, indent=1)
        if ok:   # labelled contact sheet, 4 per row
            ins = sum((["-i", f"src/mixkit/{it['id']}.jpg"] for it in ok), [])
            lab = ";".join(f"[{i}]scale=360:202:force_original_aspect_ratio=increase,crop=360:202[v{i}]" for i, it in enumerate(ok))
            rows = [list(range(i, min(i + 4, len(ok)))) for i in range(0, len(ok), 4)]
            pads = []
            for r_, row in enumerate(rows):
                ids = "".join(f"[v{i}]" for i in row)
                if len(row) < 4:
                    for j in range(4 - len(row)):
                        lab += f";color=black:s=360x202:d=1[e{r_}{j}]"; ids += f"[e{r_}{j}]"
                lab += f";{ids}hstack=4[r{r_}]"; pads.append(f"[r{r_}]")
            lab += f";{''.join(pads)}vstack={len(pads)}[o]" if len(pads) > 1 else f";{pads[0]}null[o]"
            subprocess.run([FF, "-v", "error", "-y", *ins, "-filter_complex", lab, "-map", "[o]", "-frames:v", "1", f"src/mixkit/{slug}.jpg"], check=True)
            print(f"  sheet -> src/mixkit/{slug}.jpg (left to right, top to bottom = [0], [1], ...)")

def fetch(iid, name, start, dur, vertical):
    href = None
    for f in os.listdir("src/mixkit") if os.path.isdir("src/mixkit") else []:
        if f.endswith(".json"):
            for it in json.load(open(f"src/mixkit/{f}")):
                if it["id"] == iid: href, title, sizes = it["url"], it["title"], it["sizes"]
    if not href: sys.exit(f"{iid} not in any search result; run search first")
    h = get(href).decode()
    key, lname = licence(h)
    if key != "videoFree": sys.exit(f"{iid} is under '{lname}', not the commercial-use Free License: not used")
    size = max([s for s in sizes if s <= 1080] or sizes)
    os.makedirs("hf/assets/clips", exist_ok=True)
    raw = f"src/mixkit/{iid}-{size}.mp4"
    if not os.path.exists(raw): open(raw, "wb").write(get(f"https://assets.mixkit.co/videos/{iid}/{iid}-{size}.mp4"))
    vf = "crop=ih*9/16:ih,scale=1080:1920" if vertical else "scale='min(1920,iw)':-2"
    cmd = [FF, "-v", "error", "-y", "-ss", str(start), "-i", raw] + (["-t", str(dur)] if dur else []) + \
          ["-an", "-vf", vf + ",fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-g", "15", "-movflags", "+faststart", f"hf/assets/clips/{name}.mp4"]
    subprocess.run(cmd, check=True)
    cp = "hf/assets/clips/CREDITS.json"
    cr = json.load(open(cp)) if os.path.exists(cp) else {}
    cr[name] = dict(source="Mixkit", id=iid, title=title, url=href, license=lname, license_url="https://mixkit.co/license/#videoFree",
                    note="commercial or personal use; no attribution required", trimmed=[start, dur])
    json.dump(cr, open(cp, "w"), ensure_ascii=False, indent=1)
    print(f"{name}: {title} ({lname}) -> hf/assets/clips/{name}.mp4")

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("search", "get"): sys.exit(__doc__)
    if a[0] == "search":
        n = int(a[a.index("--n") + 1]) if "--n" in a else 12
        qs = [x for i, x in enumerate(a[1:], 1) if not x.startswith("--") and a[i - 1] != "--n"]
        search(qs, n)
    else:
        opt = lambda k, d=None: (a[a.index(k) + 1] if k in a else d)
        fetch(a[1], a[2], float(opt("--from", 0)), float(opt("--dur", 0)) or None, "--vertical" in a)
