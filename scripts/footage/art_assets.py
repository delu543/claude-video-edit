"""Illustrative Asset Pass (v2.9): optional generated art for ideas, as cut-out subjects that can move.

An OPTIONAL layer, not the film's default look. Use it for abstract concepts, relations, metaphors and explanatory
objects (a balance, a group of people, a tool, a road, a door, a gap, steps, chips, coins, a lever, a symbol of an action).
Never for real people, real events, evidence, news or documentary claims, and never for whole scenes.

Run inside the project dir, after spec.py is drafted and before make.sh. The shot list is $P/art_list.json:

  {"style": "ivory_chalk",
   "assets": {
     "scale": {"line": "市场早晚会把这笔账补给你",            # the sentence it explains (required)
               "why": "差距被补平的关系",                     # what it explains (required)
               "prompt": "An antique balance scale ...",      # the WHOLE object: never ask the model for "only this part"
               "gold": "the coins",                          # the one gold accent (optional)
               "w": 1536, "h": 1024,                         # optional, default 1024 x 1024
               "cut": "luma",                                # luma (light chalk, line art, ivory) | lift (charcoal, solid or dark subjects: Vision subject lift)
               "parts": {"beam": {"box": [280,195,1262,332], "erase": [[705,0,838,9999]]},   # source px; erase = cleared
                         "stand": {"box": [630,115,915,895]}}}}}

  python3 -I art_assets.py plan              # validate the whole list and show images and cost; nothing is generated
  python3 -I art_assets.py gen               # one batch, once (cached; one retry per image on an API error only)
  "$FT_PY" -I art_assets.py sheet            # contact sheet with brightened corners, for the human check
  (write art/review.json: {"scale": "ok", "coin": "reject: fake symbol"} -- every image needs a verdict)
  python3 -I art_assets.py gen --only coin   # regenerate only clear rejects
  "$FT_PY" -I art_assets.py cut              # transparent extraction + parts -> hf/assets/art/<name>[__part].png + art/_cut_review.jpg
  (add "name:cut": "ok" to art/review.json after looking; dark areas lost -> "cut": "lift" and cut again; parts need luma)
  "$FT_PY" -I art_assets.py cut --approve    # only now can stage layers use the assets

v2.13: per asset "style" (ivory_chalk by default for metaphor objects; studio_3d, comic, light_chalk) and "provider" (minimax, openai: gpt-image-2), one list-level "palette" that ties
the styles together, "person" (a real person, comic style only), and "from" + "marks" (a real logo composited onto an asset already generated, in perspective, at no cost).

Keys: MINIMAX_API_KEY, MINIMAX_ENV_FILE or ~/.config/minimax/api_key.env; OPENAI_API_KEY, OPENAI_ENV_FILE or ~/.config/openai/api_key.env. Never printed."""
import base64, hashlib, json, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

LIST, RAW, REVIEW, OUT, MF = "art_list.json", "art/raw", "art/review.json", "hf/assets/art", "art/manifest.json"
PRICE = 0.0035                  # USD per image, MiniMax image-01 list price (check the pricing page if it matters)
PRICES = {"minimax": PRICE, "openai": 0.053}   # openai: gpt-image-2 medium, 1024 px, about 1756 output image tokens (measured 2026-11-08)
MAX_IMAGES, MAX_COST, MAX_COST_OPENAI = 15, 0.15, 0.60 # per film; more needs --allow N and a stated reason
OPENAI_MODEL, OPENAI_QUALITY = "gpt-image-2", "medium"
COMIC = ("comic",)              # the only styles a real, named person may be drawn in (a drawing, never a passable photo)
HOST = os.environ.get("MINIMAX_HOST", "https://api.minimax.io")
NOPE = ("portrait of", "photo of", "photograph", "news", "newspaper", "president", "ceo ", "real person", "documentary")

STYLES = {
    # isolated subject + ivory chalk + hatching for volume + a single gold accent: the channel's language
    "ivory_chalk": ("Hand-drawn ivory chalk illustration on pure black. ",
                    " One isolated subject and nothing else: no room, no landscape, no ground, no background. Drawn with fine confident lines, delicate "
                    "cross-hatching and soft tonal shading that build real volume, visible chalk grain, a mature restrained editorial illustration, warm "
                    "ivory lines. The background is pure solid black everywhere: no paper texture, no vignette, no frame."),
    "light_chalk": ("A simple, elegant hand-drawn chalk sketch on a pure black chalkboard. ",
                    " One isolated subject and nothing else. A few confident off-white chalk lines, light loose hatching only in the shadows, visible chalk "
                    "grain, a quiet thoughtful editorial sketch. The background is pure solid black everywhere: no paper texture, no vignette, no frame."),
    # "comic" takes its colours from the list-level "palette" (natural and muted; the channel look does not change from film to film)
    "studio_3d":   ("Photorealistic premium studio product photograph of a real, physical object. ",
                    " Natural real materials with fine surface detail, soft warm key light from upper left, gentle fill, no glow, no neon, no outlines. One isolated subject and nothing else in the frame, large and sharp. "
                    "Plain solid black background everywhere: no floor, no reflection, no vignette, no frame."),
    "comic":       ("Bold modern editorial comic illustration, not vintage and not engraving, clean confident ink outlines, flat cel shading. ",
                    " The whole figure, one isolated subject and nothing else in the frame, expressive and full of character. Colours: only {palette}. "
                    "Plain solid near-black background everywhere: no ground, no speed lines, no frame."),
}
TAIL = " No text, no letters, no numbers, no symbols, no logos, no signature."


def load():
    return json.load(open(LIST, encoding="utf-8"))


def prompt_of(style, a, palette=""):
    style = a.get("style", style)     # a film may use up to three languages, chosen by what each passage is doing
    pre, post = STYLES[style]
    if "{palette}" in post: return pre + a["prompt"].strip() + "." + post.replace("{palette}", palette or "ink black, deep green, off-white") + TAIL
    gold = f" A single small touch of warm old gold on {a['gold']}, everything else ivory." if a.get("gold") else " Ivory only."
    return pre + a["prompt"].strip() + gold + post + TAIL


def provider_of(d, a):
    return a.get("provider", d.get("provider", "minimax"))


def check(d, n_new=None, allow=0):
    """the rules that hold before anything is paid for"""
    errs = []
    if d.get("style") not in STYLES: errs.append(f"style must be one of {list(STYLES)}")
    A = d.get("assets", {})
    langs = {a.get("style", d.get("style")) for a in A.values() if not (a.get("from") or a.get("logo"))}
    if len(langs) > 3: errs.append(f"{sorted(langs)}: at most three art languages in one film, tied together by one palette")
    if len(langs) > 1 and not d.get("palette"): errs.append("several art languages need one shared \"palette\" to hold them together")
    for k, a in A.items():
        if "__" in k: errs.append(f"{k}: '__' is reserved for parts")
        if a.get("logo"):             # a real brand file used as it is: nothing is generated
            if not os.path.exists(a["logo"]): errs.append(f"{k}: logo file {a['logo']} not found")
            continue
        if a.get("from"):
            if a["from"] not in A or A[a["from"]].get("from"): errs.append(f"{k}: from must name a generated asset in this list")
            for f in ("line", "why"):
                if not str(a.get(f, "")).strip(): errs.append(f"{k}: needs '{f}'")
            continue
        if a.get("person") and a.get("style", d.get("style")) not in COMIC:
            errs.append(f"{k}: a real person ({a['person']}) may only be drawn in {COMIC}, never as a passable photograph")
        if a.get("provider", d.get("provider", "minimax")) not in PRICES: errs.append(f"{k}: provider must be one of {list(PRICES)}")
        for f in ("line", "why", "prompt"):
            if not str(a.get(f, "")).strip(): errs.append(f"{k}: needs '{f}' (every asset explains a specific sentence)")
        low = a.get("prompt", "").lower()
        hit = [w for w in NOPE if w in low]
        if hit: errs.append(f"{k}: prompt mentions {hit}: generated art is for ideas only, never for real people, events, news or evidence")
        if a.get("cut", "luma") not in ("luma", "lift"): errs.append(f"{k}: cut must be luma or lift")
        if a.get("cut") == "lift" and a.get("parts"): errs.append(f"{k}: parts are split by source pixels, which needs \"cut\": \"luma\"")
    new = list(A) if n_new is None else n_new
    new = [k for k in new if not (A[k].get("from") or A[k].get("logo"))]
    n = len(new); cap = max(MAX_IMAGES, allow)
    cost = sum(PRICES.get(provider_of(d, A[k]), PRICE) for k in new)
    limit = MAX_COST_OPENAI if any(provider_of(d, A[k]) == "openai" for k in new) else MAX_COST
    if n > cap: errs.append(f"{n} images is over the {MAX_IMAGES}-image budget: cut the list, or pass --allow {n} and state why")
    if cost > max(limit, allow * max(PRICES.values())): errs.append(f"${cost:.3f} is over the ${limit} budget")
    return errs


def key():
    if os.environ.get("MINIMAX_API_KEY"): return os.environ["MINIMAX_API_KEY"]
    env = os.environ.get("MINIMAX_ENV_FILE", os.path.expanduser("~/.config/minimax/api_key.env"))
    for line in open(env, encoding="utf-8"):
        if line.strip().startswith("MINIMAX_API_KEY"): return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("MINIMAX_API_KEY not found (see the top of art_assets.py)")


def openai_key():
    if os.environ.get("OPENAI_API_KEY"): return os.environ["OPENAI_API_KEY"]
    env = os.environ.get("OPENAI_ENV_FILE", os.path.expanduser("~/.config/openai/api_key.env"))
    for line in open(env, encoding="utf-8"):
        if line.strip().startswith("OPENAI_API_KEY"): return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("OPENAI_API_KEY not found (env, OPENAI_ENV_FILE, or ~/.config/openai/api_key.env)")


def post_openai(prompt, w, h, quality):
    body = {"model": OPENAI_MODEL, "prompt": prompt, "size": f"{w}x{h}", "quality": quality, "n": 1}
    req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + openai_key(), "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=280) as r: out = json.loads(r.read())
    return out["data"][0]["b64_json"]


def post_openai_edit(prompt, ref, w, h, quality):
    """v2.14: draw from a reference photo (a comic likeness of a real person drawn from a real still the film already
    uses). OpenAI images/edits, multipart; the photo stays local except for this one upload."""
    import uuid, mimetypes
    bnd = "----thae" + uuid.uuid4().hex
    parts = []
    for k_, v_ in (("model", OPENAI_MODEL), ("prompt", prompt), ("size", f"{w}x{h}"), ("quality", quality), ("n", "1")):
        parts.append(f'--{bnd}\r\nContent-Disposition: form-data; name="{k_}"\r\n\r\n{v_}\r\n'.encode())
    for rp in (ref if isinstance(ref, list) else [ref]):
        mt = mimetypes.guess_type(rp)[0] or "image/jpeg"
        parts.append(f'--{bnd}\r\nContent-Disposition: form-data; name="image[]"; filename="{os.path.basename(rp)}"\r\nContent-Type: {mt}\r\n\r\n'.encode()
                     + open(rp, "rb").read() + b"\r\n")
    parts.append(f"--{bnd}--\r\n".encode())
    req = urllib.request.Request("https://api.openai.com/v1/images/edits", data=b"".join(parts),
                                 headers={"Authorization": "Bearer " + openai_key(), "Content-Type": f"multipart/form-data; boundary={bnd}"}, method="POST")
    with urllib.request.urlopen(req, timeout=280) as r: out = json.loads(r.read())
    return out["data"][0]["b64_json"]


def post(body):
    req = urllib.request.Request(HOST + "/v1/image_generation", data=json.dumps(body, ensure_ascii=False).encode(),
                                 headers={"Authorization": "Bearer " + key(), "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=240) as r: out = json.loads(r.read())
    br = out.get("base_resp", {})
    if br.get("status_code", 0) != 0: raise RuntimeError(f"API error {br}")
    return out["data"]["image_base64"][0]


def gen(only, allow):
    d = load(); os.makedirs(RAW, exist_ok=True)
    mf = json.load(open(MF)) if os.path.exists(MF) else {}
    todo = []
    for k, a in d["assets"].items():
        if only and k not in only: continue
        if a.get("from") or a.get("logo"): continue    # built in cut(): no image is paid for
        p = prompt_of(d["style"], a, d.get("palette", "")); h = hashlib.sha1(f"{p}|{a.get('w')}|{a.get('h')}|{a.get('ref')}".encode()).hexdigest()[:12]
        if os.path.exists(f"{RAW}/{k}.jpg") and mf.get(k, {}).get("key") == h and k not in only: continue
        todo.append((k, a, p, h))
    errs = check(d, [t[0] for t in todo], allow)
    if errs: raise SystemExit("\n".join("!! " + e for e in errs))
    print(f"{len(todo)} image(s), about ${sum(PRICES[provider_of(d, t[1])] for t in todo):.3f}")

    def one(it):
        k, a, p, h = it
        prov = provider_of(d, a)
        body = {"model": "image-01", "prompt": p, "response_format": "base64", "n": 1, "prompt_optimizer": False, "width": a.get("w", 1024), "height": a.get("h", 1024)}
        err = ""
        for _ in range(2):   # paid call: one retry, on an API error only
            try:
                # decode first: a failed call must not truncate the image already on disk
                data = base64.b64decode((post_openai_edit(p, a["ref"], a.get("w", 1024), a.get("h", 1024), a.get("quality", OPENAI_QUALITY)) if a.get("ref") else post_openai(p, a.get("w", 1024), a.get("h", 1024), a.get("quality", OPENAI_QUALITY))) if prov == "openai" else post(body))
                open(f"{RAW}/{k}.jpg", "wb").write(data)   # openai returns png bytes; readers go by content
                return k, h, p, "ok"
            except Exception as e:  # noqa: BLE001
                err = str(e)[:200]; time.sleep(4)
        return k, h, p, "FAIL " + err
    with ThreadPoolExecutor(3) as ex: res = list(ex.map(one, todo))
    for k, h, p, st in res:
        print(" ", k, st)
        if st == "ok": mf[k] = dict(key=h, prompt=p, model=(OPENAI_MODEL if provider_of(d, d["assets"][k]) == "openai" else "image-01"), generated=time.strftime("%Y-%m-%d %H:%M"))
    json.dump(mf, open(MF, "w"), ensure_ascii=False, indent=1)
    print("next: sheet, look at every image once, write", REVIEW, "(regenerate only clear rejects, never for taste)")


def sheet():
    from PIL import Image, ImageEnhance
    d = load(); names = [k for k in d["assets"] if os.path.exists(f"{RAW}/{k}.jpg")]
    W, H, n = 560, 420, 4
    rows = (len(names) + n - 1) // n
    S = Image.new("RGB", (W * n + 10 * (n - 1), (H + 130) * rows), (60, 60, 60))
    for i, k in enumerate(names):
        im = Image.open(f"{RAW}/{k}.jpg").convert("RGB"); w, h = im.size
        x, y = (i % n) * (W + 10), (i // n) * (H + 130)
        th = im.copy(); th.thumbnail((W, H)); S.paste(th, (x, y))
        for j, box in enumerate(((0, int(h * .8), int(w * .3), h), (int(w * .7), int(h * .8), w, h))):   # signatures hide in the dark corners
            c = ImageEnhance.Brightness(im.crop(box)).enhance(3.5); c.thumbnail((W // 2 - 4, 120)); S.paste(c, (x + j * (W // 2), y + H + 4))
    os.makedirs("art", exist_ok=True); S.save("art/_review.jpg", quality=88)
    print("art/_review.jpg (top: the image; below: its bottom corners brightened). Reject: fake text or symbols, signature, wrong object, wrong meaning.")


def _alpha_luma(im, lo, hi):
    import numpy as np
    a = np.clip((im.max(axis=2) - lo) / (hi - lo), 0, 1)
    return a * a * (3 - 2 * a)


def _lift(k):
    """Vision subject lift (macOS, the compiled helper from env.sh): the subject itself, dark areas included. Tested: a charcoal
    figure in dark trousers came out whole; connected-to-the-border keying lost its legs."""
    import subprocess
    from PIL import Image, ImageFilter
    bin_ = os.path.join(os.environ.get("THAE_BIN", ""), "lift")
    if not os.path.exists(bin_): raise SystemExit("!! lift helper not found: source env.sh first")
    r = subprocess.run([bin_, f"{RAW}/{k}.jpg", f"{OUT}/{k}.png"], capture_output=True, text=True)
    if r.returncode or not os.path.exists(f"{OUT}/{k}.png"): raise SystemExit(f"!! {k}: subject lift failed: {r.stdout}{r.stderr}")
    im = Image.open(f"{OUT}/{k}.png").convert("RGBA")
    al = im.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8)); im.putalpha(al)
    bb = al.point(lambda v: 255 if v > 24 else 0).getbbox(); (im.crop(bb) if bb else im).save(f"{OUT}/{k}.png")
    return Image.open(f"{OUT}/{k}.png").size


def _mark(k, a):
    """a real brand mark placed on a generated object: the models only invent logos, so the real file is composited.
    asset: {"from": "ballot", "marks": [{"src": "art/marks/nvidia.png", "quad": [[x,y] TL, TR, BR, BL], "o": 1}]}, source px."""
    import numpy as np
    from PIL import Image
    im = Image.open(f"{RAW}/{a['from']}.jpg").convert("RGB")
    for m in a.get("marks", []):
        logo = Image.open(m["src"]).convert("RGBA"); w, h = logo.size
        q = m["quad"]; src = [(0, 0), (w, 0), (w, h), (0, h)]
        A_ = []; B_ = []
        for (X, Y), (u, v) in zip(q, src):
            A_ += [[X, Y, 1, 0, 0, 0, -u * X, -u * Y], [0, 0, 0, X, Y, 1, -v * X, -v * Y]]; B_ += [u, v]
        co = np.linalg.solve(np.array(A_, float), np.array(B_, float))
        lay = logo.transform(im.size, Image.PERSPECTIVE, tuple(co), Image.BICUBIC)
        if m.get("o", 1) < 1: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * m["o"])))
        im.paste(lay, (0, 0), lay)
    im.save(f"{RAW}/{k}.jpg", quality=96)


def _save(im, a, box, path):
    import numpy as np
    from PIL import Image
    x0, y0, x1, y1 = box
    rgb = np.clip(im / np.maximum(a[..., None], .35), 0, 1)
    Image.fromarray((np.dstack([rgb, a])[y0:y1, x0:x1] * 255).astype("uint8"), "RGBA").save(path)


def _boxy(a):
    """a filled rectangle or board left behind: the corners of the subject's own box should be empty"""
    import numpy as np
    h, w = a.shape; c = max(6, int(min(h, w) * .06))
    return np.mean([a[:c, :c].mean(), a[:c, -c:].mean(), a[-c:, :c].mean(), a[-c:, -c:].mean()]) > .35


def cut(approve=False):
    import numpy as np
    from PIL import Image
    d = load(); os.makedirs(OUT, exist_ok=True)
    rev = json.load(open(REVIEW, encoding="utf-8")) if os.path.exists(REVIEW) else {}
    for k, a in d["assets"].items():
        if a.get("from"): _mark(k, a)
    missing = [k for k, a in d["assets"].items() if not (a.get("from") or a.get("logo")) and str(rev.get(k, "")).lower() != "ok"]
    if missing: raise SystemExit(f"!! not reviewed or rejected, so not extracted: {missing} -- every image needs one human check ({REVIEW})")
    bad = 0
    for k, a in d["assets"].items():
        if a.get("logo"):
            __import__("shutil").copy(a["logo"], f"{OUT}/{k}.png"); print(f"  {k}.png (real mark)"); continue
        im = np.asarray(Image.open(f"{RAW}/{k}.jpg").convert("RGB")).astype(float) / 255
        H, W = im.shape[:2]
        m_ = a.get("cut", "luma")
        if m_ == "lift":
            w_, h_ = _lift(k); print(f"  {k}.png {w_}x{h_} (lift)"); continue
        al = _alpha_luma(im, a.get("lo", .16), a.get("hi", .42))
        mg = int(min(H, W) * .03); al[:mg] = 0; al[-mg:] = 0; al[:, :mg] = 0; al[:, -mg:] = 0
        if a.get("band"): al[:, :int(W * a["band"][0])] = 0; al[:, int(W * a["band"][1]):] = 0
        ys, xs = np.where(al > .3)
        if not len(xs): print(f"!! {k}: nothing left after extraction"); bad += 1; continue
        p = 8; box = (max(0, xs.min() - p), max(0, ys.min() - p), min(W, xs.max() + p), min(H, ys.max() + p))
        crop = al[box[1]:box[3], box[0]:box[2]]
        if _boxy(crop): print(f"!! {k}: still a filled block after extraction (corners not empty) -- do not use it as is"); bad += 1
        _save(im, al, box, f"{OUT}/{k}.png")
        print(f"  {k}.png {box[2] - box[0]}x{box[3] - box[1]} ({m_})")
        for part, pd in a.get("parts", {}).items():
            pa = al.copy()
            for x0, y0, x1, y1 in pd.get("erase", []): pa[y0:y1, x0:x1] = 0
            pbox = tuple(pd["box"]); _save(im, pa, pbox, f"{OUT}/{k}__{part}.png")
            print(f"  {k}__{part}.png {pbox[2] - pbox[0]}x{pbox[3] - pbox[1]}")
    if bad: raise SystemExit(f"{bad} problem(s) above: fix them before these assets enter the film")
    _cut_sheet(d)
    idx = f"{OUT}/INDEX.json"
    if not approve:
        if os.path.exists(idx): os.remove(idx)
        print('look at art/_cut_review.jpg (cutouts on a coloured ground: lost dark areas, dirty edges and leftover board are obvious there).')
        print(f'add one verdict per asset to {REVIEW} as "name:cut": "ok", set "cut": "lift" where dark areas went missing, then run: cut --approve')
        return
    todo = [k for k in d["assets"] if str(rev.get(k + ":cut", "")).lower() != "ok"]
    if todo: raise SystemExit(f"!! cutouts not checked yet: {todo} -- look at art/_cut_review.jpg and add \"name:cut\": \"ok\" to {REVIEW}")
    json.dump({k: {"line": a["line"], "why": a["why"]} for k, a in d["assets"].items()}, open(idx, "w"), ensure_ascii=False, indent=1)
    print("approved -> use them as stage layers: dict(id=..., art=\"name\" or \"name__part\", x=, y=, h=, t=, ...)")


def _cut_sheet(d):
    """every extracted file on a coloured ground, where anything lost or left behind shows at once"""
    from PIL import Image
    fs = sorted(f for f in os.listdir(OUT) if f.endswith(".png") and f.split("__")[0][:-4 if "__" not in f else None] in d["assets"])
    W, H, n = 300, 300, 6
    S = Image.new("RGB", ((W + 10) * n, (H + 10) * ((len(fs) + n - 1) // n)), (92, 44, 44))
    for i, f in enumerate(fs):
        im = Image.open(f"{OUT}/{f}"); im.thumbnail((W, H)); S.paste(im, ((i % n) * (W + 10) + 5, (i // n) * (H + 10) + 5), im)
    S.save("art/_cut_review.jpg", quality=88)


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else "plan"
    opt = lambda k, df=None: a[a.index(k) + 1] if k in a else df
    if cmd == "plan":
        d = load(); errs = check(d, None, int(opt("--allow", 0)))
        print(f"{len(d['assets'])} asset(s), style {d.get('style')}, about ${len(d['assets']) * PRICE:.3f}")
        for k, v in d["assets"].items(): print(f"  {k}: {v.get('line', '?')}  [{v.get('cut', 'luma')}]" + (f"  parts: {list(v['parts'])}" if v.get("parts") else ""))
        for e in errs: print("!!", e)
        sys.exit(1 if errs else 0)
    if cmd == "gen": gen(set(filter(None, opt("--only", "").split(","))), int(opt("--allow", 0)))
    elif cmd == "sheet": sheet()
    elif cmd == "cut": cut("--approve" in a)
    else: raise SystemExit(__doc__)
