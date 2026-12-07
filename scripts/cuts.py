"""Keep ranges for the rough cut: trim the head/tail to the speech, shorten long pauses, remove planned stumbles.
Reads src/silences.txt, src/asr.json, src/audio48k.wav (+ DROPS from ./spec.py if present); writes src/keeps.json.
Run inside the project dir. RECIPE=vlog keeps breathing room (only pauses > 1.2 s are shortened, to 0.45 s).

Natural delivery (2026-11-05, "口条上的剪辑要更自然"): pauses under 0.4 s are breaths inside a thought and stay
untouched (cutting them saved ~0.2 s each but added a jump cut and made the voice sound breathless). Longer pauses
are shortened by context: a clause pause keeps 0.26-0.32 s, a sentence end 0.34-0.42 s. Planned removals (false
starts, drawn-out hesitations, repeats) come from spec.DROPS = [(src_a, src_b, "why"), ...]; each boundary snaps to
the quietest 10 ms within +-0.12 s, so the cut lands between syllables, never inside one."""
import json, os, sys, wave
import array

FPS = 30
VLOG = os.environ.get("RECIPE") == "vlog"
with wave.open("src/audio48k.wav") as w:
    DURATION = w.getnframes() / w.getframerate()

sil, cur = [], None
for line in open("src/silences.txt"):
    p = line.split()
    if p[0] == "S": cur = float(p[1])
    elif cur is not None: sil.append((cur, float(p[1])))
r = json.load(open("src/asr.json"))
words = [w for s in r["segments"] for w in (s.get("words") or [])]
LEAD = 0.6 if VLOG else 0.15
START = max(0.0, words[0]["start"] - LEAD) if words else 0.0
head_sil = next(((a, b) for a, b in sil if a <= START < b), None)
if words and head_sil: START = max(START, head_sil[1] - LEAD)   # Whisper starts early: begin just before the voice, no 2-frame sliver

# Ending: Whisper's last word end is unreliable, so find where the voice really stops from the silence map,
# then keep a full beat after it. The pause after the last word is never compressed (it used to be, and both
# 2026-11-03 films stopped on the last syllable, which plays as "cut off before the sentence was finished").
TAIL = float(os.environ.get("TAIL_PAD", 1.5 if VLOG else 1.0))
# first silence that swallows the last word's end or starts after the last word began (Whisper often stretches
# the final word over the closing silence: "谢谢大家" ended at 315.84 s, the voice stopped at 314.82 s)
tail_sil = None
if words:
    last, last_start = words[-1]["end"], words[-1]["start"]
    tail_sil = next(((a, b) for a, b in sil if a < last < b or a >= last_start), None)
speech_end = tail_sil[0] if tail_sil else DURATION
END = min(DURATION, speech_end + TAIL)
if tail_sil and tail_sil[1] < END:                # another sound (reaching for the camera) starts inside the tail
    END = max(speech_end + 0.5, tail_sil[1] - 0.1)

# sentence ends: the word before the pause closes an ASR segment whose text does not end on a comma
seg_end = {}
for sg in r["segments"]:
    ws = sg.get("words") or []
    if ws: seg_end[round(ws[-1]["end"], 2)] = not sg["text"].strip().endswith((",", "，", "、"))
def sentence_end(t):
    prev = [w for w in words if w["end"] <= t + 0.35]
    if not prev: return True
    return seg_end.get(round(prev[-1]["end"], 2), False)

cuts = []
for a, b in (sil if words else []):
    if b <= START or a >= speech_end - 0.05: continue   # head is trimmed by START; the tail pause stays whole
    a, b = max(a, START), min(b, END)
    d = b - a
    if VLOG:
        if d < 1.2: continue
        keep = 0.45
    else:
        if d < 0.40: continue                           # a breath inside a thought: leave it alone
        se = sentence_end(a)
        keep = (0.34 if d < 0.8 else 0.42) if se else (0.26 if d < 0.8 else 0.32)
        if d - keep < 0.15: continue                    # saves too little to be worth a jump cut
    cuts.append((a + keep * 0.6, b - keep * 0.4))      # more decay after the word than lead-in before the next

# planned removals (false starts, hesitations, repeats), snapped to the quietest point between syllables
DROPS, dropped = [], []
if os.path.exists("spec.py"):
    sys.path.insert(0, os.getcwd())
    try:
        import spec as _spec
        DROPS = list(getattr(_spec, "DROPS", []) or [])
    except Exception as e:
        print("!! spec.py not importable for DROPS:", e)
if DROPS:
    with wave.open("src/audio48k.wav") as w:
        sr, ch = w.getframerate(), w.getnchannels()
        pcm = array.array("h", w.readframes(w.getnframes()))
    import math
    hop = sr // 100
    def db_at(t):
        i = int(t * sr) * ch
        seg = pcm[max(0, i - hop * ch // 2): i + hop * ch // 2]
        return 20 * math.log10((sum(x * x for x in seg) / max(1, len(seg))) ** 0.5 / 32768 + 1e-9)
    def quiet(t, span=0.10):
        # nearest valley, not the deepest one in reach: 6 dB per 0.1 s of distance (a wider search once moved a
        # cut 0.12 s into the next word and swallowed its first syllable)
        cands = [t + k / 100 for k in range(-int(span * 100), int(span * 100) + 1)]
        return min(cands, key=lambda x: db_at(x) + 60 * abs(x - t))
    for d in DROPS:
        inside = [db_at(d[0] + k / 100) for k in range(int((d[1] - d[0]) * 100))]
        if words and inside and sum(x < -40 for x in inside) > 0.6 * len(inside):
            print(f"!! drop {d[0]:.2f}-{d[1]:.2f} is mostly silence: a pause Whisper folded into a word, not a stumble -- skipped (the pause rules handle it)")
            continue
        a, b = quiet(d[0]), quiet(d[1])
        if b - a < 0.08: continue
        cuts.append((a, b)); dropped.append((round(a, 3), round(b, 3)))
        print(f"drop {d[0]:.2f}-{d[1]:.2f} -> {a:.2f}-{b:.2f}  {d[2] if len(d) > 2 else ''}")
# merge overlapping / touching cuts
cuts.sort()
merged = []
for a, b in cuts:
    if merged and a <= merged[-1][1] + 0.05: merged[-1] = (merged[-1][0], max(merged[-1][1], b))
    else: merged.append((a, b))
cuts = merged

snap = lambda t: round(t * FPS) / FPS
keeps, t = [], START
for a, b in cuts:
    keeps.append((snap(t), snap(a))); t = b
keeps.append((snap(t), snap(END)))
keeps = [(a, b) for a, b in keeps if b - a >= 1 / FPS]
cut_len = sum(b - a for a, b in keeps)
# v2.14: inserts (spec.INSERTS = [dict(at=src_s, dur=s, ...)]) open a pause after the keep that ends nearest to at
inserts = []
try:
    import spec as _spec
    _w = [(w["start"], w["end"]) for s_ in json.load(open("src/asr.json"))["segments"] for w in (s_.get("words") or [])]
    for it in getattr(_spec, "INSERTS", []) or []:
        b_ = min((b for _, b in keeps[:-1]), key=lambda x: abs(x - it["at"]), default=None)
        if b_ is None or abs(b_ - it["at"]) > 1.0:   # no cut nearby: split the keep at the nearest gap between two words
            # word boundaries (Chinese word timestamps usually touch); a real pause nearby wins by up to 0.3 s
            gaps = [((e0 + s1) / 2, max(0.0, s1 - e0)) for (s0, e0), (s1, e1) in zip(_w, _w[1:])]
            x = min(gaps, key=lambda g: abs(g[0] - it["at"]) - min(g[1], 0.3), default=(it["at"], 0))[0]
            k_ = next((i for i, (ka, kb) in enumerate(keeps) if x is not None and ka + 0.2 < x < kb - 0.2), None)
            if k_ is not None:
                ka, kb = keeps[k_]; x = snap(x)
                keeps[k_:k_ + 1] = [(ka, x), (x, kb)]; b_ = x
        if b_ is None:
            raise ValueError(f"no usable insert boundary at {it['at']}")
        inserts.append([b_, round(round(it["dur"] * FPS) / FPS, 4)])
        print(f"insert {it['dur']:.2f}s after {b_:.2f} (asked {it['at']:.2f})")
except Exception as e_:
    if os.path.exists("spec.py"): print("!! spec.py not importable for INSERTS:", e_)
ins_len = sum(d for _, d in inserts)
json.dump({"fps": FPS, "keeps": keeps, "drops": dropped, "inserts": inserts,
           "voice_end": round(cut_len + ins_len - (keeps[-1][1] - min(speech_end, keeps[-1][1])), 3) if words else None},
          open("src/keeps.json", "w"), indent=0)
print(len(keeps), "segments, edited length %.2f s (src %.2f)" % (sum(b - a for a, b in keeps), END - START), "vlog" if VLOG else "talking-head",
      "| voice ends %.2f s, tail %.2f s after it" % (speech_end, END - speech_end) if words else "| no speech; keep natural sound")
