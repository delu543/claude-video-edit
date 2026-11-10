"""2.5D stage card (v2.7, 2026-11-07): real material composed in depth, with a camera that moves on the words.

Why: next to the benchmark the chalk strips read thin -- small line drawings on a black ground, one per card. Her
explainer frames are composed scenes: real objects and people cut out of photos, placed at different depths, lit,
labelled with glass tags and metal type, and a camera that pushes from one element to the next while the old one
blurs back ("景深推进"). The user, 2026-11-07: "质感、动态效果和丰富度以及美术素材本身还是差了点，内容也不够丰富".

So the art language becomes a hybrid: concrete nouns are REAL (a photo cut out with Vision subject lift -- lift.swift,
the same model as "Copy Subject" in Photos), abstract relations are DRAWN (chalk arrows, rings, paths drawn over the
real objects), facts are TYPESET (metal numbers, glass tags). One scene per idea, not a strip inside a list card.

spec.py:
  dict(kind="stage", ch=..., t0=..., t1=...,
       ground="glow" | "photo:<media name>" | "none",          # what sits deepest (blurred, parallax)
       layers=[
         dict(id="cab",  cut="hansom", x=540, y=980, w=760, z=0,   t=31.6, enter="rise", light=True, mono=True),
         dict(id="p1",   photo="fifth1900", x=330, y=860, w=420, h=300, z=-260, t=33.0, tilt=-5, frame="print"),
         dict(id="b1",   bubble="sf", r=96, x=300, y=900, z=0, t=..., label=("旧金山", "SAN FRANCISCO"), fill_t=...),
         dict(id="h1",   text="被时代淘汰的 [马车夫]", x=540, y=1200, z=80, t=..., style="title"|"metal"|"tag"|"label"|"note", size=72),
         dict(id="n1",   num="10000", unit="美元", label="每个模型", x=540, y=900, z=0, t=...),
         dict(id="k1",   chalk=[("ring", "cab"), ("arrow", x1, y1, x2, y2), ("under", x1, x2, y), ("cross", x, y, s),
                                ("path", "M ..."), ("text", x, y, "字")], t=..., z=0),
       ],
       cam=[(t, "cab", 1.15), (t, "h1", 1.0), (t, dict(x=540, y=900, zoom=1.0))],   # focus moves on the words
       moves=[(t, "cab", dict(x=-200, rot=-8, o=.4, s=.8, dur=.8))],                 # actions on one layer
       out=[(t, "p1")])                                                                # a layer recedes and goes
Coordinates are frame pixels (1080 x 1920) at depth z=0; z < 0 is further away (smaller, slower, blurred when the
camera focuses nearer). Text must sit inside the safe area (x 150..930); cutouts and photos may bleed past it.
Every move is a GSAP tween on the chapter's paused timeline: deterministic and seek-safe."""
import html, os, re, subprocess
ICON_USED = set()

P = 1600                       # perspective (px)
REG = {"GFX": (300, 1300), "AVATAR": (690, 1350), "PIP_TL": (610, 1300), "PIP_TR": (610, 1300),
       "PIP_BL": (300, 1150), "PIP_BR": (300, 1150), "FULL": (300, 1200)}

def _img_size(path):
    from PIL import Image
    with Image.open(path) as im: return im.size

def cutout(A, name, k=0):
    """hf/assets/cutouts/<name>.png from hf/assets/media/<name>.jpg|png (cached); returns the served path"""
    src = next((os.path.join(A.MEDIA_DIR, name + e) for e in (".jpg", ".png", ".jpeg", ".webp") if os.path.exists(os.path.join(A.MEDIA_DIR, name + e))), None)
    out_dir = os.path.join(A.HF, "assets", "cutouts"); os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{name}{'_' + str(k) if k else ''}.png")
    if os.path.exists(out) and (src is None or os.path.getmtime(out) >= os.path.getmtime(src)):
        return out
    if src is None: raise SystemExit(f"!! stage: no photo hf/assets/media/{name}.jpg to cut out")
    r = subprocess.run([os.path.join(os.environ["THAE_BIN"], "lift"), src, out] + ([str(k)] if k else []), capture_output=True, text=True)
    if r.returncode or not os.path.exists(out):
        raise SystemExit(f"!! stage: subject lift failed for {name}: {r.stdout}{r.stderr} -- pick a photo with one clear subject")
    from PIL import Image, ImageFilter
    im = Image.open(out).convert("RGBA")        # soften the matte edge by a hair and drop stray specks
    a = im.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    im.putalpha(a); bb = a.point(lambda v: 255 if v > 24 else 0).getbbox()
    (im.crop(bb) if bb else im).save(out)
    return out

def _path_points(d):
    """absolute points of an SVG path (M L T Q C S A H V; arcs give their end points). Relative commands are
    skipped, so they never raise a false alarm."""
    import re as _re
    toks = _re.findall(r"[A-Za-z]|-?\d+(?:\.\d+)?", d)
    pts, cmd, i, cur = [], None, 0, (0.0, 0.0)
    need = {"M": 2, "L": 2, "T": 2, "Q": 4, "C": 6, "S": 4, "A": 7, "H": 1, "V": 1, "Z": 0}
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]; i += 1
            if cmd in "Zz": continue
        if cmd is None or cmd.upper() not in need or need[cmd.upper()] == 0: i += 1; continue
        n = need[cmd.upper()]
        v = [float(x) for x in toks[i:i + n] if not x.isalpha()]
        if len(v) < n: break
        i += n
        if cmd.islower(): continue
        if cmd == "H": cur = (v[0], cur[1]); pts.append(cur)
        elif cmd == "V": cur = (cur[0], v[0]); pts.append(cur)
        elif cmd == "A": cur = (v[5], v[6]); pts.append(cur)
        else:
            for j in range(0, n, 2): pts.append((v[j], v[j + 1]))
            cur = pts[-1]
    return pts

def _seg_hits(a, b, R):
    """does segment a-b pass through rectangle R = (x0, y0, x1, y1)? (Liang-Barsky clip)"""
    (x1, y1), (x2, y2) = a, b
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - R[0]), (dx, R[2] - x1), (-dy, y1 - R[1]), (dy, R[3] - y1)):
        if p == 0:
            if q < 0: return False
        else:
            r = q / p
            if p < 0: t0 = max(t0, r)
            else: t1 = min(t1, r)
            if t0 > t1: return False
    return True

FIG_H = {"adult": 178, "child": 118, "strong": 196}

def chalk_boxes(l):
    """v2.8.1: one box (x0, y0, x1, y1) per drawn chalk op, so the text check can see drawings.
    Before, chalk layers were skipped (their svg covers the whole frame), and text drawn over a figure or an
    arrow went unreported -- the very fault the user pointed at ("下面红色的字和图画重在一起了")."""
    import re as _re
    out = []
    for op in l.get("chalk", []):
        o = op[-1] if isinstance(op[-1], dict) else {}
        op = op[:-1] if o else op
        k = op[0]
        try:
            if k == "figure":
                x, y, s_ = op[1:4]; kind = o.get("kind", "adult"); hh = FIG_H.get(kind, 178) * s_
                hw = (60 if kind == "strong" else 34) * s_ + (40 * s_ if "gun_t" in o else 0)
                out.append((x - hw, y - hh - 16 * s_, x + hw, y + 4))
            elif k in ("person", "warrior"):
                x, y, s_ = op[1:4]; out.append((x - 60 * s_, y - (440 if k == "warrior" else 180) * s_, x + 150 * s_, y + 4))
            elif k in ("line", "arrow"):   # the stroke itself (+ the arrow head), not the box around it
                x1, y1, x2, y2 = op[1:5]; out.append(("seg", [(x1, y1), (x2, y2)], 14))
            elif k == "circle":   # an outline: text fully inside it (a label in a pie) does not touch the stroke
                x, y, r = op[1:4]; out.append(("ring", x, y, r))
            elif k == "under":
                x1, x2, y = op[1:4]; out.append((x1, y - 8, x2, y + 10))
            elif k == "cross":
                x, y, s_ = op[1:4]; out.append((x - s_, y - s_, x + s_, y + s_))
            elif k == "dbl":
                x, y1, y2 = op[1:4]; out.append((x - 24, min(y1, y2), x + 24, max(y1, y2)))
            elif k == "path":   # an outline: a label inside a frame or beside a zigzag is fine, a stroke through it is not
                pts = _path_points(op[1])
                if "Z" in op[1] or "z" in op[1]: pts = pts + pts[:1]
                if len(pts) > 1: out.append(("seg", pts, 6))
            elif k == "text":
                x, y, t_ = op[1:4]; sz = op[4] if len(op) > 4 else 34; w_ = len(str(t_)) * sz * .9
                out.append((x - w_ / 2, y - sz * .8, x + w_ / 2, y + sz * .3))
            elif k == "gun":
                x, y, s_ = op[1:4]; out.append((x - 64 * s_, y, x + 64 * s_, y + 36 * s_))
        except (TypeError, ValueError):
            pass
    return out

def build(c, cd, A):
    m, r2, esc = A.m, A.r2, A.esc
    a, b = m(cd["t0"]), m(cd["t1"])
    md = A.mode_at(a + 0.01)
    top, bot = cd.get("region", (getattr(A, "ZONES", {}) or {}).get(md) or REG.get(md, REG["GFX"]))   # v2.7.1: the layout's own zone
    cy = (top + bot) / 2
    sid = c.uid("stg")
    L = lambda t: r2(c.L(m(t)))
    layers = cd["layers"]
    byid = {l["id"]: l for l in layers if "id" in l}
    geo = {}                    # id -> (x, y, w, h, z) in frame px
    parts = []
    art_boxes = []
    clash = {l["id"] for l in cd.get("layers", [])} & {"w", "dr"}   # the stage's own wrapper ids: a move on one of these moves the whole scene
    if clash: raise SystemExit(f"!! stage @{cd['t0']}: layer id {sorted(clash)} is reserved -- rename it")
    # ---- ground: deepest layer, scaled so it still covers the region at its depth
    g = cd.get("ground", "glow")
    if g.startswith("photo:"):
        name = g[6:]
        fill = A.blurred_fill(name, os.path.join(A.MEDIA_DIR, name + ".jpg"))
        k = (P + 900) / P
        parts.append(f'<div class="stg-l" style="left:540px;top:{cy:.0f}px;transform:translate(-50%,-50%) translateZ(-900px) scale({k * 1.15:.3f})">'
                     f'<div class="stg-gp" style="background-image:url({fill});width:1080px;height:{bot - top + 400}px"></div></div>')
    if g != "none":
        parts.append(f'<div class="stg-l" style="left:540px;top:{cy:.0f}px;transform:translate(-50%,-50%) translateZ(-500px)">'
                     f'<div class="stg-glow" style="width:1300px;height:{(bot - top) * 1.4:.0f}px"></div></div>')
    js = c.js
    T0 = {}; fixed = []
    for i, l in enumerate(layers):
        lid = l.get("id") or f"_{i}"; l["id"] = lid
        z = l.get("z", 0); x, y = l.get("x", 540), l.get("y", cy)
        el = f"{sid}-{lid}"
        inner, w, h = "", l.get("w", 600), l.get("h")
        if "cut" in l:
            fp = cutout(A, l["cut"], l.get("k", 0)); iw, ih = _img_size(fp)
            h = w * ih / iw
            rel = os.path.relpath(fp, A.HF)
            filt = "grayscale(1) contrast(1.08) brightness(.92)" if l.get("mono") else "saturate(.92) contrast(1.04)"
            if l.get("sticker"):   # die-cut sticker: a white edge hugging the object's own outline
                o_ = l.get("edge", 6)
                filt += "".join(f" drop-shadow({dx}px {dy}px 0 #F4F2EC)" for dx, dy in ((o_, 0), (-o_, 0), (0, o_), (0, -o_)))
            inner = (f'<i class="stg-shadow" style="width:{w * .78:.0f}px;left:{w * .11:.0f}px;top:{h - 26:.0f}px"></i>'
                     + (f'<i class="stg-light" style="width:{w * 1.5:.0f}px;height:{h * 1.4:.0f}px;left:{-w * .25:.0f}px;top:{-h * .2:.0f}px"></i>' if l.get("light", True) else "")
                     + f'<img class="stg-cut" src="{rel}" style="width:{w}px;height:{h:.0f}px;filter:{filt} drop-shadow(0 24px 30px rgba(0,0,0,.55))" alt="">'
                     + (f'<i id="{el}-sh" class="stg-shine" style="width:{w}px;height:{h:.0f}px;-webkit-mask-image:url({rel});mask-image:url({rel})"></i>' if "shine" in l else ""))
        elif "art" in l:   # v2.9: a generated, cut-out subject (art_assets.py); transparent, so it sits on the channel's own ground
            fp = os.path.join(A.HF, "assets", "art", l["art"] + ".png")
            if not os.path.exists(fp): raise SystemExit(f"!! stage: no art asset {l['art']} -- run art_assets.py cut first")
            idx_ = os.path.join(A.HF, "assets", "art", "INDEX.json")
            if not os.path.exists(idx_) or l["art"].split("__")[0] not in __import__("json").load(open(idx_, encoding="utf-8")):
                raise SystemExit(f"!! stage: art asset {l['art']} has not passed review -- run art_assets.py cut --approve after looking at art/_cut_review.jpg")
            iw, ih = _img_size(fp)
            if l.get("h") and "w" not in l: h = l["h"]; w = h * iw / ih
            elif not l.get("h"): h = w * ih / iw                  # both given: the asset is drawn at that size (a coin lying flat)
            inner = f'<img class="stg-art" src="assets/art/{l["art"]}.png" style="display:block;width:{w:.1f}px;height:{h:.1f}px;opacity:{l.get("o", 1)}" alt="">'
            art_boxes.append((l["id"], l["art"].split("__")[0], l["x"] - w / 2, l["y"] - h / 2, l["x"] + w / 2, l["y"] + h / 2, l))
            if md != "GFX" and m(l["t"]) - a < 0.55:   # the layout morph takes 0.62 s: nothing arrives over the full-screen presenter
                print(f"!! stage @{cd['t0']}: art '{l['art']}' lands {m(l['t']) - a:.2f}s after the layout change -- wait until it has settled (>= 0.6 s)")
        elif "photo" in l:
            h = h or w * 0.7
            pos = l.get("pos", "50% 50%")
            src = A.mono_full(l["photo"]) if l.get("mono") else f"assets/media/{l['photo']}.jpg"
            fr = l.get("frame", "print")      # print | gilt | card3d | polaroid | torn | plain
            cr = A.media_credit(l["photo"])
            crh = f'<span class="stg-cr">{esc(cr.replace("图：", ""))}</span>' if cr and l.get("credit", True) else ""
            img = f'<div class="stg-pi"><img id="{el}-img" src="{src}" style="object-position:{pos}" alt=""><i id="{el}-sh" class="stg-shine"></i></div>'
            if fr == "gilt":   # an artwork: carved gold frame, a picture light above it, a museum plaque below
                pl = l.get("plaque")
                inner = (f'<i class="stg-spot" style="width:{w * 1.6:.0f}px;height:{h * 1.5:.0f}px;left:{-w * .3:.0f}px;top:{-h * .42:.0f}px"></i>'
                         f'<div class="stg-ph gilt" style="width:{w}px;height:{h:.0f}px;transform:rotate({l.get("tilt", 0)}deg)">{img}</div>'
                         + (f'<div class="stg-plq"><b>{esc(pl[0])}</b>' + (f'<span>{esc(pl[1])}</span>' if len(pl) > 1 else "") + '</div>' if pl else "") + crh)
            elif fr == "polaroid":
                inner = (f'<div class="stg-ph polaroid" style="width:{w}px;transform:rotate({l.get("tilt", -3)}deg)"><i class="tape"></i>'
                         f'<div style="height:{h:.0f}px;position:relative">{img}</div><div class="pcap">{esc(l.get("caption", ""))}</div></div>' + crh)
            else:
                inner = (f'<div class="stg-ph {fr}" style="width:{w}px;height:{h:.0f}px;transform:rotate({l.get("tilt", 0)}deg)">{img}</div>' + crh)
            if fr == "card3d":   # a thick printed card turning slowly in space, light gliding over it
                d_ = 4.5; n_ = max(0, int((b - m(l["t"]) - 1) / d_))
                js.append(f"tl.fromTo('#{el} .stg-ph',{{rotationY:-14,rotationX:6,transformPerspective:1200}},{{rotationY:12,rotationX:-4,duration:{d_},ease:'sine.inOut',repeat:{n_},yoyo:true}},{r2(L(l['t']) + .3)});")
            for dt, px, py, zz in l.get("detail", []):   # push into a detail of the picture (e.g. the brushwork)
                js.append(f"tl.to('#{el}-img',{{scale:{zz},transformOrigin:'{px}% {py}%',duration:1.6,ease:'power2.inOut'}},{L(dt)});")
        elif "coin" in l:   # a logo / currency / emblem as a metal coin that flips in and keeps turning a little
            r = l.get("r", 110); w = h = 2 * r
            src = l["coin"]; face = f'<img src="assets/media/{src}.jpg" alt="">' if os.path.exists(os.path.join(A.MEDIA_DIR, src + ".jpg")) else f'<b>{esc(src)}</b>'
            inner = (f'<div id="{el}-c" class="stg-coin" style="width:{2 * r}px;height:{2 * r}px"><div class="cf">{face}</div><i class="cgl"></i></div>'
                     + (f'<div class="stg-bl"><b>{esc(l["label"][0])}</b>' + (f'<span>{esc(l["label"][1])}</span>' if len(l["label"]) > 1 else "") + '</div>' if l.get("label") else ""))
            js.append(f"tl.fromTo('#{el}-c',{{rotationY:-540,transformPerspective:1000}},{{rotationY:0,duration:1.3,ease:'power3.out'}},{L(l['t'])});")
            d_ = 3.2; n_ = max(0, int((b - m(l["t"]) - 1.6) / d_))
            if n_: js.append(f"tl.to('#{el}-c',{{rotationY:22,duration:{d_},ease:'sine.inOut',repeat:{n_},yoyo:true}},{r2(L(l['t']) + 1.35)});")
        elif "flag" in l:   # a flag (or banner, poster) waving: vertical strips riding one travelling sine
            w = l.get("w", 480); h = l.get("h", w * 2 / 3); n = 24; sw = w / n
            src = f"assets/media/{l['flag']}.jpg"
            strips = "".join(f'<i class="fs" style="left:{k * sw:.1f}px;width:{sw + .6:.1f}px;height:{h:.0f}px;background-image:url({src});'
                             f'background-size:{w}px {h:.0f}px;background-position:{-k * sw:.1f}px 0"></i>' for k in range(n))
            inner = f'<div id="{el}-fl" class="stg-flag" style="width:{w}px;height:{h:.0f}px">{strips}<i class="fshade"></i></div>'
            dur_ = max(1.0, b - m(l["t"])); per = 1.6
            js.append(f"(function(){{const s=document.querySelectorAll('#{el}-fl .fs');s.forEach((e,k)=>{{tl.fromTo(e,{{y:-7*Math.sin(k*.5)}},{{y:7*Math.sin(k*.5+Math.PI),duration:{per / 2},ease:'sine.inOut',repeat:{int(dur_ / (per / 2))},yoyo:true,delay:0}},{r2(L(l['t']) + 0.0)}+k*0.035);}});}})();")
        elif "bubble" in l:
            r = l.get("r", 90); w = h = 2 * r
            src = l["bubble"]
            if os.path.exists(os.path.join(A.MEDIA_DIR, src + ".jpg")):
                face = f'<img src="assets/media/{src}.jpg" style="object-position:{l.get("pos", "50% 40%")}" alt="">'
            else:
                face = f'<b>{esc(src)}</b>'
            if l.get("grey"):
                face = face.replace('<b>', '<b style="color:rgba(245,245,247,.38)">').replace('<img ', '<img style="filter:grayscale(1) brightness(.45)" ')
            lab = l.get("label")
            inner = (f'<div class="stg-bub{" grey" if l.get("grey") else ""}" style="width:{2 * r}px;height:{2 * r}px"><div id="{el}-f" class="stg-bf">{face}</div><i class="stg-gl"></i></div>'
                     + (f'<div class="stg-bl"><b>{esc(lab[0])}</b>' + (f'<span>{esc(lab[1])}</span>' if len(lab) > 1 else "") + '</div>' if lab else ""))
            if "fill_t" in l:   # grey placeholder until it is named (benchmark: unrevealed bubbles are grey)
                js.append(f"tl.fromTo('#{el}-f',{{filter:'grayscale(1) brightness(.45)'}},{{filter:'grayscale(0) brightness(1)',duration:.6,ease:'power2.out'}},{L(l['fill_t'])});")
                A.sfx(m(l["fill_t"]), "pop", 0.2)
        elif "text" in l:
            st = l.get("style", "title")
            size = l.get("size", {"title": 76, "metal": 92, "tag": 34, "label": 30, "note": 40}[st])
            w = l.get("w", 780)
            body = A.rich_kw(c, l["text"], l["t"]) if st in ("title", "note") else A.rich(l["text"])
            if st in ("title", "metal"):
                A.screen_text(m(l["t"]), b, l["text"])
            inner = f'<div class="stg-t {st}" style="font-size:{size}px;width:{w}px">{body}</div>'
            h = size * 1.3
            lim = A.CAP_TOP.get(md, 1330) - 100 - h / 2   # v2.7: headline and caption never crowd each other
            if st in ("title", "metal", "note") and y > lim:
                print(f"   stage text '{l['text']}' moved up {y - lim:.0f}px to clear the caption by 100px")
                y = lim
            if not (150 <= x - w / 2 and x + w / 2 <= 930) and st in ("title", "metal", "note") and w > 0:
                print(f"!! stage text '{l['text']}' box x {x - w / 2:.0f}..{x + w / 2:.0f} leaves the safe area 150..930")
        elif "num" in l:
            w = l.get("w", 760); h = 220
            inner = (f'<div class="stg-num">' + (f'<div class="stg-nl">{esc(l.get("label", ""))}</div>' if l.get("label") else "")
                     + f'<div class="stg-nv"><span id="{el}-v">0</span><em>{esc(l.get("unit", ""))}</em></div></div>')
            v = float(str(l["num"]).replace(",", "")); comma = "," in str(l["num"]) or v >= 10000
            fmt = "Math.round(o.v).toLocaleString('en-US')" if comma else "Math.round(o.v)"
            js.append(f"(function(){{const el=document.getElementById('{el}-v');const o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{v},duration:1.1,ease:'expo.out',onUpdate:()=>{{el.textContent={fmt};}}}},{r2(L(l['t']) + .15)});}})();")
            A.sfx(m(l["t"]) + 1.0, "ping", 0.26)
        elif "icon" in l:   # a licensed silhouette in the channel's material (icons.py)
            import icons
            vw, vh, body = icons.icon(l["icon"]); h = w * vh / vw
            ICON_USED.add(l["icon"])
            tone = l.get("tone", "light")    # light | gold | dim
            gid = f"{el}-g"
            stops = {"light": ("#FBFAF6", "#D9D6CF", "#9E9B94"), "gold": ("#FFE7B0", "#F0B44C", "#A8731A"), "dim": ("#5E5E64", "#47474C", "#333337")}[tone]
            glow = {"light": "rgba(255,244,222,.22)", "gold": "rgba(255,200,110,.35)", "dim": "rgba(0,0,0,0)"}[tone]
            flip = ' transform="scale(-1,1)" transform-origin="center"' if l.get("flip") else ""
            inner = ((f'<i class="stg-shadow" style="width:{w * .8:.0f}px;left:{w * .1:.0f}px;top:{h - 20:.0f}px"></i>' if l.get("floor", True) else "")
                     + f'<svg class="stg-ic" viewBox="0 0 {vw} {vh}" width="{w}" height="{h:.0f}" style="filter:drop-shadow(0 0 22px {glow}) drop-shadow(0 18px 24px rgba(0,0,0,.55))">'
                     f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{stops[0]}"/><stop offset=".55" stop-color="{stops[1]}"/>'
                     f'<stop offset="1" stop-color="{stops[2]}"/></linearGradient></defs><g fill="url(#{gid})" color="url(#{gid})"{flip}>{body.replace("currentColor", f"url(#{gid})")}</g></svg>')
        elif "ring" in l:   # a clean drawn circle (scope, reach, orbit); draws on, can stall part-way
            r = l["ring"]; w = h = 2 * r + 20
            col = l.get("col", "rgba(245,245,247,.75)"); sw = l.get("sw", 3)
            dash = f'stroke-dasharray="1" ' if not l.get("dots") else ""
            inner = (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="overflow:visible"><circle id="{el}-c" cx="{r + 10}" cy="{r + 10}" r="{r}" fill="{l.get("fill", "none")}" '
                     f'stroke="{col}" stroke-width="{sw}" pathLength="1" {dash}stroke-dashoffset="0" style="transform-origin:{r + 10}px {r + 10}px;transform:rotate({l.get("start", -90)}deg)"/></svg>')
            share = l.get("stall", 1.0)
            js.append(f"tl.fromTo('#{el}-c',{{strokeDashoffset:1}},{{strokeDashoffset:{1 - share:.2f},duration:{l.get('dur', .9)},ease:'power2.out'}},{L(l['t'])});")
            if share < 1: js.append(f"tl.to('#{el}-c',{{opacity:.35,duration:.8}},{r2(L(l['t']) + l.get('dur', .9))});")
            if os.path.exists(os.path.join(A.HF, "assets", "sfx", "pen-circle.mp3")): A.sfx(m(l["t"]), "pen-circle", 0.5)
        elif "chalk" in l:
            inner = _chalk(A, c, el, l, geo, L)
            w, h = 1080, 1920; x, y = 540, 960
        geo[lid] = (x, y, w, h or 0, z)
        T0[lid] = l.get("t", cd["t0"])
        # v2.13: a drawing appears the way it is drawn -- a soft-edged reveal that sweeps across it (sketch) or up it, course by course (build)
        rv = {"sketch": "115deg", "build": "0deg"}.get(l.get("enter", ""))
        mask = (f'--rv:140%;-webkit-mask-image:linear-gradient({rv},#000 calc(var(--rv) - 16%),rgba(0,0,0,.35) var(--rv),transparent calc(var(--rv) + 6%));'
                f'mask-image:linear-gradient({rv},#000 calc(var(--rv) - 16%),rgba(0,0,0,.35) var(--rv),transparent calc(var(--rv) + 6%))') if rv else ""
        layer_html = (f'<div class="stg-l" style="left:{x}px;top:{y}px;transform:translate(-50%,-50%) translateZ({z}px)">'
                      f'<div id="{el}-d" class="stg-d"><div id="{el}" class="stg-i" style="{mask}">{inner}</div></div></div>')
        if "text" in l and not l.get("world"):   # words stay in screen space: the camera never drags or scales them
            fixed.append(layer_html.replace(f"translateZ({z}px)", "translateZ(0px)"))
        else:
            parts.append(layer_html)
        if "shine" in l:   # one light sweep over the material when it matters (metal, glass, gloss paper)
            js.append(f"tl.fromTo('#{el}-sh',{{xPercent:-120,opacity:1}},{{xPercent:120,opacity:1,duration:1.0,ease:'power2.inOut'}},{L(l['shine'])});")
        if "grow" in l and "chalk" not in l:   # spreads out from its own centre (a ripple, a reach widening)
            js.append(f"tl.fromTo('#{el}',{{scale:{l.get('from', .4)}}},{{scale:1,duration:{l.get('grow_dur', 1.1)},ease:'power3.out',immediateRender:false}},{L(l['grow'])});")
        if "chalk" not in l and "ring" not in l:
            enter = l.get("enter", {"cut": "rise", "photo": "drop", "bubble": "pop", "coin": "fade", "flag": "rise", "icon": "rise"}.get(next((k for k in ("cut", "photo", "bubble", "coin", "flag", "icon") if k in l), ""), "fade"))
            js.append(f"tl.fromTo('#{el}',{_ENTER[enter]},{L(l['t'])});")
            if enter in ("sketch", "build") and os.path.exists(os.path.join(A.HF, "assets", "sfx", "chalk.mp3")):   # only with the soft pack (sfx_pack.mjs)
                A.sfx(m(l["t"]), "chalk", 0.6)
            if "cut" in l or "photo" in l:
                A.sfx(m(l["t"]), "whoosh", 0.12, 0.05)
            elif "bubble" in l:
                A.sfx(m(l["t"]), "pop", 0.22)
            if ("cut" in l or "bubble" in l or "art" in l) and l.get("float", True):   # alive while it holds: a slow float (on the inner wrapper, so it adds to any moves)
                d_ = 2.8; n_ = max(0, int((b - m(l["t"]) - 1.0) / d_))
                if n_: js.append(f"tl.to('#{el}-d',{{y:-9,duration:{d_},ease:'sine.inOut',repeat:{n_},yoyo:true}},{r2(L(l['t']) + .9)});")
    # ---- actions and exits
    for t, lid, mv in cd.get("moves", []):
        kv = []
        for k_, v in mv.items():
            if k_ in ("dur", "ease"): continue
            kv.append({"rot": f"rotation:{v}", "s": f"scale:{v}", "o": f"opacity:{v}", "x": f"x:{v}", "y": f"y:{v}"}.get(k_, f"{k_}:{v}"))
        js.append(f"tl.to('#{sid}-{lid.replace(':', '-')}',{{{','.join(kv)},duration:{mv.get('dur', .8)},ease:'{mv.get('ease', 'power2.inOut')}'}},{L(t)});")   # "kid:0-gun" = a part inside a drawing
    for t, lid in cd.get("out", []):
        js.append(f"tl.to('#{sid}-{lid}',{{opacity:0,scale:.92,filter:'blur(10px)',duration:.5,ease:'power2.in'}},{L(t)});")
    # ---- camera: dolly + pan in depth; depth of field follows the focus
    ox = 540
    cams = cd.get("cam") or []
    keys = []
    for t, f, *zoom in cams:
        zf = zoom[0] if zoom else 1.0
        if isinstance(f, dict):
            fx, fy, fz, zf = f.get("x", 540), f.get("y", cy), f.get("z", 0), f.get("zoom", zf)
        else:
            fx, fy, _, _, fz = geo[f]
        keys.append((t, ox - fx, cy - fy, -fz + P * (1 - 1 / zf), fz))
    wid = f"{sid}-w"
    first = keys[0] if keys else (cd["t0"], 0, 0, 0, 0)
    js.append(f"tl.set('#{wid}',{{x:{first[1]:.0f},y:{first[2]:.0f},z:{first[3]:.0f}}},{L(cd['t0'])});")
    _dof(js, sid, layers, geo, first[4], L(cd["t0"]), 0.01)
    for i, (t, x_, y_, z_, fz) in enumerate(keys):
        if i == 0: continue
        js.append(f"tl.to('#{wid}',{{x:{x_:.0f},y:{y_:.0f},z:{z_:.0f},duration:1.1,ease:'power3.inOut'}},{L(t)});")
        _dof(js, sid, layers, geo, fz, L(t), 0.9)
        A.sfx(m(t), "whoosh", 0.08, 0.05)
    # v2.7: words never sit on top of a drawing (the user: "下面红色的字和图画重在一起了"). Check every text box against
    # every other layer's box as the final camera frames it; report overlaps so the scene is re-laid, not shipped.
    fx_, fy_, fz_ = (keys[-1][1], keys[-1][2], keys[-1][3]) if keys else (0, 0, 0)
    def proj(x, y, z, w, h):
        k = P / max(1, P - (z + fz_)); ox_, oy_ = 540, cy
        return ((x + fx_ - ox_) * k + ox_ - w * k / 2, (y + fy_ - oy_) * k + oy_ - h * k / 2, w * k, h * k)
    for l in layers:
        if "text" not in l: continue
        tx, ty, tw, th, _ = geo[l["id"]]
        tb = (tx - tw / 2, ty - th / 2, tw, th)
        gone = {oid: t for t, oid in cd.get("out", [])}
        for o in layers:
            if o is l or "text" in o or o.get("behind_text"): continue
            if o["id"] in gone and gone[o["id"]] <= l.get("t", cd["t0"]) + 0.3: continue   # already leaving when the text lands
            if l["id"] in gone and gone[l["id"]] <= o.get("t", cd["t0"]): continue          # the text leaves before it arrives
            if "chalk" in o:   # v2.8.1: drawings count too (one box per stroke group)
                oz = geo[o["id"]][4]
                for bx_ in chalk_boxes(o):
                    if bx_[0] == "seg":   # polyline: hit when any stroke segment passes through the text box
                        _, pts_, pad_ = bx_
                        PP = [proj(px, py, oz, 0, 0)[:2] for px, py in pts_]
                        R_ = (tb[0] + 8 - pad_, tb[1] + 8 - pad_, tb[0] + tb[2] - 8 + pad_, tb[1] + tb[3] - 8 + pad_)
                        hit = any(_seg_hits(PP[i], PP[i + 1], R_) for i in range(len(PP) - 1))
                        xs_, ys_ = [p[0] for p in pts_], [p[1] for p in pts_]
                        x0, y0, x1, y1 = min(xs_), min(ys_), max(xs_), max(ys_)
                    elif bx_[0] == "ring":   # outline only: overlap when the text box crosses the circle's stroke
                        _, cx_, cy_, r_ = bx_
                        bx, by, bw, bh = proj(cx_, cy_, oz, 2 * r_, 2 * r_); R = bw / 2; ccx, ccy = bx + R, by + R
                        x0_, y0_, x1_, y1_ = tb[0] + 8, tb[1] + 8, tb[0] + tb[2] - 8, tb[1] + tb[3] - 8
                        far = max(((xx - ccx) ** 2 + (yy - ccy) ** 2) ** .5 for xx in (x0_, x1_) for yy in (y0_, y1_))
                        nx, ny = min(max(ccx, x0_), x1_), min(max(ccy, y0_), y1_)
                        near = ((nx - ccx) ** 2 + (ny - ccy) ** 2) ** .5
                        hit = near < R + 4 and far > R - 4
                        x0, y0, x1, y1 = cx_ - r_, cy_ - r_, cx_ + r_, cy_ + r_
                    else:
                        x0, y0, x1, y1 = bx_
                        bx, by, bw, bh = proj((x0 + x1) / 2, (y0 + y1) / 2, oz, x1 - x0, y1 - y0)
                        hit = bx < tb[0] + tb[2] - 8 and tb[0] + 8 < bx + bw and by < tb[1] + tb[3] - 8 and tb[1] + 8 < by + bh
                    if hit:
                        print(f"!! stage @{cd['t0']}: text '{l['text']}' overlaps a drawing in '{o['id']}' "
                              f"({x0:.0f},{y0:.0f})-({x1:.0f},{y1:.0f}) -- move one of them")
                        break
                continue
            ox, oy, ow, oh, oz = geo[o["id"]]
            if not oh: continue
            bx, by, bw, bh = proj(ox, oy, oz, ow, oh)
            if "art" in o and l.get("style", "title") in ("title", "metal"):   # v2.9: a headline keeps 36 px from an art subject
                gy = max(by - (tb[1] + tb[3]), tb[1] - (by + bh)); gx = max(bx - (tb[0] + tb[2]), tb[0] - (bx + bw))
                if max(gx, gy) < 36: print(f"!! stage @{cd['t0']}: headline '{l['text']}' is only {max(gx, gy):.0f}px from art '{o['id']}' (needs 36) -- give it air")
            if "ring" in o and o.get("stall", 1) <= .55 and o.get("start", -90) == 180: bh *= .5   # only its upper half is drawn
            if bx < tb[0] + tb[2] - 8 and tb[0] + 8 < bx + bw and by < tb[1] + tb[3] - 8 and tb[1] + 8 < by + bh:
                print(f"!! stage @{cd['t0']}: text '{l['text']}' overlaps '{o['id']}' -- move one of them")
    # v2.10: pictures do not pile on each other (the user: "所有素材都叠到一起了"). A designed contact says on="<layer>"; parts of one object are exempt.
    gone_ = {oid: t_ for t_, oid in cd.get("out", [])}
    for i_, A1 in enumerate(art_boxes):
        for A2 in art_boxes[i_ + 1:]:
            if A1[1] == A2[1] or A1[6].get("on") or A2[6].get("on"): continue
            if gone_.get(A1[0], 1e9) <= A2[6]["t"] or gone_.get(A2[0], 1e9) <= A1[6]["t"]: continue
            ix, iy = min(A1[4], A2[4]) - max(A1[2], A2[2]), min(A1[5], A2[5]) - max(A1[3], A2[3])
            if ix > 0 and iy > 0 and ix * iy > .12 * min((A1[4] - A1[2]) * (A1[5] - A1[3]), (A2[4] - A2[2]) * (A2[5] - A2[3])):
                print(f"!! stage @{cd['t0']}: pictures '{A1[0]}' and '{A2[0]}' pile on each other -- separate them, or mark a designed contact with on=")
    # v2.10: a generated picture acts out the sentence; holding still under a float is not enough once a scene runs past 5 s
    if art_boxes and b - a > 5 and not cd.get("moves"):
        print(f"!! stage @{cd['t0']}: {r2(b - a)} s of pictures with no action -- give the subject a move on the words")
    # slow drift between camera moves keeps the scene breathing (never a frozen frame)
    seg = [(keys[i][0], keys[i + 1][0] if i + 1 < len(keys) else cd["t1"]) for i in range(len(keys))] or [(cd["t0"], cd["t1"])]
    for s0, s1 in seg:
        d = m(s1) - m(s0) - (1.2 if s0 != cd["t0"] or keys else 0)
        if d > 1.5:
            js.append(f"tl.to('#{sid}-dr',{{z:'+=34',x:'+=6',duration:{r2(d)},ease:'sine.inOut'}},{r2(L(s0) + (1.15 if keys and s0 != keys[0][0] else 0))});")
    mask = "" if md == "GFX" else (f"-webkit-mask-image:linear-gradient(180deg,transparent {top - 40}px,#000 {top + 30}px,#000 {bot - 30}px,transparent {bot + 40}px);"
                                    f"mask-image:linear-gradient(180deg,transparent {top - 40}px,#000 {top + 30}px,#000 {bot - 30}px,transparent {bot + 40}px);")
    c.html.append(f'<div id="{sid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b - a)}" data-track-index="6">'
                  f'<div class="stg" style="perspective-origin:540px {cy:.0f}px;{mask}"><div id="{sid}-dr" class="stg-dr" style="transform-origin:540px {cy:.0f}px">'
                  f'<div id="{wid}" class="stg-w">{"".join(parts)}</div></div>{"".join(fixed)}</div></div>')
    js.append(f"tl.fromTo('#{sid}',{{opacity:0}},{{opacity:1,duration:.25,ease:'power1.out'}},{c.L(a)});")
    # exit on the clip itself: opacity / filter on a preserve-3d element would flatten the scene mid-fade
    js.append(f"tl.to('#{sid}',{{opacity:0,scale:.96,filter:'blur(10px)',duration:.4,ease:'power2.in'}},{r2(c.L(b) - .42)});")
    return sid

_ENTER = {
    "rise": "{opacity:0,y:70,scale:.94,filter:'blur(14px)'},{opacity:1,y:0,scale:1,filter:'blur(0px)',duration:.9,ease:'springSoft'}",
    "drop": "{opacity:0,y:-90,rotation:-4,filter:'blur(10px)'},{opacity:1,y:0,rotation:0,filter:'blur(0px)',duration:.85,ease:'springSoft'}",
    "pop":  "{opacity:0,scale:.55,filter:'blur(8px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.7,ease:'springPunch'}",
    "sketch": "{'--rv':'-30%',opacity:1},{'--rv':'140%',duration:1.3,ease:'power1.inOut'}",   # v2.13: drawn on, sweeping across
    "build": "{'--rv':'-30%',opacity:1},{'--rv':'140%',duration:1.7,ease:'none'}",            # v2.13: built up from the bottom, steadily
    "settle": "{opacity:0,y:-34,filter:'blur(6px)'},{opacity:1,y:0,filter:'blur(0px)',duration:.6,ease:'springSoft'}",   # v2.9: a short landing that never reaches the words above
    "fade": "{opacity:0,y:18,filter:'blur(10px)'},{opacity:1,y:0,filter:'blur(0px)',duration:.7,ease:'power2.out'}",
    "left": "{opacity:0,x:-160,filter:'blur(12px)'},{opacity:1,x:0,filter:'blur(0px)',duration:.9,ease:'springSoft'}",
    "right": "{opacity:0,x:160,filter:'blur(12px)'},{opacity:1,x:0,filter:'blur(0px)',duration:.9,ease:'springSoft'}",
    "flip": "{opacity:0,rotationY:70,transformPerspective:1400,filter:'blur(6px)'},{opacity:1,rotationY:0,filter:'blur(0px)',duration:1.0,ease:'springSoft'}",
}

def _dof(js, sid, layers, geo, fz, t, dur):
    for l in layers:
        if "chalk" in l or "text" in l or "num" in l: continue   # readable text is never defocused (clarity first)
        dz = abs(geo[l["id"]][4] - fz)
        blur, op = min(12, dz * 0.022), 1 - min(.45, dz * 0.0007)
        js.append(f"tl.to('#{sid}-{l['id']}-d',{{filter:'blur({blur:.1f}px)',opacity:{op:.2f},duration:{dur},ease:'power2.inOut'}},{t});")

def _chalk(A, c, el, l, geo, L):
    """chalk drawn over the scene in frame coordinates: one svg (1080 x 1920) on the layer's depth.
    ops (each may end with a dict: t=<source s>, dash=True, stall=0.55 (draw only that share, then fade), col=...):
      ("ring", id|(x,y,w,h)[, pad])  ("circle", x, y, r)  ("arrow", x1, y1, x2, y2)  ("dbl", x, y1, y2)  ("line", x1, y1, x2, y2)
      ("under", x1, x2, y)  ("cross", x, y, s)  ("path", d)  ("text", x, y, s[, size])  ("person", x, y, s[, pose])  ("gun", x, y, s[, flip])
    The whole layer can grow out from a point (grow=t, origin=(x, y)) -- e.g. a ripple spreading -- and take moves."""
    import math
    from chalk import Sketch, draw, WHITE, GOLD, GREY
    S = Sketch(el, 1080, 1920, 61)
    t0 = L(l["t"]); gap = l.get("gap", .45)
    plan = []
    for k, op in enumerate(l["chalk"]):
        o = op[-1] if isinstance(op[-1], dict) else {}
        op = op[:-1] if o else op
        g = f"{el}-{k}"; kind = op[0]
        col = o.get("col", GOLD if l.get("gold", True) else WHITE)
        e = dict(stroke=col, strokeWidth=o.get("w", 4.4))
        if o.get("dash"): e.update(strokeLineDash=[14, 12])
        snd = "chalk"
        if kind == "ring":
            tgt = op[1]
            x, y, w, h, _ = geo[tgt] if isinstance(tgt, str) else (*tgt, 0)
            pad = op[2] if len(op) > 2 else 26
            S.ellipse(g, x, y, w + pad * 2, (h or w * .5) + pad * 2, **dict(e, strokeWidth=4.6, roughness=1.6)); snd = "pen-circle"
        elif kind == "circle":
            x, y, r = op[1:4]; S.circle(g, x, y, 2 * r, **dict(e, roughness=1.1)); snd = "pen-circle"
        elif kind == "arrow":
            x1, y1, x2, y2 = op[1:5]
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - abs(x2 - x1) * .12
            S.curve(g, [(x1, y1), (mx, my), (x2, y2)], **e)
            ang = math.atan2(y2 - my, x2 - mx)
            for s_ in (-1, 1):
                a_ = ang + math.pi + s_ * .45
                S.line(g, x2, y2, x2 + 30 * math.cos(a_), y2 + 30 * math.sin(a_), **e)
        elif kind == "dbl":   # a measuring bracket: double-headed vertical arrow with end ticks
            x, y1, y2 = op[1:4]
            S.line(g, x, y1, x, y2, **e)
            for yy, d in ((y1, 1), (y2, -1)):
                S.line(g, x - 22, yy, x + 22, yy, **e)
                S.line(g, x, yy, x - 14, yy + 22 * d, **e); S.line(g, x, yy, x + 14, yy + 22 * d, **e)
        elif kind == "line":
            S.line(g, *op[1:5], **e)
        elif kind == "under":
            x1, x2, y = op[1:4]
            S.curve(g, [(x1, y), ((x1 + x2) / 2, y + 5), (x2, y - 3)], **dict(e, strokeWidth=5, roughness=1.2))
        elif kind == "cross":
            x, y, s_ = op[1:4]
            S.line(g, x - s_, y - s_, x + s_, y + s_, stroke="#FF6B4A", strokeWidth=6); S.line(g, x + s_, y - s_, x - s_, y + s_, stroke="#FF6B4A", strokeWidth=6)
        elif kind == "path":
            S.path(g, op[1], **e)
        elif kind == "person":
            x, y, s_ = op[1:4]; S.person(g, x, y, s_, op[4] if len(op) > 4 else "stand", col=o.get("col", WHITE))
        elif kind == "warrior":   # the archetypal strong man: broad armoured torso, helmet crest, cape, halberd (feet at x, y)
            x, y, s_ = op[1:4]; W_, Gd = o.get("col", WHITE), GOLD
            P = lambda px, py: f"{x + px * s_:.1f} {y + py * s_:.1f}"
            ew = dict(stroke=W_, strokeWidth=4.2 * s_ ** .5)
            S.path(g, f"M {P(-30,-150)} Q {P(-44,-80)} {P(-56,0)} M {P(30,-150)} Q {P(44,-80)} {P(54,0)}", **dict(ew, strokeWidth=15 * s_ ** .5))   # legs, wide stance
            S.path(g, f"M {P(-72,-272)} C {P(-80,-226)} {P(-54,-176)} {P(-40,-150)} L {P(40,-150)} C {P(54,-176)} {P(80,-226)} {P(72,-272)} Z",
                   **dict(ew, **Sketch.fill(W_, 10 * s_ ** .5, 1.4)))                                                                   # tapered armoured chest
            S.path(g, f"M {P(-78,-262)} Q {P(-108,-214)} {P(-102,-180)}", **dict(ew, strokeWidth=11 * s_ ** .5))                 # free arm
            S.path(g, f"M {P(-46,-196)} L {P(46,-196)} M {P(-40,-172)} L {P(40,-172)}", **dict(ew, stroke=Gd))               # armour bands
            S.ellipse(g, x - 74 * s_, y - 268 * s_, 54 * s_, 34 * s_, **dict(ew, **Sketch.fill(Gd, 5, 1.4)))                       # pauldrons
            S.ellipse(g, x + 74 * s_, y - 268 * s_, 54 * s_, 34 * s_, **dict(ew, **Sketch.fill(Gd, 5, 1.4)))
            S.path(g, f"M {P(-80,-268)} C {P(-130,-200)} {P(-120,-110)} {P(-150,-60)}", **dict(ew, stroke=GREY))               # cape
            S.ellipse(g, x, y - 304 * s_, 46 * s_, 52 * s_, **dict(ew, **Sketch.fill(W_, 5, 1.4)))                                 # head
            S.path(g, f"M {P(-26,-322)} Q {P(0,-360)} {P(26,-322)}", **dict(ew, stroke=Gd))                                        # helmet
            S.path(g, f"M {P(0,-352)} C {P(18,-392)} {P(52,-396)} {P(64,-372)}", **dict(ew, stroke=Gd, strokeWidth=6 * s_ ** .5))  # crest
            S.line(g, x + 82 * s_, y - 268 * s_, x + 112 * s_, y - 214 * s_, **dict(ew, strokeWidth=10 * s_ ** .5))               # arm
            S.line(g, x + 112 * s_, y + 6 * s_, x + 112 * s_, y - 400 * s_, **dict(ew, stroke=Gd, strokeWidth=5 * s_ ** .5))     # halberd shaft
            S.path(g, f"M {P(112,-400)} L {P(112,-440)} M {P(112,-372)} Q {P(150,-388)} {P(146,-350)} Q {P(132,-360)} {P(112,-356)}", **dict(ew, stroke=Gd))
        elif kind == "gun":   # a simple pistol silhouette, scribble-filled
            x, y, s_ = op[1:4]; f = -1 if (len(op) > 4 and op[4]) else 1
            P_ = lambda px, py: f"{x + f * px * s_:.1f} {y + py * s_:.1f}"
            d = f"M {P_(0,0)} L {P_(64,0)} L {P_(64,12)} L {P_(26,12)} L {P_(22,36)} L {P_(8,36)} L {P_(12,12)} L {P_(0,12)} Z"
            S.path(g, d, **dict(e, **Sketch.fill(col, 4, 1.4)))
        elif kind == "text":
            x, y, s_ = op[1:4]
            S.text(g, x, y, s_, size=op[4] if len(op) > 4 else 34, col=col, weight=600); snd = None
        elif kind == "figure":   # refined chalk figure; may lift an arm and take a pistol at gun_t (prop belongs to the hand)
            x, y, s_ = op[1:4]
            fc = o.get("col", WHITE)
            S.figure(g, x, y, s_, o.get("kind", "adult"), "hang", o.get("dir", 1), fc, o.get("fill", False), o.get("w", 3.2))
            if "gun_t" in o:
                ga = f"{g}-ar"
                hx, hy = S.figure(ga, x, y, s_, o.get("kind", "adult"), "hold", o.get("dir", 1), fc, False, o.get("w", 3.2))
                last = max(i for i, it in enumerate(S.items) if it[0] == ga)   # keep only the raised front arm
                S.items = [it for i, it in enumerate(S.items) if it[0] != ga or i == last]
                S.pistol(f"{g}-gun", hx, hy, s_ * o.get("gun_s", 1.0), o.get("dir", 1))
                S.attrs[ga] = 'opacity="0"'; S.attrs[f"{g}-gun"] = 'opacity="0"'
            snd = None if o.get("drop") else "chalk"
        tk = L(o["t"]) if "t" in o else r2_(t0 + k * gap)
        plan.append((g, kind, tk, o, snd))
    for g, kind, tk, o, snd in plan:
        if kind == "figure" and "gun_t" in o:   # the arm comes up and the pistol is in the hand: arm swap + quick draw
            tg = L(o["gun_t"])
            c.js.append(f"tl.set('#{g}-ar',{{opacity:1}},{tg});")
            c.js.append(f"tl.fromTo('#{g}-ar path',{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:.25,ease:'power2.out'}},{tg});")
            c.js.append(f"tl.set('#{g}-gun',{{opacity:1}},{r2_(tg + .12)});")
            c.js.append(f"tl.fromTo('#{g}-gun path',{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:.35,ease:'power2.out'}},{r2_(tg + .12)});")
            # hide the hanging front arm: it is the last path drawn for the hang pose
            c.js.append(f"tl.set('#{g} > path:last-child',{{opacity:0}},{tg});")
            A.sfx(A.m(o["gun_t"]), "pop", 0.18)
        if kind == "figure" and o.get("drop"):   # falls in and lands with a small settle (count is shown by arrivals)
            c.js.append(f"tl.fromTo('#{g}',{{y:{-o.get('fall', 300)},opacity:0}},{{y:0,opacity:1,duration:.62,ease:'bounce.out'}},{tk});")
            continue
        if kind == "text":
            c.js.append(f"tl.fromTo('#{g}',{{opacity:0,y:10}},{{opacity:1,y:0,duration:.4,ease:'power2.out'}},{tk});")
        elif o.get("stall"):   # starts to spread, stops part-way, fades: something that does not reach
            c.js.append(f"tl.fromTo('#{g} path',{{strokeDashoffset:1}},{{strokeDashoffset:{1 - o['stall']:.2f},duration:1.1,ease:'power2.out'}},{tk});")
            c.js.append(f"tl.to('#{g}',{{opacity:.28,duration:.8,ease:'power1.in'}},{r2_(tk + 1.1)});")
        else:
            draw(c.js, f"#{g}", tk, o.get("dur", .7 if kind in ("ring", "circle") else (.9 if kind == "person" else .5)))
        # v2.8.1 (audio.md: 1-2 drawing sounds per illustration): one sound per layer at most, and never two drawing
        # sounds within 0.8 s anywhere -- every stroke clicking made 27 effects a minute
        ts_ = A.m(l["t"]) + (tk - t0)
        if snd and not getattr(c, "_snd_layer", {}).get(el) and ts_ - getattr(c, "_snd_last", -9) >= 0.8 \
                and os.path.exists(os.path.join(A.HF, "assets", "sfx", snd + ".mp3")):
            A.sfx(ts_, snd, 0.6 if snd == "chalk" else 0.8)
            c._snd_layer = dict(getattr(c, "_snd_layer", {}), **{el: True}); c._snd_last = ts_
    if "grow" in l:   # the drawing spreads out from a point (ripple), in sync with the words
        ox, oy = l.get("origin", (540, 960))
        c.js.append(f"tl.fromTo('#{el}',{{scale:{l.get('from', .35)},transformOrigin:'{ox}px {oy}px'}},{{scale:1,duration:{l.get('grow_dur', 1.1)},ease:'power3.out'}},{L(l['grow'])});")
    return S.svg(cls="eb-art-svg stg-ck")

def r2_(x): return round(x, 3)

def op_shoulder(o, l, g):
    return "0 0"


RC_MASK = ('--rv:140%;-webkit-mask-image:linear-gradient(115deg,#000 calc(var(--rv) - 16%),rgba(0,0,0,.35) var(--rv),transparent calc(var(--rv) + 6%));'
           'mask-image:linear-gradient(115deg,#000 calc(var(--rv) - 16%),rgba(0,0,0,.35) var(--rv),transparent calc(var(--rv) + 6%))')

def build_recap(c, cd, A):
    """v2.8 structured memory card at the end -- the thing viewers save.
    The user, 2026-11-07: "把能力提炼成一张清晰的结构化记忆卡……让观众一眼看清核心要点，感知到这段内容值得反复回看".
    spec:
      dict(kind="recap", ch=..., t0=<source s>, t1=9999,            # 9999 = to the end of the film (incl. END_TAIL)
           kicker="AI 时代 · 稀缺能力清单",
           art=[chalk ops], art_t=<s>,                              # optional small picture of the film's central image
           items=[dict(t=<s>, key="a", name="缺口发现力", parts=[(t, "记录日常抱怨"), (t, "区分个体 / 共性需求")]), ...],
           lines=[(t, "不必和 AI 比输出答案的速度"), (t, "用这两项能力 建立你的[护城河]")],
           q=(t, "这两种能力，你先练哪一个？"))
    Rules: every word comes from what was said (distilled, never new claims); names match the chapter cards; 2-4 items,
    each "name = action + action"; it assembles on the words and then holds still for the last >= 2 s (screenshot)."""
    m, r2, esc = A.m, A.r2, A.esc
    a = m(cd["t0"]); b = A.FILM if cd.get("t1", 9999) >= 9999 else m(cd["t1"])
    rid = c.uid("rc"); L = lambda t: r2(c.L(m(t)))
    js = c.js
    W = 760
    rows = [f'<div id="{rid}-k" class="rc-k"><i></i><span>{esc(cd.get("kicker", ""))}</span><i></i></div>']
    art_svg = ""
    if cd.get("art"):
        el = f"{rid}-art"
        art_svg = _chalk(A, c, el, dict(chalk=cd["art"], t=cd.get("art_t", cd["t0"]), gold=True), {}, L)
        rows.append(f'<div class="rc-art" style="height:{cd.get("art_h", 170)}px"></div>')
    lst = []   # v2.8.1: the items are ONE block centred as a whole; inside it every marker sits in one column
    for k, it in enumerate(cd["items"]):
        iid = f"{rid}-i{k}"
        parts = it["parts"]
        # one action per line ("= …" then "+ …"): larger type, scannable, nothing squeezed onto one long line
        fs = max(32, min(38, int((W - 200) / max(1.0, max(A.glyph_w(p) for _, p in parts) + 1.4))))
        ph = "".join(f'<div class="rc-pl"><em id="{iid}-{"eq" if j == 0 else "pl" + str(j)}" class="rc-op">{"=" if j == 0 else "+"}</em>'
                     f'<span id="{iid}-p{j}" class="rc-pt">{A.rich(p)}</span></div>' for j, (_, p) in enumerate(parts))
        head_ = (f'<div class="rc-h"><span class="rc-i">{esc(it.get("key", "abcd"[k]))}</span><b class="rc-n">{A.rich_chars(it["name"])}</b></div>'
                 f'<div class="rc-p" style="font-size:{fs}px">{ph}</div>')
        ti = L(it["t"])
        if it.get("art"):
            # v2.13 (the user, 2026-11-10, on the closing checklist: "可以稍微多一点美术素材 / 整体还是有些挤 / 不够有质感"):
            # each step carries the film's own chalk drawing of it, drawn in as the step lands; picture left, words right
            arts = it["art"] if isinstance(it["art"], (list, tuple)) else [it["art"]]
            imgs = "".join(f'<img src="assets/art/{x}.png" alt="">' for x in arts)
            lst.append(f'<div id="{iid}" class="rc-it rc-row"><div id="{iid}-ic" class="rc-ic n{len(arts)}" style="{RC_MASK}">{imgs}</div>'
                       f'<div class="rc-tx">{head_}</div></div>')
            js.append(f"tl.fromTo('#{iid}-ic',{{'--rv':'-30%',opacity:1}},{{'--rv':'140%',duration:1.1,ease:'power1.inOut'}},{r2(ti - .1)});")
            if os.path.exists(os.path.join(A.HF, "assets", "sfx", "chalk.mp3")): A.sfx(m(it["t"]) - .1, "chalk", 0.45)
        else:
            lst.append(f'<div id="{iid}" class="rc-it">{head_}</div>')
        js.append(f"tl.fromTo('#{iid} .rc-i',{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.45,ease:'back.out(2)'}},{ti});")
        js.append(f"tl.fromTo('#{iid} .rc-n .c',{{opacity:0,y:18,filter:'blur(6px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.55,ease:'power2.out',stagger:.04}},{ti});")
        if not it.get("art"): A.sfx(m(it["t"]), "pop", 0.2)
        js.append(f"tl.fromTo('#{iid}-eq',{{opacity:0,x:-10}},{{opacity:1,x:0,duration:.35,ease:'power2.out'}},{L(parts[0][0])});")
        for j, (tp, _) in enumerate(parts):
            if j: js.append(f"tl.fromTo('#{iid}-pl{j}',{{opacity:0,scale:.4}},{{opacity:1,scale:1,duration:.3,ease:'back.out(2.5)'}},{r2(L(tp) - .1)});")
            js.append(f"tl.fromTo('#{iid}-p{j}',{{opacity:0,x:16,filter:'blur(6px)'}},{{opacity:1,x:0,filter:'blur(0px)',duration:.5,ease:'power2.out'}},{L(tp)});")
        A.screen_text(m(it["t"]), b, it["name"] + "".join(p for _, p in parts))
    rows.append(f'<div class="rc-list{" rc-rows" if any(it.get("art") for it in cd["items"]) else ""}">' + "".join(lst) + '</div>')
    if cd.get("lines"):
        ls = []
        for j, (tl_, s_) in enumerate(cd["lines"]):
            body, kj = A.rich_head(c, s_, tl_)
            js.extend(kj)
            ls.append(f'<div id="{rid}-l{j}" class="rc-l"><span style="white-space:nowrap">{body}</span></div>')
            js.append(f"tl.fromTo('#{rid}-l{j} .c',{{opacity:0,y:20,filter:'blur(8px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.55,ease:'power2.out',stagger:.03}},{L(tl_)});")
            A.screen_text(m(tl_), b, s_)
        rows.append('<div class="rc-ls">' + "".join(ls) + '</div>')
    if cd.get("q"):
        tq, sq = cd["q"]
        rows.append(f'<div id="{rid}-q" class="rc-q"><i></i><span>{esc(sq)}</span><i></i></div>')
        js.append(f"tl.fromTo('#{rid}-q',{{opacity:0,y:12}},{{opacity:1,y:0,duration:.6,ease:'power2.out'}},{L(tq)});")
    c.html.append(f'<div id="{rid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b - a)}" data-track-index="6">'
                  + (f'<div class="rc-artl">{art_svg}</div>' if art_svg else "")
                  + f'<div id="{rid}-c" class="rc" style="top:{cd.get("top", 330)}px">{"".join(rows)}</div></div>')
    js.append(f"tl.fromTo('#{rid}-k',{{opacity:0,y:-10}},{{opacity:1,y:0,duration:.6,ease:'power2.out'}},{c.L(a) + .1});")
    js.append(f"tl.fromTo('#{rid}',{{opacity:0}},{{opacity:1,duration:.35,ease:'power1.out'}},{c.L(a)});")
    hold = max(0.0, (b - a) - 2.2)   # a very slow settle, then perfectly still for the last 2 s (the screenshot)
    js.append(f"tl.fromTo('#{rid}-c',{{scale:1.015}},{{scale:1,duration:{r2(hold)},ease:'power1.out'}},{c.L(a)});")
    return rid
