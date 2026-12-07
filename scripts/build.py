"""Generate the HyperFrames project (index.html + compositions/*) from spec.py."""
import json, math, os, re, sys, html
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.getcwd()                      # the edit project dir (holds spec.py, src/, hf/)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
from tmap import m, K, VOICE_END, dropped, TOTAL, INS, ins_at
import motifs
import spec

HF = os.path.join(ROOT, "hf")
EDITORIAL_ACCENT = "#F0B44C"   # the channel's one accent (gold) in the editorial package
def style(name):
    """project override first (styles/<name>), else the skill default; accent recoloured by spec.THEME"""
    p = os.path.join(ROOT, "styles", name)
    css = open(p if os.path.exists(p) else os.path.join(HERE, name)).read()
    acc = (getattr(spec, "THEME", {}) or {}).get("accent") or (EDITORIAL_ACCENT if STYLE.get("package", "editorial") == "editorial" else None)
    if acc:
        r, g, b = int(acc[1:3], 16), int(acc[3:5], 16), int(acc[5:7], 16)
        css = css.replace("#D4FF3A", acc).replace("212,255,58", f"{r},{g},{b}")
        hx = lambda k: "#%02X%02X%02X" % tuple(round(v + (255 - v) * k) if k > 0 else round(v * (1 + k)) for v in (r, g, b))
        css = css.replace("#F4FFC4", hx(0.72)).replace("#9DC21A", hx(-0.28))   # light / dark stops of the accent gradients
    return css
DUR = round(TOTAL - 0.02, 2)   # v2.14: inserts included
# v2.8: a film may hold a few silent seconds after the last word (music only) so an end card -- the structured
# recap viewers save -- can be read and screenshot. spec.END_TAIL seconds; FILM is the full length.
END_TAIL = float(getattr(spec, "END_TAIL", 0) or 0)
FILM = round(DUR + END_TAIL, 2)
_m = m
def m(t): return min(DUR, _m(t))   # a closing card may say t1=9999 ("to the end"); never run past the film
LIME, RED, INK, PAPER = "#D4FF3A", "#FF5A3C", "#0B0C0F", "#F5F3EE"
LIME = (getattr(spec, "THEME", {}) or {}).get("accent") or ("#F0B44C" if (getattr(spec, "STYLE", {}) or {}).get("package", "editorial") == "editorial" else LIME)   # JS highlights follow the accent

def r2(x): return round(x, 3)
def ease_io(u): return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2

# ---------------------------------------------------------------- platform safe area (v2.5, 2026-11-06)
# Measured on a published film (视频号 / 抖音 on a 19.5:9 iPhone): the app fills the screen height and crops ~50-60 px
# off each side; its top bar (back, search) covers y < ~260, its button column covers x > ~890 from y ~930 down, and the
# author / description / progress block covers y > ~1600 (higher with long descriptions). Third-party guides agree in
# shape (top ~240, bottom 320-660, right column ~120-180) but disagree in numbers, so we keep a conservative margin:
# anything that must be read or seen stays inside the safe area. Backgrounds and media may bleed to the edges.
# v2.6 (2026-11-06, the user: "不管它是自适应的问题还是什么问题……就算被裁掉也只会裁到人物本身，不会把文字、动画和动效给
# 切掉了"; "不要过于居中，整体还是要保持自然"): every overlay -- text, cards, drawings, circles, labels, credits -- sits a
# step further in, ~14 % from each side, so any app's fill crop only ever trims the presenter or the background.
SAFE = dict(left=150, right=930, top=300, bottom=1440)
CARD_W = 760          # x 150..910 (zones sit 10 px left of centre): text ends ~876

# ---------------------------------------------------------------- modes / camera
TR = 0.62  # mode transition length (edited s)
AV_CY, AV_R = 382, 196  # top-centre avatar (AVATAR) circle centre y / radius
# circular speaker masks: mode -> (centre x, centre y, radius). Full-frame graphics everywhere else.
CIRCLES = {
    "AVATAR": (540, AV_CY, AV_R),     # top centre, big: diagrams below it
    "PIP_BL": (182, 1430, 140),       # bottom-left corner: content gets the whole 250..1166 band
    "PIP_BR": (898, 1430, 140),       # bottom-right (under the app's like/comment rail: use sparingly)
    "PIP_TL": (186, 408, 140),        # top-left corner: content below it
    "PIP_TR": (894, 408, 140),        # top-right corner
}
LEGACY = {"SPLIT": "PIP_BL"}          # never split the frame top/bottom
def is_circle(md): return md in CIRCLES
# GFX = no speaker at all (title cards, real-footage montage): hard cut in and out
STYLE = dict(preset="explainer", captions="clean", sfx="music-led")   # benchmark 2026-11: plain captions, music-led sound
STYLE.update(getattr(spec, "STYLE", {}))
# package: "hud" = the v1 digital look (REC timer, viewfinder brackets, glitch cuts, scan lines);
# "editorial" = v2.0 default after the user's 2026-11-04 note ("Claude 这种机械风太强"): none of that chrome,
# a topic tag with a countdown (benchmark vertical), and the project's own art in scenes.py + styles/look.css
EDITORIAL = STYLE.get("package", "editorial") == "editorial"
# editorial frame plan: use the whole 9:16 height, not just the middle third.
# Avatar, content and caption spread over ~280-1510; only the platform's own text area at the bottom stays free.
if EDITORIAL:   # v2.5: every circle inside the safe area (was 190/890 wide and 1430 low: cropped and under the app's text)
    CIRCLES.update(AVATAR=(540, 488, 178), PIP_TL=(272, 476, 118), PIP_TR=(808, 476, 118),
                   PIP_BL=(272, 1336, 106), PIP_BR=(808, 1336, 106))
CAP_TOP = {"FULL": 1240, "AVATAR": 1258, "PIP_TL": 1258, "PIP_TR": 1258, "PIP_BL": 1182, "PIP_BR": 1182, "GFX": 1258}
if EDITORIAL:
    CAP_TOP.update(AVATAR=1370, PIP_TL=1330, PIP_TR=1330, GFX=1330, PIP_BL=1158, PIP_BR=1158)

# ---------------------------------------------------------------- v2.7.1 layout geometry from the portrait
# The user, 2026-11-07: "调整一下头像圆形蒙版的位置：有时候它和文字离得有点近，不管放在上下左右哪一个角，布局都应该显得自然一些".
# Hand-placed numbers left 24-34 px between the portrait and the content below it, and in the bottom corners the
# caption line ran into the portrait. Now every content zone and caption line is derived from where the portrait
# sits: CLEAR px of air from its visual edge (radius + ring), the same in every corner.
RING, CLEAR, CAP_H = 12, 70, 72      # ring + halo beyond the radius; air to content / caption; caption line box
ZONES = {}
if EDITORIAL:
    CIRCLES.update(AVATAR=(540, 472, 172), PIP_TL=(272, 432, 112), PIP_TR=(808, 432, 112),
                   PIP_BL=(272, 1340, 100), PIP_BR=(808, 1340, 100))
    _bl_top = CIRCLES["PIP_BL"][1] - CIRCLES["PIP_BL"][2] - RING
    CAP_TOP.update(PIP_BL=_bl_top - CLEAR - CAP_H, PIP_BR=_bl_top - CLEAR - CAP_H)
    _below = lambda md: CIRCLES[md][1] + CIRCLES[md][2] + RING + CLEAR
    ZONES = {md: (_below(md), CAP_TOP[md] - CLEAR) for md in ("AVATAR", "PIP_TL", "PIP_TR")}
    ZONES.update({md: (SAFE["top"], CAP_TOP[md] - CLEAR) for md in ("PIP_BL", "PIP_BR", "GFX")})
ZONE_CSS = "".join(f".z-{md} {{ top:{a}px !important; height:{b - a}px !important; }}\n" for md, (a, b) in ZONES.items())
MODES = [(m(x[0]), LEGACY.get(x[1], x[1])) for x in spec.MODES]
TRANS = {round(m(x[0]), 3): x[2] for x in spec.MODES if len(x) > 2}   # per-switch transition style, when given

def mode_at(t):
    cur = MODES[0][1]
    for s, md in MODES:
        if t >= s - 1e-6: cur = md
    return cur

face = json.load(open(os.path.join(ROOT, "src/face.json")))
if not face and any(is_circle(mode) for _, mode in MODES):
    sys.exit("No tracked face for the avatar. Check src/face.json or choose FULL / GFX for this footage.")
FT = [f["t"] for f in face]
def smooth(key, scale, win=4):
    v = [f[key] * scale for f in face]
    out = []
    for i in range(len(v)):
        a, b = max(0, i - win), min(len(v), i + win + 1)
        out.append(sum(v[a:b]) / (b - a))
    return out
FX, FY, FHt = smooth("cx", 1080), smooth("cy", 1920), smooth("h", 1920, 10)
def fh_at(t):
    i = min(range(len(FT)), key=lambda j: abs(FT[j] - t)) if False else None
    lo, hi = 0, len(FT) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if FT[mid] <= t: lo = mid
        else: hi = mid
    return FHt[lo]
def face_at(t):
    if not FT:
        return 540, 960  # full-frame footage without a presenter zooms about its centre
    if t <= FT[0]: return FX[0], FY[0]
    if t >= FT[-1]: return FX[-1], FY[-1]
    lo, hi = 0, len(FT) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if FT[mid] <= t: lo = mid
        else: hi = mid
    u = (t - FT[lo]) / (FT[hi] - FT[lo])
    return FX[lo] + (FX[hi] - FX[lo]) * u, FY[lo] + (FY[hi] - FY[lo]) * u

# cut points on the edited timeline
CUTS = [m(b) for a, b in K[:-1]]   # v2.14: m() already counts the inserts

PUNCH = [(m(a), s, (m(e) if e else None)) for a, s, e in spec.PUNCH]

DRIFT, DRIFT_T = 0.022, 7.0   # slow push-in: +2.2% over 7 s, reset on every reframe

OPEN_SETTLE = 1.4   # v2.8 golden 3 s: the film opens already in motion -- slightly pushed in, settling
def full_scale(t):
    k = (1 + STYLE.get("opening_push", 0.07) * (1 - ease_io(t / OPEN_SETTLE))) if t < OPEN_SETTLE and spec.MODES[0][1] == "FULL" else 1.0
    return k * _full_scale(t)

def _full_scale(t):
    for a, s, e in PUNCH:
        if a <= t < (e if e else a + 0.01):
            return s * (1 + DRIFT * min(1, (t - a) / DRIFT_T))
    # alternate reframe on jump cuts inside FULL stretches (hides the jump)
    seg_start = max([s for s, md in MODES if s <= t] or [0])
    seg_start = max([seg_start] + [e for a, s_, e in PUNCH if e and e <= t])
    k, last = 0, seg_start
    for c in CUTS:
        if c <= seg_start or c > t: continue
        if c - last >= 2.4:
            k += 1; last = c
    base = 1.0 if k % 2 == 0 else 1.065
    return base * (1 + DRIFT * min(1, (t - last) / DRIFT_T))

def pose(md, t):
    fx, fy = face_at(t)
    if md == "FULL":
        s = full_scale(t)
        return dict(s=s, tx=fx, ty=fy, clip=(0, 0, 0, 0, 0))
    if md == "GFX":
        return dict(s=1.0, tx=fx, ty=fy, clip=(960, 540, 960, 540, 0))
    # whole head (hair included) in the circle: head centre sits ~0.22 face-heights above the face centre
    cx, cy, r = CIRCLES[md]
    s = 0.42 * r / 196
    return dict(s=s, tx=cx, ty=cy + 0.22 * fh_at(t) * s, clip=(cy - r, 1080 - cx - r, 1920 - cy - r, cx - r, r))


def cam_at(t):
    md = mode_at(t)
    p = pose(md, t)
    for s, md2 in MODES[1:]:
        if s <= t < s + TR:
            prev = mode_at(s - 0.01)
            if "GFX" in (prev, md2):          # hard cut: no glide into / out of a speaker-less shot
                continue
            a, b = pose(prev, t), pose(md2, t)
            u = ease_io((t - s) / TR)
            p = dict(s=a["s"] + (b["s"] - a["s"]) * u, tx=a["tx"] + (b["tx"] - a["tx"]) * u,
                     ty=a["ty"] + (b["ty"] - a["ty"]) * u, clip=b["clip"])
    fx, fy = face_at(t)
    s = p["s"]
    x, y = p["tx"] - s * fx, p["ty"] - s * fy
    if not any(s0 <= t < s0 + TR for s0, _ in MODES[1:]):
        top, right, bottom, left, _ = p["clip"]
        x = min(left, max(1080 - right - 1080 * s, x)); y = min(top, max(1920 - bottom - 1920 * s, y))
    return x, y, s

def cam_keys():
    keys, t, step = [], 0.0, 0.25
    events = sorted(set([r2(c) for c in CUTS] + [r2(a) for a, _, _ in PUNCH] + [r2(e) for _, _, e in PUNCH if e]))
    while t < DUR:
        in_tr = any(s <= t < s + TR for s, _ in MODES[1:])
        nxt = t + (1 / 15 if in_tr else step)
        for ev in events:
            if t < ev < nxt: nxt = ev
        for s, _ in MODES[1:]:
            if t < s < nxt: nxt = s
        keys.append(t); t = max(r2(nxt), r2(t + 0.01))
    out, prev_s = [], None
    for t in keys:
        x, y, s = cam_at(t)
        hard = any(abs(t - a) < 1e-3 and ("GFX" in (md_, mode_at(a - 0.01))) for a, md_ in MODES[1:])
        jump = hard or (prev_s is not None and abs(s - prev_s) > 0.03 and not any(a <= t < a + TR for a, _ in MODES[1:]))
        out.append([r2(t), round(x, 1), round(y, 1), round(s, 4), 1 if jump else 0])
        prev_s = s
    return out

# ---------------------------------------------------------------- rich text
def rich(s):
    s = html.escape(s)
    s = re.sub(r"\[(.+?)\]", r'<em class="l">\1</em>', s)
    s = re.sub(r"\{(.+?)\}", r'<em class="r">\1</em>', s)
    return s

def rich_chars(s):
    """rich text where every glyph is its own span (for staggered reveals)."""
    out, cls = [], ""
    for ch in s:
        if ch == "[": cls = " l"; continue
        if ch == "{": cls = " r"; continue
        if ch in "]}": cls = ""; continue
        out.append(f'<span class="c{cls}">{"&nbsp;" if ch == " " else html.escape(ch)}</span>')
    return "".join(out)

# ---------------------------------------------------------------- on-screen text registry (v2.7)
# Every headline / label the viewer can read is registered with when it is visible, so the caption line can step aside
# when it would only repeat it (the user, 2026-11-07: the same sentence twice on screen -- big text + caption).
SCREEN_TEXT = []
def screen_text(a, b, text):
    SCREEN_TEXT.append((a, b, re.sub(r"[\[\]{}\s，。、？！,.?!：:·—\-]", "", text)))

# ---------------------------------------------------------------- SFX
SFX = []
VOICE_LED_DROP = ("whoosh", "swipe-digital", "whoosh-cinematic", "impact-bass-1", "impact-bass-2", "riser", "glitch-1", "glitch-3")
def sfx(t, name, vol, lead=0.0):
    if STYLE["sfx"] == "none":
        return
    if STYLE["sfx"] == "voice-led":    # v2.11: a talk, not a trailer: no air moves or booms; only small touches tied to something being drawn or marked
        if name in VOICE_LED_DROP: return
        vol *= 0.7
    SFX.append((max(0, r2(t - lead)), name, vol))
WHOOSH = ["whoosh", "swipe-digital", "whoosh"]
for i, (s, md) in enumerate(MODES[1:]):
    w = WHOOSH[i % 3]
    if STYLE["sfx"] == "dense":
        sfx(s, w, 2.6 if w == "swipe-digital" else 0.32, 0.06)
        sfx(s + 0.02, "glitch-3", 0.10, 0.2)
    elif md != "GFX":                      # music-led: one soft air move per layout change, none on hard cuts
        sfx(s, w, 1.6 if w == "swipe-digital" else 0.2, 0.06)

for t_ in getattr(spec, "BGM_NODES", []):   # v2.12: one soft note on each joint of the argument, with the breath in the music
    sfx(m(t_), "ping", 0.3)

# ---------------------------------------------------------------- zones
def zone_style(md, w=CARD_W):
    left = (1080 - w) // 2
    if md == "FULL": return f"left:{left}px;width:{w}px;bottom:{1920-1226}px;"
    if md in ("PIP_BL", "PIP_BR"): return f"left:{left}px;width:{w}px;top:300px;"
    if md in ("PIP_TL", "PIP_TR"): return f"left:{left}px;width:{w}px;top:600px;"
    return f"left:{left}px;width:{w}px;top:{(CIRCLES['AVATAR'][1] + CIRCLES['AVATAR'][2] + 34) if EDITORIAL else AV_CY + AV_R + 44}px;"

# ---------------------------------------------------------------- card builders
class Comp:
    def __init__(self, cid, start, end):
        self.id, self.start, self.end = cid, start, end
        self.html, self.js, self.n = [], [], 0
    def uid(self, p):
        self.n += 1
        return f"{self.id}-{p}{self.n}"
    def L(self, t): return r2(t - self.start)

ENTERS = {
    "rise":  "{opacity:0,y:46,scale:.965,filter:'blur(12px)'},{opacity:1,y:0,scale:1,filter:'blur(0px)',duration:.7,ease:'expo.out'}",
    "wipe":  "{opacity:0,x:-40,clipPath:'inset(0% 100% 0% 0%)'},{opacity:1,x:0,clipPath:'inset(0% 0% 0% 0%)',duration:.75,ease:'expo.out'}",
    "pop":   "{opacity:0,scale:.82,filter:'blur(6px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.55,ease:'back.out(1.7)'}",
    "slide": "{opacity:0,x:120,rotationY:-18,transformPerspective:1400},{opacity:1,x:0,rotationY:0,duration:.8,ease:'expo.out'}",
    "drop":  "{opacity:0,y:-60,filter:'blur(10px)'},{opacity:1,y:0,filter:'blur(0px)',duration:.65,ease:'power3.out'}",
}
ENTER_ORDER = ["rise", "wipe", "pop", "slide", "rise", "drop", "wipe"]
# editorial package: a card arrives like a lit object, tipped back in depth, settling forward (no clip wipes or pops)
ENTERS_ED = {   # small angles, short blur: a card settles in, it does not fly in
    "rise":  "{opacity:0,y:44,rotationX:7,transformPerspective:1600,transformOrigin:'50% 100%',filter:'blur(8px)'},{opacity:1,y:0,rotationX:0,filter:'blur(0px)',duration:.9,ease:'springSoft'}",
    "tiltL": "{opacity:0,x:-36,rotationY:7,transformPerspective:1600,filter:'blur(8px)'},{opacity:1,x:0,rotationY:0,filter:'blur(0px)',duration:.9,ease:'springSoft'}",
    "tiltR": "{opacity:0,x:36,rotationY:-7,transformPerspective:1600,filter:'blur(8px)'},{opacity:1,x:0,rotationY:0,filter:'blur(0px)',duration:.9,ease:'springSoft'}",
    "settle": "{opacity:0,scale:.965,filter:'blur(4px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.7,ease:'springFirm'}",
}
_enter_i = [0]; _last_enter = [None]
def pick_enter(card):
    """variety by default (never one fixed treatment); card['enter'] pins one"""
    want = (card or {}).get("enter") if isinstance(card, dict) else None
    if EDITORIAL:
        k = want if want in ENTERS_ED else ["rise", "settle", "tiltL", "rise", "settle", "tiltR"][_enter_i[0] % 6]
        _enter_i[0] += 1
        return ENTERS_ED[k]
    if want in ENTERS:
        _last_enter[0] = want; return ENTERS[want]
    while True:
        k = ENTER_ORDER[_enter_i[0] % len(ENTER_ORDER)]; _enter_i[0] += 1
        if k != _last_enter[0]: break
    _last_enter[0] = k
    return ENTERS[k]
ENTER = ENTERS["rise"]
EXIT = "{opacity:0,scale:.93,filter:'blur(12px)',duration:.4,ease:'power2.in'}"   # recede into depth, not slide away

def wrap_card(c, card, a, b, inner, glass=True, md=None, w=CARD_W, extra_cls=""):
    """timed .clip wrapper + transformed inner card."""
    chrome = glass and not EDITORIAL   # corner ticks + scan line are HUD language; the editorial package drops them
    cid = c.uid("k")
    md = md or mode_at(a + 0.01)
    gcls = ("glass" if glass else "bare") + (" fz" if md == "FULL" else "") + (" az" if md in ("AVATAR", "PIP_TL", "PIP_TR") else "") + (" pz" if md in ("PIP_BL", "PIP_BR") else "")
    c.html.append(f'<div id="{cid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="{2 + c.n % 3}"><div id="{cid}-z" class="zone z-{md}">'
                  f'<div id="{cid}-in" class="card {gcls} {extra_cls}" style="width:{w}px">'
                  + (f'<i class="tk tl"></i><i class="tk tr"></i><i class="tk bl"></i><i class="tk br"></i><i id="{cid}-scan" class="scan"></i>' if chrome else "")
                  + inner + "</div></div></div>")
    la = c.L(a); lb = c.L(b)
    if isinstance(card, dict) and card.get("_instant"):   # v2.8: the opening card is already there at frame 0
        pass
    elif isinstance(card, dict) and card.get("_from_depth") and EDITORIAL:   # v2.7: focus pulls onto it from the previous card
        c.js.append(f"tl.fromTo('#{cid}-in',{{opacity:0,scale:1.07,filter:'blur(12px)'}},{{opacity:1,scale:1,filter:'blur(0px)',duration:.85,ease:'power3.out'}},{la});")
    else:
        c.js.append(f"tl.fromTo('#{cid}-in',{pick_enter(card)},{la});")
    if glass and "<div class=\"lb\">" in inner:
        c.js.append(f"tl.fromTo('#{cid}-in > .lb',{{opacity:0,x:-14}},{{opacity:1,x:0,duration:.45,ease:'expo.out'}},{la+0.12});")
    if chrome:
        c.js.append(f"tl.fromTo('#{cid}-scan',{{yPercent:0,opacity:.9}},{{yPercent:2400,opacity:0,duration:.75,ease:'power2.inOut'}},{la+0.05});")
    if lb - la > 2.2:   # keep the card alive: slow push while it holds (editorial: a slight turn in depth as well)
        turn = ",rotationY:-2.5,rotationX:1.5,transformPerspective:1600" if EDITORIAL else ""
        c.js.append(f"tl.to('#{cid}-in',{{scale:1.022{turn},duration:{r2(lb - la - 1.15)},ease:'sine.inOut'}},{r2(la+0.72)});")
    if isinstance(card, dict) and card.get("_handoff") and EDITORIAL:
        # v2.7 depth hand-off (benchmark "景深推进"): the old card does not just vanish -- it shrinks, blurs and sinks
        # back while the next one comes into focus in the same place
        c.js.append(f"tl.to('#{cid}-in',{{opacity:0,scale:.84,y:-50,filter:'blur(14px)',duration:.7,ease:'power2.inOut'}},{r2(lb-0.7)});")
    else:
        c.js.append(f"tl.to('#{cid}-in',{EXIT},{r2(lb-0.42)});")
    if isinstance(card, dict) and EDITORIAL:
        camera_beats(c, cid, card, a, b)
    if STYLE["sfx"] == "dense":
        sfx(a, "click-soft", 0.5)
    return cid

BEATS = []   # (edited s) camera beats added inside long holds -> hf/beats.json (pace.py counts them)
def card_times(cd):
    out = []
    def walk(x, key=None):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("t0", "t1", "ch", "kind"): continue
                if (k in ("t", "strike", "label_t") or k.startswith("t_") or k.endswith("_t")) and isinstance(v, (int, float)): out.append(v)
                else: walk(v, k)
        elif isinstance(x, (list, tuple)):
            if len(x) >= 2 and isinstance(x[0], (int, float)) and isinstance(x[1], str): out.append(x[0])
            else:
                for v in x: walk(v, key)
    walk(cd)
    return sorted(m(t) for t in out)

def camera_beats(c, cid, cd, a, b, gap=3.6):
    """v2.7: a hold longer than `gap` with nothing new landing gets a slow camera move on the whole zone (push in a few
    percent, drift a little) on a word boundary near its middle -- the benchmark never holds a frozen frame; her
    in-between changes are mostly camera motion, not new elements"""
    ts = [a + 0.6] + [t for t in card_times(cd) if a < t < b] + [b - 0.5]
    k = 0
    for t0, t1 in zip(ts, ts[1:]):
        if t1 - t0 < gap: continue
        tm = t0 + (t1 - t0) * 0.5
        dx = (-14, 12, -8)[k % 3]; k += 1
        c.js.append(f"tl.to('#{cid}-z',{{scale:'+=0.035',x:'+={dx}',y:'-=8',duration:1.1,ease:'power2.inOut'}},{r2(c.L(tm))});")
        BEATS.append(round(tm, 2))

def row_in(c, rid, t, kind="wipe"):
    lt = c.L(t)
    if kind == "wipe":
        c.js.append(f"tl.fromTo('#{rid}',{{opacity:0,x:-18,clipPath:'inset(0% 100% 0% 0%)'}},{{opacity:1,x:0,clipPath:'inset(0% 0% 0% 0%)',duration:.6,ease:'expo.out'}},{lt});")
    elif kind == "chars":
        c.js.append(f"tl.fromTo('#{rid} .c',{{opacity:0,yPercent:55,filter:'blur(8px)'}},{{opacity:1,yPercent:0,filter:'blur(0px)',duration:.5,ease:'expo.out',stagger:.028}},{lt});")
    elif kind == "stamp":
        c.js.append(f"tl.fromTo('#{rid}',{{opacity:0,scale:1.7,rotation:-6}},{{opacity:1,scale:1,rotation:-6,duration:.32,ease:'power4.out'}},{lt});")
        sfx(t, "impact-bass-1", 0.22)

def first_row_t(cd):
    """earliest time any row of a card lands (rows may be {t:..} or {checks:[(t, s)...]})"""
    ts = []
    for r in cd.get("rows", []):
        if "t" in r: ts.append(r["t"])
        for ck in r.get("checks", []): ts.append(ck[0])
    if cd.get("art"): ts.append(cd["art"]["t"])
    return min(ts) if ts else None

def card_span(cd):
    """a card never sits empty: it lands ~0.2 s before its first row (v2.0: empty glass panels for 1-2 s read as filler)"""
    a, b = m(cd["t0"]), m(cd["t1"])
    f = first_row_t(cd)
    if f is not None and m(f) - a > 0.6:
        a = m(f) - 0.2
    return a, b

def build_board(c, cd):
    a, b = card_span(cd)
    rows = []
    for r in cd["rows"]:
        rid = c.uid("r")
        if "kv" in r:
            k, v = r["kv"]
            rows.append(f'<div id="{rid}" class="row kv"><span class="k">{html.escape(k)}</span><span class="v">{rich(v)}</span></div>')
            row_in(c, rid, m(r["t"]))
        elif "checks" in r:
            items = []
            for t, s_ in r["checks"]:
                iid = c.uid("ck")
                items.append(f'<span id="{iid}" class="ckc"><b>✓</b>{html.escape(s_)}</span>')
                c.js.append(f"tl.fromTo('#{iid}',{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.35,ease:'back.out(2.2)'}},{c.L(m(t))});")
                sfx(m(t), "pop", 0.3)
            rows.append(f'<div class="row cks">{"".join(items)}</div>')
        elif "check" in r:
            rows.append(f'<div id="{rid}" class="row ck"><b>✓</b><span>{html.escape(r["check"])}</span></div>')
            row_in(c, rid, m(r["t"])); sfx(m(r["t"]), "pop", 0.3)
        elif "stamp" in r:
            rows.append(f'<div class="row stw"><div id="{rid}" class="stamp">{rich(r["stamp"])}</div></div>')
            row_in(c, rid, m(r["t"]), "stamp")
        elif "big" in r:
            rows.append(f'<div id="{rid}" class="row big">{rich_chars(r["big"])}</div>')
            row_in(c, rid, m(r["t"]), "chars"); sfx(m(r["t"]), "ping", 0.35)
        else:
            sk = ""
            if "strike" in r:
                sid = c.uid("s"); sk = f'<i id="{sid}" class="strike"></i>'
                c.js.append(f"tl.fromTo('#{sid}',{{scaleX:0}},{{scaleX:1,duration:.45,ease:'power3.inOut'}},{c.L(m(r['strike']))});")
                sfx(m(r["strike"]), "error", 0.12)
            rows.append(f'<div id="{rid}" class="row tx"><span class="sw">{rich(r["text"])}{sk}</span></div>')
            row_in(c, rid, m(r["t"]))
    inner = f'<div class="lb"><i class="dot"></i>{html.escape(cd.get("label",""))}</div>' + "".join(rows)
    wrap_card(c, cd, a, b, inner)

def glyph_w(text):
    """rough rendered width of a line in em: CJK and full-width punctuation 1.0, Latin/digits/space ~0.56"""
    t = re.sub(r"[\[\]{}]", "", text)
    return sum(1.0 if ord(ch) > 0x2E7F else 0.56 for ch in t)

def _split2(text):
    """best place to break a line in two: balanced widths, never inside [..] / {..}, each half >= 3 glyphs,
    preferring a space or punctuation; returns (left, right) or None"""
    plain = re.sub(r"[\[\]{}]", "", text)
    if len(plain) < 6: return None
    best, depth = None, 0
    for i, ch in enumerate(text):
        if ch in "[{": depth += 1
        elif ch in "]}": depth -= 1
        if depth or i == 0 or i >= len(text) - 1: continue
        l, r = text[:i + 1].rstrip(), text[i + 1:].lstrip()
        if min(len(re.sub(r"[\[\]{}]", "", x)) for x in (l, r)) < 3: continue
        cost = abs(glyph_w(l) - glyph_w(r)) - (0.8 if ch in " ，,、·：:" else 0)
        if best is None or cost < best[0]: best = (cost, l.rstrip(" ，,、·"), r.lstrip(" ，,、·：:。"))   # no line opens with punctuation
    return best[1:] if best else None

READ_FLOOR = {"hook": 60, "q2": 64, "fin": 64}   # px on a 1080-wide frame: below this a phone viewer squints

def fit_text(text, width, fs_max, kind):
    """v2.4 default: one line, shrunk to fit -- but never below the readable floor (the user, 2026-11-06: "不能为了保持
    单行而将文字缩得难以阅读"). Past the floor the line breaks once, balanced, never leaving a glyph or two alone.
    Returns (font_size, html). Stops the build only when even two balanced lines don't fit at the floor."""
    floor = READ_FLOOR[kind]
    fs = min(fs_max, int(width / max(1.0, glyph_w(text) * 1.02)))
    if fs >= floor:
        return fs, f'<span style="white-space:nowrap">{rich_chars(text)}</span>'
    sp = _split2(text)
    if sp:
        l, r = sp
        fs2 = min(fs_max, int(width / max(1.0, max(glyph_w(l), glyph_w(r)) * 1.02)))
        if fs2 >= floor:
            print(f"!! two lines at {fs2}px (one line would be {fs}px): {l} / {r} -- prefer shortening it in spec.py (the user: no new line breaks)")
            return fs2, f'<span style="white-space:nowrap">{rich_chars(l)}</span><br><span style="white-space:nowrap">{rich_chars(r)}</span>'
    raise SystemExit(f"!! '{text}' does not fit one line at >= {floor}px nor two balanced lines -- shorten it in spec.py")

# ---- v2.7 headline over the presenter: its own typeface, a designed layout, clear air above the caption ----
# The user, 2026-11-07 (screenshot of "没有紧迫感 / 一点困难 就搁置 / 然后 无疾而终" over the presenter): the caption and
# the headline used the same font, sat too close, and the headline layout "就像 PPT 随便贴上去的一样". So:
#  - statements are set in a heavy serif (Noto Serif SC, OFL); captions stay in the sans -- two voices, never confused
#  - the block ends HEAD_GAP above the caption line; a caption that only repeats it is hidden (SCREEN_TEXT)
#  - the layout follows the shape of the sentence instead of three centred lines of one size:
#      punch  one line: a short gold rule draws in above it
#      setup  two lines, the second carries the point: small spaced sans set-up line, big serif punch line
#      pair   two lines that both carry a point: two serif lines, a gold hairline between
#      rule   three lines: a left-aligned block on a gold vertical rule that draws down as the lines arrive;
#             the last line (the conclusion) a size larger
#  - each [key word] gets a hand-drawn gold underline as it is spoken (same pen as rings and arrows)
HEAD_GAP = 100
SERIF = "'Noto Serif SC'"

def rich_head(c, text, t_src):
    """per-glyph spans (for the staggered rise) with every [..] / {..} group wrapped so a pen underline can draw under it"""
    out, js = [], []
    for mm in re.finditer(r"([\[{])(.+?)[\]}]|([^\[{]+)", text):
        if mm.group(3):
            out.append(rich_chars(mm.group(3))); continue
        cls = "l" if mm.group(1) == "[" else "r"
        kid = c.uid("hk")
        out.append(f'<span id="{kid}" class="hk-k {cls}">{rich_chars(mm.group(1) + mm.group(2) + ("]" if cls == "l" else "}"))}{KW_LINE}</span>')
        ts = spoken_at(mm.group(2), t_src)
        ts = ts if ts is not None and ts >= t_src else t_src + 0.45
        js.append(f"tl.fromTo('#{kid} .kw-u path',{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:.55,ease:'power2.out'}},{r2(c.L(m(ts)) + 0.2)});")
    return "".join(out), js

def hook_layout(rows):
    tx = [r for r in rows if "text" in r]
    if len(tx) == 1: return "punch"
    if len(tx) == 2:
        has = ["[" in r["text"] or "{" in r["text"] for r in tx]
        return "setup" if has == [False, True] else "pair"
    return "rule"

def build_hook_ed(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    md = mode_at(a + 0.01)
    lay = cd.get("layout") or hook_layout(cd["rows"])
    tx = [r for r in cd["rows"] if "text" in r]
    W_ = SAFE["right"] - SAFE["left"] - 64   # v2.10: room for the slow camera push and the headline's own side bearing; v2.13: and the zone's 10 px shift to the left
    rows, extra_js = [], []
    if lay == "punch":
        rid = c.uid("hr"); rows.append(f'<i id="{rid}" class="hd-bar"></i>')
        c.js.append(f"tl.fromTo('#{rid}',{{scaleX:0}},{{scaleX:1,duration:.6,ease:'power3.out'}},{c.L(max(a, m(tx[0]['t']) - 0.1))});")
    if lay == "rule":
        rid = c.uid("hv"); rows.append(f'<i id="{rid}" class="hd-vr"></i>')
        span = max(0.6, m(tx[-1]["t"]) - m(tx[0]["t"]) + 0.5)
        c.js.append(f"tl.fromTo('#{rid}',{{scaleY:0}},{{scaleY:1,duration:{r2(span)},ease:'power1.inOut'}},{c.L(m(tx[0]['t']))});")
    for i, r in enumerate(cd["rows"]):
        rid = c.uid("h")
        if "stamp" in r:
            rows.append(f'<div class="row stw"><div id="{rid}" class="stamp lime">{rich(r["stamp"])}</div></div>')
            row_in(c, rid, m(r["t"]), "stamp"); continue
        k = tx.index(r)
        small = (lay == "setup" and k == 0)
        screen_text(m(r["t"]), b, r["text"])
        if small:   # the set-up line: quiet spaced sans, so the punch line below carries the weight
            fs = min(46, max(36, int(W_ / max(1.0, glyph_w(r["text"]) * 1.2))))
            rows.append(f'<div id="{rid}" class="hd-set" style="font-size:{fs}px">{rich(r["text"])}</div>')
            if not (cd.get("_instant") and m(r["t"]) <= 0.35):
                c.js.append(f"tl.fromTo('#{rid}',{{opacity:0,scaleX:1.12,y:10,filter:'blur(6px)'}},{{opacity:1,scaleX:1,y:0,filter:'blur(0px)',duration:.8,ease:'power3.out'}},{c.L(max(a, m(r['t'])))});")
            continue
        cap = {"punch": 108, "setup": 104, "pair": 92, "rule": 80}[lay]
        if lay == "rule" and k == len(tx) - 1: cap = 92
        width = W_ - (60 if lay == "rule" else 0)
        fs, _ = fit_text(r["text"], width, cap, "hook")
        body, kj = rich_head(c, r["text"], r["t"])
        extra_js += kj
        if lay == "pair" and k == 1:
            hid = c.uid("hp"); rows.append(f'<i id="{hid}" class="hd-hair"></i>')
            c.js.append(f"tl.fromTo('#{hid}',{{scaleX:0}},{{scaleX:1,duration:.5,ease:'power2.out'}},{c.L(max(a, m(r['t']) - 0.15))});")
        rows.append(f'<div id="{rid}" class="hd-l{" last" if k == len(tx) - 1 else ""}" style="font-size:{fs}px">'
                    f'<span style="white-space:nowrap">{body}</span></div>')
        if cd.get("_instant") and m(r["t"]) <= 0.35:
            sfx(0.02, "impact-bass-1", 0.10)   # a soft hit on frame 0: sound and picture start together
        else:
            row_in(c, rid, max(m(r["t"]), 0.0), "chars"); sfx(m(r["t"]), "whoosh", 0.16, 0.05)
    if cd.get("kicker"):   # v2.8: a small label that marks a method / takeaway ("缺口发现力 · 练法 1") -- the same names the recap uses
        kid_ = c.uid("hk")
        rows.insert(0, f'<div id="{kid_}" class="hd-kick"><i></i>{html.escape(cd["kicker"])}</div>')
        if not cd.get("_instant"):
            c.js.append(f"tl.fromTo('#{kid_}',{{opacity:0,y:10}},{{opacity:1,y:0,duration:.5,ease:'power2.out'}},{c.L(a + 0.05)});")
    cid = wrap_card(c, cd, a, b, "".join(rows), glass=False, extra_cls=f"hook hd hd-{lay}", w=SAFE["right"] - SAFE["left"])
    c.js.extend(extra_js)
    return cid

def build_hook(c, cd):
    if EDITORIAL: return build_hook_ed(c, cd)
    a, b = m(cd["t0"]), m(cd["t1"])
    rows = []
    for r in cd["rows"]:
        rid = c.uid("h")
        if "stamp" in r:
            rows.append(f'<div class="row stw"><div id="{rid}" class="stamp lime">{rich(r["stamp"])}</div></div>')
            row_in(c, rid, m(r["t"]), "stamp")
        else:
            # one line, never a stranded last glyph: shrink long lines to fit the 900 px card (86 px max)
            fs, body = fit_text(r["text"], SAFE["right"] - SAFE["left"] - 64, 86, "hook")
            rows.append(f'<div id="{rid}" class="hookline" style="font-size:{fs}px">{body}</div>')
            row_in(c, rid, max(m(r["t"]), 0.0), "chars"); sfx(m(r["t"]), "whoosh", 0.18, 0.05)
    wrap_card(c, cd, a, b, "".join(rows), glass=False, extra_cls="hook", w=SAFE["right"] - SAFE["left"])

_np = os.path.join(HF, "assets/news/news.json")
NEWS = json.load(open(_np)) if os.path.exists(_np) else {}
def build_news(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    n = NEWS[cd["id"]]
    # v2.13 (editorial): the article is the card. One white sheet with soft depth and a single source line --
    # the user, 2026-11-10: the dark frame + label + second header + black badge "机械感太强了，得有苹果那种质感"
    W = CARD_W + 20 if EDITORIAL else CARD_W - 40
    md_n = mode_at(a + 0.01)
    H = {"PIP_BL": 620, "PIP_BR": 620, "FULL": 300}.get(md_n, 400)   # screenshot window per layout
    if md_n in ZONES: H = min(H, ZONES[md_n][1] - ZONES[md_n][0] - 200)   # v2.7.1: the whole card fits its zone
    if EDITORIAL: H += 40   # no label row above the sheet
    facts = cd.get("facts") or []
    if facts: H -= 110   # v2.4: the fact line lives inside the card, the window gives it the room
    k = W / n["w"]   # css px of capture -> card px
    img_h = n["h"] * k
    cid = c.uid("n")
    marks, js_after = [], []
    pans = []
    for i, ht in enumerate(cd["hl"]):
        if i >= len(n["hl"]): break
        rects = n["hl"][i]["rects"]
        if not rects: continue
        top = min(q["y"] for q in rects) * k
        pan = max(0, min(img_h - H, top - H * 0.42))
        pans.append((m(ht), pan))
        for j, q in enumerate(rects):
            mid = c.uid("m")
            marks.append(f'<i id="{mid}" class="mark" style="left:{q["x"]*k-4:.0f}px;top:{q["y"]*k-3:.0f}px;width:{q["w"]*k+8:.0f}px;height:{q["h"]*k+6:.0f}px"></i>')
            js_after.append(f"tl.fromTo('#{mid}',{{scaleX:0}},{{scaleX:1,duration:.38,ease:'power2.inOut'}},{c.L(m(ht)+0.75+j*0.36)});")
        sfx(m(ht) + 0.75, "key-press", 1.8)
    src = html.escape(n["source"]); date = html.escape(n["date"])
    # the header stays one line inside the narrower safe-area card: a long source name gets a smaller size, not a wrap
    src_fs = max(18, min(26, int((W - 330) / max(1.0, glyph_w(n["source"]) * 1.0))))
    if EDITORIAL:
        try:
            y_, mo_, d_ = (int(x) for x in n["date"].split("-")); date = f"{y_} 年 {mo_} 月 {d_} 日"
        except ValueError: pass
        inner = (f'<div class="nw nsheet"><div class="nchrome"><span class="nsrc">{src}</span><span class="ndate">{date}</span><span class="ntag">原文</span></div>'
                 f'<div class="nbody" style="height:{H}px"><div id="{cid}-pan" class="npan">'
                 f'<img src="assets/news/{cd["id"]}.png" style="width:{W}px;height:{img_h:.0f}px" alt="">{"".join(marks)}</div>'
                 f'<i class="nfadet"></i><i class="nfade"></i></div></div>')
    else: inner = (f'<div class="lb"><i class="dot"></i>{html.escape(cd["label"])}</div>'
             f'<div class="nw"><div class="nchrome"><span class="nsrc" style="font-size:{src_fs}px">{src}</span><span class="ndate">{date}</span><span class="ntag">原文截图</span></div>'
             f'<div class="nbody" style="height:{H}px"><div id="{cid}-pan" class="npan">'
             f'<img src="assets/news/{cd["id"]}.png" style="width:{W}px;height:{img_h:.0f}px" alt="">{"".join(marks)}</div>'
             f'<i class="nfade"></i></div></div>')
    if facts:
        fs_ = []
        for t, k_, v in facts:
            fid = c.uid("nf")
            fs_.append(f'<div id="{fid}" class="nf"><span class="k">{html.escape(k_)}</span><span class="v">{rich(v)}</span></div>')
            c.js.append(f"tl.fromTo('#{fid}',{{opacity:0,y:14}},{{opacity:1,y:0,duration:.5,ease:'power2.out'}},{c.L(m(t))});")
            sfx(m(t), "pop", 0.22)
        inner += f'<div class="nfacts">{"".join(fs_)}</div>'
    kid = wrap_card(c, cd, a, b, inner, glass=not EDITORIAL, w=CARD_W + 20, extra_cls="news" if EDITORIAL else "")
    if EDITORIAL:   # the sheet rises into focus; no mechanical flip
        c.js.append(f"tl.fromTo('#{kid}-in .nsheet',{{y:46,scale:.965,filter:'blur(10px)'}},{{y:0,scale:1,filter:'blur(0px)',duration:.9,ease:'power3.out'}},{c.L(a)});")
    else:
        c.js.append(f"tl.fromTo('#{kid}-in',{{rotationX:22,transformPerspective:1400}},{{rotationX:0,duration:.9,ease:'expo.out'}},{c.L(a)});")
    c.js.append(f"tl.fromTo('#{cid}-pan',{{y:0}},{{y:0,duration:.01}},{c.L(a)});")
    for t, pan in pans:
        c.js.append(f"tl.to('#{cid}-pan',{{y:{-pan:.0f},duration:.85,ease:'power3.inOut'}},{c.L(t)});")
    if not pans:  # slow drift so a long hold stays alive
        c.js.append(f"tl.to('#{cid}-pan',{{y:{-min(36, max(0, img_h - H)):.0f},duration:{r2(b-a-1.2)},ease:'sine.inOut'}},{c.L(a)+0.8});")
    c.js.extend(js_after)
    sfx(a + 0.05, "shutter", 0.45)

def fmt_js(): return "n=>Math.round(n).toLocaleString('en-US')"

def build_stat(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    nid, bid = c.uid("num"), c.uid("bars")
    bars = cd["bars"]
    inner = (f'<div class="lb"><i class="dot"></i>{html.escape(cd["label"])}' + (f'<span class="tagr">{html.escape(cd["tag"])}</span>' if cd.get("tag") else "") + '</div>'
             f'<div class="stat"><span id="{nid}" class="sn">0</span><span class="su">{html.escape(cd["suf"])}</span></div>'
             f'<div id="{bid}" class="cmp"><div class="cmpl">{html.escape(bars["label"])}</div>'
             f'<div class="cbar"><i class="cb3" style="width:13%"></i><i class="cb3 b2" style="width:8%"></i><i class="cb3 b3" style="width:5.3%"></i><b class="cbx">爱优腾</b></div>'
             f'<div class="cbar hot"><i id="{bid}-hot" class="cbh"></i><b class="cbx l">{html.escape(bars["mult"])}</b></div></div>')
    wrap_card(c, cd, a, b, inner)
    lt = c.L(m(cd["t_num"]))
    c.js.append(f"(()=>{{const o={{v:0}},el=document.getElementById('{nid}');tl.fromTo(o,{{v:0}},{{v:{cd['num']},duration:1.3,ease:'expo.out',onUpdate:()=>{{el.textContent=Math.round(o.v).toLocaleString('en-US')}}}},{lt});}})();")
    sfx(m(cd["t_num"]) + 1.0, "ping", 0.4)
    bt = c.L(m(bars["t"]))
    c.js.append(f"tl.fromTo('#{bid}',{{opacity:0,y:20}},{{opacity:1,y:0,duration:.5,ease:'expo.out'}},{bt});")
    c.js.append(f"tl.fromTo('#{bid} .cb3',{{scaleX:0}},{{scaleX:1,duration:.5,ease:'expo.out',stagger:.08}},{bt+0.1});")
    c.js.append(f"tl.fromTo('#{bid}-hot',{{scaleX:0}},{{scaleX:1,duration:1.1,ease:'expo.inOut'}},{bt+0.6});")
    sfx(m(bars["t"]) + 1.6, "pop", 0.35)

def build_stat2(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    ida, idb, ba, bb = c.uid("a"), c.uid("b"), c.uid("ba"), c.uid("bb")
    (la, va, ta), (lb_, vb, tb) = cd["a"], cd["b"]
    # bar heights in % of the track. Default (100, 22) means "b is far smaller"; when b is bigger pass e.g.
    # heights=(12, 100), or the picture contradicts the numbers
    ha, hb = cd.get("heights", (100, 22))
    inner = (f'<div class="lb"><i class="dot"></i>{html.escape(cd["label"])}</div>'
             '<div class="vb">'
             f'<div class="vbc"><div id="{ida}" class="vbv">{va}</div><div class="vbt"><i id="{ba}" class="vbb g" style="height:{ha}%"></i></div><div class="vbl">{la}</div></div>'
             f'<div class="vbc"><div id="{idb}" class="vbv r">{vb}</div><div class="vbt"><i id="{bb}" class="vbb r" style="height:{hb}%"></i></div><div class="vbl">{lb_}</div></div>'
             '<div class="vbn">示意 · 非等比</div></div>')
    wrap_card(c, cd, a, b, inner)
    if EDITORIAL:   # a number that counts while its bar grows reads as data, not as a label
        for vid, val, tt in ((ida, va, ta), (idb, vb, tb)):
            mm = re.match(r"(\D*)(\d[\d,]*)(.*)", val)
            if not mm: continue
            pre, num, post = mm.groups(); n_ = int(num.replace(",", "")); comma = "," in num
            fmt = "Math.round(o.v).toLocaleString('en-US')" if comma else "Math.round(o.v)"
            c.js.append(f"(function(){{const el=document.getElementById('{vid}');const o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{n_},duration:.9,ease:'power2.out',"
                        f"onUpdate:()=>{{el.textContent={json.dumps(pre)}+{fmt}+{json.dumps(post)};}}}},{r2(c.L(m(tt)) + 0.2)});}})();")
    c.js.append(f"tl.fromTo('#{ba}',{{scaleY:0}},{{scaleY:1,duration:1.4,ease:'expo.out'}},{c.L(a)+0.35});")
    c.js.append(f"tl.fromTo('#{ida}',{{opacity:0,y:20}},{{opacity:1,y:0,duration:.5,ease:'expo.out'}},{c.L(m(ta))+0.3});")
    c.js.append(f"tl.fromTo('#{bb}',{{scaleY:0}},{{scaleY:1,duration:.7,ease:'expo.out'}},{c.L(m(tb))});")
    c.js.append(f"tl.fromTo('#{idb}',{{opacity:0,y:20}},{{opacity:1,y:0,duration:.5,ease:'expo.out'}},{c.L(m(tb))+0.2});")
    c.js.append(f"tl.to('#{ba}',{{opacity:.45,duration:.5}},{c.L(m(tb))});")
    sfx(m(ta), "ping", 0.35); sfx(m(tb), "impact-bass-1", 0.2)

PILL_TOP = {"PIP_BL": 1010, "PIP_BR": 1010, "PIP_TL": 1080, "PIP_TR": 1080, "AVATAR": 1080, "FULL": 1060, "GFX": 1060}

def build_pill(c, cd):
    _old_overlay("pill")
    a, b = m(cd["t0"]), m(cd["t1"])
    pid = c.uid("p")
    c.html.append(f'<div id="{pid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="5">'
                  f'<div id="{pid}-in" class="pillx" style="top:{PILL_TOP[mode_at(a + 0.01)]}px">{rich(cd["text"])}</div></div>')
    t = c.L(m(cd["t_in"]))
    c.js.append(f"tl.fromTo('#{pid}-in',{{opacity:0,scale:1.5,rotation:-4}},{{opacity:1,scale:1,rotation:-4,duration:.35,ease:'power4.out'}},{t});")
    c.js.append(f"tl.to('#{pid}-in',{{opacity:0,duration:.25}},{c.L(b)-0.28});")
    sfx(m(cd["t_in"]), "impact-bass-1", 0.2)

def _old_overlay(kind):
    if EDITORIAL:   # v2.4: floating chips over a screenshot read as "临时随便插进去的"; facts belong in the news card
        print(f"!! '{kind}' is the old floating-chip overlay: in the editorial package put these numbers in the news card's facts=[(t, label, value)]")

def build_pill2(c, cd):
    _old_overlay("pill2")
    a, b = m(cd["t0"]), m(cd["t1"])
    pid = c.uid("p")
    items = []
    for t, k, v in cd["items"]:
        iid = c.uid("pi")
        items.append(f'<div id="{iid}" class="p2"><span class="k">{k}</span><span class="v">{rich(v)}</span></div>')
        c.js.append(f"tl.fromTo('#{iid}',{{opacity:0,x:60}},{{opacity:1,x:0,duration:.55,ease:'expo.out'}},{c.L(m(t))});")
        sfx(m(t), "ping", 0.35)
    c.html.append(f'<div id="{pid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="5"><div id="{pid}-in" class="p2w" style="top:{PILL_TOP[mode_at(a + 0.01)] - 70}px">{"".join(items)}</div></div>')
    c.js.append(f"tl.to('#{pid}-in',{{opacity:0,duration:.25}},{c.L(b)-0.28});")

def build_question(c, cd, size=150):
    a, b = m(cd["t0"]), m(cd["t1"])
    qid = c.uid("q")
    txt = rich_chars(cd["text"])
    glyphs = len(re.sub(r"[\[\]{}]", "", cd["text"]))
    fs = min(size, int(960 / max(1, glyphs)))          # one line, never wraps the question mark
    st = f' style="font-size:{fs}px"'
    c.html.append(f'<div id="{qid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="5">'
                  f'<div class="qwrap"><div id="{qid}-r" class="q qr"{st}>{txt}</div><div id="{qid}-c" class="q qc"{st}>{txt}</div><div id="{qid}-m" class="q"{st}>{txt}</div></div></div>')
    la = c.L(a)
    c.js.append(f"tl.fromTo('#{qid}-m .c',{{opacity:0,scale:1.6}},{{opacity:1,scale:1,duration:.3,ease:'power4.out',stagger:.04}},{la});")
    c.js.append(f"tl.fromTo('#{qid}-r',{{opacity:0,x:0}},{{keyframes:[{{opacity:.85,x:-14,duration:.05}},{{x:9,duration:.05}},{{x:-5,duration:.05}},{{opacity:0,x:0,duration:.12}}]}},{la+0.2});")
    c.js.append(f"tl.fromTo('#{qid}-c',{{opacity:0,x:0}},{{keyframes:[{{opacity:.85,x:14,duration:.05}},{{x:-9,duration:.05}},{{x:5,duration:.05}},{{opacity:0,x:0,duration:.12}}]}},{la+0.2});")
    c.js.append(f"tl.to('#{qid}-m',{{opacity:0,filter:'blur(10px)',duration:.25}},{c.L(b)-0.27});")
    sfx(a + 0.2, "glitch-1", 0.22, 0.09)

def build_question2(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    rows = []
    t, s = cd["lead"]
    rid = c.uid("ql"); rows.append(f'<div class="leadw"><div id="{rid}" class="lead"><i></i><span>{html.escape(s)}</span><i></i></div></div>'); row_in(c, rid, m(t))
    for t, s in cd["q"]:
        rid = c.uid("qq"); fs, body = fit_text(s, SAFE["right"] - SAFE["left"] - 64, 96, "q2"); screen_text(m(t), b, s); rows.append(f'<div id="{rid}" class="hookline q2" style="font-size:{fs}px">{body}</div>'); row_in(c, rid, m(t), "chars")
        sfx(m(t), "ping", 0.3)
    wrap_card(c, cd, a, b, "".join(rows), glass=False, extra_cls="hook q2c", w=SAFE["right"] - SAFE["left"])

def build_chapter(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    cid = c.uid("ch")
    md = mode_at(a + 0.01)
    c.html.append(f'<div id="{cid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="5">'
                  f'<div id="{cid}-in" class="chap" style="{zone_style(md, CARD_W)}"><div class="chn">CHAPTER {cd["num"]}</div>'
                  f'<div id="{cid}-l" class="chl"></div><div class="cht">{rich_chars(cd["title"])}</div></div></div>')
    la = c.L(a)
    c.js.append(f"tl.fromTo('#{cid}-in .chn',{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.5,ease:'expo.out'}},{la});")
    c.js.append(f"tl.fromTo('#{cid}-l',{{scaleX:0}},{{scaleX:1,duration:.7,ease:'expo.inOut'}},{la+0.1});")
    c.js.append(f"tl.fromTo('#{cid}-in .c',{{opacity:0,yPercent:60}},{{opacity:1,yPercent:0,duration:.5,ease:'expo.out',stagger:.035}},{la+0.25});")
    c.js.append(f"tl.to('#{cid}-in',{EXIT},{c.L(b)-0.34});")
    sfx(a, "whoosh", 0.25, 0.05)

def build_swap(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    r1, r2_, f1, f2 = c.uid("w"), c.uid("w"), c.uid("f"), c.uid("f")
    rows = cd.get("rows", [(136.8, "去年", "选角", "演员", "追着问档期"), (143.68, "今年", "演员", "项目方", "追着要项目")])
    (ta, ya, wa1, wa2, na), (tb, yb, wb1, wb2, nb) = rows
    inner = (f'<div class="lb"><i class="dot"></i>{html.escape(cd.get("label", "WHO CHASES WHOM"))}</div>'
             f'<div id="{r1}" class="sw2"><span class="yr">{ya}</span><span class="who">{wa1}</span><span id="{f1}" class="flow"><i></i></span><span class="who">{wa2}</span><span class="why">{na}</span></div>'
             f'<div id="{r2_}" class="sw2"><span class="yr l">{yb}</span><span class="who">{wb1}</span><span id="{f2}" class="flow l"><i></i></span><span class="who">{wb2}</span><span class="why l">{nb}</span></div>')
    wrap_card(c, cd, a, b, inner)
    for rid, fid, t in ((r1, f1, ta), (r2_, f2, tb)):
        row_in(c, rid, m(t))
        c.js.append(f"tl.fromTo('#{fid} i',{{xPercent:-120}},{{xPercent:260,duration:1.1,ease:'power2.inOut',repeat:2}},{c.L(m(t))+0.3});")
        sfx(m(t), "pop", 0.3)

def build_trend(c, cd):
    a, b = card_span(cd)
    rows = []
    for r in cd["rows"]:
        rid, pid = c.uid("t"), c.uid("pl")
        up = r["dir"] == "up"
        pts = "0,70 60,52 120,58 180,34 240,22 300,6" if up else "0,8 60,14 120,10 180,38 240,52 300,72"
        col = LIME if up else RED
        rows.append(f'<div id="{rid}" class="trow"><span class="tn">{html.escape(r["name"])}</span>'
                    f'<svg class="spark" viewBox="0 0 300 80" width="300" height="80"><polyline id="{pid}" points="{pts}" fill="none" stroke="{col}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="420" stroke-dashoffset="420"/></svg>'
                    f'<span class="tv">{rich(r["note"])}</span></div>')
        row_in(c, rid, m(r["t"]))
        c.js.append(f"tl.fromTo('#{pid}',{{strokeDashoffset:420}},{{strokeDashoffset:0,duration:1.1,ease:'power2.inOut'}},{c.L(m(r['t']))+0.2});")
        sfx(m(r["t"]), "ping" if up else "error", 0.25 if up else 0.12)
    inner = f'<div class="lb"><i class="dot"></i>{html.escape(cd["label"])}</div>' + "".join(rows)
    wrap_card(c, cd, a, b, inner)

def build_dumbbell(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    did = c.uid("db")
    v = cd["variant"]
    md = mode_at(a + 0.01)
    parts = [f'<div id="{did}-bar" class="dbar"></div>',
             f'<div id="{did}-L" class="dw L"><span>{html.escape(cd["left_label"])}</span></div>',
             f'<div id="{did}-R" class="dw R"><span>{html.escape(cd["right_label"])}</span></div>',
             f'<div id="{did}-mid" class="dmid">{html.escape(cd["mid_label"])}</div>']
    js = []
    T = lambda t: c.L(m(t))
    tb = T(cd["t_build"])
    js.append(f"tl.fromTo('#{did}-bar',{{scaleX:0}},{{scaleX:1,duration:.8,ease:'expo.inOut'}},{tb});")
    js.append(f"tl.fromTo(['#{did}-L','#{did}-R'],{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:.6,ease:'back.out(1.6)',stagger:.12}},{tb+0.45});")
    sfx(m(cd["t_build"]) + 0.45, "pop", 0.35)
    def items(lst, side):
        out = []
        for t, s in lst:
            iid = c.uid("di")
            out.append(f'<div id="{iid}" class="dit">{html.escape(s)}</div>')
            js.append(f"tl.fromTo('#{iid}',{{opacity:0,y:16}},{{opacity:1,y:0,duration:.45,ease:'expo.out'}},{T(t)});")
            sfx(m(t), "click-soft", 0.6)
        return f'<div class="dlist {side}">{"".join(out)}</div>'
    if v in ("intro", "choose"):
        parts.append(items(cd.get("left_items", []), "L"))
        parts.append(items(cd.get("right_items", []), "R"))
    if v == "intro":
        js.append(f"tl.to(['#{did}-L','#{did}-R'],{{scale:1.16,duration:.9,ease:'power3.inOut'}},{T(cd['grow_t'])});")
        js.append(f"tl.to('#{did}-bar',{{scaleY:.28,backgroundColor:'{RED}',duration:.9,ease:'power3.inOut'}},{T(cd['thin_t'])});")
        js.append(f"tl.fromTo('#{did}-mid',{{opacity:0,y:-10}},{{opacity:1,y:0,duration:.5,ease:'expo.out'}},{T(cd['thin_t'])+0.4});")
        sfx(m(cd["grow_t"]), "impact-bass-2", 0.16); sfx(m(cd["thin_t"]) + 0.3, "error", 0.12)
    if v == "squeeze":
        js.append(f"tl.to('#{did}-bar',{{backgroundColor:'{RED}',duration:.5}},{T(cd['tags'][0][0])});")
        tags = []
        for t, s in cd["tags"]:
            iid = c.uid("tg")
            tags.append(f'<span id="{iid}" class="dtag">{html.escape(s)}</span>')
            js.append(f"tl.fromTo('#{iid}',{{opacity:0,y:-18,scale:.8}},{{opacity:1,y:0,scale:1,duration:.4,ease:'back.out(2)'}},{T(t)});")
            sfx(m(t), "pop", 0.3)
        parts.append(f'<div class="dtags">{"".join(tags)}</div>')
        js.append(f"tl.fromTo('#{did}-mid',{{opacity:0}},{{opacity:1,duration:.4}},{T(cd['tags'][0][0])});")
        for side, (t, s) in (("L", cd["left_push"]), ("R", cd["right_push"])):
            iid = c.uid("pu")
            parts.append(f'<div id="{iid}" class="dpush {side}"><b>{"→" if side=="L" else "←"}</b>{html.escape(s)}</div>')
            js.append(f"tl.fromTo('#{iid}',{{opacity:0,x:{-80 if side=='L' else 80}}},{{opacity:1,x:0,duration:.7,ease:'expo.out'}},{T(t)});")
            sfx(m(t), "whoosh", 0.22, 0.05)
        js.append(f"tl.to('#{did}-bar',{{scaleX:.55,duration:2.4,ease:'power2.inOut'}},{T(cd['right_push'][0])});")
    if v == "choose":
        js.append(f"tl.fromTo(['#{did}-L span','#{did}-R span'],{{opacity:.5}},{{opacity:1,duration:.3}},{T(cd['left_t'])});")
        ok = c.uid("ok")
        okt = cd.get("ok_text", "✓ 都是好方向")
        parts.append(f'<div id="{ok}" class="dok"><span>{okt}</span><span>{okt}</span></div>')
        js.append(f"tl.fromTo('#{ok} span',{{opacity:0,scale:.7}},{{opacity:1,scale:1,duration:.4,ease:'back.out(2)',stagger:.12}},{T(cd['ok_t'])});")
        js.append(f"tl.to('#{did}-bar',{{backgroundColor:'{RED}',scaleY:.5,duration:.6}},{T(cd['mid_t'])});")
        js.append(f"tl.fromTo('#{did}-mid',{{opacity:0,y:-10}},{{opacity:1,y:0,duration:.5,ease:'expo.out'}},{T(cd['mid_t'])});")
        sfx(m(cd["ok_t"]), "pop", 0.3); sfx(m(cd["mid_t"]), "impact-bass-1", 0.18)
    head = cd.get("label") or {"intro": "MARKET SHAPE · 哑铃结构", "squeeze": "被挤压的中间层", "choose": "你更靠近哪一头？"}[v]
    inner = f'<div class="lb"><i class="dot"></i>{head}</div><div id="{did}" class="db {v}">' + "".join(parts) + "</div>"
    wrap_card(c, cd, a, b, inner, w=960)
    c.js.extend(js)

def build_ledger(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    T = lambda t: c.L(m(t))
    up, dn, book, sk, tr = c.uid("u"), c.uid("d"), c.uid("bk"), c.uid("sk"), c.uid("tf")
    upx, dnx = cd.get("up", ("作为 [流量]", "升值 ↑")), cd.get("down", ("作为 演员", "贬值 ↓"))
    cols = cd.get("cols", ("成本栏 COST", "收入栏 REVENUE"))
    toks = cd.get("tokens", ("演技", "流量"))
    inner = (f'<div class="lb"><i class="dot"></i>{html.escape(cd.get("label", "同一批演员 · 两种身份"))}</div>'
             f'<div class="lg2"><div id="{up}" class="lgr"><span>{rich(upx[0])}</span><b class="l">{upx[1]}</b></div>'
             f'<div id="{dn}" class="lgr"><span>{rich(dnx[0])}</span><b class="r">{dnx[1]}</b></div></div>'
             f'<div id="{book}" class="book"><div class="bh">{html.escape(cd.get("title", "出钱人的账本"))}</div>'
             f'<div class="bcols"><div class="bc"><div class="bct r">{cols[0]}</div><i></i><i></i><i></i></div>'
             f'<div class="bc"><div class="bct l">{cols[1]}</div><i></i><i></i><i></i></div></div>'
             f'<div id="{sk}" class="tok r">{toks[0]}</div><div id="{tr}" class="tok l">{toks[1]}</div></div>')
    wrap_card(c, cd, a, b, inner, w=CARD_W + 20)
    for i_, t in ((up, cd["up_t"]), (dn, cd["down_t"])):
        row_in(c, i_, m(t)); sfx(m(t), "ping", 0.25)
    c.js.append(f"tl.fromTo('#{book}',{{opacity:0,y:30,rotationX:30,transformPerspective:1200}},{{opacity:1,y:0,rotationX:0,duration:.8,ease:'expo.out'}},{T(cd['book_t'])});")
    sfx(m(cd["book_t"]), "whoosh", 0.22, 0.05)
    for i_, t in ((sk, cd["skill_t"]), (tr, cd["traffic_t"])):
        c.js.append(f"tl.fromTo('#{i_}',{{opacity:0,y:-140,rotation:-10}},{{opacity:1,y:0,rotation:0,duration:.6,ease:'bounce.out'}},{T(t)});")
        sfx(m(t) + 0.3, "impact-bass-1", 0.16)

def build_grid(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    T = lambda t: c.L(m(t))
    gid, one, five, ok, lead = c.uid("g"), c.uid("o"), c.uid("f"), c.uid("ok"), c.uid("ld")
    hits1, hits5 = [37], [37, 12, 58, 81, 66]
    cells = "".join(f'<i class="gc{" h1" if i in hits1 else ""}{" h5" if i in hits5 and i not in hits1 else ""}"></i>' for i in range(100))
    txt = cd.get("texts", ("投 <b>100</b> 部戏", "爆 [1] 部", "爆 [5] 部", "就非常够本"))
    inner = (f'<div class="lb"><i class="dot"></i>{html.escape(cd.get("label", "行业好的时候 · 投资方的算法"))}</div>'
             f'<div class="gridw"><div id="{gid}" class="grid">{cells}</div>'
             f'<div class="gtx"><div id="{lead}" class="gl1">{txt[0]}</div><div id="{one}" class="gl2">{rich(txt[1])}</div><div id="{five}" class="gl2">{rich(txt[2])}</div>'
             f'<div id="{ok}" class="stamp lime sm">{html.escape(txt[3])}</div></div></div>')
    wrap_card(c, cd, a, b, inner)
    c.js.append(f"tl.fromTo('#{gid} .gc',{{opacity:0,scale:.3}},{{opacity:1,scale:1,duration:.3,ease:'power2.out',stagger:{{each:.006,from:'start'}}}},{c.L(a)+0.3});")
    row_in(c, lead, a + 0.3)
    row_in(c, one, m(cd["t_one"])); row_in(c, five, m(cd["t_five"]))
    c.js.append(f"tl.to('#{gid} .h1',{{backgroundColor:'{LIME}',boxShadow:'0 0 18px {LIME}',duration:.25}},{T(cd['t_one'])});")
    c.js.append(f"tl.to('#{gid} .h5',{{backgroundColor:'{LIME}',boxShadow:'0 0 18px {LIME}',duration:.25,stagger:.07}},{T(cd['t_five'])});")
    row_in(c, ok, m(cd["t_ok"]), "stamp")
    sfx(m(cd["t_one"]), "ping", 0.35); sfx(m(cd["t_five"]), "pop", 0.3)

def build_jobs(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    T = lambda t: c.L(m(t))
    head, foot = c.uid("jh"), c.uid("jf")
    tiles = []
    for t, s in cd["items"]:
        jid, pid = c.uid("j"), c.uid("jp")
        tiles.append(f'<div id="{jid}" class="job"><div class="jn">{html.escape(s)}</div>'
                     f'<svg viewBox="0 0 200 60" width="200" height="60"><polyline id="{pid}" points="0,6 50,14 90,12 130,34 170,44 200,56" fill="none" stroke="{RED}" stroke-width="5" stroke-linecap="round" stroke-dasharray="260" stroke-dashoffset="260"/></svg>'
                     f'<div class="jp">{cd.get("unit", "价格 ↓")}</div></div>')
        c.js.append(f"tl.fromTo('#{jid}',{{opacity:0,scale:.85,y:20}},{{opacity:1,scale:1,y:0,duration:.45,ease:'back.out(1.8)'}},{T(t)});")
        c.js.append(f"tl.fromTo('#{pid}',{{strokeDashoffset:260}},{{strokeDashoffset:0,duration:.8,ease:'power2.inOut'}},{T(t)+0.2});")
        sfx(m(t), "pop", 0.28)
    fk, fv = cd.get("foot", ("能把步骤说清楚的", "{价格都会往下走}"))
    inner = (f'<div class="lb"><i class="dot"></i>{html.escape(cd.get("label", "AI × 所有行业"))}</div>'
             f'<div id="{head}" class="row tx">{rich(cd.get("head", "把 [手艺] 变得更便宜"))}</div>'
             f'<div class="jobs">{"".join(tiles)}</div>'
             f'<div id="{foot}" class="row kv"><span class="k">{html.escape(fk)}</span><span class="v">{rich(fv)}</span></div>')
    wrap_card(c, cd, a, b, inner)
    row_in(c, head, m(cd["t_head"])); row_in(c, foot, m(cd["t_foot"]))

def build_versus(c, cd):
    a, b = m(cd["t0"]), m(cd["t1"])
    T = lambda t: c.L(m(t))
    def col(items, cls):
        out = []
        for t, s in items:
            iid = c.uid("v")
            out.append(f'<div id="{iid}" class="vi">{rich(s)}</div>')
            c.js.append(f"tl.fromTo('#{iid}',{{opacity:0,x:{-24 if cls=='L' else 24}}},{{opacity:1,x:0,duration:.5,ease:'expo.out'}},{T(t)});")
            sfx(m(t), "click-soft", 0.55)
        return "".join(out)
    lf, rf, rh = c.uid("lf"), c.uid("rf"), c.uid("rh")
    (lh, lsub), (rhd, rsub) = cd.get("heads", (("演技", "SKILL"), ("票房", "BOX OFFICE")))
    inner = (f'<div class="lb"><i class="dot"></i>{html.escape(cd.get("label", "在你的行业里"))}</div><div class="vs">'
             f'<div class="vcol"><div class="vh">{lh}</div><div class="vsub">{lsub}</div>{col(cd["left"], "L")}<div id="{lf}" class="vf r">{cd["left_foot"][1]}</div></div>'
             '<div class="vmid">VS</div>'
             f'<div class="vcol"><div id="{rh}" class="vh l">{rhd}</div><div class="vsub">{rsub}</div>{col(cd["right"], "R")}<div id="{rf}" class="vf l">{cd["right_foot"][1]}</div></div></div>')
    wrap_card(c, cd, a, b, inner, w=980)
    c.js.append(f"tl.fromTo('#{rh}',{{opacity:.25}},{{opacity:1,duration:.4}},{T(cd['right_t'])});")
    for i_, t in ((lf, cd["left_foot"][0]), (rf, cd["right_foot"][0])):
        c.js.append(f"tl.fromTo('#{i_}',{{opacity:0,scale:1.4}},{{opacity:1,scale:1,duration:.35,ease:'power4.out'}},{T(t)});")
        sfx(m(t), "impact-bass-1", 0.18)

def build_finale(c, cd):
    a, b = m(cd["t0"]), min(DUR, m(cd["t1"]))
    rows = []
    for t, s in cd["rows"]:
        rid = c.uid("fl")
        rows.append((rid, m(t), s))
    # one line at a time, centred in the chest zone, big
    for i, (rid, t, s) in enumerate(rows):
        end = rows[i + 1][1] if i + 1 < len(rows) else m(cd["t_end"])
        fs, body = fit_text(s, SAFE["right"] - SAFE["left"], 104, "fin"); screen_text(t, end, s)
        c.html.append(f'<div id="{rid}" class="clip slot" data-start="{c.L(t)}" data-duration="{r2(end-t)}" data-track-index="{3+i%2}">'
                      f'<div id="{rid}-in" class="fin" style="font-size:{fs}px">{body}</div></div>')
        c.js.append(f"tl.fromTo('#{rid}-in .c',{{opacity:0,yPercent:70,filter:'blur(10px)'}},{{opacity:1,yPercent:0,filter:'blur(0px)',duration:.5,ease:'expo.out',stagger:.03}},{c.L(t)});")
        c.js.append(f"tl.to('#{rid}-in',{{opacity:0,y:-20,filter:'blur(8px)',duration:.25,ease:'power2.in'}},{c.L(end)-0.27});")
    eid = c.uid("end")
    te = m(cd["t_end"])
    c.html.append(f'<div id="{eid}" class="clip slot" data-start="{c.L(te)}" data-duration="{r2(b-te)}" data-track-index="5">'
                  f'<div id="{eid}-bg" class="endbg"></div><div id="{eid}-in" class="endc">'
                  + "".join(f'<div class="enl{" l" if i % 2 else ""}">{html.escape(x)}</div>' for i, x in enumerate(cd.get("end_lines", ["演技 · 越来越便宜", "票房 · 越来越贵"])))
                  + f'<div class="enq">{html.escape(cd.get("end_q", "你在哪一头？"))}</div></div></div>')
    c.js.append(f"tl.fromTo('#{eid}-bg',{{opacity:0}},{{opacity:1,duration:.5}},{c.L(te)});")
    c.js.append(f"tl.fromTo('#{eid}-in > div',{{opacity:0,y:30,filter:'blur(10px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.6,ease:'expo.out',stagger:.22}},{c.L(te)+0.1});")
    peak = m(cd.get("peak_t", cd["rows"][1][0]))   # the line the riser builds into
    sfx(peak, "impact-bass-2", 0.3)
    sfx(peak - (SFX_DUR["riser"] - 0.4), "riser", 0.10)   # the riser's top lands on the line (10 s library / 2.5 s soft pack)
    sfx(te, "impact-bass-1", 0.22)


# ---------------------------------------------------------------- benchmark components (2026-11)
import random
MEDIA_DIR = os.path.join(HF, "assets", "media")
def media_credit(name):
    p = os.path.join(MEDIA_DIR, "CREDITS.json")
    c = json.load(open(p)).get(name) if os.path.exists(p) else None
    if not c: return ""
    # v2.14: name the real source -- show stills and collages are not Commons files (the line used to say so for every photo)
    src_ = c.get("source") or ("Wikimedia Commons" if "wikimedia" in (c.get("page") or "") else "")
    return "图：" + " · ".join(x for x in (c["author"], c["license"], src_) if x)

def blurred_fill(name, src):
    """pre-rendered blurred + darkened copy for the frame fill (no CSS filters on media)"""
    out = os.path.join(MEDIA_DIR, f"_fill_{name}.jpg")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        from PIL import Image, ImageFilter, ImageEnhance
        im = Image.open(src).convert("RGB")
        # tiny + heavy blur + near-black: reads as tone and colour, never as a recognisable blown-up picture
        im = im.resize((135, max(1, round(im.height * 135 / im.width)))).filter(ImageFilter.GaussianBlur(6)).resize((540, round(im.height * 540 / im.width)), Image.BICUBIC)
        im = ImageEnhance.Brightness(im.filter(ImageFilter.GaussianBlur(14))).enhance(0.2)
        ImageEnhance.Color(im).enhance(0.5).save(out, quality=88)
    return f"assets/media/_fill_{name}.jpg"

BAND = {"GFX": (500, 680), "FULL": (0, 1920), "PIP_TL": (600, 600), "PIP_TR": (600, 600),
        "PIP_BL": (290, 820), "PIP_BR": (290, 820), "AVATAR": (622, 560)}
if EDITORIAL:   # footage windows grow into the frame plan above (avatar 280-560, window 620-1300, caption 1360)
    BAND.update(GFX=(560, 720), **{md: (ZONES[md][0], ZONES[md][1] - ZONES[md][0]) for md in ("AVATAR", "PIP_TL", "PIP_TR", "PIP_BL", "PIP_BR")})

def fit_title(t, cap=140, width=740):
    """font size so a .tc-t line (letter-spacing .12em) fits inside the frame"""
    n = len(re.sub(r"[\[\]{}]", "", t))
    return min(cap, int(width / max(1, n * 1.12)))

XF = 0.45   # v2.14 cross-dissolve length between back-to-back real material (photo / footage), seconds
def _xfade(cd, a, b):
    """(fade_in_over_previous, fade_out_into_next) for a material card: true when the neighbouring card is real material that
    starts within 0.2 s, so the two overlap by XF and dissolve (the user, 2026-11-12: 照片、视频之间切换的节奏和淡入淡出要优化)"""
    cs = spec.CARDS
    try: i = next(k for k, x in enumerate(cs) if x is cd)
    except StopIteration: return False, False
    mat = ("media", "clip")
    prv = cs[i - 1] if i > 0 else None; nxt = cs[i + 1] if i + 1 < len(cs) else None
    xin = bool(prv and prv["kind"] in mat and 0 <= a - m(prv["t1"]) < 0.2)
    xout = bool(nxt and nxt["kind"] in mat and 0 <= m(nxt["t0"]) - b < 0.2)
    return xin, xout

def build_media_items(c, cd):
    """several real photos cut on the words in one band, under one documentary label (e.g. "只要清华北大":
    Tsinghua's gate on 清华, Peking University's plaque on 北大). items=[(src_t, name[, pos])]"""
    a, b = m(cd["t0"]), m(cd["t1"])
    xin, xout = _xfade(cd, a, b)   # v2.14: back-to-back real material dissolves into the next instead of cutting
    if xout: b = b + XF
    md = mode_at(a + 0.01)
    top, h = cd.get("band", BAND.get(md, BAND["GFX"]))
    mid = c.uid("mi")
    items = cd["items"]
    parts, creds = [], []
    for k, it in enumerate(items):
        name = it[1]; src = os.path.join(MEDIA_DIR, name + ".jpg")
        if md == "GFX":   # a full-frame fill only when nobody is on screen (it would cover the avatar)
            parts.append(f'<div id="{mid}-f{k}" class="md-fill" style="background-image:url({blurred_fill(name, src)})"></div>')
        cr = media_credit(name)
        if cr and cr.replace("图：", "") not in creds: creds.append(cr.replace("图：", ""))   # once per source
    PRINT = cd.get("frame") == "print"   # v2.14: the photo as a framed print that drops in and settles (the user: "有框框的设计就很好")
    parts.append(f'<div class="md-band{" md-prints" if PRINT else ""}" style="top:{top}px;height:{h}px">')
    for k, it in enumerate(items):
        pos = it[2] if len(it) > 2 else "50% 50%"
        if PRINT:
            from PIL import Image as _Im
            iw_, ih_ = _Im.open(os.path.join(MEDIA_DIR, it[1] + ".jpg")).size
            ph_ = (h - 150) * 0.90; pw_ = ph_ * iw_ / ih_   # the area above the label: the label sits under the print, not on it
            if pw_ > 1080 * 0.80: pw_ = 1080 * 0.80; ph_ = pw_ * ih_ / iw_
            parts.append(f'<div id="{mid}-p{k}" class="mi-print" style="width:{pw_ + 24:.0f}px;height:{ph_ + 24:.0f}px">'
                         f'<img id="{mid}-i{k}" src="assets/media/{it[1]}.jpg" alt=""></div>')
        else:
            parts.append(f'<img id="{mid}-i{k}" class="mi-img" src="assets/media/{it[1]}.jpg" style="object-position:{pos}" alt="">')
    parts.append('<i class="md-vig"></i>')
    if creds: parts.append(f'<div class="md-cr">{html.escape("图：" + " · ".join(creds))}</div>')
    parts.append("</div>")
    if cd.get("label"):
        lab = rich_kw(c, cd["label"], cd.get("label_t", cd["t0"])); screen_text(m(cd.get("label_t", cd["t0"])), b, cd["label"])
        parts.append(f'<div id="{mid}-lb" class="bv-lb" style="top:{top + h - 150}px"><span id="{mid}-lbi" class="bv-li">{lab}</span></div>')
    c.html.append(f'<div id="{mid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="6">' + "".join(parts) + "</div>")
    la, lb = c.L(a), c.L(b)
    c.js.append(f"tl.fromTo('#{mid}',{{opacity:0,filter:'blur(6px)'}},{{opacity:1,filter:'blur(0px)',duration:{XF if xin else .4},ease:'power2.out'}},{la});")
    moves = [(1.0, 1.07, 0, -20), (1.08, 1.0, 0, 0), (1.0, 1.06, 0, 20)]
    if PRINT:
        rots = [-2.6, 2.2, -1.4, 1.8]
        for k, it in enumerate(items):
            t0 = max(a, m(it[0])); t1 = m(items[k + 1][0]) if k + 1 < len(items) else b; r = rots[k % len(rots)]
            el = f"#{mid}-p{k}"
            c.js.append(f"tl.set('{el}',{{opacity:0,rotation:{r}}},0);")
            # drops in tilted and a little large, settles with a small overshoot; later prints land on top of earlier ones
            c.js.append(f"tl.fromTo('{el}',{{opacity:0,y:80,rotation:{r * 3.2},scale:1.08}},{{opacity:1,y:0,rotation:{r},scale:1,duration:.75,ease:'back.out(1.4)'}},{r2(c.L(t0))});")
            c.js.append(f"tl.to('{el}',{{scale:1.035,duration:{r2(max(.5, t1 - t0 - .75))},ease:'none'}},{r2(c.L(t0) + .75)});")
            if k + 1 < len(items):
                c.js.append(f"tl.to('{el}',{{opacity:.5,x:{-70 if k % 2 == 0 else 70},scale:.92,duration:.55,ease:'power2.inOut'}},{r2(c.L(t1))});")
            if os.path.exists(os.path.join(HF, "assets", "sfx", "click-soft.mp3")): sfx(t0, "click-soft", 0.18)
    for k, it in enumerate(items):
        if PRINT: break
        t0 = max(a, m(it[0])); t1 = m(items[k + 1][0]) if k + 1 < len(items) else b
        s0, s1, x0, x1 = moves[k % len(moves)]
        for el in [f"{mid}-i{k}"] + ([f"{mid}-f{k}"] if md == "GFX" else []):   # hard cut on the word
            c.js.append(f"tl.set('#{el}',{{opacity:0}},0);")
            c.js.append(f"tl.set('#{el}',{{opacity:1}},{r2(c.L(t0))});")
            if k + 1 < len(items): c.js.append(f"tl.set('#{el}',{{opacity:0}},{r2(c.L(t1))});")
        c.js.append(f"tl.fromTo('#{mid}-i{k}',{{scale:{s0},x:{x0}}},{{scale:{s1},x:{x1},duration:{r2(t1 - t0)},ease:'none',immediateRender:false}},{r2(c.L(t0))});")
    if cd.get("label"):
        lt = c.L(m(cd["label_t"])) if "label_t" in cd else la + 0.25
        c.js.append(f"tl.fromTo('#{mid}-lbi',{{yPercent:110}},{{yPercent:0,duration:.6,ease:'power3.out'}},{r2(lt)});")
    c.js.append(f"tl.to('#{mid}',{{opacity:0,duration:{XF if xout else .35},ease:'power1.inOut'}},{r2(lb-(XF if xout else .36))});")

def build_media(c, cd):
    """real photo in a band (or full frame) over its own blurred fill; slow push; optional title / name tag"""
    if cd.get("items"): return build_media_items(c, cd)
    a, b = m(cd["t0"]), m(cd["t1"])
    name = cd["src"]
    src = os.path.join(MEDIA_DIR, name + ".jpg")
    md = mode_at(a + 0.01)
    top, h = cd.get("band", BAND.get(md, BAND["GFX"]))
    mid = c.uid("md")
    fill = blurred_fill(name, src) if md == "GFX" or "band" in cd else None   # no full-frame fill over an avatar
    img_src = mono_copy_full(name) if cd.get("mono") else f"assets/media/{name}.jpg"
    pos = cd.get("pos")
    if not pos:   # portrait photo in a landscape window: keep the face (upper third) in frame
        from PIL import Image
        with Image.open(src) as im_: pos = "50% 22%" if im_.height > im_.width else "50% 50%"
    parts = [f'<div class="md-fill" style="background-image:url({fill})"></div>' if fill else "",
             f'<div class="md-band" style="top:{top}px;height:{h}px"><img id="{mid}-img" src="{img_src}" style="object-position:{pos}" alt="">'
             f'<i class="md-vig"></i>']
    if cd.get("lower"):
        cn, en, role = (list(cd["lower"]) + ["", ""])[:3]
        parts.append(f'<div id="{mid}-lt" class="md-lt"><em>{html.escape(en)}</em><b>{html.escape(cn)}</b><span>{html.escape(role)}</span></div>')
    cr = cd.get("credit", media_credit(name))
    if cr: parts.append(f'<div class="md-cr">{html.escape(cr)}</div>')
    parts.append("</div>")
    if cd.get("title"):
        parts.append(f'<div id="{mid}-tt" class="md-tt" style="top:{top + h // 2 - 90}px"><div class="tc-t" style="font-size:{fit_title(cd["title"])}px">{rich_chars(cd["title"])}</div>'
                     + (f'<div class="tc-e">{html.escape(cd.get("en", ""))}</div>' if cd.get("en") else "") + "</div>")
    c.html.append(f'<div id="{mid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="6">' + "".join(parts) + "</div>")
    la, lb = c.L(a), c.L(b)
    moves = [(1.0, 1.08, 0, -24), (1.12, 1.0, 0, 0), (1.0, 1.06, 0, 24), (1.06, 1.06, -30, 30)]   # push L / pull out / push R / pan
    k_ = len([h for h in c.html if 'md-band' in h]) % len(moves)
    s0, s1, x0, x1 = moves[k_]
    if "push" in cd: s0, s1, x0, x1 = 1.0, cd["push"], 0, cd.get("drift", -24)
    c.js.append(f"tl.fromTo('#{mid}',{{opacity:0}},{{opacity:1,duration:.18,ease:'none'}},{la});")
    c.js.append(f"tl.fromTo('#{mid}-img',{{scale:{s0},x:{x0}}},{{scale:{s1},x:{x1},duration:{r2(b-a)},ease:'none'}},{la});")
    if cd.get("lower"):
        c.js.append(f"tl.fromTo('#{mid}-lt',{{opacity:0,x:-30,clipPath:'inset(0% 100% 0% 0%)'}},{{opacity:1,x:0,clipPath:'inset(0% 0% 0% 0%)',duration:.6,ease:'expo.out'}},{la+0.35});")
    if cd.get("title"):
        c.js.append(f"tl.fromTo('#{mid}-tt .c',{{opacity:0,y:28,filter:'blur(14px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.7,ease:'expo.out',stagger:.05}},{la+0.15});")
        c.js.append(f"tl.fromTo('#{mid}-tt',{{scale:1}},{{scale:1.05,duration:{r2(b-a)},ease:'none'}},{la});")
    c.js.append(f"tl.to('#{mid}',{{opacity:0,duration:.16}},{r2(lb-0.17)});")

def build_titlecard(c, cd):
    """chapter-scale title: kicker + metallic title + wide-tracked English over moving particles or a photo"""
    a, b = m(cd["t0"]), m(cd["t1"])
    tid = c.uid("tc")
    rng = random.Random(len(cd["title"]) * 97 + int(cd["t0"] * 10))
    bg = cd.get("bg", "particles")
    if bg.startswith("media:"):
        name = bg[6:]
        back = f'<div class="md-fill" style="background-image:url({blurred_fill(name, os.path.join(MEDIA_DIR, name + ".jpg"))})"></div><img id="{tid}-ph" class="tc-ph" src="assets/media/{name}.jpg" alt="">'
    else:
        dots = "".join(f'<i class="pt" style="left:{rng.uniform(0,1080):.0f}px;top:{rng.uniform(200,2100):.0f}px;width:{(sz:=rng.choice([2,2,3,3,4,6]))}px;height:{sz}px;opacity:{rng.uniform(.25,.9):.2f}"></i>' for _ in range(80))
        back = f'<div class="tc-bg"><i class="tc-glow"></i>{dots}</div>'
    c.html.append(f'<div id="{tid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="6">{back}'
                  f'<div id="{tid}-in" class="tc-in"><div class="tc-k"><i></i>{html.escape(cd.get("kicker", ""))}<i></i></div>'
                  f'<div class="tc-t" style="font-size:{fit_title(cd["title"])}px">{rich_chars(cd["title"])}</div><div class="tc-e">{html.escape(cd.get("en", ""))}</div></div></div>')
    la, lb, d = c.L(a), c.L(b), r2(b - a)
    if bg.startswith("media:"):
        c.js.append(f"tl.fromTo('#{tid}-ph',{{scale:1.14}},{{scale:1.02,duration:{d},ease:'power1.out'}},{la});")
    else:
        c.js.append(f"tl.fromTo('#{tid} .pt',{{y:0}},{{y:-420,duration:{d},ease:'none',stagger:{{each:0.0,from:'random'}}}},{la});")
        c.js.append(f"tl.fromTo('#{tid} .tc-glow',{{scale:.8,opacity:.5}},{{scale:1.25,opacity:1,duration:{d},ease:'sine.out'}},{la});")
    c.js.append(f"tl.fromTo('#{tid}-in .tc-t .c',{{opacity:0,y:34,filter:'blur(16px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.8,ease:'expo.out',stagger:.06}},{la+0.08});")
    c.js.append(f"tl.fromTo('#{tid}-in .tc-k',{{opacity:0,scaleX:1.3}},{{opacity:1,scaleX:1,duration:.9,ease:'expo.out'}},{la+0.25});")
    c.js.append(f"tl.fromTo('#{tid}-in .tc-e',{{opacity:0}},{{opacity:1,duration:.6}},{la+0.55});")
    c.js.append(f"tl.fromTo('#{tid}-in',{{scale:1}},{{scale:1.06,duration:{d},ease:'none'}},{la});")
    c.js.append(f"tl.to('#{tid}-in',{{opacity:0,filter:'blur(10px)',duration:.25}},{r2(lb-0.27)});")
    sfx(a, "impact-bass-2", 0.2)
    sfx(a, "whoosh-cinematic", 0.12, 0.6)

def build_number(c, cd):
    """big metallic number with a slot-machine digit roll; label above, English below"""
    a, b = m(cd["t0"]), m(cd["t1"])
    t_in = m(cd.get("t_in", cd["t0"]))
    cols = []
    for ch in cd["value"]:
        if ch.isdigit():
            strip = "".join(f"<span>{k % 10}</span>" for k in range(20))
            cols.append(f'<span class="nb-col"><span class="nb-strip" data-d="{ch}">{strip}</span></span>')
        else:
            cols.append(f'<span class="nb-sym">{html.escape(ch)}</span>')
    # v2.10: value and unit always stay on one line inside the safe width (x 150-930): the size gives way, the unit never wraps
    _nb_u = 12 + len(cd.get("unit", "")) * 76
    _nb_f = (690 - _nb_u) / (max(1, len(cd["value"]) + len(cd.get("prefix", ""))) * .713)   # digits measure .713 em in the real player
    nb_style = f' style="font-size:{_nb_f:.0f}px !important"' if _nb_f < 220 else ""
    inner = (f'<div class="nb-l">{html.escape(cd.get("label", ""))}</div>'
             f'<div class="nb-v"{nb_style}>{html.escape(cd.get("prefix", ""))}<span class="nb-digits">{"".join(cols)}</span><span class="nb-u">{html.escape(cd.get("unit", ""))}</span></div>'
             f'<div class="nb-e">{html.escape(cd.get("en", ""))}</div>')
    if cd.get("items"):   # v2.8 roadmap: name what is coming, so the structure is clear from the start
        rm = c.uid("rm")
        # v2.8.1: one row only when it fits the safe width (x 150-930); otherwise a centred column, never clipped
        _w = sum(len(x) for x in cd["items"]) * 50 + len(cd["items"]) * 48 + (len(cd["items"]) - 1) * 45
        inner += (f'<div id="{rm}" class="nb-rm{" col" if _w > 760 else ""}">' + '<i class="sep"></i>'.join(f'<span><b>{"①②③④⑤"[k]}</b>{html.escape(x)}</span>' for k, x in enumerate(cd["items"])) + '</div>')
        c.js.append(f"tl.fromTo('#{rm} span',{{opacity:0,y:12}},{{opacity:1,y:0,duration:.5,ease:'power2.out',stagger:.25}},{c.L(m(cd.get('items_t', cd.get('t_in', cd['t0']))) + 0.9)});")
    if cd.get("promise"):   # v2.8 (v2.8.1: below the roadmap): what the viewer takes away if they stay (e.g. "文末 · 一张能力清单")
        pr = c.uid("pr")
        inner += f'<div id="{pr}" class="nb-pr"><i></i>{html.escape(cd["promise"])}<i></i></div>'
        c.js.append(f"tl.fromTo('#{pr}',{{opacity:0,y:10}},{{opacity:1,y:0,duration:.6,ease:'power2.out'}},{c.L(m(cd.get('promise_t', cd.get('items_t', cd['t0'])))) + (0.9 + 0.25 * len(cd.get('items', [])) + 0.4 if cd.get('items') and 'promise_t' not in cd else 1.6)});")
    kid = wrap_card(c, cd, a, b, inner, glass=False, extra_cls="nb", w=1000)
    lt = c.L(t_in)
    # roll every digit column to its value, rightmost digit settling first (seek-safe: plain fromTo per strip)
    c.js.append(f"[...document.querySelectorAll('#{kid}-in .nb-strip')].reverse().forEach((s,i)=>{{const d=+s.dataset.d;"
                f"tl.fromTo(s,{{yPercent:0,filter:'blur(6px)'}},{{yPercent:-(10+d)*5,filter:'blur(0px)',duration:1.1+i*0.12,ease:'expo.out'}},{lt});}});")
    c.js.append(f"tl.fromTo('#{kid}-in .nb-u',{{opacity:0,x:-16}},{{opacity:1,x:0,duration:.5,ease:'expo.out'}},{lt+0.6});")
    sfx(t_in + 1.0, "ping", 0.32)

def build_place(c, cd):
    """vlog location tag: pin + place (+ English, + time), top-left, drops in and slides out"""
    a, b = m(cd["t0"]), m(cd["t1"])
    pid = c.uid("pl")
    sub = " · ".join(x for x in (cd.get("en", ""), cd.get("time", "")) if x)
    c.html.append(f'<div id="{pid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="6">'
                  f'<div id="{pid}-in" class="plc"><i id="{pid}-pin" class="pin"><i class="pinh"></i></i><div><b>{html.escape(cd["place"])}</b>'
                  + (f'<span>{html.escape(sub)}</span>' if sub else "") + '</div></div></div>')
    la, lb = c.L(a), c.L(b)
    c.js.append(f"tl.fromTo('#{pid}-in',{{opacity:0,x:-40,clipPath:'inset(0% 100% 0% 0%)'}},{{opacity:1,x:0,clipPath:'inset(0% 0% 0% 0%)',duration:.6,ease:'expo.out'}},{la});")
    c.js.append(f"tl.fromTo('#{pid}-pin',{{y:-26,opacity:0}},{{y:0,opacity:1,duration:.5,ease:'bounce.out'}},{la+0.1});")
    c.js.append(f"tl.to('#{pid}-in',{{opacity:0,x:-20,duration:.3,ease:'power2.in'}},{r2(lb-0.32)});")
    sfx(a + 0.1, "pop", 0.18)


def build_montage(c, cd):
    """phrase-matched real-footage montage: one still per beat, each with its own push, hard cuts between"""
    items = cd["items"]                    # [(t, src[, credit])]
    end = m(cd["t1"])
    for k, it in enumerate(items):
        t, src = it[0], it[1]
        t_next = items[k + 1][0] if k + 1 < len(items) else cd["t1"]
        sub = dict(src=src, t0=t, t1=t_next, push=1.10 if k % 2 == 0 else 1.06, drift=(-30 if k % 2 == 0 else 30))
        if len(it) > 2: sub["credit"] = it[2]
        if "band" in cd: sub["band"] = cd["band"]
        if cd.get("mono"): sub["mono"] = True
        if len(it) > 3: sub["pos"] = it[3]
        build_media(c, sub)

def build_cascade(c, cd):
    """research flip-through: real screenshots land on a pile one after another (credibility beat)"""
    a, b = m(cd["t0"]), m(cd["t1"])
    cid = c.uid("cs")
    items = cd["items"]                    # [(t, path under hf/assets, optional caption)]
    rng = random.Random(len(items) * 31 + int(cd["t0"]))
    cards = []
    for k, it in enumerate(items):
        rot = rng.uniform(-6, 6); dx = rng.uniform(-50, 50); dy = rng.uniform(-30, 30)
        cards.append(f'<div class="cs-pos" style="left:{150 + dx:.0f}px;top:{360 + dy:.0f}px;transform:rotate({rot:.1f}deg)"><div id="{cid}-{k}" class="cs-card">'
                     f'<img src="{it[1]}" alt="">' + (f'<span>{html.escape(it[2])}</span>' if len(it) > 2 else "") + '</div></div>')
    c.html.append(f'<div id="{cid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="6"><div class="cs-bg"></div>{"".join(cards)}</div>')
    for k, it in enumerate(items):
        t = c.L(m(it[0]))
        c.js.append(f"tl.fromTo('#{cid}-{k}',{{opacity:0,y:240,scale:1.12,filter:'blur(8px)'}},{{opacity:1,y:0,scale:1,filter:'blur(0px)',duration:.45,ease:'expo.out'}},{t});")
        if k: c.js.append(f"tl.to('#{cid}-{k-1}',{{opacity:.55,scale:.94,filter:'blur(3px)',duration:.4}},{t});")
        sfx(m(it[0]), "click-soft", 0.4)
    c.js.append(f"tl.to('#{cid}',{{opacity:0,duration:.2}},{r2(c.L(b)-0.22)});")

def person_cutout(name):
    """Vision person matte -> RGBA cutout PNG next to the photo (cached)"""
    src = os.path.join(MEDIA_DIR, name + ".jpg")
    out = os.path.join(MEDIA_DIR, f"_cut_{name}.png")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        import subprocess
        from PIL import Image, ImageFilter
        mask = os.path.join(MEDIA_DIR, f"_mask_{name}.png")
        subprocess.run([os.path.join(os.environ["THAE_BIN"], "seg"), src, mask], check=True, capture_output=True)
        im = Image.open(src).convert("RGB")
        mk = Image.open(mask).convert("L").resize(im.size).filter(ImageFilter.GaussianBlur(1.2))
        im.putalpha(mk)
        bb = mk.point(lambda v: 255 if v > 60 else 0).getbbox() or (0, 0, im.width, im.height)
        im.crop(bb).save(out)                       # tight crop: the person only
    return f"assets/media/_cut_{name}.png"

def mono_copy(name):
    src = os.path.join(MEDIA_DIR, name + ".jpg")
    out = os.path.join(MEDIA_DIR, f"_bw_{name}.jpg")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        from PIL import Image, ImageEnhance
        from PIL import ImageFilter
        im = ImageEnhance.Contrast(Image.open(src).convert("L")).enhance(1.15)
        im = im.resize((900, round(im.height * 900 / im.width))).filter(ImageFilter.GaussianBlur(5))
        ImageEnhance.Brightness(im).enhance(0.42).convert("RGB").save(out, quality=90)
    return f"assets/media/_bw_{name}.jpg"

def mono_copy_full(name):
    """full-resolution black-and-white version for documentary / emotional beats"""
    src = os.path.join(MEDIA_DIR, name + ".jpg")
    out = os.path.join(MEDIA_DIR, f"_mono_{name}.jpg")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        from PIL import Image, ImageEnhance
        im = ImageEnhance.Contrast(Image.open(src).convert("L")).enhance(1.12)
        im.convert("RGB").save(out, quality=92)
    return f"assets/media/_mono_{name}.jpg"

def build_quote(c, cd):
    """pull-quote: a person's own words over their photo (or the dark ground), big quote mark, attribution"""
    a, b = m(cd["t0"]), m(cd["t1"])
    qid = c.uid("qt")
    # v2.14: a quote breaks at its own punctuation into whole lines, each kept on one line and sized to fit -- free wrapping
    # left "来了。" alone on a second line (the user: no stray glyphs, no new line breaks)
    q_lines = [x.strip() for x in re.split(r"[，。；,;]", cd["text"]) if x.strip()]
    q_fs = max(44, min(76, int(720 / max(1.0, max(glyph_w(x) for x in q_lines) * 1.02))))
    q_body = "".join(f'<div class="qt-l" style="white-space:nowrap">{rich_chars(x)}</div>' for x in q_lines)
    screen_text(m(cd["t0"]), m(cd["t1"]), cd["text"])
    bg = ""
    if cd.get("src"):
        bg = f'<div class="md-fill" style="background-image:url({blurred_fill(cd["src"], os.path.join(MEDIA_DIR, cd["src"] + ".jpg"))})"></div>' \
             f'<img id="{qid}-ph" class="qt-ph" src="{mono_copy_full(cd["src"])}" alt="">'
    c.html.append(f'<div id="{qid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="6">{bg}'
                  f'<div id="{qid}-in" class="qt"><i class="qt-m">“</i><div class="qt-t" style="font-size:{q_fs}px">{q_body}</div>'
                  f'<div class="qt-who">— {html.escape(cd.get("who", ""))}</div></div></div>')
    la = c.L(a)
    if cd.get("src"):
        c.js.append(f"tl.fromTo('#{qid}-ph',{{scale:1.08}},{{scale:1.0,duration:{r2(b-a)},ease:'none'}},{la});")
    c.js.append(f"tl.fromTo('#{qid}-in .qt-m',{{opacity:0,scale:2,y:-30}},{{opacity:1,scale:1,y:0,duration:.6,ease:'expo.out'}},{la+0.05});")
    c.js.append(f"tl.fromTo('#{qid}-in .c',{{opacity:0,y:20}},{{opacity:1,y:0,duration:.35,ease:'power2.out',stagger:.035}},{la+0.25});")
    c.js.append(f"tl.fromTo('#{qid}-in .qt-who',{{opacity:0,x:-20}},{{opacity:1,x:0,duration:.5,ease:'expo.out'}},{la+0.6});")
    c.js.append(f"tl.to('#{qid}',{{opacity:0,duration:.2}},{r2(c.L(b)-0.22)});")
    sfx(a + 0.05, "whoosh", 0.16, 0.05)

def build_behind(c, cd):
    """cold-open / hook: giant keyword(s) BETWEEN a photo and the cut-out person (depth), optional mono photo + name tag"""
    a, b = m(cd["t0"]), m(cd["t1"])
    bid = c.uid("bh")
    name = cd["src"]
    photo = mono_copy(name) if cd.get("mono", True) else f"assets/media/{name}.jpg"
    cut = person_cutout(name)
    words = cd["words"] if isinstance(cd["words"], list) else [cd["words"]]
    pos = cd.get("pos", "50% 22%")          # object-position: keep the face in frame
    wl = "".join(f'<div class="bh-w">{rich_chars(w)}</div>' for w in words)
    lt = ""
    if cd.get("lower"):
        cn, en, role = (list(cd["lower"]) + ["", ""])[:3]
        lt = f'<div id="{bid}-lt" class="md-lt bh-lt"><em>{html.escape(en)}</em><b>{html.escape(cn)}</b><span>{html.escape(role)}</span></div>'
    cr = cd.get("credit", media_credit(name))
    c.html.append(f'<div id="{bid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="6">'
                  f'<div id="{bid}-cam" class="bh-cam"><img class="bh-ph" src="{photo}" style="object-position:{pos}" alt="">'
                  f'<div id="{bid}-words" class="bh-words">{wl}</div>'
                  f'<img class="bh-cut" src="{cut}" style="width:{int(1080 * cd.get("person", 0.8))}px" alt=""></div>{lt}'
                  + (f'<div class="md-cr bh-cr">{html.escape(cr)}</div>' if cr else "") + '</div>')
    la, d = c.L(a), r2(b - a)
    c.js.append(f"tl.fromTo('#{bid}-cam',{{scale:1.12}},{{scale:1.0,duration:{d},ease:'power1.out'}},{la});")
    c.js.append(f"tl.fromTo('#{bid}-words .c',{{opacity:0,scale:1.6,filter:'blur(18px)'}},{{opacity:1,scale:1,filter:'blur(0px)',duration:.55,ease:'expo.out',stagger:.08}},{la+0.12});")
    c.js.append(f"tl.fromTo('#{bid}-words',{{y:0}},{{y:-40,duration:{d},ease:'none'}},{la});")
    if lt:
        c.js.append(f"tl.fromTo('#{bid}-lt',{{opacity:0,x:-30,clipPath:'inset(0% 100% 0% 0%)'}},{{opacity:1,x:0,clipPath:'inset(0% 0% 0% 0%)',duration:.6,ease:'expo.out'}},{la+0.6});")
    c.js.append(f"tl.to('#{bid}',{{opacity:0,duration:.16}},{r2(c.L(b)-0.17)});")
    sfx(a + 0.12, "impact-bass-1", 0.24)

def build_dip(c, cd):
    """dip to black between sections: a breath before the next movement"""
    a, b = m(cd["t0"]), m(cd["t1"])
    did = c.uid("dp")
    c.html.append(f'<div id="{did}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="7"><div id="{did}-k" class="dipk"></div></div>')
    half = r2((b - a) / 2)
    c.js.append(f"tl.fromTo('#{did}-k',{{opacity:0}},{{opacity:1,duration:{half},ease:'power2.in'}},{c.L(a)});")
    c.js.append(f"tl.to('#{did}-k',{{opacity:0,duration:{half},ease:'power2.out'}},{r2(c.L(a)+half)});")


# ---------------------------------------------------------------- editorial list card + mini charts (v2.0)
# Cards must match the real-footage sections in finish, not fall back to flat geometric panels: numbered rows with
# real type hierarchy, hairline dividers, a brush-stroke strike instead of a ruler bar, a conclusion plate instead of
# a rotated outline stamp, area charts with an end marker instead of bare polylines; depth from layered shadows.
BRUSH = ('<svg class="eb-brush" viewBox="0 0 200 24" preserveAspectRatio="none">'   # v2.3: a pen stroke, then a lighter second pass
         '<path d="M2,12.6 C40,11.0 80,12.2 120,10.8 C150,9.8 176,10.4 198,9.4"/>'
         '<path class="dry" d="M10,15.4 C52,14.2 96,15.0 140,13.8 C164,13.1 182,13.5 194,12.8"/></svg>')

def ed_row_in(c, rid, t):
    c.js.append(f"tl.fromTo('#{rid}',{{opacity:0,y:26,filter:'blur(8px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.75,ease:'springFirm'}},{c.L(t)});")

# ---- speech-synced emphasis: a [keyword] lights up when it is said, not when its card lands (less template feel)
_ASR_CHARS = None
def spoken_at(phrase, after_src, within=8.0):
    """source second at which the presenter says `phrase` (first two glyphs), searching just after after_src"""
    global _ASR_CHARS
    if _ASR_CHARS is None:
        _ASR_CHARS = []
        r_ = json.load(open(os.path.join(ROOT, "src/asr.json")))
        for sg in r_["segments"]:
            for w in sg.get("words") or []:
                if dropped(w["start"], w["end"]): continue
                g = [ch for ch in w["word"].strip() if ch.strip()]
                for i, ch in enumerate(g):
                    _ASR_CHARS.append((ch, w["start"] + (w["end"] - w["start"]) * i / max(1, len(g))))
    key = re.sub(r"[\W_]", "", phrase)[:2]
    if not key: return None
    for i, (ch, t) in enumerate(_ASR_CHARS):
        if t < after_src - 0.3 or t > after_src + within: continue
        if "".join(x for x, _ in _ASR_CHARS[i:i + len(key)]) == key: return t
    return None

# v2.3 (2026-11-06): the emphasis is drawn by hand -- plain bright gold (no metal gradient, no glint) and a
# pen-like underline drawn on as the word is said; the conclusion circles its key word and draws an arrow.
KW_LINE = ('<svg class="kw-u" viewBox="0 0 100 10" preserveAspectRatio="none">'
           '<path pathLength="1" d="M1,6.4 C22,4.7 47,5.5 69,4.5 C82,4.0 92,4.3 99,3.5"/></svg>')
RING = ('<svg class="cr-o" viewBox="0 0 100 40" preserveAspectRatio="none">'
        '<path pathLength="1" d="M58,4.5 C84,3 99,10 98,20 C97,31 74,37 50,37 C24,37 2,32 2,20 C2,9 22,3.5 46,3.5 C58,3.5 70,5 77,8.5"/></svg>')
ARROW = ('<svg class="eb-ar" viewBox="0 0 60 30"><path pathLength="1" d="M3,16 C18,13.6 34,14.2 54,15"/>'
         '<path pathLength="1" d="M40,5 C46,9 51,12 55,15 C50,18 45,22 40,26"/></svg>')
CROSS = ('<svg class="eb-ar" viewBox="0 0 60 30"><path pathLength="1" d="M18,4 C26,12 34,19 42,27"/>'
         '<path pathLength="1" d="M42,4 C34,12 26,19 18,27"/></svg>')

def rich_kw(c, text, t_src, lead=0.0):
    """rich() for editorial rows: each [word] starts white and a gold sweep passes over it as it is spoken
    (transform-only mask reveal, seek-safe); falls back to 0.5 s after the row when the word is not found"""
    out, pos = [], 0
    for mm in re.finditer(r"\[(.+?)\]", text):
        out.append(rich(text[pos:mm.start()]))
        w, kid = mm.group(1), c.uid("kw")
        ts = spoken_at(w, t_src)
        ts = ts if ts is not None and ts >= t_src else t_src + 0.5
        lt = r2(c.L(m(ts)) - lead)
        out.append(f'<em class="kw" id="{kid}" data-layout-allow-overlap><span class="kw-b" data-layout-allow-overlap>{html.escape(w)}</span><span class="kw-m" data-layout-allow-overlap><span class="kw-g" data-layout-allow-overlap>{html.escape(w)}</span></span>{KW_LINE}</em>')
        c.js.append(f"tl.fromTo('#{kid} .kw-m',{{xPercent:-101}},{{xPercent:0,duration:.55,ease:'power3.out'}},{lt});")
        c.js.append(f"tl.fromTo('#{kid} .kw-g',{{xPercent:101}},{{xPercent:0,duration:.55,ease:'power3.out'}},{lt});")
        c.js.append(f"tl.fromTo('#{kid} .kw-u path',{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:.6,ease:'power2.out'}},{r2(lt + 0.15)});")
        c.js.append(f"tl.set('#{kid} .kw-b',{{opacity:0}},{r2(lt + 0.56)});")   # gold copy now fully over it
        pos = mm.end()
    out.append(rich(text[pos:]))
    return "".join(out)

def build_board_ed(c, cd):
    a, b = card_span(cd)
    rows, n, impacts = [], 0, []
    for r in cd["rows"]:
        rid = c.uid("r")
        if "kv" in r:
            k, v = r["kv"]
            rows.append(f'<div id="{rid}" class="eb-row eb-kv"><span class="k">{html.escape(k)}</span><i class="eb-lead"></i><span class="v">{rich(v)}</span></div>')
            ed_row_in(c, rid, m(r["t"]))
        elif "checks" in r:
            # v2.4 (2026-11-06, the user: glossy chips beside the hand-drawn ring were "非常突兀"; "为什么不放在同一行"):
            # all items on ONE centred line, light type, each with a tick drawn by the same pen as the arrows and rings
            items, total = [], 0.0
            for t, s_ in r["checks"]:
                total += glyph_w(s_) + 1.3
            n_ck = len(r["checks"])
            fs = min(42, int((CARD_W - 60) / max(1.0, total + 0.9 * (n_ck - 1))))
            split = None
            if fs < 34 and n_ck >= 3:   # v2.4: readable first -- two balanced centred rows rather than squinting type
                split = (n_ck + 1) // 2
                widths = [glyph_w(x) + 1.3 for _, x in r["checks"]]
                w1, w2 = sum(widths[:split]) + 0.9 * (split - 1), sum(widths[split:]) + 0.9 * (n_ck - split - 1)
                fs = min(42, int((CARD_W - 60) / max(w1, w2)))
            if fs < 30:
                raise SystemExit(f"!! checks too long even on two rows: {[s_ for _, s_ in r['checks']]} -- shorten them")
            for k_, (t, s_) in enumerate(r["checks"]):
                iid = c.uid("ck")
                if split and k_ == split: items.append('<i class="eb-ckbr"></i>')
                items.append(f'<span id="{iid}" class="eb-ck"><svg class="eb-tk" viewBox="0 0 30 26"><path pathLength="1" d="M3 14 C6 16 9 19 11 22 C14 14 20 7 28 3"/></svg>{html.escape(s_)}</span>')
                c.js.append(f"tl.fromTo('#{iid}',{{opacity:0,y:14}},{{opacity:1,y:0,duration:.45,ease:'power2.out'}},{c.L(m(t))});")
                c.js.append(f"tl.fromTo('#{iid} path',{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:.35,ease:'power1.inOut'}},{r2(c.L(m(t)) + 0.15)});")
                sfx(m(t), "pop", 0.22)
            rows.append(f'<div class="eb-chips{" two" if split else ""}" style="font-size:{fs}px">{"".join(items)}</div>')
        elif "stamp" in r:   # the card's conclusion (v2.3): light type on the ground, an arrow drawn in, the key word circled by hand
            warn = "{" in r["stamp"]; screen_text(m(r["t"]), b, r["stamp"])
            raw = re.sub(r"\s*\[\s*", "[", re.sub(r"\s*\]\s*", "]", r["stamp"].replace("{", "[").replace("}", "]")))   # the ring's margin is the space
            txt = html.escape(raw)
            body = re.sub(r"\[(.+?)\]", lambda mm: f'<em class="cr">{mm.group(1)}{RING}</em>', txt)
            n_ = len(re.sub(r"[\[\]\s]", "", raw)) + (1.0 if "[" in raw else 0.4)   # one line, never a stranded glyph
            fs = min(56, int((CARD_W - 120) / max(1.0, n_ * 1.04)))
            rows.append(f'<div id="{rid}" class="eb-con{" warn" if warn else ""}">{CROSS if warn else ARROW}<b style="font-size:{fs}px">{body}</b></div>')
            t_ = c.L(m(r["t"]))
            c.js.append(f"tl.fromTo('#{rid}',{{opacity:0,y:16,filter:'blur(6px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.7,ease:'springSoft'}},{t_});")
            c.js.append(f"tl.fromTo('#{rid} .eb-ar path',{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:.4,ease:'power2.out',stagger:.18}},{r2(t_ + 0.1)});")
            if "<em" in body:
                c.js.append(f"tl.fromTo('#{rid} .cr-o path',{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:.6,ease:'power1.inOut'}},{r2(t_ + 0.4)});")
            # v2.4: the ring is drawn by hand, so it sounds like a marker on paper (when the project has the soft pack)
            if "<em" in body and os.path.exists(os.path.join(HF, "assets", "sfx", "pen-circle.mp3")):
                sfx(m(r["t"]) + 0.4, "pen-circle", 0.9)
            else:
                sfx(m(r["t"]), "click-soft", 0.24)
        elif "big" in r:
            # the glint is a copy of the line (a ::after, so checks don't see overlapping text) clipped to its own glyphs: light passes over the letters only (a
            # blended band over the whole box showed as a grey rectangle on the dark card, 2026-11-05)
            rows.append(f'<div id="{rid}" class="eb-big">{rich_chars(r["big"])}</div>'); screen_text(m(r["t"]), b, r["big"])
            t_ = c.L(m(r["t"]))   # v2.3: letters rise softly in turn (no 3D flip, no glint band)
            c.js.append(f"tl.fromTo('#{rid} .c',{{opacity:0,y:22,filter:'blur(8px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.6,ease:'power2.out',stagger:.03}},{t_});")
            sfx(m(r["t"]), "ping", 0.26)
        else:
            n += 1
            sk = ""
            body = rich_kw(c, r["text"], r["t"]); screen_text(m(r["t"]), b, r["text"])
            if "strike" in r:   # erase: the brush runs through the middle and the words go to a grey ghost behind it
                sid = c.uid("s"); sk = f'<span id="{sid}" class="eb-sk">{BRUSH}</span>'
                ghost = html.escape(re.sub(r"[\[\]]", "", r["text"]))
                body = f'<span class="eb-xg">{ghost}</span><span id="{sid}-m" class="eb-xm"><span id="{sid}-i" class="eb-xi">{body}</span></span>'
                ts = c.L(m(r["strike"]))
                c.js.append(f"tl.fromTo('#{sid}',{{scaleX:0}},{{scaleX:1,duration:.5,ease:'power2.inOut'}},{ts});")
                c.js.append(f"tl.fromTo('#{sid}-m',{{xPercent:0}},{{xPercent:101,duration:.5,ease:'power2.inOut'}},{r2(ts + 0.06)});")
                c.js.append(f"tl.fromTo('#{sid}-i',{{xPercent:0}},{{xPercent:-101,duration:.5,ease:'power2.inOut'}},{r2(ts + 0.06)});")
                sfx(m(r["strike"]), "error", 0.12)
            # v2.7: a list line is sized to fit its line -- it never breaks (the user: no new line breaks); sparse cards read
            # larger only when the line still fits
            base = 62 if (sum(1 for q in cd["rows"] if "text" in q or "kv" in q) <= 2 and not any("checks" in q for q in cd["rows"])) else 54
            fs_row = max(44, min(base, int((CARD_W - 150) / max(1.0, glyph_w(r["text"]) * 1.03))))
            if any("checks" in q for q in cd["rows"]): fs_row = 44   # v2.13: a line under ticked items never outweighs them (struck 54 px under 42 px ticks read upside down)
            if fs_row == 44 and glyph_w(r["text"]) * 44 * 1.03 > CARD_W - 150:
                print(f"!! list line too long for one line even at 44px: {r['text']} -- shorten it")
            num = f'<span class="eb-n">{n:02d}</span>' if sum(1 for q in cd["rows"] if "text" in q) >= 2 else ""   # v2.8.1: one line is not a list
            rows.append(f'<div id="{rid}" class="eb-row">{num}<span class="eb-t" style="font-size:{fs_row}px;white-space:nowrap"><span class="eb-w"><span class="eb-x">{body}</span>{sk}</span></span></div>')
            ed_row_in(c, rid, m(r["t"]))
    art = motifs.render(c, cd["art"], API) if cd.get("art") else ""   # a small picture of what the words mean
    # v2.4 default: no numbered list -> centre the whole card; a card can say align="left" / "center" (long sentences,
    # news-like or data-heavy layouts read better left-aligned -- the user, 2026-11-06: keep room for sensible exceptions)
    centred = cd.get("align", "center" if not any(("text" in r or "kv" in r) for r in cd["rows"]) else "left") == "center"
    head = (f'<div class="eb-head{" c" if centred else ""}">' + ('<i class="l"></i>' if centred else "")
            + f'<span>{html.escape(cd.get("label", ""))}</span><i></i></div>')
    inner = head + art + "".join(rows)
    n_rows = sum(1 for r in cd["rows"] if "text" in r or "kv" in r)
    sparse = n_rows <= 2 and not any("checks" in r for r in cd["rows"])
    cid = wrap_card(c, cd, a, b, inner, extra_cls="eb" + (" ebc" if centred else "") + (" sparse" if sparse else ""))
    for t_ in impacts:   # the card takes the hit of its conclusion
        c.js.append(f"tl.to('#{cid}-in',{{keyframes:[{{x:-8,y:3,duration:.045}},{{x:7,y:-2,duration:.045}},{{x:-4,y:1,duration:.05}},{{x:0,y:0,duration:.06}}]}},{r2(t_)});")

def build_trend_ed(c, cd):
    a, b = card_span(cd)
    rows = []
    for k, r in enumerate(cd["rows"]):
        rid, pid, aid, did = c.uid("t"), c.uid("pl"), c.uid("ar"), c.uid("dt")
        up = r["dir"] == "up"
        ys = [78, 66, 70, 50, 36, 20] if up else [18, 24, 20, 46, 60, 80]
        xs = [0, 70, 140, 210, 280, 350]
        path = f"M{xs[0]},{ys[0]}" + "".join(f" C{xs[i-1]+35},{ys[i-1]} {xs[i]-35},{ys[i]} {xs[i]},{ys[i]}" for i in range(1, 6))
        col = LIME if up else "#FF6B4A"
        gid = c.uid("g")
        svg = (f'<svg class="eb-chart" viewBox="0 0 360 100" width="360" height="100"><defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
               f'<stop offset="0" stop-color="{col}" stop-opacity=".38"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient></defs>'
               '<g class="eb-grid"><line x1="0" y1="25" x2="350" y2="25"/><line x1="0" y1="50" x2="350" y2="50"/><line x1="0" y1="75" x2="350" y2="75"/></g>'
               f'<path id="{aid}" d="{path} L350,100 L0,100 Z" fill="url(#{gid})" opacity="0"/>'
               f'<path id="{pid}" d="{path}" fill="none" stroke="{col}" stroke-width="5" stroke-linecap="round" stroke-dasharray="520" stroke-dashoffset="520"/>'
               f'<g id="{did}" opacity="0"><circle cx="350" cy="{ys[-1]}" r="14" fill="{col}" opacity=".22"/><circle cx="350" cy="{ys[-1]}" r="7" fill="#fff"/></g></svg>')
        arrow = "↑" if up else "↓"
        rows.append(f'<div id="{rid}" class="eb-trow"><div class="eb-tl"><b>{html.escape(r["name"])}</b>'
                    f'<span class="eb-pill{" dn" if not up else ""}">{arrow} {rich(r["note"])}</span></div>{svg}</div>')
        t = c.L(m(r["t"]))
        ed_row_in(c, rid, m(r["t"]))
        c.js.append(f"tl.fromTo('#{pid}',{{strokeDashoffset:520}},{{strokeDashoffset:0,duration:1.2,ease:'power2.inOut'}},{r2(t+0.2)});")
        c.js.append(f"tl.fromTo('#{aid}',{{opacity:0}},{{opacity:1,duration:.8}},{r2(t+0.7)});")
        c.js.append(f"tl.fromTo('#{did}',{{opacity:0,scale:.4,transformOrigin:'350px {ys[-1]}px'}},{{opacity:1,scale:1,duration:.45,ease:'back.out(2)'}},{r2(t+1.3)});")
        sfx(m(r["t"]), "ping" if up else "error", 0.25 if up else 0.12)
    inner = f'<div class="eb-head"><span>{html.escape(cd["label"])}</span><i></i></div>' + "".join(rows)
    wrap_card(c, cd, a, b, inner, extra_cls="eb")

CLIP_DIR = os.path.join(HF, "assets", "clips")
_clip_len = {}
def clip_len(name):
    if name not in _clip_len:
        import subprocess, shutil
        fp = shutil.which("ffprobe") or "ffprobe"
        out = subprocess.run([fp, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(CLIP_DIR, name + ".mp4")], capture_output=True, text=True).stdout
        _clip_len[name] = float(out or 0)
    return _clip_len[name]

def video(c, a, b, name, box=(0, 0, 1080, 1920), start=0.0, pos="50% 50%", track=7, cls="", rate=1.0):
    """one muted b-roll <video> on the edited timeline; box = (left, top, width, height)"""
    vid = c.uid("v")
    need = start + (b - a) * rate
    if need > clip_len(name) + 0.05:
        print(f"!! clip {name}: needs {need:.1f}s from {start:.1f}s but is {clip_len(name):.1f}s long - it will freeze on its last frame")
    l, t, w, h = box
    rate_attr = f' data-playback-rate="{rate}"' if rate != 1.0 else ""
    c.html.append(f'<video id="{vid}" class="clip bv {cls}" src="assets/clips/{name}.mp4" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-media-start="{start}"{rate_attr} '
                  f'data-track-index="{track}" muted playsinline style="left:{l}px;top:{t}px;width:{w}px;height:{h}px;object-position:{pos}"></video>')
    return vid

def build_clip(c, cd):
    """real moving footage in a window (default: the layout's media band) or full frame.
    items=[(src_t, name[, media_start[, pos]])] cuts between clips on the words; name + start for one clip."""
    a, b = m(cd["t0"]), m(cd["t1"])
    md = mode_at(a + 0.01)
    # v2.13: footage runs right up to the next layout switch -- a gap of a few tenths showed an empty dark band before the
    # presenter came back (the switch itself may have been moved later for reading time)
    nxt = min((s_ for s_, _ in MODES if s_ > b - 0.05), default=None)
    fade_at = None
    if nxt is not None and nxt - b < 0.8:   # the footage layer sits above the presenter's grow-in: it dissolves into the switch
        b = nxt + 0.2; fade_at = nxt - 0.1
    xin, xout = _xfade(cd, a, b)   # v2.14: footage and photos dissolve into each other back to back
    if xout and fade_at is None: b = b + XF
    top, h = cd.get("band", BAND.get(md, BAND["GFX"]))
    items = cd.get("items") or [(cd["t0"], cd["src"], cd.get("start", 0.0), cd.get("pos", "50% 50%"))]
    vids = []
    for k, it in enumerate(items):
        t0 = max(a, m(it[0])); t1 = m(items[k + 1][0]) if k + 1 < len(items) else b
        if k + 1 < len(items): t1 = t1 + 0.3   # cuts inside one footage card dissolve too (the next video sits above)
        vids.append(video(c, t0, t1, it[1], (0, top, 1080, h), it[2] if len(it) > 2 else 0.0, it[3] if len(it) > 3 else "50% 50%", rate=cd.get("rate", 1.0)))
    last_v = vids[-1]
    oid = c.uid("bo")
    c.js.append(f"tl.fromTo('#{vids[0]}',{{opacity:0}},{{opacity:1,duration:{XF if xin else .4},ease:'power2.out'}},{c.L(a)});")
    for k in range(1, len(vids)):
        c.js.append(f"tl.fromTo('#{vids[k]}',{{opacity:0}},{{opacity:1,duration:.3,ease:'power1.inOut'}},{c.L(max(a, m(items[k][0])))});")
    if fade_at is None:
        c.js.append(f"tl.to(['#{last_v}','#{oid}'],{{opacity:0,duration:{XF if xout else .35},ease:'power1.inOut'}},{r2(c.L(b) - (XF if xout else .36))});")
    if fade_at is not None:
        c.js.append(f"tl.fromTo(['#{last_v}','#{oid}'],{{opacity:1}},{{opacity:0,duration:.26,ease:'power1.in'}},{r2(c.L(fade_at))});")
    parts = [f'<i class="bv-edge" style="top:{top}px;height:{h}px"></i>']
    if cd.get("label"):
        # on the footage's lower third, never below the window (the caption lives there)
        lt0 = m(cd["label_t"]) if "label_t" in cd else a + 0.25
        lab = rich_kw(c, cd["label"], cd.get("label_t", cd["t0"])) if EDITORIAL else rich(cd["label"]); screen_text(lt0, b, cd["label"])
        parts.append(f'<div id="{oid}-lb" class="bv-lb" style="top:{top + h - 150}px"><span id="{oid}-lbi" class="bv-li">{lab}</span></div>')
    if cd.get("credit", True):
        parts.append(f'<div class="bv-cr" style="top:{top + 16}px">Mixkit</div>')
    c.html.append(f'<div id="{oid}" class="clip slot" data-start="{c.L(a)}" data-duration="{r2(b-a)}" data-track-index="8">' + "".join(parts) + "</div>")
    la, lb = c.L(a), c.L(b)
    if cd.get("label"):
        lt = c.L(m(cd["label_t"])) if "label_t" in cd else la + 0.25   # label lands on its words
        if EDITORIAL:   # the line rises out of a mask like a documentary caption
            c.js.append(f"tl.fromTo('#{oid}-lbi',{{yPercent:110}},{{yPercent:0,duration:.6,ease:'power3.out'}},{r2(lt)});")
        else:
            c.js.append(f"tl.fromTo('#{oid}-lb',{{opacity:0,y:24,filter:'blur(8px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.6,ease:'expo.out'}},{r2(lt)});")

import stage as STAGE
def build_stage(c, cd): return STAGE.build(c, cd, API)
def build_recap(c, cd): return STAGE.build_recap(c, cd, API)

def build_scene(c, cd):
    """a project scene: scenes.py defines def <fn>(c, cd, api) and writes c.html / c.js itself"""
    if not PROJECT_SCENES or not hasattr(PROJECT_SCENES, cd["fn"]):
        raise SystemExit(f"scene '{cd['fn']}' not found in the project's scenes.py")
    getattr(PROJECT_SCENES, cd["fn"])(c, cd, API)

BUILDERS_EXTRA = dict(quote=build_quote, behind=build_behind, dip=build_dip, media=build_media, titlecard=build_titlecard, number=build_number, place=build_place, montage=build_montage, cascade=build_cascade)

BUILDERS = dict(board=build_board, hook=build_hook, news=build_news, stat=build_stat, stat2=build_stat2,
                pill=build_pill, pill2=build_pill2, question=build_question, question2=build_question2,
                chapter=build_chapter, swap=build_swap, trend=build_trend, dumbbell=build_dumbbell,
                ledger=build_ledger, grid=build_grid, jobs=build_jobs, versus=build_versus, finale=build_finale)
BUILDERS.update(BUILDERS_EXTRA)
BUILDERS.update(clip=build_clip, scene=build_scene, stage=build_stage, recap=build_recap)
if EDITORIAL:
    BUILDERS.update(board=build_board_ed, trend=build_trend_ed)

_fp = os.path.join(ROOT, "src", "fonts.css")
FONTS = open(_fp).read() if os.path.exists(_fp) else ""
def make_grain():
    """fine monochrome film grain (deterministic), shown at a few percent over the frame"""
    out = os.path.join(HF, "assets", "look", "grain.png")
    if os.path.exists(out): return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    from PIL import Image
    import random as _r
    rng = _r.Random(11); w, h = 360, 640
    im = Image.new("L", (w, h)); im.putdata([int(128 + rng.gauss(0, 46)) for _ in range(w * h)])
    im.save(out)
def look_css(name="look.css"):
    p = os.path.join(ROOT, "styles", name)
    return open(p).read() if os.path.exists(p) else ""
try:
    import scenes as PROJECT_SCENES   # the project's own hand-designed scenes (scenes.py next to spec.py)
except ImportError:
    PROJECT_SCENES = None
def editorial(part):
    """editorial.css is two halves: page rules (root only) and card rules (chapter compositions only)"""
    css = style("editorial.css"); k = css.index("/* ==== CARDS:")
    return css[:k] if part == "root" else css[k:]
CSS_CARDS = FONTS + style("cards.css") + "\n" + (editorial("cards") + "\n" + ZONE_CSS if EDITORIAL else "") + "\n" + look_css() + "\n" + (getattr(PROJECT_SCENES, "CSS", "") if PROJECT_SCENES else "")
SFX_DUR = dict(whoosh=0.575, **{'whoosh-cinematic':5.544}, **{'swipe-digital':0.912, 'click-soft':0.366, 'impact-bass-1':2.116, 'impact-bass-2':2.592, 'glitch-1':2.638, 'glitch-3':3.096, 'key-press':0.432}, pop=0.72, ping=1.32, riser=10.032, shutter=0.34, error=1.62, typing=1.541)
_pack = os.path.join(HF, "assets", "sfx", "PACK.json")   # v2.4: sfx_pack.mjs swapped some files: use their real lengths
if os.path.exists(_pack):
    for _s in json.load(open(_pack))["sounds"]:
        SFX_DUR[os.path.basename(_s["file"])[:-4]] = _s["duration"]

FULL_SPANS = [(s0, (MODES[i + 1][0] if i + 1 < len(MODES) else DUR)) for i, (s0, md0) in enumerate(MODES) if md0 == "FULL"]

def yield_to_presenter(c):
    """a card that spans a short FULL return (presenter back on camera) steps aside and comes back afterwards,
    so returns can be added to MODES without splitting cards by hand"""
    for h in c.html:
        mm = re.match(r'<div id="([^"]+)" class="clip slot" data-start="([\d.]+)" data-duration="([\d.]+)"', h)
        if not mm: continue
        sid, a, b = mm.group(1), c.start + float(mm.group(2)), c.start + float(mm.group(2)) + float(mm.group(3))
        if mode_at(a + 0.01) == "FULL": continue
        for s0, e0 in FULL_SPANS:
            if a + 0.3 < s0 and e0 < b - 0.3:
                c.js.append(f"tl.to('#{sid}',{{opacity:0,duration:.15,ease:'power1.in'}},{r2(s0 - c.start)});")
                c.js.append(f"tl.to('#{sid}',{{opacity:1,duration:.3,ease:'power2.out'}},{r2(e0 - c.start)});")

def write_comp(c):
    yield_to_presenter(c)
    body = "\n".join(c.html)
    js = "\n".join(c.js)
    doc = f"""<template id="{c.id}-template">
<style>
#root {{ position:absolute; inset:0; }}
{CSS_CARDS}
</style>
<div id="root" data-composition-id="{c.id}" data-width="1080" data-height="1920">
{body}
</div>
<script>
const __spr=(k,c)=>{{const dt=1/600;let x=0,v=0;const a=[0];for(let i=0;i<6000;i++){{v+=(-k*(x-1)-c*v)*dt;x+=v*dt;a.push(x);if(i>60&&Math.abs(x-1)<5e-4&&Math.abs(v)<5e-3)break;}}a[a.length-1]=1;const n=a.length-1;return p=>p<=0?0:p>=1?1:(q=>a[Math.floor(q)]+(a[Math.floor(q)+1]-a[Math.floor(q)])*(q-Math.floor(q)))(p*n);}};
gsap.registerEase("springSoft",__spr(170,19.6));gsap.registerEase("springFirm",__spr(170,26));gsap.registerEase("springPunch",__spr(320,17.9));
const tl = gsap.timeline({{ paused: true }});
{js}
window.__timelines["{c.id}"] = tl;
</script>
</template>
"""
    open(os.path.join(HF, "compositions", f"{c.id}.html"), "w").write(doc)

# ---------------------------------------------------------------- captions
def captions():
    r = json.load(open(os.path.join(ROOT, "src/asr.json")))
    chars = []  # (char, src_t0, src_t1)
    segs = []
    for s in r["segments"]:
        sw = [w for w in s.get("words") or [] if not dropped(w["start"], w["end"])]   # words cut on purpose (DROPS) are not shown
        if not sw: continue
        s = dict(s, words=sw)
        text = "".join(w["word"] for w in s["words"]).strip()
        ctimes = []
        for w in s["words"]:
            g = [ch for ch in w["word"].strip() if ch.strip()]
            n = max(1, len(g))
            for i, ch in enumerate(g):
                ctimes.append((w["start"] + (w["end"] - w["start"]) * i / n, w["start"] + (w["end"] - w["start"]) * (i + 1) / n))
        fixed = text
        for a_, b_ in spec.FIX:
            fixed = fixed.replace(a_, b_)
        segs.append((fixed, ctimes, s["words"][0]["start"], s["words"][-1]["end"]))
    groups = []
    for text, ctimes, s0, s1 in segs:
        # proportional char -> time
        glyph = [ch for ch in text]
        n = len(glyph)
        def t_of(i):
            j = min(len(ctimes) - 1, int(i * len(ctimes) / max(1, n)))
            return ctimes[j]
        # split into phrases at punctuation, then cap at 13 glyphs
        parts, cur, start_i = [], "", 0
        for i, ch in enumerate(glyph):
            if ch in "，。！？、；：,.!?;:" and not (ch == "." and 0 < i < n - 1 and glyph[i-1].isdigit() and glyph[i+1].isdigit()):
                if cur.strip(): parts.append((cur, start_i, i))
                cur, start_i = "", i + 1
                continue
            cur += ch
        if cur.strip(): parts.append((cur, start_i, n))
        for ptxt, i0, i1 in parts:
            ptxt = ptxt.strip()
            L_ = len(ptxt)
            k = math.ceil(L_ / 13)
            cuts_ = [0]
            for q in range(1, k):
                ideal = round(L_ * q / k)
                best = ideal
                for d in (0, 1, -1, 2, -2, 3, -3):
                    j = ideal + d
                    if 2 <= j <= L_ - 2 and (ptxt[j-1] in "的了是在就和也都还呢吧啊着过" or ptxt[j] in "那但可所就而我你他它这"):
                        best = j; break
                # v2.13: never cut inside a number, a Latin word or a number + unit ("被800 / 0万美元" happened)
                def _glued(x, y): return (x.isascii() and x.isalnum() and y.isascii() and (y.isalnum() or y in ".%")) or (x.isdigit() and y in ".%万亿千百年月日号个岁倍元块") or (x in "万亿千百" and y in "美元块人倍") or (x == "美" and y == "元")
                if 0 < best < L_ and _glued(ptxt[best-1], ptxt[best]):
                    lo = best
                    while lo > 0 and _glued(ptxt[lo-1], ptxt[lo]): lo -= 1
                    hi = best
                    while hi < L_ and _glued(ptxt[hi-1], ptxt[hi]): hi += 1
                    best = lo if (best - lo <= hi - best and lo > cuts_[-1]) or hi >= L_ else hi
                cuts_.append(best)
            cuts_.append(L_)
            for q in range(k):
                sub = ptxt[cuts_[q]:cuts_[q+1]]
                a0 = i0 + cuts_[q]
                a1 = min(i1, a0 + len(sub))
                groups.append([sub, m(t_of(a0)[0]), m(t_of(max(a0, a1 - 1))[1])])
    # v2.8.1: a caption chunk of 1-2 glyphs never stands alone (the user: 不能出现孤字) -- it joins its neighbour
    i = 0
    while i < len(groups):
        g_ = groups[i]
        if len(g_[0].strip()) <= 2 and len(groups) > 1:
            if i > 0 and len(groups[i - 1][0]) + len(g_[0]) <= 15 and g_[1] - groups[i - 1][2] < 0.8:
                groups[i - 1][0] += g_[0]; groups[i - 1][2] = max(groups[i - 1][2], g_[2]); groups.pop(i); continue
            if i + 1 < len(groups) and len(groups[i + 1][0]) + len(g_[0]) <= 15:
                groups[i + 1][0] = g_[0] + groups[i + 1][0]; groups[i + 1][1] = min(groups[i + 1][1], g_[1]); groups.pop(i); continue
        i += 1
    # timing: open at first glyph, close at next group's start (cap 0.6s linger)
    out = []
    for i, (txt, a, b) in enumerate(groups):
        nxt = groups[i + 1][1] if i + 1 < len(groups) else DUR
        end = min(nxt, b + 0.6)
        if end - a < 0.35: end = min(nxt, a + 0.35)
        out.append((txt, max(0.08, a), max(a + 0.2, end)))
    return out

def cap_html(caps):
    kw = sorted(spec.KEYWORDS, key=len, reverse=True)
    rows, js = [], []
    for i, (txt, a, b) in enumerate(caps):
        md = mode_at(a + 0.25)      # a layout change in the caption's first moments: it is born on the new line
        top = CAP_TOP[md]
        marked = txt
        spans = []
        j = 0
        while j < len(marked):
            hit = next((k for k in kw if marked.startswith(k, j)), None)
            if hit:
                spans.append(f'<em class="k">{html.escape(hit)}</em>'); j += len(hit)
            else:
                spans.append(html.escape(marked[j])); j += 1
        cid = f"cap{i}"
        base = {"keyword": 60, "vlog": 58}.get(STYLE["captions"], 56)
        cfs = min(base, max(44, int((SAFE["right"] - SAFE["left"] - 50) / max(1.0, glyph_w(txt) * 1.02))))   # v2.6: stays in the safe width
        rows.append(f'<div id="{cid}" class="clip cg" data-start="{r2(a)}" data-duration="{r2(b-a)}" data-track-index="0" style="top:{top}px"><span class="ct" style="font-size:{cfs}px">{"".join(spans)}</span></div>')
        if STYLE["captions"] in ("keyword", "vlog") and 'class="k"' in "".join(spans):
            js.append(f"tl.fromTo('#{cid} .ct',{{opacity:0,y:14,scale:1.06,filter:'blur(6px)'}},{{opacity:1,y:0,scale:1,filter:'blur(0px)',duration:.22,ease:'back.out(2)'}},{r2(a)});")
        else:
            js.append(f"tl.fromTo('#{cid} .ct',{{opacity:0,y:14,filter:'blur(6px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.16,ease:'power2.out'}},{r2(a)});")
        # v2.10: a caption that outlives a layout change moves to the new caption line with it, instead of sitting on the portrait
        for T_, md_ in MODES[1:]:
            if a + .25 <= T_ < b - .05 and CAP_TOP[md_] != top:
                js.append(f"tl.set('#{cid} .ct',{{y:{CAP_TOP[md_] - top}}},{r2(T_)});")
        js.append(f"tl.set('#{cid} .ct',{{opacity:0,visibility:'hidden'}},{r2(b)});")
    doc = f"""<template id="captions-template">
<style>
{FONTS}
#root {{ position:absolute; inset:0; }}
.cg {{ position:absolute; left:0; width:1080px; text-align:center; overflow:visible; }}
.ct {{ display:inline-block; padding:6px 22px 10px; font-family:'Noto Sans SC'; font-weight:{ {"keyword": 800, "vlog": 900}.get(STYLE["captions"], 600) }; font-size:{ {"keyword": 60, "vlog": 58}.get(STYLE["captions"], 56) }px; line-height:1.18; color:#F7F6F2; letter-spacing:.01em;
  text-shadow:0 2px 2px rgba(0,0,0,.55),0 0 18px rgba(0,0,0,.55),0 6px 28px rgba(0,0,0,.45); }}
.ct .k {{ font-style:normal; color:{ {"keyword": LIME, "vlog": "#FFD84A"}.get(STYLE["captions"], "inherit") }; {"font-size:1.16em;" if STYLE["captions"] == "vlog" else ""} }}
{look_css("captions.css")}</style>
<div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(rows)}
</div>
<script>
const __spr=(k,c)=>{{const dt=1/600;let x=0,v=0;const a=[0];for(let i=0;i<6000;i++){{v+=(-k*(x-1)-c*v)*dt;x+=v*dt;a.push(x);if(i>60&&Math.abs(x-1)<5e-4&&Math.abs(v)<5e-3)break;}}a[a.length-1]=1;const n=a.length-1;return p=>p<=0?0:p>=1?1:(q=>a[Math.floor(q)]+(a[Math.floor(q)+1]-a[Math.floor(q)])*(q-Math.floor(q)))(p*n);}};
gsap.registerEase("springSoft",__spr(170,19.6));gsap.registerEase("springFirm",__spr(170,26));gsap.registerEase("springPunch",__spr(320,17.9));
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines["captions"] = tl;
</script>
</template>
"""
    open(os.path.join(HF, "compositions", "captions.html"), "w").write(doc)
    return caps

READ_CPS = 6.0        # glyphs per second for text read cold (labels, notes, anything not being said)
READ_CPS_HEARD = 8.5  # text whose words are being spoken as it lands is read along with the voice
def read_need(text, t_src=None):
    plain = re.sub(r"[\[\]{}\s，。、？！,.?!：:·—\-]", "", text)
    heard = t_src is not None and spoken_at(plain[:2], t_src - 0.8, within=2.0) is not None
    return 0.9 + len(plain) / (READ_CPS_HEARD if heard else READ_CPS)

def src_for(edited, lo):
    """source second whose edited time is `edited` (m is monotonic): binary search from lo"""
    a_, b_ = lo, lo + 30
    for _ in range(40):
        mid = (a_ + b_) / 2
        if m(mid) < edited: a_ = mid
        else: b_ = mid
    return round(b_, 2)

MATERIAL_KINDS = ("stage", "media", "clip", "montage", "cascade", "scene", "quote", "behind", "news")
def material_gate():
    """v2.7 (the user, 2026-11-07): every piece of material must say why it deserves this second --
    必要 (would cutting it lose information or feeling?), 优质 (does its picture, framing, colour and motion meet the film's
    bar?), 匹配 (does it fit the words, the shots around it and the channel?). Material cards and board art carry
    why=("必要: ...", "优质: ...", "匹配: ...") in spec.py; a card that cannot answer all three is replaced or cut.
    Progress is judged by understanding, memorability and flow -- never by counting more material or more motion."""
    miss = [f'{cd["kind"]} @{cd["t0"]}' for cd in spec.CARDS
            if (cd["kind"] in MATERIAL_KINDS or cd.get("art")) and not (isinstance(cd.get("why"), (list, tuple)) and len(cd["why"]) == 3)]
    if miss:
        print(f"!! {len(miss)} material cards without why=(必要, 优质, 匹配): {', '.join(miss[:8])}{' ...' if len(miss) > 8 else ''}")

def shift_switch(s_old, d, cards):
    """move one layout switch later by d (edited s): MODES, its transition style, its whoosh, and the start of a card
    that would otherwise begin before its layout (never later than that card's first line)"""
    global FULL_SPANS
    for i, (s, md) in enumerate(MODES):
        if abs(s - s_old) < 1e-6:
            MODES[i] = (round(s + d, 3), md)
            if round(s, 3) in TRANS: TRANS[round(s + d, 3)] = TRANS.pop(round(s, 3))
    for i, (t, name, vol) in enumerate(SFX):
        if abs(t - max(0, r2(s_old - 0.06))) < 1e-3 and name in ("whoosh", "swipe-digital"):
            SFX[i] = (r2(t + d), name, vol)
    for c2 in cards:
        a2 = m(c2["t0"])
        if s_old - 0.05 <= a2 < s_old + d + 0.05:
            f = first_row_t(c2)
            c2["t0"] = src_for(min(s_old + d + 0.05, m(f) - 0.05) if f else s_old + d + 0.05, c2["t0"])
    FULL_SPANS = [(s0, (MODES[i + 1][0] if i + 1 < len(MODES) else DUR)) for i, (s0, md0) in enumerate(MODES) if md0 == "FULL"]

def read_time_pass():
    """v2.7 reading time (the user, 2026-11-07: "动态效果可能刚展示出来，观众还没看清楚到底是什么字，直接就划过去了" --
    across the whole film). Every line of explanatory text stays readable, after it has landed, for 0.9 s + one second
    per 6 glyphs. A card that is too short is held longer -- up to the next card or the next layout switch; when there
    is no room the build says so, and the spec must give that line more time or fewer words."""
    cards = sorted(spec.CARDS, key=lambda c: c["t0"])
    switches = [s for s, _ in MODES[1:]]
    short = []
    for i, cd in enumerate(cards):
        lines = []
        for r in cd.get("rows", []) or []:
            if not isinstance(r, dict): continue
            for k in ("text", "big", "stamp"):
                if k in r and "t" in r: lines.append((r["t"], r[k]))
        if cd["kind"] == "question2":
            for t, s_ in cd.get("q", []): lines.append((t, s_))
        if cd.get("label") and cd["kind"] in ("clip", "media"): lines.append((cd.get("label_t", cd["t0"]), cd["label"]))
        for l in cd.get("layers", []) or []:
            if "text" in l and l.get("style", "title") in ("title", "metal", "note"): lines.append((l["t"], l["text"]))
        if not lines or cd["kind"] == "finale": continue
        end = m(cd["t1"]) - 0.42
        need_end = max(m(t) + 0.7 + read_need(s_, t) for t, s_ in lines)
        if need_end <= end + 0.05: continue
        nxt = min([m(c2["t0"]) - 0.05 for c2 in cards[i + 1:] if c2["ch"] == cd["ch"] and m(c2["t0"]) > m(cd["t0"])] + [DUR - 0.3])
        sw = min([s for s in switches if s > m(cd["t1"]) - 0.3] + [DUR])
        if sw < nxt and sw < need_end + 0.42:   # only the layout switch is in the way: let it wait (<= 1.2 s)
            d = min(1.2, need_end + 0.42 - sw, nxt - sw - 0.1)
            if d > 0.05:
                shift_switch(sw, d, cards)
                switches = [s for s, _ in MODES[1:]]
                sw += d
        room = min(nxt, sw)
        target = min(need_end + 0.42, room)
        if target > m(cd["t1"]) + 0.05:
            cd["t1"] = src_for(target, cd["t1"])
        if need_end + 0.42 > room + 0.05:
            worst = max(lines, key=lambda x: m(x[0]) + read_need(x[1]))
            short.append(f"{worst[1]} (needs {need_end + 0.42 - m(worst[0]):.1f}s from landing, has {room - m(worst[0]):.1f}s)")
    if short:
        print(f"!! {len(short)} lines cannot stay up long enough to be read -- give them more time or fewer words in spec.py:")
        for x in short: print("   ", x)

def dedupe_captions(caps):
    """v2.7: a caption that only repeats the headline / label on screen at that moment is hidden (the same sentence twice
    reads as clutter, and the caption then crowds the headline). A caption counts as a repeat when at least 3 of its
    glyphs match the visible text in order and they cover >= 55 % of the caption or >= 65 % of the on-screen text."""
    import difflib
    keep, hid = [], []
    for txt, a, b in caps:
        ct = re.sub(r"[\s，。、？！,.?!：:·—\-]", "", txt)
        rep = False
        for s0, s1, st in SCREEN_TEXT:
            if not (s0 - 0.4 <= a <= s1 - 0.2) or not ct or not st: continue
            mt = sum(bl.size for bl in difflib.SequenceMatcher(None, ct, st, autojunk=False).get_matching_blocks() if bl.size >= 2)
            if mt >= 3 and (mt / len(ct) >= 0.55 or mt / len(st) >= 0.65):
                rep = True; break
        (hid if rep else keep).append((txt, a, b))
    if hid:
        print(f"captions hidden while the same words are on screen: {len(hid)} (e.g. {' / '.join(h[0] for h in hid[:4])})")
    return keep, hid

# ---------------------------------------------------------------- root
def build_root(keys, chapters):
    clips = {"FULL": "inset(0px 0px 0px 0px round 0px)", "GFX": "inset(960px 540px 960px 540px round 0px)"}
    for k_, (cx, cy, r) in CIRCLES.items():
        clips[k_] = f"inset({cy-r}px {1080-cx-r}px {1920-cy-r}px {cx-r}px round {r}px)"
    def rig(md):  # ring / label / glow transforms that move the AVATAR decoration onto this circle
        cx, cy, r = CIRCLES[md]
        k = (2 * r + 8) / 400
        return k, f"x:{cx-540},y:{cy-AV_CY}", f"x:{cx-540},y:{cy+r-(AV_CY+AV_R)}"
    js = [f"const K={json.dumps(keys, separators=(',', ':'))};",
          "gsap.set('#cam',{x:K[0][1],y:K[0][2],scale:K[0][3]});",
          "for(let i=1;i<K.length;i++){const p=K[i-1],k=K[i];if(k[4]){tl.set('#cam',{x:k[1],y:k[2],scale:k[3]},k[0]);}else{tl.to('#cam',{x:k[1],y:k[2],scale:k[3],duration:Math.max(.001,k[0]-p[0]),ease:'none'},p[0]);}}",
          f"gsap.set('#camWin',{{clipPath:'{clips['FULL']}'}});", "gsap.set('#flash',{opacity:0});gsap.set('#ring',{scale:.6,opacity:0,x:0,y:0});gsap.set('#avLab',{x:0,y:0});gsap.set('#avGlow',{x:0,y:0});gsap.set('#ringd',{rotation:0});gsap.set('#gx i',{opacity:0,x:0});"]
    deco = lambda md: "#fullDeco" if md == "FULL" else (None if md == "GFX" else "#avDeco")
    js.append("gsap.set('#avDeco',{opacity:0});gsap.set('#fullDeco',{opacity:1});")
    prev = "FULL"
    for i, (s, md) in enumerate(MODES[1:]):
        hard = "GFX" in (prev, md)
        style_ = TRANS.get(round(s, 3)) or ("flash" if hard and STYLE.get("cut") == "flash" else
                 ("glitch" if (not hard and i % 3 != 1 and not EDITORIAL) else ("clean" if not hard else "hard")))
        if style_ == "dip":
            js.append(f"tl.fromTo('#flash',{{opacity:0,backgroundColor:'#000'}},{{immediateRender:false,keyframes:[{{opacity:1,duration:.18}},{{opacity:0,duration:.32}}]}},{r2(s-0.18)});")
        if style_ == "flash":
            js.append(f"tl.fromTo('#flash',{{opacity:.85,backgroundColor:'#fff'}},{{immediateRender:false,opacity:0,duration:.22,ease:'power2.out'}},{r2(s)});")
        if hard:
            js.append(f"tl.set('#camWin',{{clipPath:'{clips[md]}'}},{r2(s)});")
        else:
            js.append(f"tl.to('#camWin',{{clipPath:'{clips[md]}',duration:{TR},ease:'power3.inOut'}},{r2(s)});")
        if deco(prev) != deco(md):
            if deco(prev): js.append(f"tl.to('{deco(prev)}',{{opacity:0,duration:{0.01 if hard else .25}}},{r2(s)});")
            if deco(md): js.append(f"tl.to('{deco(md)}',{{opacity:1,duration:{0.01 if hard else .4}}},{r2(s if hard else s+0.3)});")
        if is_circle(md):
            k, pos, lab = rig(md)
            if is_circle(prev):   # circle to circle: the rig glides with the camera window
                js.append(f"tl.to('#ring',{{{pos},scale:{k:.4f},opacity:1,duration:{TR},ease:'power3.inOut'}},{r2(s)});")
                js.append(f"tl.to('#avLab',{{{lab},duration:{TR},ease:'power3.inOut'}},{r2(s)});tl.to('#avGlow',{{{pos},duration:{TR},ease:'power3.inOut'}},{r2(s)});")
            else:
                js.append(f"tl.set('#ring',{{{pos},scale:{k*0.6:.4f},opacity:0}},{r2(s)});tl.to('#ring',{{scale:{k:.4f},opacity:1,duration:.7,ease:'expo.out'}},{r2(s+0.25)});")
                js.append(f"tl.set('#avLab',{{{lab}}},{r2(s)});tl.set('#avGlow',{{{pos}}},{r2(s)});")
            end = next((s2 for s2, _ in MODES if s2 > s), DUR)
            js.append(f"tl.set('#ringd',{{rotation:0}},{r2(s)});tl.to('#ringd',{{rotation:{int((end-s)*12)},duration:{r2(end-s-0.05)},ease:'none'}},{r2(s)});")
        # glitch slices (layout morphs only; speaker-less shots are clean hard cuts)
        gx1, gx2 = [-60, 40, -20, 70][i % 4], [30, -50, 15][i % 3]
        if style_ == "glitch": js.append(f"tl.to('#gx i',{{keyframes:[{{opacity:.8,x:{gx1},duration:.06}},{{x:{gx2},duration:.06}},{{opacity:0,x:0,duration:.08}}],stagger:.012}},{r2(s+0.05)});")
        prev = md
    # chapter labels in the HUD
    for i, (cid, st, num, title, *_en) in enumerate(spec.CHAPTERS):
        a = m(st)
        b = m(spec.CHAPTERS[i + 1][1]) if i + 1 < len(spec.CHAPTERS) else DUR
        js.append(f"tl.fromTo('#hc{i}',{{opacity:0,x:-14}},{{opacity:1,x:0,duration:.5,ease:'expo.out'}},{r2(a+0.2)});")
        if b < DUR: js.append(f"tl.to('#hc{i}',{{opacity:0,duration:.2}},{r2(b)});")
    # running timecode
    js.append(f"(()=>{{const o={{v:0}},el=document.getElementById('tc');const f=n=>String(Math.floor(n)).padStart(2,'0');"
              f"tl.fromTo(o,{{v:0}},{{v:{DUR},duration:{DUR},ease:'none',onUpdate:()=>{{const s=o.v;el.textContent=f(s/60)+':'+f(s%60)+':'+f((s%1)*30);}}}},0);}})();")
    js.append(f"tl.fromTo('#recdot',{{opacity:1}},{{opacity:.15,duration:.6,ease:'steps(1)',repeat:{int(DUR/1.2)},yoyo:true}},0);")
    hud_ch = "".join(f'<div id="hc{i}" class="hch"><b>CH.{c[2]}</b><span>{c[3]}</span>' + (f'<em>{c[4]}</em>' if len(c) > 4 else '') + '</div>' for i, c in enumerate(spec.CHAPTERS))
    hosts = []
    for i, (cid, a, b) in enumerate(chapters):
        hosts.append(f'<div id="{cid}" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" data-start="{r2(a)}" data-duration="{r2(b-a)}" data-track-index="{10+i}" data-track-kind="graphics" data-width="1080" data-height="1920"></div>')
    # v2.14 (the user, 2026-11-11: "不要整段全是我一个人在说，在说的间隙……把一些原片直接插入进去"): INSERTS -- a real clip
    # plays with its own sound in a pause the voice track holds open (cuts.py / render_talk.py), full frame or in a
    # 16:9 window, then the presenter picks up again. spec: INSERTS = [dict(at=src_s, dur=s, src="clip", start=0,
    # vol=0.9, sound=True, fit="cover"|"window", pos="50% 50%", label="…", credit="…", bed=-10, why=(必要, 优质, 匹配))]
    for k_, it in enumerate(getattr(spec, "INSERTS", []) or []):
        at_ = next((a_ for a_, _ in INS if abs(a_ - it["at"]) < 1.5), None)
        if at_ is None:
            print(f"!! insert @{it['at']} is not in src/keeps.json -- re-run prep.sh after editing INSERTS"); continue
        d_ = dict(INS)[at_]; t0_ = ins_at(at_); iid = f"ins{k_}"
        snd = it.get("sound", True); win = it.get("fit", "cover") == "window"
        box = "left:0;top:656px;width:1080px;height:608px" if win else "left:0;top:0;width:1080px;height:1920px"
        hosts.append(f'<div id="{iid}-g" class="clip insg{" win" if win else ""}" data-start="{r2(t0_)}" data-duration="{r2(d_)}" data-track-index="8"></div>')
        hosts.append(f'<video id="{iid}" class="clip insv" src="assets/clips/{it["src"]}.mp4" data-start="{r2(t0_)}" data-duration="{r2(d_)}" '
                     f'data-media-start="{it.get("start", 0)}" data-track-index="9" data-has-audio="{"true" if snd else "false"}" '
                     f'data-volume="{it.get("vol", 0.9)}" {"" if snd else "muted "}playsinline style="{box};object-position:{it.get("pos", "50% 50%")}"></video>')
        ov = ""
        if it.get("label"):
            if not win: ov += '<i class="ins-scrim"></i>'
            ov += f'<div class="ins-lb" style="top:{1264 + 60 if win else 1330}px"><span id="{iid}-li" class="bv-li">{rich(it["label"])}</span></div>'
            screen_text(t0_ + 0.3, t0_ + d_, it["label"])
        if it.get("credit"):
            ov += f'<div class="ins-cr" style="top:{656 - 44 if win else 300}px">{html.escape(it["credit"])}</div>'
        hosts.append(f'<div id="{iid}-o" class="clip inso" data-start="{r2(t0_)}" data-duration="{r2(d_)}" data-track-index="9">{ov}</div>')
        js.append(f"tl.fromTo('#{iid}-g',{{opacity:0}},{{opacity:1,duration:.18,ease:'power1.out'}},{r2(t0_)});")
        js.append(f"tl.fromTo('#{iid}',{{opacity:0,scale:1.035}},{{opacity:1,scale:1,duration:.32,ease:'power2.out'}},{r2(t0_)});")
        js.append(f"tl.to('#{iid}',{{scale:1.03,duration:{r2(max(.4, d_ - .5))},ease:'none'}},{r2(t0_ + .32)});")
        js.append(f"tl.to(['#{iid}','#{iid}-g','#{iid}-o'],{{opacity:0,duration:.2,ease:'power1.in'}},{r2(t0_ + d_ - .2)});")
        if it.get("label"):
            js.append(f"tl.fromTo('#{iid}-li',{{yPercent:110}},{{yPercent:0,duration:.55,ease:'power3.out'}},{r2(t0_ + .3)});")
    hosts.append(f'<div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{DUR}" data-track-index="20" data-track-kind="captions" data-width="1080" data-height="1920"></div>')
    sounds, lanes = [], [0.0] * 12
    for i, (t, name, vol) in enumerate(sorted(SFX)):
        if t >= FILM - 0.3: continue
        d = min(SFX_DUR[name], FILM - t)
        lane = next(j for j in range(12) if lanes[j] <= t + 1e-3); lanes[lane] = t + d
        sounds.append(f'<audio id="sx{i}" class="clip" src="assets/sfx/{name}.mp3" data-start="{t}" data-duration="{r2(d)}" data-track-index="{30 + lane}" data-volume="{vol}"></audio>')
    root_css = FONTS + style("root.css")
    if STYLE.get("preset") == "vlog" or EDITORIAL:
        root_css += "\n#hud, #fullDeco .br, #gx { display:none; }\n"
    root_css += "\n" + (editorial("root") if EDITORIAL else "") + "\n" + look_css()
    if EDITORIAL:
        make_grain()
        n_ = int(DUR / 0.33)   # grain jumps every 2-3 frames, like film, not a smooth drift
        js.append(f"tl.to('#grain',{{keyframes:[{{x:-41,y:23,duration:.083,ease:'steps(1)'}},{{x:17,y:-31,duration:.083,ease:'steps(1)'}},{{x:-9,y:-12,duration:.083,ease:'steps(1)'}},{{x:33,y:19,duration:.083,ease:'steps(1)'}}],repeat:{n_}}},0);")
    # v2.7 living ground (editorial): wherever the presenter is not full-frame, the frame behind the graphics is never
    # a flat black slab -- two soft light pools drift slowly, fine dust floats up at three depths, a vignette holds the
    # edges. All of it far below the content in contrast (dust <= 22 % opacity), so it reads as air, not decoration.
    ground_html = ""
    if EDITORIAL:
        rng_ = random.Random(7); dots = []
        for k in range(54):
            d = rng_.choice([2, 2, 3, 3, 4, 6, 9, 14]); bl = 0 if d < 6 else (2 if d < 10 else 5)
            dots.append(f'<i style="left:{rng_.uniform(0, 1080):.0f}px;top:{rng_.uniform(0, 2300):.0f}px;width:{d}px;height:{d}px;'
                        f'opacity:{rng_.uniform(.05, .22 if d < 6 else .14):.2f};filter:blur({bl}px)"></i>')
        ground_html = '<i id="pool1" class="pool"></i><i id="pool2" class="pool p2"></i><div id="dust">' + "".join(dots) + '</div><i class="gvig"></i>'
        js.append(f"tl.fromTo('#dust',{{y:0}},{{y:-420,duration:{DUR},ease:'none'}},0);")
        n9 = max(1, int(DUR / 9))
        js.append(f"tl.fromTo('#pool1',{{x:-60,y:-30}},{{x:80,y:50,duration:9,ease:'sine.inOut',repeat:{n9},yoyo:true}},0);")
        js.append(f"tl.fromTo('#pool2',{{x:50,y:40,scale:1}},{{x:-70,y:-60,scale:1.12,duration:11,ease:'sine.inOut',repeat:{max(1, int(DUR / 11))},yoyo:true}},0);")
    # v2.7.1: the top-left topic tag + countdown is gone for good (the user, 2026-11-07: "左上角倒计时……直接删掉，以后剪视频不要了")
    tag = None; tag_html = ""
    if STYLE.get("tag"): print("note: STYLE['tag'] is ignored -- the topic tag / countdown was removed in v2.7.1")
    if tag:
        tag_html = (f'<div id="tag"><b>{html.escape(tag[0])}</b>' + (f'<span>{html.escape(tag[1])}</span>' if len(tag) > 1 else "")
                    + '<em id="tagt">0:00</em></div>')
        js.append(f"(function(){{const el=document.getElementById('tagt');const o={{v:0}};"
                  f"tl.fromTo(o,{{v:{DUR}}},{{v:0,duration:{DUR},ease:'none',onUpdate:()=>{{const s=Math.max(0,Math.ceil(o.v));el.textContent=Math.floor(s/60)+':'+String(s%60).padStart(2,'0');}}}},0);}})();")
        for s0, md0 in MODES:   # shares the top only with a top-right avatar (benchmark); off on GFX, AVATAR, PIP_TL
            js.append(f"tl.to('#tag',{{opacity:{0 if md0 in ('GFX', 'AVATAR', 'PIP_TL', 'PIP_BL', 'PIP_BR') else 1},duration:.2}},{r2(s0)});")
    bgm = getattr(spec, "BGM", None)   # dict(src="assets/bgm/x.mp3", volume=0.12, start=0)
    if bgm:
        # fade the bed out across the held beat after the last word (starts ~0.5 s before the voice stops)
        fade_out = 2.5 if VOICE_END is None else r2(min(2.5, max(1.2, FILM - VOICE_END + 0.5)))
        if END_TAIL: fade_out = 2.8   # the music resolves under the held end card
        sounds.append(f'<audio id="bgm" class="clip" src="{bgm["src"]}" data-start="0" data-duration="{FILM}" data-media-start="{bgm.get("start", 0)}" '
                      f'data-track-index="40" data-volume="{bgm.get("volume", 0.12)}" data-fade-in="0.25" data-fade-out="{fade_out}"></audio>')
    doc = f"""<!doctype html>
<html lang="zh-CN" data-resolution="portrait">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
{root_css}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{FILM}" data-width="1080" data-height="1920">
  <div id="bg"><i class="glow"></i><i class="glow2"></i>{ground_html}</div>
  <div id="avDeco"><div id="avGlow" class="avgrid"></div><div id="ring"><i id="ringd"></i><i class="ring2"></i></div><div id="avLab" class="avlab"><i class="rd"></i>LIVE · 讲解中</div></div>
  <div id="camWin"><div id="cam">
    <video id="talk" class="clip" src="assets/talk.mp4" data-start="0" data-duration="{DUR}" data-track-index="1" data-has-audio="true" data-volume="1" playsinline></video>
  </div></div>
  <div id="fullDeco"><i class="scrim"></i><i class="br tl"></i><i class="br tr"></i><i class="br bl"></i><i class="br bR"></i></div>
  <div id="hud"><div class="hl">{hud_ch}</div><div class="hr"><i id="recdot"></i><b>REC</b><span id="tc">00:00:00</span></div></div>
  <div id="flash"></div>
  <div id="gx"><i style="top:420px;height:8px"></i><i style="top:610px;height:3px"></i><i style="top:900px;height:14px"></i><i style="top:1180px;height:4px"></i><i style="top:1420px;height:10px"></i><i style="top:1660px;height:3px"></i></div>
  {chr(10).join(hosts)}
  {tag_html}
  {'<div id="grain"></div>' if EDITORIAL else ''}
  {chr(10).join(sounds)}
</div>
<script>
const __spr=(k,c)=>{{const dt=1/600;let x=0,v=0;const a=[0];for(let i=0;i<6000;i++){{v+=(-k*(x-1)-c*v)*dt;x+=v*dt;a.push(x);if(i>60&&Math.abs(x-1)<5e-4&&Math.abs(v)<5e-3)break;}}a[a.length-1]=1;const n=a.length-1;return p=>p<=0?0:p>=1?1:(q=>a[Math.floor(q)]+(a[Math.floor(q)+1]-a[Math.floor(q)])*(q-Math.floor(q)))(p*n);}};
gsap.registerEase("springSoft",__spr(170,19.6));gsap.registerEase("springFirm",__spr(170,26));gsap.registerEase("springPunch",__spr(320,17.9));
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines["main"] = tl;
</script>
</body>
</html>
"""
    open(os.path.join(HF, "index.html"), "w").write(doc)

import types
API = types.SimpleNamespace(m=m, r2=r2, sfx=sfx, mode_at=mode_at, video=video, clip_len=clip_len, CIRCLES=CIRCLES, BAND=BAND,
                            DUR=DUR, FILM=FILM, rich=rich, rich_chars=rich_chars, esc=html.escape, fit_title=fit_title,
                            media_credit=media_credit, blurred_fill=blurred_fill, MEDIA_DIR=MEDIA_DIR, CLIP_DIR=CLIP_DIR, HF=HF,
                            wrap_card=wrap_card, card_span=card_span, rich_kw=rich_kw, spoken_at=spoken_at, LIME=LIME, BRUSH=BRUSH,
                            ART_STYLE=STYLE.get("art", "chalk"), PROJECT_SCENES=PROJECT_SCENES,
                            mono_full=mono_copy_full, screen_text=screen_text, SAFE=SAFE, CAP_TOP=CAP_TOP, ZONES=ZONES,
                            glyph_w=glyph_w, rich_head=rich_head)

def main():
    comps = {}
    bounds = []
    for i, (cid, st, num, title, *_en) in enumerate(spec.CHAPTERS):
        a = m(st) if i else 0.0
        b = m(spec.CHAPTERS[i + 1][1]) if i + 1 < len(spec.CHAPTERS) else FILM
        comps[cid] = Comp(cid, a, b)
        bounds.append((cid, a, b))
    if STYLE.get("auto_read_time", True):
        read_time_pass()
    original_review = not os.path.isfile(os.path.join(ROOT, "PROFILE.md"))
    if original_review:
        material_gate()
    first = min(spec.CARDS, key=lambda c: c["t0"], default=None)
    if first and m(first["t0"]) <= 0.35 and first["kind"] == "hook":
        first["_instant"] = True   # v2.8: frame 0 already carries the hook (feeds autoplay frame 0 first)
    elif EDITORIAL and original_review:
        first_time = f"{m(first['t0']):.2f}s" if first else "no card"
        print(f"!! opening: first card: {first_time} -- frame 0 shows no hook; start a headline at 0 (golden 3 s)")
    HAND = ("board", "hook", "question2", "trend", "number", "stat2", "versus")
    for i, cd in enumerate(spec.CARDS):   # v2.7: back-to-back cards in the same layout hand over in depth
        nx = spec.CARDS[i + 1] if i + 1 < len(spec.CARDS) else None
        if nx and cd["kind"] in HAND and nx["kind"] in HAND and nx["ch"] == cd["ch"] \
                and 0 <= m(nx["t0"]) - m(cd["t1"]) <= 0.7 and mode_at(m(cd["t1"]) - 0.05) == mode_at(m(nx["t0"]) + 0.05):
            cd["_handoff"] = True; nx["_from_depth"] = True
    for cd in spec.CARDS:
        c = comps[cd["ch"]]
        fr = first_row_t(cd) if cd["kind"] == "board" else None   # hooks have no panel: nothing shows before a line
        if fr is not None and m(fr) - m(cd["t0"]) > 0.9:   # v2.8.1 (A17): a card never sits on screen empty
            print(f"!! card {cd['kind']} @{cd['t0']} is empty for {m(fr) - m(cd['t0']):.1f}s before its first line -- start it later or land a line sooner")
        if m(cd["t0"]) < c.start - 0.01:   # v2.8.1: a card cannot start before its chapter's sub-composition does
            print(f"!! card {cd['kind']} @{cd['t0']} starts before chapter {cd['ch']} -- move the chapter start or the card to the previous chapter")
        # v2.13 (the user, 2026-11-10: "这里应该是没有剪辑好，一些素材的切换没有把控好"): a card never runs across a layout
        # switch. A footage band laid out for PIP_TR stayed up after a presenter return to FULL and cut his face in half.
        _a, _b = m(cd["t0"]), m(cd["t1"])
        for _s, _md in MODES:
            if _a + 0.3 < _s < _b - 0.3 and _md != mode_at(_a + 0.01):
                print(f"!! card {cd['kind']} @{cd['t0']} runs across the switch to {_md} at {_s:.2f}s (cut time) -- end it before the switch or split it into two cards")
        BUILDERS[cd["kind"]](c, cd)
    # cards may run past their chapter end: extend host to the latest card end
    out_bounds = []
    for cid, a, b in bounds:
        c = comps[cid]
        last = b
        for h in c.html:
            mm = re.search(r'data-start="([\d.]+)" data-duration="([\d.]+)"', h)
            if mm: last = max(last, a + float(mm.group(1)) + float(mm.group(2)))
        out_bounds.append((cid, a, min(FILM, last)))
        write_comp(c)
    caps = captions()
    caps, hid = dedupe_captions(caps)
    cap_html(caps)
    build_root(cam_keys(), out_bounds)
    # settled-frame sample times for `hyperframes check --at`: every card once all of its parts have landed.
    # (2026-11-05: a gold word on the gold conclusion plate was invisible and the default 9 samples never hit it)
    def times_in(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("t", "strike", "label_t") or (k.startswith("t_") and k != "t_new") or k.endswith("_t"):
                    if isinstance(v, (int, float)): yield v
                    elif isinstance(v, (list, tuple)): yield from (q for q in v if isinstance(q, (int, float)))
                elif k == "t_new" and isinstance(v, (list, tuple)): yield from v
                else: yield from times_in(v)
        elif isinstance(x, (list, tuple)):
            if len(x) == 2 and isinstance(x[0], (int, float)) and isinstance(x[1], str): yield x[0]   # checks (t, text)
            else:
                for v in x: yield from times_in(v)
    at = []
    for cd in spec.CARDS:
        last = max([cd["t0"]] + [t for t in times_in({k: v for k, v in cd.items() if k not in ("t0", "t1")})])
        tt = min(m(last) + 1.0, m(cd["t1"]) - 0.5)
        if tt > m(cd["t0"]): at.append(round(tt, 2))
    json.dump(sorted(BEATS), open(os.path.join(HF, "beats.json"), "w"))
    if STAGE.ICON_USED:   # attribution for licensed silhouettes (game-icons is CC BY 3.0)
        import icons
        os.makedirs(os.path.join(HF, "assets", "icons"), exist_ok=True)
        json.dump({k: icons.credit(k) for k in sorted(STAGE.ICON_USED)}, open(os.path.join(HF, "assets", "icons", "CREDITS.json"), "w"), ensure_ascii=False, indent=1)
    open(os.path.join(HF, "check_at.txt"), "w").write(",".join(str(x) for x in sorted(set(at))))
    # v2.8.1: animation windows for layout_audit.cjs -- every card's entrance and exit, every stage move / camera key
    # and every row landing, sampled densely (the faults the user saw happened while things moved, not when settled)
    win = []
    for cd in spec.CARDS:
        a_, b_ = m(cd["t0"]), (FILM if cd.get("t1", 0) >= 9999 else m(cd["t1"]))
        win += [(a_, a_ + 0.9), (max(a_, b_ - 0.6), b_)]
        for k_, v_ in cd.items():
            if k_ in ("moves", "cam", "out") and isinstance(v_, list):
                win += [(m(it[0]), m(it[0]) + 1.4) for it in v_ if isinstance(it, (list, tuple)) and it and isinstance(it[0], (int, float))]
        for r_ in cd.get("rows", []) or []:
            if isinstance(r_, dict) and isinstance(r_.get("t"), (int, float)): win.append((m(r_["t"]), m(r_["t"]) + 0.7))
            if isinstance(r_, dict) and isinstance(r_.get("strike"), (int, float)): win.append((m(r_["strike"]), m(r_["strike"]) + 0.6))
        for l_ in cd.get("layers", []) or []:
            if isinstance(l_.get("t"), (int, float)): win.append((m(l_["t"]), m(l_["t"]) + 0.8))
    json.dump({"duration": FILM, "windows": sorted((round(x, 2), round(y, 2)) for x, y in win if y > x)},
              open(os.path.join(HF, "audit_windows.json"), "w"))
    print("DUR", DUR, ("+ tail %.1f" % END_TAIL) if END_TAIL else "", "captions", len(caps), "sfx", len(SFX), "cards", len(spec.CARDS), "| settled samples:", len(at), "-> hf/check_at.txt")

main()
