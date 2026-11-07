"""Join music pieces into one bed that follows the film's structure. Run inside the project dir after bgm.mjs
downloaded the parts (use the *_raw.mp3 files: bgm.mjs's looped copies are only previews).

  python3 -I bgm_join.py out.wav  A.mp3@0  B.mp3@64.5/cut  C.mp3@108.4:+2/dip  D.mp3@341.2  [--xfade 3] [--peak D.mp3=31.0@370.8]

Each part is FILE@SRC_SECONDS[:+OFFSET][/MODE]: the part takes over at that SOURCE second of the original footage
(mapped to the cut timeline with tmap); OFFSET skips into the file. A part longer than its window plays straight
through (no loop); a shorter one is looped with 3 s crossfades at its quietest bar-length points.
--peak FILE=T@SRC shifts that part so its moment T (seconds into the file) lands on source second SRC (overrides OFFSET).

How a part takes over (MODE), v2.4 (2026-11-06: the user asked for better music changes):
  xfade  (default) equal-power crossfade of --xfade seconds centred on the start. Same-mood continuation.
  cut    the old piece fades out over 0.9 s ending exactly at the start, the new one enters at full level within
         0.12 s. Put it on a title card / hard visual cut (the title card's boom covers the seam): a new section.
  dip    the old piece fades out over 1.8 s ending 0.25 s before the start; the new one fades in over 1.6 s.
         A breath in the music: put it where a story or a new thought begins after a full sentence.
Every part is first levelled to the same loudness in the phone band (300 Hz - 9 kHz), so a change of track is never
also a jump in level on a phone. Prints the spec BGM line; then run bgm_mix.py to duck and level the bed."""
import os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
from tmap import m, K

FF = shutil.which("ffmpeg") or "ffmpeg"
FP = shutil.which("ffprobe") or "ffprobe"
PHONE = "highpass=f=300:poles=2,highpass=f=300:poles=2,lowpass=f=9000"

def dur(f): return float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
def lufs(f, pre=""):
    e = subprocess.run([FF, "-hide_banner", "-nostats", "-i", f, "-af", pre + "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    v = re.findall(r"I:\s+(-?[\d.]+) LUFS", e); return float(v[-1]) if v else -30.0
def run(*a): subprocess.run([FF, "-v", "error", "-y", *a], check=True)

def quiet_points(f):
    """momentary loudness every 0.1 s: loop seams go at the quietest point"""
    e = subprocess.run([FF, "-hide_banner", "-nostats", "-i", f, "-af", "ebur128=peak=none", "-f", "null", "-"], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"M:\s*(-?[\d.]+)", e)]   # momentary, every 0.1 s
    return st

args = sys.argv[1:]
if len(args) < 2: sys.exit(__doc__)
out = args[0]
xf = float(args[args.index("--xfade") + 1]) if "--xfade" in args else 3.0
peaks = {}
for i, a in enumerate(args):
    if a == "--peak":
        f, rest = args[i + 1].split("="); t, src = rest.split("@"); peaks[f] = (float(t), float(src))
parts = []
for a in args[1:]:
    mm = re.fullmatch(r"(.+?)@([\d.]+)(?::\+([\d.]+))?(?:/(xfade|cut|dip))?", a)
    if mm and os.path.exists(mm.group(1)):
        parts.append(dict(f=mm.group(1), start=m(float(mm.group(2))), off=float(mm.group(3) or 0), mode=mm.group(4) or "xfade"))
try:
    import spec as _spec
    _TAIL = float(getattr(_spec, "END_TAIL", 0) or 0)   # v2.8: the bed also covers the held end card
except Exception:
    _TAIL = 0.0
total = sum(b - a for a, b in K) + _TAIL + 2.0
for p in parts:
    if p["f"] in peaks:
        t, src = peaks[p["f"]]; p["off"] = max(0.0, t - (m(src) - p["start"]))

# how each boundary is shaped: (fade-out start, fade-out length) for the old part, (fade-in start, length) for the new
def shape(mode, s):
    if mode == "cut": return (s - 0.9, 0.9), (s, 0.12)
    if mode == "dip": return (s - 2.05, 1.8), (s, 1.6)
    return (s - xf / 2, xf), (s - xf / 2, xf)

tmp = os.path.join("src", "music", "_join"); os.makedirs(tmp, exist_ok=True)
ref = None
pieces = []
for k, p in enumerate(parts):
    nxt = parts[k + 1] if k + 1 < len(parts) else None
    a0 = 0.0 if k == 0 else shape(p["mode"], p["start"])[1][0]
    a1 = total if nxt is None else sum(shape(nxt["mode"], nxt["start"])[0])
    need = a1 - a0
    # level every part to the same phone-band loudness first (measured on the part of the file that will play)
    lev = os.path.join(tmp, f"lev{k}.wav")
    run("-i", p["f"], "-af", "silenceremove=start_periods=1:start_threshold=-55dB,areverse,"   # library files often end in
        "silenceremove=start_periods=1:start_threshold=-55dB,areverse", "-ar", "48000", "-ac", "2", lev)   # seconds of silence
    Ip = lufs(lev, PHONE + ",")
    if ref is None: ref = Ip
    gain = ref - Ip
    L = dur(lev) - p["off"]
    seg = os.path.join(tmp, f"p{k}.wav")
    head = max(0.0, p["off"] - (p["start"] - a0)) if k else p["off"]   # file position at cut time a0
    if need <= L - 0.05 or (nxt is None and need <= L + 5.0):   # the last piece may end on its own natural ending
        run("-ss", f"{head:.3f}", "-i", lev, "-af", f"apad,atrim=0:{need:.3f},asetpts=PTS-STARTPTS,volume={gain:.2f}dB", seg)
        loops = 0
    else:   # loop: seams at the quietest momentary point in the last third of each pass, 3 s crossfades
        st = quiet_points(lev)
        lo, hi = int(len(st) * 0.66), len(st) - 30
        cutp = (min(range(lo, max(lo + 1, hi)), key=lambda i: st[i]) / 10) if hi > lo else dur(lev)
        body = cutp - head
        loops = int(need // max(1.0, body - 3)) + 1
        ins, chain, cur = [], "", "[0:a]"
        for j in range(loops):
            ins += ["-ss", f"{head:.3f}", "-t", f"{body:.3f}", "-i", lev]
        for j in range(1, loops):
            chain += f"{cur}[{j}:a]acrossfade=d=3:c1=qsin:c2=qsin[x{j}];"; cur = f"[x{j}]"
        chain += f"{cur}atrim=0:{need:.3f},asetpts=PTS-STARTPTS,volume={gain:.2f}dB[o]"
        run(*ins, "-filter_complex", chain, "-map", "[o]", seg)
    fades = []
    if k:
        fi_s, fi_d = shape(p["mode"], p["start"])[1]
        fades.append(f"afade=t=in:st={fi_s - a0:.3f}:d={fi_d}:curve=qsin")
    if nxt is not None:
        fo_s, fo_d = shape(nxt["mode"], nxt["start"])[0]
        fades.append(f"afade=t=out:st={fo_s - a0:.3f}:d={fo_d}:curve=qsin")
    pieces.append((seg, a0, fades))
    print(f"part {k}: {os.path.basename(p['f'])} {p['mode']:<5} cut {a0:7.2f}-{a1:7.2f}s  file from {head:.2f}s  "
          f"{'looped x' + str(loops) if loops else 'straight'}  level {gain:+.1f} dB")

inputs, flt = [], []
for k, (seg, a0, fades) in enumerate(pieces):
    inputs += ["-i", seg]
    flt.append(f"[{k}:a]{','.join(fades) or 'anull'},adelay={int(a0 * 1000)}|{int(a0 * 1000)}[d{k}]")
mix = ";".join(flt) + ";" + "".join(f"[d{k}]" for k in range(len(pieces))) + f"amix=inputs={len(pieces)}:normalize=0,atrim=0:{total:.3f}[o]"
run(*inputs, "-filter_complex", mix, "-map", "[o]", "-ar", "48000", "-ac", "2", out)
print(f"{out}: {total:.1f}s, {len(parts)} parts, {lufs(out):.1f} LUFS")
import json   # where the music changes (cut seconds): mix_preview.py puts each change in the audition pack
json.dump([dict(t=round(p["start"], 2), mode=p["mode"], file=os.path.basename(p["f"])) for p in parts[1:]],
          open(os.path.join("src", "music", "changes.json"), "w"), indent=1)
print(f"next: python3 -I {HERE}/bgm_mix.py {out}   (ducks it under the voice and sets its level; writes hf/assets/bgm/bed.m4a)")
