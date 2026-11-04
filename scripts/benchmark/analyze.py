import glob, json, sys, numpy as np
from PIL import Image
tag = sys.argv[1]
fs = sorted(glob.glob(f"{tag}/f*.jpg"))
ts = [float(f.split('_')[-1][:-4]) for f in fs]
small = [np.asarray(Image.open(f).convert('L').resize((96, 54)), np.float32) for f in fs]
d = [0] + [float(np.abs(small[i] - small[i-1]).mean()) for i in range(1, len(small))]
cuts = [(ts[i], round(d[i], 1)) for i in range(1, len(d)) if d[i] > 18]
print("frames", len(fs), "span", ts[0], ts[-1])
print("hard changes (t, diff):", cuts)
gaps = np.diff([c[0] for c in cuts]) if len(cuts) > 1 else []
if len(gaps): print("avg seconds between visual changes: %.2f  (median %.2f)" % (np.mean(gaps), np.median(gaps)))
# motion: mean diff within shots
print("mean frame-to-frame motion: %.1f" % np.mean(d[1:]))
a = json.load(open(f"{tag}/audio.json"))
A = np.array(a)
rms, lo, mid, hi = A[:, 1], A[:, 2], A[:, 3], A[:, 4]
print("audio rms dB: median %.1f, p10 %.1f, p90 %.1f" % (np.median(rms), np.percentile(rms, 10), np.percentile(rms, 90)))
quiet = rms < np.percentile(rms, 15)
print("in quietest 15%% (speech gaps): rms %.1f dB, low band %.1f, high band %.1f  -> bed present if far above -70" % (rms[quiet].mean(), lo[quiet].mean(), hi[quiet].mean()))
# transient hits: high-band jumps
jumps = [(A[i, 0], int(hi[i] - hi[i-3])) for i in range(3, len(A)) if hi[i] - hi[i-3] > 18 and hi[i] > -60]
dedup = []
for t, j in jumps:
    if not dedup or t - dedup[-1][0] > 0.6: dedup.append((t, j))
print("high-band transients (t, +dB):", dedup[:40])
lows = [(A[i, 0], int(lo[i] - lo[i-3])) for i in range(3, len(A)) if lo[i] - lo[i-3] > 15 and lo[i] > -45]
dd = []
for t, j in lows:
    if not dd or t - dd[-1][0] > 0.6: dd.append((t, j))
print("low-band hits (t, +dB):", dd[:30])
