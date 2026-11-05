import glob, os, re, shutil, sys
from fontTools.ttLib import TTFont
HF = sys.argv[1]
text, text_css = "", ""
for f in [os.path.join(HF, "index.html")] + glob.glob(os.path.join(HF, "compositions/*.html")):
    raw = open(f).read(); text_css += raw
    text += re.sub(r"<[^>]+>", " ", raw)
need = {ord(c) for c in text if ord(c) > 127}
need |= set(range(32, 127))
out = os.path.join(HF, "assets/fonts"); os.makedirs(out, exist_ok=True)
for f in glob.glob(out + "/ns?-*.woff2"): os.remove(f)
css = []
def ranges(cps):
    cps = sorted(cps); out = []; s = p = cps[0]
    for c in cps[1:]:
        if c == p + 1: p = c; continue
        out.append((s, p)); s = p = c
    out.append((s, p))
    return ",".join(f"U+{a:X}" if a == b else f"U+{a:X}-{b:X}" for a, b in out)
total = 0
# sans for captions and labels; serif (Noto Serif SC, OFL) for editorial titles: v2.0, user 2026-11-04 asked for less
# machine-like design, and a project uses it with font-family:'Noto Serif SC'
FAMILIES = [("Noto Sans SC", "noto-sans-sc", "nsc", (500, 600, 700, 800, 900))]
if "Noto Serif SC" in text_css:
    FAMILIES.append(("Noto Serif SC", "noto-serif-sc", "nss", (600, 900)))
for fam, folder, tag, weights in FAMILIES:
    src = os.path.expanduser(f"~/.cache/hyperframes/fonts/{folder}")
    for w in weights:
        covered = set()
        for f in sorted(glob.glob(f"{src}/{w}-normal-*.woff2")):
            cmap = set(TTFont(f).getBestCmap().keys())
            hit = (need & cmap) - covered
            if not hit: continue
            covered |= hit
            name = f"{tag}-{w}-{os.path.basename(f).split('-')[-1]}"
            shutil.copy(f, os.path.join(out, name)); total += os.path.getsize(f)
            css.append(f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{w};font-display:block;src:url('assets/fonts/{name}') format('woff2');unicode-range:{ranges(cmap)};}}")
        miss = need - covered
        print(fam, w, "files", sum(1 for c in css if f"'{fam}';font-style:normal;font-weight:{w};" in c), "missing", len(miss), "".join(chr(c) for c in list(miss)[:20]))
open(os.path.join(os.path.dirname(os.path.abspath(HF)), "src", "fonts.css"), "w").write("\n".join(css) + "\n")
print("bytes", total)
