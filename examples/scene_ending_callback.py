"""Ending callback scene (example from a 2026-11 film; copy into the project's scenes.py and adapt).

Rule it demonstrates (requirements.md section 4, the user 2026-11-06): the last 8-10 s leave ONE image to remember,
built from the film's own drawings, plus a short line and one question -- not a text summary on a dark box.
Here: a wall with one gap (the film's "gap" card) is circled; a road (the "road" card) is drawn up to it; a gold
figure walks the road and steps into the gap, which turns gold ("occupy a better niche": the slot is the niche).

spec.py (GFX layout from t0 to the end; times are source seconds):
  (t0 - 0.05, "GFX") in MODES, then
  dict(ch=..., kind="scene", fn="ending", t0=..., t1=<film end>, t_find=..., t_road=..., t_walk=..., t_arrive=...,
       t_fill=..., t_line=..., t_q=..., peak_t=<the closing hit, e.g. the montage's first cut>,
       label_a="<ability 1 in 4 chars>", label_b="<ability 2 in 3-4 chars>", line="<= 10 chars, [gold]", q="<one question>",
       beats=[(t, "what moves"), ...])
"""
import math
from chalk import Sketch, draw, WHITE, GOLD, GREY

def _L(c, api):
    return lambda t: api.r2(c.L(api.m(t)))

def _chalk(api, t, v=0.7):
    api.sfx(api.m(t), "chalk", v)

# ------------------------------------------------------------------ ending: one image to remember (a full-screen GFX scene)
# The user, 2026-11-06: the ending "没有给用户留下记忆锚点，也没有回味感 ... 多画一点，把规则延展到最后".
# Both abilities become one picture, built from the film's own drawings: a wall with one gap (能力一, the "missing" card),
# circled; a road (能力二, the "road" card) drawn up to it; a gold figure walks the road and steps into the gap, which
# turns gold -- the closing line was about "a better niche": the slot is the niche. Then two short lines and one question.
END_CSS = """
.endsc { position:absolute; left:0; top:0; width:1080px; height:1920px; }
.endsc .ck-wrap { position:absolute; left:80px; top:330px; width:920px; height:780px; transform:scale(.82); transform-origin:50% 0; }   /* v2.6: drawing inside x 150..930 */
.endsc .el1 { position:absolute; left:0; width:1080px; top:1034px; text-align:center; font:600 68px 'Noto Sans SC'; color:#F4F4EF; letter-spacing:.06em; white-space:nowrap; }
.endsc .el1 em { font-style:normal; color:#F0B44C; }
.endsc .el2 { position:absolute; left:0; width:1080px; top:1140px; text-align:center; font:500 38px 'Noto Sans SC'; color:rgba(244,244,239,.72); letter-spacing:.12em; white-space:nowrap; }
.endsc .el2 svg { display:block; margin:10px auto 0; width:300px; height:16px; overflow:visible; }
.endsc .el2 path { fill:none; stroke:#F0B44C; stroke-width:3.2; stroke-linecap:round; stroke-dasharray:1; stroke-dashoffset:0; }
"""
CSS = END_CSS   # in a project scenes.py that already has CSS: CSS = CSS + END_CSS

def ending(c, cd, api):
    L = _L(c, api); js = c.js
    a, b = api.m(cd["t0"]), min(api.DUR, api.m(cd["t1"]))
    p = c.uid("en"); S = Sketch(p, 920, 780, 151)
    bw, bh, gap_i, y0 = 128, 140, 3, 120
    xs = [24 + i * 146 for i in range(6)]
    for i, x in enumerate(xs):
        if i == gap_i:
            S.rect(f"{p}-gap", x, y0, bw, bh, stroke=GREY, strokeWidth=2.2, roughness=1.6, strokeLineDash=[8, 10]); continue
        S.rect(f"{p}-w{i}", x, y0, bw, bh, strokeWidth=3.2, **Sketch.fill(WHITE, 9, 1.3, -40 + 25 * i))
    gx = xs[gap_i]; cx = gx + bw / 2
    S.rect(f"{p}-fill", gx + 6, y0 + 6, bw - 12, bh - 12, stroke=GOLD, strokeWidth=2.4, **Sketch.fill(GOLD, 7, 1.8, -35))
    S.ellipse(f"{p}-ring", cx, y0 + bh / 2, 230, 230, stroke=GOLD, strokeWidth=4.2, roughness=1.7)
    S.text(f"{p}-l1", cx + 150, 52, cd.get("label_a", "找到缺口"), size=40, col=GOLD, weight=600, anchor="start", ls=4)
    road = [(70, 740), (210, 700), (330, 640), (420, 560), (470, 450), (cx - 6, 340), (cx, y0 + bh + 10)]
    S.curve(f"{p}-rd", road, strokeWidth=4.4, roughness=.9)
    for k in range(5):   # ticks along the road, like a path being walked
        (x1, y1), (x2, y2) = road[k], road[k + 1]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        S.line(f"{p}-tk", mx - 10, my + 12, mx + 10, my - 12, stroke=GREY, strokeWidth=2.2)
    S.text(f"{p}-l2", 120, 660, cd.get("label_b", "推到底"), size=40, col=WHITE, weight=600, anchor="start", ls=4)
    sx, sy = road[0]
    S.person(f"{p}-ma", sx, sy, .64, "walkA", GOLD); S.attrs[f"{p}-ma"] = 'opacity="0"'
    S.person(f"{p}-mb", sx, sy, .64, "walkB", GOLD); S.attrs[f"{p}-mb"] = 'opacity="0"'
    S.person(f"{p}-ms", sx, sy, .64, "stand", GOLD); S.attrs[f"{p}-ms"] = 'opacity="0"'
    S.attrs[f"{p}-fill"] = 'style="filter:drop-shadow(0 0 18px rgba(240,180,76,.55))"'
    svg = S.svg()
    l1, l2, ul = c.uid("e1"), c.uid("e2"), c.uid("eu")
    c.html.append(f'<div id="{p}" class="clip slot" data-start="{c.L(a)}" data-duration="{api.r2(b - a)}" data-track-index="5"><div class="endsc">'
                  f'<div class="ck-wrap">{svg}</div>'
                  f'<div id="{l1}" class="el1">{api.rich(cd["line"])}</div>'
                  f'<div id="{l2}" class="el2">{api.esc(cd["q"])}<svg viewBox="0 0 300 16"><path id="{ul}" pathLength="1" d="M4 10 C80 4 200 4 296 9"/></svg></div>'
                  f'</div></div>')
    t0, tf, tr, tw0, tw1, tin, tfill, tl1, tq = (L(cd[k]) for k in ("t0", "t_find", "t_road", "t_walk", "t_arrive", "t_arrive", "t_fill", "t_line", "t_q"))
    for i in range(6):
        if i != gap_i: draw(js, f"#{p}-w{i}", api.r2(t0 + .08 * i), .45)
    draw(js, f"#{p}-gap", api.r2(t0 + .4), .5)
    draw(js, f"#{p}-ring", tf, .7)
    js.append(f"tl.fromTo('#{p}-l1',{{opacity:0,x:-10}},{{opacity:1,x:0,duration:.5,ease:'power2.out'}},{api.r2(tf + .35)});")
    draw(js, f"#{p}-rd", tr, 1.0); draw(js, f"#{p}-tk", api.r2(tr + .5), .5, stagger=.08)
    js.append(f"tl.fromTo('#{p}-l2',{{opacity:0,y:10}},{{opacity:1,y:0,duration:.5,ease:'power2.out'}},{api.r2(tr + .8)});")
    # the walk: the figure follows the road (keyframed positions), two drawn poses swap every step
    pts = road[:-1] + [(cx, y0 + bh + 34)]   # stops just under the slot
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; tot = sum(seg)
    dur = max(1.2, tw1 - tw0)
    kf = ",".join(f"{{x:{pts[i + 1][0] - sx:.0f},y:{pts[i + 1][1] - sy:.0f},duration:{dur * seg[i] / tot:.2f},ease:'none'}}" for i in range(len(seg)))
    js.append(f"tl.set('#{p}-mb',{{opacity:1}},{api.r2(tw0 - .3)});")
    js.append(f"tl.fromTo('#{p}-ma, #{p}-mb, #{p}-ms',{{x:0,y:0}},{{keyframes:[{kf}]}},{tw0});")
    steps = int(dur / .26)
    for k in range(steps):
        ts = api.r2(tw0 + k * .26)
        js.append(f"tl.set('#{p}-ma',{{opacity:{1 if k % 2 == 0 else 0}}},{ts});"); js.append(f"tl.set('#{p}-mb',{{opacity:{0 if k % 2 == 0 else 1}}},{ts});")
    js.append(f"tl.set('#{p}-ma, #{p}-mb',{{opacity:0}},{api.r2(tw1)});"); js.append(f"tl.set('#{p}-ms',{{opacity:1}},{api.r2(tw1)});")
    # steps up into the slot, and the slot turns gold around it
    js.append(f"tl.to('#{p}-ms',{{y:'-=40',duration:.45,ease:'power2.out'}},{api.r2(tw1 + .05)});")   # steps up into the slot: feet on its floor
    draw(js, f"#{p}-fill", tfill, .5)
    js.append(f"tl.to('#{p}-ring',{{opacity:.35,duration:.6}},{api.r2(tfill + .3)});")
    js.append(f"tl.fromTo('#{l1} .c, #{l1}',{{opacity:0,y:18,filter:'blur(8px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.7,ease:'power2.out'}},{tl1});")
    js.append(f"tl.fromTo('#{l2}',{{opacity:0,y:12}},{{opacity:1,y:0,duration:.6,ease:'power2.out'}},{tq});")
    js.append(f"tl.fromTo('#{ul}',{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:.6,ease:'power1.inOut'}},{api.r2(tq + .3)});")
    # sound: chalk on the wall and the road, a marker for the ring, a soft step, one low hit when the slot fills
    _chalk(api, cd["t0"], .8); api.sfx(api.m(cd["t_find"]), "pen-circle", 1.0); _chalk(api, cd["t_road"], .7)
    api.sfx(api.m(cd["t_arrive"]) + .1, "pop", 0.24); api.sfx(api.m(cd["t_fill"]), "impact-bass-2", 0.2); api.sfx(api.m(cd["t_fill"]), "ping", 0.22)
    # the closing build that the finale card used to carry: a riser into the montage, a low hit on its first cut
    pk = api.m(cd["peak_t"])
    api.sfx(pk, "impact-bass-2", 0.3); api.sfx(pk - 2.1, "riser", 0.10)
