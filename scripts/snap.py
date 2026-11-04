"""Review stills chosen from spec.py, so every card and layout switch gets looked at.
usage (in project dir, after `source env.sh`):
  python3 -I snap.py cards        # one still per card, ~1.4 s after it lands (and one late frame for long cards)
  python3 -I snap.py transitions  # 3 stills across every layout switch
  python3 -I snap.py at 12.5,80   # explicit SOURCE seconds
Prints the contact-sheet paths; open every sheet before rendering."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.getcwd())
from tmap import m
import spec

mode = sys.argv[1] if len(sys.argv) > 1 else "cards"
ts = []
if mode == "cards":
    for c in spec.CARDS:
        a, b = m(c["t0"]), m(c["t1"])
        ts.append(min(b - 0.4, a + 1.4))
        if b - a > 9: ts.append(b - 1.2)
elif mode == "transitions":
    for t, *_ in spec.MODES[1:]:
        e = m(t)
        ts += [e + 0.12, e + 0.36, e + 1.1]
else:
    ts = [m(float(x)) for x in sys.argv[2].split(",")]
ts = sorted(set(round(max(0, t), 2) for t in ts))
out = subprocess.run(["npx", "hyperframes", "snapshot", "hf", "--at", ",".join(map(str, ts)), "--no-end",
                      "--timeout", "170000", "--json"], capture_output=True, text=True)
raw = out.stdout
try:
    d = json.loads(raw[raw.index("{"):])
    for p in d.get("contactSheets") or d.get("sheets") or []:
        print(p)
    if not (d.get("contactSheets") or d.get("sheets")):
        print(json.dumps(d)[:1500])
except Exception:
    print(raw[-2000:], out.stderr[-1500:])
print(len(ts), "stills at cut-timeline seconds:", ts)
