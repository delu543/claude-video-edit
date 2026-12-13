"""Suggest sentences that could be cut to tighten an improvised talk (v2.7). Prints a list; changes nothing.
usage (in project dir): python3 -I trim_suggest.py [--window 40]
The user decides: approved cuts go into spec.py DROPS (re-check each with asr.py and the energy envelope, A22).
Flags: (1) a sentence that repeats an earlier one within the window (>= 60 % of its glyphs in order), (2) a sentence
that is mostly filler (对吧 / 然后 / 就是 / 其实 / 反正 / 那个 / 这个 ...), (3) a restart (a sentence whose first 4+ glyphs
repeat the previous sentence's start). Benchmarks are scripted; this is the closest an edit can get without re-shooting."""
import json, re, sys, difflib
win = float(sys.argv[sys.argv.index("--window") + 1]) if "--window" in sys.argv else 40.0
r = json.load(open("src/asr.json"))
sents = []
for sg in r["segments"]:
    ws = sg.get("words") or []
    if not ws: continue
    txt = "".join(w["word"] for w in ws).strip()
    for part in re.split(r"(?<=[。！？!?])", txt):
        p = part.strip()
        if p: sents.append((ws[0]["start"], ws[-1]["end"], p))
FILL = ["对吧", "然后", "就是", "其实", "反正", "那个", "这个", "的话", "嗯", "啊", "呢", "吧", "所以说", "怎么说"]
plain = lambda s: re.sub(r"[\s，。、？！,.?!：:]", "", s)
out = []
for i, (a, b, s) in enumerate(sents):
    p = plain(s)
    if len(p) < 4: continue
    f = sum(p.count(x) * len(x) for x in FILL) / len(p)
    if f >= 0.45: out.append((a, b, "mostly filler", s)); continue
    for a2, b2, s2 in sents[max(0, i - 12):i]:
        if a - a2 > win: continue
        q = plain(s2)
        mt = sum(bl.size for bl in difflib.SequenceMatcher(None, p, q, autojunk=False).get_matching_blocks() if bl.size >= 2)
        if mt / len(p) >= 0.6:
            out.append((a, b, f"repeats {a2:.1f}s: {s2[:24]}", s)); break
    if i and plain(sents[i - 1][2])[:4] == p[:4] and len(p) > 6:
        out.append((a, b, "restart of the previous sentence", s))
print(f"{len(out)} candidates (source seconds) -- for the user to approve, nothing is cut:")
for a, b, why, s in out:
    print(f"  {a:7.1f}-{b:7.1f}  {why:40.40s}  {s[:60]}")
