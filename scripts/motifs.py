"""Small illustrated motifs for editorial cards (v2.2, 2026-11-05).

A text card can carry one picture of what the sentence means, drawn in the channel's material (metal greys, one
gold, glass, soft shadows) and timed to the words -- "信息差" as two sides that cannot see through a frosted wall,
"问题越来越多" as tiles piling up faster, "关键的人也变熟了" as a figure walking over and getting linked in,
"跟钱没有关系" as a coin stack that dissolves. The presenter stays the focus: a motif is a strip of ~230 px inside
the card, never a scene of its own, and it moves only when the words arrive.

Use from spec.py on an editorial board card:  art=dict(kind="gap", t=..., t_a=..., t_b=...)
  gap     t (appear), t_a (left side tries to see), t_b (right side tries)       labels=("他们", "老板")
  pile    t (first tile), t_more (when "越来越多" is said; tiles accelerate)
  walker  t (walk starts), t_link (links draw: "熟了")
  pair    pile on the left + walker on the right in one strip: t, t_more, t_walk, t_link
  coins   t (coins land), t_gone (dissolve: "没有关系")
Every motif is plain SVG + GSAP on transforms/opacity/stroke: deterministic and seek-safe.
New motifs go here, one function each, same signature; register them in KINDS."""
import html, math, random

W, H = 820, 230

def _defs(p):
    return (f'<defs>'
            f'<linearGradient id="{p}m" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#B9B9C2"/><stop offset=".55" stop-color="#7A7A84"/><stop offset="1" stop-color="#4A4A52"/></linearGradient>'
            f'<linearGradient id="{p}g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE9B8"/><stop offset=".5" stop-color="#F5BC55"/><stop offset="1" stop-color="#B97C1B"/></linearGradient>'
            f'<linearGradient id="{p}gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset=".5" stop-color="#fff" stop-opacity=".08"/><stop offset="1" stop-color="#fff" stop-opacity=".16"/></linearGradient>'
            f'<linearGradient id="{p}t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4A4A52"/><stop offset="1" stop-color="#26262B"/></linearGradient>'
            f'<radialGradient id="{p}sh"><stop offset="0" stop-color="#000" stop-opacity=".55"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'
            f'</defs>')

def _person(p, pid, x, y, s=1.0, fill="m", legs=False):
    """a figure: head, shoulders, optional legs (for walking); feet at y + 84*s"""
    f = f"url(#{p}{fill})"
    lg = ""
    if legs:
        lg = (f'<rect id="{pid}-l1" x="-9" y="44" width="8" height="30" rx="4" fill="{f}" style="transform-box:fill-box;transform-origin:50% 0%"/>'
              f'<rect id="{pid}-l2" x="1" y="44" width="8" height="30" rx="4" fill="{f}" style="transform-box:fill-box;transform-origin:50% 0%"/>')
    else:
        lg = f'<path d="M-12,44 L-11,74 Q-5,77 -1,74 L0,50 L1,74 Q5,77 11,74 L12,44 Z" fill="{f}" opacity=".92"/>'
    return (f'<g transform="translate({x},{y}) scale({s})">'
            f'<g id="{pid}"><ellipse cx="0" cy="80" rx="26" ry="6" fill="url(#{p}sh)"/>{lg}<path d="M-23,46 C-23,24 -13,17 0,17 C13,17 23,24 23,46 Q0,50 -23,46 Z" fill="{f}"/>'
            f'<circle cx="0" cy="0" r="13" fill="{f}"/><circle cx="-4" cy="-5" r="4" fill="#fff" opacity=".22"/></g></g>')

def _label(x, y, text, gold=False):
    col = "#F5BC55" if gold else "rgba(245,245,247,.6)"
    return f'<text x="{x}" y="{y}" text-anchor="middle" font-family="Noto Sans SC" font-weight="700" font-size="24" letter-spacing="2" fill="{col}">{html.escape(text)}</text>'

def _svg(p, body):
    return f'<svg class="eb-art-svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{_defs(p)}{body}</svg>'

# ---------------------------------------------------------------------------------------------- gap: 信息差
def gap(c, art, api):
    p = c.uid("ag"); L = lambda t: api.r2(c.L(api.m(t)))
    la, lb = art.get("labels", ("他们", "老板"))
    body = [f'<g id="{p}-L">' + _person(p, p + "-p0", 100, 44, 1.15) + _person(p, p + "-p1", 180, 30, 1.15) + _person(p, p + "-p2", 260, 44, 1.15) + _label(180, 214, la) + '</g>',
            f'<g id="{p}-R">' + _person(p, p + "-p3", 700, 30, 1.25, "g") + _label(700, 214, lb, True) + '</g>',
            f'<g id="{p}-w"><rect x="396" y="14" width="28" height="196" rx="10" fill="url(#{p}gl)" stroke="rgba(255,255,255,.28)" stroke-width="1.5"/>'
            f'<rect x="404" y="22" width="4" height="180" rx="2" fill="#fff" opacity=".22"/></g>',
            f'<path id="{p}-sa" d="M300,96 L388,96" stroke="#F5BC55" stroke-width="3" stroke-dasharray="6 8" opacity="0"/>',
            f'<circle id="{p}-da" cx="300" cy="96" r="7" fill="#FFE3A6" opacity="0"/><circle id="{p}-ra" cx="396" cy="96" r="10" fill="none" stroke="#FFE3A6" stroke-width="2" opacity="0"/>',
            f'<path id="{p}-sb" d="M640,96 L432,96" stroke="#F5BC55" stroke-width="3" stroke-dasharray="6 8" opacity="0"/>',
            f'<circle id="{p}-db" cx="640" cy="96" r="7" fill="#FFE3A6" opacity="0"/><circle id="{p}-rb" cx="424" cy="96" r="10" fill="none" stroke="#FFE3A6" stroke-width="2" opacity="0"/>']
    js = c.js
    t = L(art["t"])
    for i, d in enumerate(("p0", "p1", "p2", "p3")):
        js.append(f"tl.fromTo('#{p}-{d}',{{opacity:0,y:26}},{{opacity:1,y:0,duration:.8,ease:'springSoft'}},{api.r2(t + 0.08 * i)});")
    js.append(f"tl.fromTo('#{p}-w',{{opacity:0,scaleY:0,transformOrigin:'50% 100%'}},{{opacity:1,scaleY:1,duration:.7,ease:'springFirm'}},{api.r2(t + 0.35)});")
    for side, key, x0, x1 in (("a", "t_a", 300, 388), ("b", "t_b", 640, 432)):
        if key not in art: continue
        ts = L(art[key]); dx = x1 - x0
        js.append(f"tl.fromTo('#{p}-s{side}',{{opacity:0,strokeDashoffset:0}},{{opacity:.85,strokeDashoffset:-28,duration:.6,ease:'none'}},{ts});")
        js.append(f"tl.fromTo('#{p}-d{side}',{{opacity:0,x:0}},{{opacity:1,x:{dx},duration:.6,ease:'power2.in'}},{ts});")
        js.append(f"tl.to('#{p}-d{side}',{{opacity:0,duration:.2}},{api.r2(ts + 0.6)});")
        js.append(f"tl.to('#{p}-s{side}',{{opacity:.25,duration:.5}},{api.r2(ts + 0.6)});")
        js.append(f"tl.fromTo('#{p}-r{side}',{{opacity:.9,scale:.4,transformOrigin:'50% 50%'}},{{opacity:0,scale:2.6,duration:.7,ease:'power2.out'}},{api.r2(ts + 0.6)});")
        js.append(f"tl.to('#{p}-w',{{keyframes:[{{x:{-3 if side == 'a' else 3},duration:.05}},{{x:0,duration:.18,ease:'power2.out'}}]}},{api.r2(ts + 0.6)});")
        api.sfx(api.m(art[key]) + 0.6, "click-soft", 0.3)
    return _svg(p, "".join(body))

# ---------------------------------------------------------------------------------------------- pile: 越来越多
def _pile_parts(p, c, art, api, x0=0, w=380):
    L = lambda t: api.r2(c.L(api.m(t)))
    slots = [(0, 0), (1, 0), (2, 0), (3, 0), (0.5, 1), (1.5, 1), (2.5, 1), (1, 2), (2, 2), (1.5, 3)]
    tile, gapx = 46, 10
    bx = x0 + (w - (4 * tile + 3 * gapx)) / 2
    body, js = [], c.js
    rng = random.Random(7)
    t = c.L(api.m(art["t"])); tm = c.L(api.m(art.get("t_more", art["t"] + 1.2)))
    times = [t, t + 0.45]
    k = 2; dt = 0.26
    while k < len(slots):
        times.append(max(times[-1] + 0.1, tm + (k - 2) * dt)); dt *= 0.82; k += 1
    for i, (cx, row) in enumerate(slots):
        x = bx + cx * (tile + gapx); y = 214 - (row + 1) * (tile + 6)
        g = "?" if i % 3 != 1 else "!"
        tid = f"{p}-t{i}"
        body.append(f'<g transform="translate({x:.1f},{y:.1f})"><g id="{tid}" style="transform-box:fill-box;transform-origin:50% 100%">'
                    f'<rect width="{tile}" height="{tile}" rx="14" fill="url(#{p}t)" stroke="rgba(255,255,255,.16)" stroke-width="1.2"/>'
                    f'<rect x="1.5" y="1.5" width="{tile-3}" height="{tile/2}" rx="12" fill="#fff" opacity=".06"/>'
                    f'<text x="{tile/2}" y="{tile/2 + 10}" text-anchor="middle" font-family="Noto Sans SC" font-weight="900" font-size="28" fill="url(#{p}g)">{g}</text></g></g>')
        rot = rng.choice([-9, -6, 6, 9])
        js.append(f"tl.fromTo('#{tid}',{{opacity:0,y:-70,rotation:{rot},transformOrigin:'50% 100%'}},{{opacity:1,y:0,rotation:0,duration:.6,ease:'springPunch'}},{api.r2(times[i])});")
    api.sfx(api.m(art.get("t_more", art["t"])), "pop", 0.22)
    return "".join(body)

def pile(c, art, api):
    p = c.uid("ap")
    return _svg(p, _pile_parts(p, c, art, api, 220, 380))

# ---------------------------------------------------------------------------------------------- walker: 变熟了
def _walker_parts(p, c, art, api, x0=0, w=W, t_walk=None):
    L = lambda t: api.r2(c.L(api.m(t)))
    gx = [x0 + w * .62, x0 + w * .78, x0 + w * .94]
    body = [_person(p, f"{p}-g{i}", x, 40 + (12 if i != 1 else 0)) for i, x in enumerate(gx)]
    for i, x in enumerate(gx):   # gold rim that appears on each when they become "familiar"
        body.append(f'<circle id="{p}-h{i}" cx="{x}" cy="{40 + (12 if i != 1 else 0)}" r="18" fill="none" stroke="#F5BC55" stroke-opacity=".7" stroke-width="1.6" opacity="0"/>')
    start, stop = x0 + w * .08, x0 + w * .42
    body.append(f'<g id="{p}-wk" transform="translate(0,0)">' + _person(p, f"{p}-me", start, 46, 1.0, "g", legs=True) + '</g>')
    for i, x in enumerate(gx):
        y = 40 + (12 if i != 1 else 0)
        body.append(f'<path id="{p}-k{i}" d="M{stop + 14},{58} Q{(stop + x) / 2},{20 + 8 * i} {x - 14},{y + 6}" fill="none" stroke="#F5BC55" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="300" stroke-dashoffset="300" opacity=".9"/>')
    js = c.js
    tw = c.L(api.m(t_walk if t_walk is not None else art["t"]))
    for i in range(3):
        js.append(f"tl.fromTo('#{p}-g{i}',{{opacity:0,y:18}},{{opacity:1,y:0,duration:.7,ease:'springSoft'}},{api.r2(tw - 0.35 + 0.07 * i)});")
    js.append(f"tl.fromTo('#{p}-me',{{opacity:0}},{{opacity:1,duration:.25}},{api.r2(tw - 0.2)});")
    dur = 1.1
    js.append(f"tl.fromTo('#{p}-wk',{{x:0}},{{x:{stop - start:.1f},duration:{dur},ease:'power1.inOut'}},{api.r2(tw)});")
    steps = 6   # a step every ~0.18 s: legs swing in turn, the body bobs
    for s in range(steps):
        ts = api.r2(tw + s * dur / steps); a = 22 if s % 2 == 0 else -22
        js.append(f"tl.to('#{p}-me-l1',{{rotation:{a},transformOrigin:'50% 0%',duration:{dur/steps:.3f},ease:'sine.inOut'}},{ts});")
        js.append(f"tl.to('#{p}-me-l2',{{rotation:{-a},transformOrigin:'50% 0%',duration:{dur/steps:.3f},ease:'sine.inOut'}},{ts});")
        js.append(f"tl.to('#{p}-me',{{y:{-4 if s % 2 == 0 else 0},duration:{dur/steps:.3f},ease:'sine.inOut'}},{ts});")
    end = api.r2(tw + dur)
    js.append(f"tl.to('#{p}-me-l1, #{p}-me-l2',{{rotation:0,duration:.2}},{end});")
    js.append(f"tl.to('#{p}-me',{{y:0,duration:.2}},{end});")
    tl_ = c.L(api.m(art.get("t_link", (t_walk if t_walk is not None else art["t"]) + 1.3)))
    tl_ = max(tl_, tw + dur)
    for i in range(3):
        js.append(f"tl.fromTo('#{p}-k{i}',{{strokeDashoffset:300}},{{strokeDashoffset:0,duration:.55,ease:'power2.out'}},{api.r2(tl_ + 0.12 * i)});")
        js.append(f"tl.fromTo('#{p}-h{i}',{{opacity:0,scale:.6,transformOrigin:'50% 50%'}},{{opacity:1,scale:1,duration:.5,ease:'springSoft'}},{api.r2(tl_ + 0.12 * i + 0.4)});")
    api.sfx(api.m(art.get("t_link", art["t"])), "ping", 0.2)
    return "".join(body)

def walker(c, art, api):
    p = c.uid("aw")
    return _svg(p, _walker_parts(p, c, art, api))

def pair(c, art, api):
    """problems piling up on the left, a figure getting to know the key people on the right"""
    p = c.uid("pp")
    sep = '<rect x="372" y="24" width="1" height="180" fill="rgba(255,255,255,.12)"/>'
    return _svg(p, _pile_parts(p, c, art, api, 0, 360) + sep + _walker_parts(p, c, art, api, 390, 430, art["t_walk"]))

# ---------------------------------------------------------------------------------------------- coins: 跟钱没关系
def coins(c, art, api):
    p = c.uid("ac")
    rng = random.Random(23)
    cx, base, n = W / 2, 178, 5
    body, js = [f'<ellipse id="{p}-sh" cx="{cx}" cy="{base + 22}" rx="120" ry="14" fill="url(#{p}sh)"/>'], c.js
    t = c.L(api.m(art["t"])); tg = c.L(api.m(art["t_gone"]))
    for i in range(n):
        y = base - i * 22; x = cx + rng.uniform(-6, 6)
        cid = f"{p}-c{i}"
        body.append(f'<g id="{cid}"><path d="M{x-74},{y} L{x-74},{y+12} A74,22 0 0 0 {x+74},{y+12} L{x+74},{y} Z" fill="#9A6A17"/>'
                    f'<ellipse cx="{x}" cy="{y}" rx="74" ry="22" fill="url(#{p}g)"/>'
                    f'<ellipse cx="{x}" cy="{y}" rx="54" ry="15" fill="none" stroke="#FFF1CF" stroke-opacity=".55" stroke-width="2"/>'
                    f'<ellipse cx="{x - 22}" cy="{y - 7}" rx="20" ry="4" fill="#fff" opacity=".35"/></g>')
        js.append(f"tl.fromTo('#{cid}',{{opacity:0,y:-60}},{{opacity:1,y:0,duration:.55,ease:'springPunch'}},{api.r2(t + 0.12 * i)});")
        # dissolve: the coin goes, and its gold drifts up as dust (top coin first)
        td = tg + 0.09 * (n - 1 - i)
        js.append(f"tl.to('#{cid}',{{opacity:0,scale:1.06,transformOrigin:'50% 50%',duration:.45,ease:'power2.in'}},{api.r2(td)});")
        for k in range(14):
            px = x + rng.uniform(-70, 70); py = y + rng.uniform(-14, 14); r = rng.uniform(1.6, 4.4)
            did = f"{cid}-d{k}"
            body.append(f'<circle id="{did}" cx="{px:.1f}" cy="{py:.1f}" r="{r:.1f}" fill="{"#FFE3A6" if k % 3 else "#F5BC55"}" opacity="0"/>')
            dx, dy = rng.uniform(-90, 90), rng.uniform(-150, -50)
            js.append(f"tl.fromTo('#{did}',{{opacity:0,x:0,y:0}},{{keyframes:[{{opacity:1,duration:.12}},{{opacity:0,x:{dx:.0f},y:{dy:.0f},duration:{rng.uniform(.9, 1.4):.2f},ease:'power2.out'}}]}},{api.r2(td + 0.15)});")
    js.append(f"tl.fromTo('#{p}-sh',{{opacity:0}},{{opacity:1,duration:.4}},{api.r2(t)});")
    js.append(f"tl.to('#{p}-sh',{{opacity:0,duration:.6}},{api.r2(tg + 0.2)});")
    api.sfx(api.m(art["t"]), "pop", 0.2); api.sfx(api.m(art["t_gone"]), "whoosh", 0.12)
    return _svg(p, "".join(body))

KINDS = dict(gap=gap, pile=pile, walker=walker, pair=pair, coins=coins)

def render(c, art, api):
    if art["kind"] not in KINDS:
        raise SystemExit(f"art kind '{art['kind']}' not in motifs.KINDS: {sorted(KINDS)}")
    return f'<div class="eb-art">{KINDS[art["kind"]](c, art, api)}</div>'
