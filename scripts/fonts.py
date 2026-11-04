import glob, os, re, shutil, sys
from fontTools.ttLib import TTFont
HF = sys.argv[1]
text = ""
for f in [os.path.join(HF, "index.html")] + glob.glob(os.path.join(HF, "compositions/*.html")):
    text += re.sub(r"<[^>]+>", " ", open(f).read())
need = {ord(c) for c in text if ord(c) > 127}
need |= set(range(32, 127))
src = os.path.expanduser("~/.cache/hyperframes/fonts/noto-sans-sc")
out = os.path.join(HF, "assets/fonts"); os.makedirs(out, exist_ok=True)
for f in glob.glob(out + "/nsc-*.woff2"): os.remove(f)
css = []
def ranges(cps):
    cps = sorted(cps); out = []; s = p = cps[0]
    for c in cps[1:]:
        if c == p + 1: p = c; continue
        out.append((s, p)); s = p = c
    out.append((s, p))
    return ",".join(f"U+{a:X}" if a == b else f"U+{a:X}-{b:X}" for a, b in out)
total = 0
for w in (500, 600, 700, 800, 900):
    covered = set()
    for f in sorted(glob.glob(f"{src}/{w}-normal-*.woff2")):
        cmap = set(TTFont(f).getBestCmap().keys())
        hit = (need & cmap) - covered
        if not hit: continue
        covered |= hit
        name = f"nsc-{w}-{os.path.basename(f).split('-')[-1]}"
        shutil.copy(f, os.path.join(out, name)); total += os.path.getsize(f)
        css.append(f"@font-face{{font-family:'Noto Sans SC';font-style:normal;font-weight:{w};font-display:block;src:url('assets/fonts/{name}') format('woff2');unicode-range:{ranges(cmap)};}}")
    miss = need - covered
    print(w, "files", sum(1 for c in css if f"weight:{w};" in c), "missing", len(miss), "".join(chr(c) for c in list(miss)[:20]))
open(os.path.join(os.path.dirname(os.path.abspath(HF)), "src", "fonts.css"), "w").write("\n".join(css) + "\n")
print("bytes", total)
