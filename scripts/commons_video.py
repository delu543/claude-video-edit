"""Real footage WITH its own sound from Wikimedia Commons (v2.14) -- for inserts and b-roll where Mixkit has nothing
specific (a real event, a real place, a real machine, archive newsreels, government and NASA footage).
Only licences that allow reuse on a monetised account: public domain, CC0, CC BY, CC BY-SA (never NC / ND).
Run inside the project dir.

  python3 -I commons_video.py search "<english words>" [--n 8]
      lists candidate videos (title, length, size, licence, author, page) and saves a poster frame per candidate to
      src/commons_video/<query>_<i>.jpg so you can look before choosing
  python3 -I commons_video.py get "<File:... title>" <name> [--from 3.0] [--dur 5] [--mute]
      downloads the original, trims, re-encodes for seeking (H.264, keyframe every 0.5 s, 1080 wide, AAC 48 kHz kept
      unless --mute) to hf/assets/clips/<name>.mp4 and records title / author / licence / page in
      hf/assets/clips/CREDITS.json (CC BY / BY-SA need the credit line in the delivery notes)

Other creators' videos on Douyin, Bilibili, YouTube and the like are NOT sources: their authors hold the rights, and
"no copyright notice" does not mean free to use. Use licensed libraries, public-domain archives, official press kits
that allow editorial use, or footage the user shot or licensed."""
import json, os, re, shutil, subprocess, sys, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "talking-head-autoedit/1.4 (personal video editing)"}
OK = re.compile(r"^(public domain|pd|cc0|cc[- ]by(-sa)?[- ]?\d)", re.I)
FF = shutil.which("ffmpeg") or os.path.join(os.environ.get("FFBIN", ""), "ffmpeg")


def get(params):
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
        return json.load(r)


def strip(h):
    return re.sub(r"<[^>]+>", "", h or "").strip()


def fetch(url, path, tries=4):
    import time
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r, open(path, "wb") as f:
                shutil.copyfileobj(r, f)
            return
        except Exception:
            if k == tries - 1: raise
            time.sleep(1.5 * (k + 1))


def info(titles=None, query=None, n=8):
    p = {"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|size|mediatype|extmetadata",
         "iiurlwidth": 640}
    if query:
        p.update({"generator": "search", "gsrsearch": f"filetype:video {query}", "gsrnamespace": 6, "gsrlimit": 40})
    else:
        p["titles"] = titles
    d = get(p)
    out = []
    for pg in sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda x: x.get("index", 0)):
        ii = (pg.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = strip(md.get("LicenseShortName", {}).get("value"))
        if not OK.match(lic) or re.search(r"\bnc\b|\bnd\b|-nc|-nd", lic.lower()):
            continue
        out.append(dict(title=pg["title"], w=ii.get("width", 0), h=ii.get("height", 0), dur=round(ii.get("duration") or 0, 1),
                        license=lic, author=strip(md.get("Artist", {}).get("value"))[:120],
                        page=ii.get("descriptionurl"), thumb=ii.get("thumburl"), url=ii.get("url")))
        if len(out) >= n: break
    return out


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "search":
        q = sys.argv[2]
        safe = re.sub(r"[^a-z0-9]+", "_", q.lower()).strip("_")[:40]
        for i, c in enumerate(info(query=q, n=int(opt("--n", 8)))):
            if c["thumb"]:
                try: fetch(c["thumb"], f"src/commons_video/{safe}_{i}.jpg")
                except Exception: pass
            print(i, c["title"], f'{c["dur"]}s {c["w"]}x{c["h"]}', c["license"], "|", c["author"][:60], "|", c["page"])
    elif cmd == "get":
        title, name = sys.argv[2], sys.argv[3]
        c = (info(titles=title) or [None])[0]
        if not c: sys.exit(f"!! {title}: not found or licence not reusable")
        raw = f"src/commons_video/raw_{name}{os.path.splitext(c['url'])[1]}"
        if not os.path.exists(raw): fetch(c["url"], raw)
        fr, du = float(opt("--from", 0)), opt("--dur")
        out = f"hf/assets/clips/{name}.mp4"; os.makedirs(os.path.dirname(out), exist_ok=True)
        a = [FF, "-v", "error", "-y", "-ss", str(fr), "-i", raw] + (["-t", du] if du else [])
        a += ["-vf", "scale=1080:-2:flags=lanczos,fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
              "-g", "15", "-keyint_min", "15", "-sc_threshold", "0", "-movflags", "+faststart"]
        a += ["-an"] if "--mute" in sys.argv else ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
        subprocess.run(a + [out], check=True)
        cp = "hf/assets/clips/CREDITS.json"
        cr = json.load(open(cp)) if os.path.exists(cp) else {}
        cr[name] = {"source": "Wikimedia Commons", "title": c["title"], "author": c["author"], "license": c["license"],
                    "url": c["page"], "trimmed": [fr, fr + float(du)] if du else [fr, None], "sound": "--mute" not in sys.argv}
        json.dump(cr, open(cp, "w"), ensure_ascii=False, indent=1)
        print("saved", out, c["license"], "|", c["author"][:80])
