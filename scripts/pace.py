"""Pacing check against the benchmark (benchmark-xiaolin.md §4): run in the project dir after writing spec.py.
usage: python3 -I pace.py
Collects every visual event the spec creates (layout switches, card/row/highlight entries, punches, hard
cuts in footage) on the cut timeline, then reports
  - events per minute overall and per layout,
  - dead stretches: no visual event for longer than the limit of that layout
      FULL (presenter talking)     6.0 s   -- she returns every 8-15 s and holds 2-6 s
      graphics / avatar / GFX       2.5 s   -- explainer stretches change every 0.7-2 s
  - presenter cadence: longest stretch without a FULL shot (target <= 15 s in explainer recipe).
Benchmark: explainer openings 30-40 big changes/min (50-90 incl. element entries)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
from tmap import m, K, TOTAL
import spec

DUR = TOTAL
LEGACY = {"SPLIT": "PIP_BL"}
modes = [(m(x[0]), LEGACY.get(x[1], x[1])) for x in spec.MODES]
def mode_at(t):
    cur = modes[0][1]
    for s, md in modes:
        if t >= s - 1e-6: cur = md
    return cur

ev = [s for s, _ in modes]
ev += [m(p[0]) for p in getattr(spec, "PUNCH", [])]
def walk(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in ("t0", "t", "t_in", "t_num", "t_build", "t_one", "t_five", "t_ok", "t_head", "t_foot", "grow_t", "thin_t",
                     "book_t", "skill_t", "traffic_t", "up_t", "down_t", "ok_t", "mid_t", "right_t", "strike") and isinstance(v, (int, float)):
                ev.append(m(v))
            elif k in ("shine", "fill_t", "grow") and isinstance(v, (int, float)):   # v2.7 stage events
                ev.append(m(v))
            elif k in ("cam", "detail", "moves", "out") and isinstance(v, (list, tuple)):   # camera moves and actions in a stage
                ev.extend(m(it[0]) for it in v if isinstance(it, (list, tuple)) and it and isinstance(it[0], (int, float)))
            elif k == "hl":
                ev.extend(m(t) + 0.75 for t in v)
            elif k == "art" and isinstance(v, dict):   # v2.4: an illustration's drawing steps are visual events too
                for kk, vv in v.items():
                    if isinstance(vv, (int, float)) and kk not in ("w", "h"): ev.append(m(vv))
                    elif isinstance(vv, (list, tuple)): ev.extend(m(t) for t in vv if isinstance(t, (int, float)))
            elif (k.startswith("t_") or k == "label_t") and isinstance(v, (int, float)):
                ev.append(m(v))
            elif k.startswith("t_") and isinstance(v, (list, tuple)) and all(isinstance(t, (int, float)) for t in v):
                ev.extend(m(t) for t in v)
            else:
                walk(v)
    elif isinstance(x, (list, tuple)):
        if len(x) >= 2 and isinstance(x[0], (int, float)) and isinstance(x[1], str):
            ev.append(m(x[0]))          # (t, text) style items
        for y in x: walk(y)
walk(spec.CARDS)
_bp = os.path.join("hf", "beats.json")   # v2.7: camera beats build.py added inside long holds
if os.path.exists(_bp): ev += json.load(open(_bp))
ev = sorted(set(round(t, 2) for t in ev if 0 <= t <= DUR))
print(f"duration {DUR/60:.1f} min, visual events {len(ev)}, {len(ev)/(DUR/60):.1f}/min (benchmark element-level 50-90/min)")
# real moving footage (kind="clip") is never a dead stretch: the picture moves on its own (v2.0)
LIVE = [(m(cd["t0"]), m(cd["t1"])) for cd in getattr(spec, "CARDS", []) if cd.get("kind") == "clip"]
def live_cover(a, b): return sum(max(0, min(b, y) - max(a, x)) for x, y in LIVE)
# ending (qa A13): the last word needs a held beat after it, measured on the actual voice track when it exists
import re, shutil, subprocess
from tmap import VOICE_END
def voice_tail():
    ff, f = shutil.which("ffmpeg"), "hf/assets/talk.mp4"
    if ff and os.path.exists(f):
        st = max(0.0, DUR - 6)
        out = subprocess.run([ff, "-hide_banner", "-ss", f"{st:.3f}", "-i", f, "-vn", "-af",
                              "asetnsamples=2400,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level",
                              "-f", "null", "-"], capture_output=True, text=True).stderr
        lv = [float(x) if x not in ("-inf", "inf", "nan") else -120.0 for x in re.findall(r"RMS_level=(\S+)", out)]
        loud = [i for i, v in enumerate(lv) if v > -40]
        if loud: return DUR - st - (loud[-1] + 1) * 0.05, "measured on talk.mp4 up to the film's end"
    if VOICE_END is not None: return DUR - VOICE_END, "from keeps.json"
    return None, ""
def talk_len():   # audio stream length: video timestamps can hide gaps that frame counts miss
    fp = shutil.which("ffprobe")
    if not (fp and os.path.exists("hf/assets/talk.mp4")): return None
    out = subprocess.run([fp, "-v", "error", "-select_streams", "a", "-show_entries", "stream=duration", "-of", "csv=p=0",
                          "hf/assets/talk.mp4"], capture_output=True, text=True).stdout.strip()
    try: return float(out)
    except ValueError: return None

def report_audio_timing(original):
    tl = talk_len()
    if tl is not None and abs(tl - DUR) > 0.1:   # AAC adds up to ~70 ms of padding at the end; real drift was ~0.5 s
        print(f"\n!! talk.mp4 is {tl:.2f}s but keeps.json adds up to {DUR:.2f}s ({tl - DUR:+.2f}s): captions and cards drift off the voice"
              " and the film ends before the voice does — re-run prep.sh with render_talk.py v1.10 (frame-exact cuts)")
    tail, how = voice_tail()
    if tail is not None:
        target = "; target 0.8-1.5 s" if original else ""
        print(f"\nending: {tail:.2f}s after the last word ({how}{target})")
        if getattr(spec, "END_TAIL", 0):
            print(f"  + END_TAIL {spec.END_TAIL:.1f}s held end card (recap) after that, music only")
        if tail < 0: print("  !! the voice is still talking when the film ends — the last word is cut off; re-run prep.sh (v1.10)")
        elif original and tail < 0.6: print("  !! the film stops on the last syllable — re-run prep.sh (cuts.py keeps a 1 s tail since v1.10) or TAIL_PAD=1.2")

if os.path.isfile("PROFILE.md"):
    boundaries = sorted({0.0, DUR, *ev})
    gap = max((b - a for a, b in zip(boundaries, boundaries[1:])), default=0)
    print(f"Profile review (PROFILE.md): longest interval between timeline events {gap:.1f}s; {len(spec.CARDS)} cards")
    report_audio_timing(original=False)
    sys.exit(0)

dead = []
prev = 0.0
for t in ev + [DUR]:
    gap = t - prev - live_cover(prev, t)
    md = mode_at(prev + 0.01)
    limit = 6.0 if md == "FULL" else 2.5
    if gap > limit:
        dead.append((prev, t, md, gap))
    prev = t
print(f"dead stretches (no visual change longer than the limit): {len(dead)}")
for a, b, md, g in sorted(dead, key=lambda x: -x[3])[:12]:
    print(f"  {a:7.1f}-{b:7.1f}s  {g:4.1f}s  in {md}")
# stretches where the presenter is NOT full-frame (circle avatars and GFX count as "away")
full_gaps, off_start = [], None
for i, (s, md) in enumerate(modes + [(DUR, "END")]):
    if md != "FULL" and md != "END" and off_start is None:
        off_start = s
    elif (md == "FULL" or md == "END") and off_start is not None:
        full_gaps.append((off_start, s)); off_start = None
longest = max((b - a for a, b in full_gaps), default=0)
print(f"longest stretch without the presenter full-frame: {longest:.1f}s (explainer target <= 15 s; vlog n/a)")

# ---- suggestions: what is being said inside each dead stretch, and where the presenter could come back
import json
segs = []   # (cut t, source t, text) straight from the transcript, so source times are always right
if os.path.exists("src/asr.json"):
    for sg in json.load(open("src/asr.json"))["segments"]:
        if sg.get("words"):
            st = sg["words"][0]["start"]
            segs.append((m(st), st, sg["text"].strip()))
def said(a, b):
    return [(src, txt) for cut, src, txt in segs if a <= cut < b]
if dead:
    print("\nfill these (add a row / highlight / chip / number / push on the words below):")
    for a, b, md, g in sorted(dead, key=lambda x: -x[3])[:8]:
        lines = said(a, b)
        print(f"  [{md} {a:.1f}-{b:.1f}s cut]  " + " / ".join(f"{src:.1f}s {txt}" for src, txt in lines[:4]))
long_off = [(a, b) for a, b in full_gaps if b - a > 15]
if long_off:
    print("\npresenter returns (cut a FULL shot of 2-4 s in at a sentence start, about every 12 s):")
    for a, b in long_off:
        t, picks = a + 12, []
        while t < b - 4:
            cands = [(abs(cut - t), cut, src, txt) for cut, src, txt in segs if a + 6 < cut < b - 4]
            if not cands: break
            _, cut, src, txt = min(cands)
            picks.append(f"{src:.1f}s 「{txt[:18]}」")
            t = max(t + 12, cut + 12)
        print(f"  stretch {a:.1f}-{b:.1f}s cut: " + "; ".join(picks))

# ---- pacing curve: benchmark = fast hook, steadier middle, fast close
def rate(a, b):
    n = sum(1 for t in ev if a <= t < b)
    return n / max(1e-3, (b - a) / 60)
open_r, mid_r, end_r = rate(0, min(60, DUR)), rate(60, max(61, DUR - 45)), rate(max(0, DUR - 45), DUR)
print(f"\npacing curve (events/min): opening {open_r:.0f} | middle {mid_r:.0f} | closing {end_r:.0f}")
print("  benchmark shape: opening fastest (her big changes 28-41/min), middle steadier (16-23/min), closing speeds up again (24-41/min)")
if open_r < mid_r: print("  -> the opening is slower than the middle: front-load the hook (title card, montage, number)")
if end_r < mid_r: print("  -> the close is slower than the middle: end on a fast montage / big-type lines, not a long hold")

# ---- variety (toolkit.md): no single treatment fixed across the film
from collections import Counter
kinds = [c["kind"] for c in spec.CARDS]
cnt = Counter(kinds)
report_audio_timing(original=True)
# v2.8 golden 3 s: frame 0 must carry a hook, and the first 3 s must already move
first = min(spec.CARDS, key=lambda c: c["t0"], default=None)
ev3 = [t for t in ev if t < 3.0] + ([0.7] if spec.MODES[0][1] == "FULL" else [])   # build.py opens on a camera settle (0-1.4 s)
if first:
    print(f"opening: first card at {m(first['t0']):.2f}s ({first['kind']}), {len(ev3)} visual events in the first 3 s"
          + ("" if m(first["t0"]) <= 0.35 and len(ev3) >= 2 else "  !! frame 0 needs a hook and the first 3 s at least 2 changes"))
else:
    print("opening: no card; check the first shot against the original recipe")

print("\nvariety:")
# the same footage or photo twice in one film reads as padding (user: "真实的视频、图片素材尽量不要重复")
from collections import Counter as _C
_uses = _C()
for cd in getattr(spec, "CARDS", []):
    if cd.get("kind") == "clip":
        for it in (cd.get("items") or [(cd["t0"], cd.get("src"))]): _uses[("clip", it[1])] += 1
    elif cd.get("kind") in ("media", "quote", "behind") and cd.get("src"): _uses[("photo", cd["src"])] += 1
    elif cd.get("kind") in ("montage", "media") and cd.get("items"):
        for it in cd.get("items", []): _uses[("photo", it[1])] += 1
_rep = [(k, n) for k, n in _uses.items() if n > 1]
print(f"\nmaterial: {len(_uses)} distinct clips/photos" + ("" if not _rep else "  !! reused: " + ", ".join(f"{k[1]}×{n}" for k, n in _rep) + " — find another shot for each repeat"))
REAL = {"clip", "media", "montage", "news"}   # real material: the benchmark is mostly this, so it is not capped (v2.0)
designed = Counter({k: v for k, v in cnt.items() if k not in REAL})
top, n = designed.most_common(1)[0] if designed else ("-", 0)
print(f"  card kinds used: {len(cnt)}  ({', '.join(f'{k}×{v}' for k, v in cnt.most_common())})")
real_stage = sum(1 for c in spec.CARDS if c["kind"] == "stage" and any("cut" in l or "photo" in l for l in c.get("layers", [])))
real_share = (sum(cnt.get(k, 0) for k in REAL) + real_stage) / max(1, len(kinds))   # v2.7: stages built on real photos count
print(f"  real material (clip / media / montage / news / stages on real photos): {real_share:.0%} of cards (benchmark: most of the off-camera time)")
if kinds and real_share < 0.3:
    print("  note: under 30% real material (advisory only) — add real material only where it passes the three questions (必要 / 优质 / 匹配)")
if kinds and n / len(kinds) > 0.35:
    print(f"  !! '{top}' is {n/len(kinds):.0%} of all cards (limit 35%) — swap some for another treatment from toolkit.md")
if kinds and cnt.get("board", 0) / len(kinds) > 0.25:
    print(f"  !! 'board' is {cnt['board']/len(kinds):.0%} of all cards (limit 25%) — use a more specific component (number, media, quote, versus...)")
pun = sorted(m(p[0]) for p in getattr(spec, "PUNCH", []))
close = [(a, b) for a, b in zip(pun, pun[1:]) if b - a < 8]
if close: print(f"  !! {len(close)} punch-ins less than 8 s apart (first at {close[0][0]:.1f}s cut) — space them out")
run, prev_k = 1, None
for k in kinds:
    run = run + 1 if k == prev_k else 1
    if run == 3 and k not in REAL: print(f"  !! '{k}' three times in a row — vary the treatment")
    prev_k = k
strong = {"mono": sum(1 for c in spec.CARDS if c.get("mono")), "behind": cnt.get("behind", 0), "titlecard": cnt.get("titlecard", 0),
          "cascade": cnt.get("cascade", 0), "flash cuts": sum(1 for x in spec.MODES if len(x) > 2 and x[2] == "flash"),
          "dip": cnt.get("dip", 0) + sum(1 for x in spec.MODES if len(x) > 2 and x[2] == "dip")}
print("  strong treatments: " + ", ".join(f"{k} {v}" for k, v in strong.items()))
for k, v in strong.items():
    if v > 2: print(f"  !! '{k}' used {v} times — strong treatments lose force when repeated (keep to 1-2)")
mc = Counter(md for _, md in modes)
print("  layouts: " + ", ".join(f"{k}×{v}" for k, v in mc.most_common()))
if len([k for k in mc if k.startswith("PIP") or k == "AVATAR"]) <= 1:
    print("  !! only one avatar position in the whole film — move the circle between AVATAR / corners per section")
