"""Decide what kind of footage this is before choosing an editing recipe.
usage: python3 -I classify.py <raw file or folder> [more files...]   (after `source env.sh`)
Prints one JSON line: {"type": "...", "confidence": 0..1, "signals": {...}, "recipe": "..."}

Types
  talking_head : one (or few) long locked-off takes, a face on screen most of the time, dense speech
                 -> recipe references/recipes/explainer.md  (口播 / 科普)
  vlog         : many clips or handheld moving camera, face only part of the time, changing places,
                 speech interrupted by ambient sound -> recipe references/recipes/vlog.md
  broll        : little or no speech, no steady face -> footage montage (recipes/vlog.md, music-led part)
  mixed        : talking-head takes plus location clips -> explainer recipe with vlog inserts
The numbers are heuristics measured on the user's own material; report the signals, and ask only when
confidence < 0.6."""
import glob, json, os, subprocess, sys, tempfile

EXT = (".mp4", ".mov", ".m4v", ".mts")
FF = os.environ.get("FFBIN", "")
def ff(name): return os.path.join(FF, name) if FF else name

def files(args):
    out = []
    for a in args:
        if os.path.isdir(a):
            out += sorted(f for f in glob.glob(os.path.join(a, "*")) if f.lower().endswith(EXT) and not os.path.basename(f).startswith("._"))
        elif a.lower().endswith(EXT):
            out.append(a)
    return out

def probe(f):
    r = subprocess.run([ff("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)

def scene_cuts(f, dur):
    """hard scene changes inside one file (a vlog file often holds several shots)"""
    r = subprocess.run([ff("ffmpeg"), "-hide_banner", "-t", str(min(dur, 600)), "-i", f, "-vf",
                        "scale=160:-1,select='gt(scene,0.32)',showinfo", "-an", "-f", "null", "-"], capture_output=True, text=True)
    return r.stderr.count("pts_time:")

def motion(f, dur):
    """mean absolute frame difference at 2 fps. Calibrated 2026-11-03: the user's seated talking head with hand
    gestures measured 13.5; handheld walking vlog footage should sit well above 22 (re-calibrate on first vlog)."""
    r = subprocess.run([ff("ffmpeg"), "-hide_banner", "-t", str(min(dur, 300)), "-i", f, "-vf",
                        "fps=2,scale=96:-1,format=gray,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    vals = [float(l.split("=")[-1]) for l in r.stderr.splitlines() if "lavfi.signalstats.YAVG=" in l]
    return sum(vals) / len(vals) if vals else 0.0

def speech_ratio(f, dur):
    """share of time above the speech threshold (-36 dB) after silence detection"""
    r = subprocess.run([ff("ffmpeg"), "-hide_banner", "-t", str(min(dur, 600)), "-i", f, "-vn", "-af",
                        "silencedetect=noise=-36dB:d=0.4", "-f", "null", "-"], capture_output=True, text=True)
    sil = sum(float(l.split("silence_duration:")[-1]) for l in r.stderr.splitlines() if "silence_duration:" in l)
    return max(0.0, 1 - sil / max(1e-3, min(dur, 600)))

def face_ratio(f, dur):
    """share of sampled frames with a face (Vision), sampled every 2 s over the first 5 min"""
    tool = os.path.join(os.environ.get("THAE_BIN", ""), "face")
    if not os.path.exists(tool):
        return None
    with tempfile.TemporaryDirectory() as folder:
        out = os.path.join(folder, "faces.json")
        result = subprocess.run([tool, f, "2.0", out], capture_output=True)
        if result.returncode:
            return None
        try:
            with open(out) as data:
                n = len(json.load(data))
        except (OSError, ValueError):
            return None
    return min(1.0, n / max(1, int(min(dur, 300) / 2)))

def main():
    missing = [a for a in sys.argv[1:] if not os.path.exists(a)]
    if missing:
        print(json.dumps({"error": "not found (card unplugged?)", "paths": missing}, ensure_ascii=False)); return
    fs = files(sys.argv[1:])
    if not fs:
        print(json.dumps({"error": "no video files"})); return
    total = 0; shots = 0; mot = []; sp = []; fc = []
    for f in fs:
        d = probe(f); total += d
        shots += 1 + scene_cuts(f, d)
        mot.append((motion(f, d), d)); sp.append((speech_ratio(f, d), d))
        r = face_ratio(f, d)
        if r is not None: fc.append((r, d))
    w = lambda xs: sum(v * d for v, d in xs) / max(1e-3, sum(d for _, d in xs)) if xs else None
    sig = dict(files=len(fs), minutes=round(total / 60, 1), shots=shots, shots_per_min=round(shots / max(0.1, total / 60), 2),
               motion=round(w(mot), 2), speech=round(w(sp), 2), face=None if not fc else round(w(fc), 2))
    face = sig["face"] if sig["face"] is not None else 0.5
    th = (sig["shots_per_min"] < 0.6) + (sig["motion"] < 18) + (face > 0.75) + (sig["speech"] > 0.6)
    vl = (sig["shots_per_min"] > 1.5 or len(fs) >= 4) + (sig["motion"] > 22) + (face < 0.6) + (0.2 < sig["speech"] < 0.65)
    if sig["speech"] < 0.2 and face < 0.4:
        t, conf, recipe = "broll", 0.7, "recipes/vlog.md (music-led montage)"
    elif th >= 3 and vl <= 1:
        t, conf, recipe = "talking_head", 0.6 + 0.1 * th, "recipes/explainer.md"
    elif vl >= 3:
        t, conf, recipe = "vlog", 0.55 + 0.1 * vl, "recipes/vlog.md"
    else:
        t, conf, recipe = "mixed", 0.5, "recipes/explainer.md + vlog inserts"
    print(json.dumps(dict(type=t, confidence=round(min(conf, 0.95), 2), signals=sig, recipe=recipe), ensure_ascii=False))

main()
