"""Search Wikimedia Commons for real photos with clear licences and save them with credits.
usage (in project dir):  python3 -I commons.py "<search words>" <name> [n=6] [--pick k]
  - without --pick: prints the top n candidates (title, size, licence, url) and saves 480px previews to
    hf/assets/media/_cand/<name>_<i>.jpg so you can look before choosing
  - with --pick k: downloads candidate k at 2000px width to hf/assets/media/<name>.jpg and appends the
    attribution to hf/assets/media/CREDITS.json (title, author, licence, source page)
Only licences that allow reuse are accepted (PD / CC0 / CC BY / CC BY-SA); never NC / ND."""
import json, os, re, sys, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "talking-head-autoedit/1.3 (personal video editing; contact via user)"}
OK = re.compile(r"^(public domain|pd|cc0|cc[- ]by(-sa)?[- ]?\d)", re.I)

def get(params):
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)

def strip(html):
    return re.sub(r"<[^>]+>", "", html or "").strip()

def search(q, n):
    d = get({"action": "query", "format": "json", "generator": "search", "gsrsearch": f"filetype:bitmap {q}",
             "gsrnamespace": 6, "gsrlimit": 30, "prop": "imageinfo", "iiprop": "url|size|extmetadata",
             "iiurlwidth": 480})
    out = []
    for p in sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = strip(md.get("LicenseShortName", {}).get("value"))
        if not OK.match(lic) or "nc" in lic.lower() or "nd" in lic.lower():
            continue
        if ii.get("width", 0) < 1000:
            continue
        out.append(dict(title=p["title"], w=ii["width"], h=ii["height"], license=lic,
                        author=strip(md.get("Artist", {}).get("value"))[:120],
                        page=ii.get("descriptionurl"), thumb=ii.get("thumburl"), url=ii.get("url")))
        if len(out) >= n:
            break
    return out

def fetch(url, path, tries=4):
    # Commons' CDN sometimes drops the TLS handshake (SSLEOFError); retry with a short backoff
    import time
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                data = r.read()
            open(path, "wb").write(data); return
        except Exception:
            if k == tries - 1: raise
            time.sleep(1.5 * (k + 1))

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    q, name = args[0], args[1]
    n = int(args[2]) if len(args) > 2 else 6
    pick = int(sys.argv[sys.argv.index("--pick") + 1]) if "--pick" in sys.argv else None
    cands = search(q, max(n, (pick or 0) + 1))
    if pick is None:
        for i, c in enumerate(cands):
            fetch(c["thumb"], f"hf/assets/media/_cand/{name}_{i}.jpg")
            print(i, c["title"], f'{c["w"]}x{c["h"]}', c["license"], "|", c["author"], "|", c["page"])
        sys.exit(0)
    c = cands[pick]
    big = get({"action": "query", "format": "json", "titles": c["title"], "prop": "imageinfo",
               "iiprop": "url", "iiurlwidth": 2000})
    url = list(big["query"]["pages"].values())[0]["imageinfo"][0].get("thumburl") or c["url"]
    fetch(url, f"hf/assets/media/{name}.jpg")
    cp = "hf/assets/media/CREDITS.json"
    cr = json.load(open(cp)) if os.path.exists(cp) else {}
    cr[name] = {k: c[k] for k in ("title", "author", "license", "page")}
    json.dump(cr, open(cp, "w"), ensure_ascii=False, indent=1)
    print("saved", f"hf/assets/media/{name}.jpg", c["license"], c["author"])
