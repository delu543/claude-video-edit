"""Licensed silhouette icons for stage scenes (v2.7, 2026-11-07).

Why: hand-plotted chalk stick figures did not meet the bar for people and objects (the user: "画面画得不是很好，你的标准
不行"). Mature icon sets give well-drawn silhouettes; the stage renders them in the channel's material (lit fill, rim
light, floor shadow), so they read as designed objects, not clip art.
Sets (fetched once with `npm pack` into ~/.cache/talking-head-autoedit/icons, nothing is vendored):
  game-icons        CC BY 3.0  (game-icons.net: Lorc, Delapouite & contributors) -> credit in CREDITS / 交付说明
  material-symbols  Apache-2.0 (Google)
Use as "game-icons:strong", "material-symbols:man"."""
import json, os, subprocess, tarfile, glob
CACHE = os.path.expanduser("~/.cache/talking-head-autoedit/icons")
LICENSE = {"game-icons": "game-icons.net (Lorc, Delapouite & contributors) · CC BY 3.0",
           "material-symbols": "Material Symbols (Google) · Apache-2.0"}
_sets = {}

def _load(name):
    if name in _sets: return _sets[name]
    p = os.path.join(CACHE, name + ".json")
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        subprocess.run(["npm", "pack", f"@iconify-json/{name}", "--silent"], cwd=CACHE, check=True, capture_output=True)
        tgz = sorted(glob.glob(os.path.join(CACHE, f"iconify-json-{name}-*.tgz")))[-1]
        with tarfile.open(tgz) as t:
            f = t.extractfile("package/icons.json"); open(p, "wb").write(f.read())
        os.remove(tgz)
    _sets[name] = json.load(open(p))
    return _sets[name]

def icon(ref):
    """'set:name' -> (viewBox w, h, svg body)"""
    s, n = ref.split(":", 1)
    d = _load(s)
    ic = d["icons"].get(n) or d["icons"].get(d.get("aliases", {}).get(n, {}).get("parent", ""))
    if not ic: raise SystemExit(f"!! icon {ref} not found")
    return ic.get("width", d.get("width", 24)), ic.get("height", d.get("height", 24)), ic["body"]

def credit(ref): return LICENSE.get(ref.split(":", 1)[0], "")
