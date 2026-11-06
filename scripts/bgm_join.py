"""Join two or more music pieces into one bed that follows the film's structure (e.g. a measured body track,
then a piece that builds for the close). Run inside the project dir after bgm.mjs downloaded the parts.

  python3 -I bgm_join.py out.mp3  A.mp3@0  B.mp3@269.5:+12  [--xfade 3] [--peak B.mp3=26.0@300.0]

Each part is FILE@SRC_SECONDS[:+OFFSET]: the part starts (fully faded in) at that SOURCE second of the original
footage, mapped to the cut timeline with tmap; OFFSET skips into the file. A part is looped (3 s crossfade seams,
silence trimmed) until the next part begins. --peak FILE=T@SRC shifts that part so its moment T (seconds into the
file, e.g. the top of its build) lands on source second SRC; it overrides the part's own OFFSET.
Parts are crossfaded with an equal-power fade of --xfade seconds centred on each start. Prints the spec BGM line."""
import json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
from tmap import m, K

FF = shutil.which("ffmpeg") or "ffmpeg"
FP = shutil.which("ffprobe") or "ffprobe"
def dur(f): return float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)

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
    mm = re.fullmatch(r"(.+?)@([\d.]+)(?::\+([\d.]+))?", a)
    if mm and os.path.exists(mm.group(1)): parts.append([mm.group(1), m(float(mm.group(2))), float(mm.group(3) or 0)])
total = sum(b - a for a, b in K) + 2.0
for p in parts:
    if p[0] in peaks:
        t, src = peaks[p[0]]; p[2] = max(0.0, t - (m(src) - p[1]))
tmp = os.path.join("src", "music", "_join"); os.makedirs(tmp, exist_ok=True)
pieces = []
for k, (f, start, off) in enumerate(parts):
    end = parts[k + 1][1] if k + 1 < len(parts) else total
    a0 = max(0.0, start - (xf / 2 if k else 0)); a1 = min(total, end + (xf / 2 if k + 1 < len(parts) else 0))
    need = a1 - a0 + (off if k == 0 else 0)
    seg = os.path.join(tmp, f"p{k}.wav")
    L = dur(f) - off
    loops = max(1, int(need // max(1.0, L - 3)) + 1)
    # loop with crossfaded seams, then cut the window this part covers
    chain, inputs = "", []
    for j in range(loops):
        inputs += ["-ss", str(off if j == 0 else 0), "-i", f]
    if loops == 1:
        chain = f"[0:a]atrim=0:{need:.3f},asetpts=PTS-STARTPTS[o]"
    else:
        cur = "[0:a]"
        for j in range(1, loops):
            nxt = f"[x{j}]"
            chain += f"{cur}[{j}:a]acrossfade=d=3:c1=tri:c2=tri{nxt};"; cur = nxt
        chain += f"{cur}atrim=0:{need:.3f},asetpts=PTS-STARTPTS[o]"
    subprocess.run([FF, "-v", "error", "-y", *inputs, "-filter_complex", chain, "-map", "[o]", "-ar", "48000", "-ac", "2", seg], check=True)
    pieces.append((seg, a0))
# lay the pieces on the timeline and crossfade where they overlap (equal power)
inputs, flt = [], []
for k, (seg, a0) in enumerate(pieces):
    inputs += ["-i", seg]
    fades = []
    if k: fades.append(f"afade=t=in:st=0:d={xf}:curve=qsin")
    if k + 1 < len(pieces):
        L = dur(seg); fades.append(f"afade=t=out:st={max(0, L - xf):.3f}:d={xf}:curve=qsin")
    flt.append(f"[{k}:a]{','.join(fades) or 'anull'},adelay={int(a0 * 1000)}|{int(a0 * 1000)}[d{k}]")
mix = ";".join(flt) + ";" + "".join(f"[d{k}]" for k in range(len(pieces))) + f"amix=inputs={len(pieces)}:normalize=0,atrim=0:{total:.3f}[o]"
subprocess.run([FF, "-v", "error", "-y", *inputs, "-filter_complex", mix, "-map", "[o]", "-c:a", "libmp3lame", "-b:a", "256k", out], check=True)
lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run([FF, "-hide_banner", "-i", out, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)
I = float(lufs[-1]) if lufs else -16.0
vol = round(10 ** ((-25.0 - I) / 20), 2)   # bed ~10 LU under a -15 LUFS voice before the carve
print(f"{out}: {total:.1f}s, {len(parts)} parts, {I:.1f} LUFS")
print(f'spec.py:  BGM = dict(src="{os.path.relpath(out, "hf")}", volume={vol}, start=0, carve=0.8)')
