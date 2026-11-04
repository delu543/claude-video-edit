"""Per-segment metrics -> <tag>/metrics.json and one summary line."""
import glob, json, sys, numpy as np
from PIL import Image
tag = sys.argv[1]
fs = sorted(glob.glob(f"{tag}/f*.jpg"))
ts_chk = [float(f.split('_')[-1][:-4]) for f in fs]
if len(ts_chk) < 10 or max(ts_chk) - min(ts_chk) < 5:
    print(json.dumps({'tag': tag, 'error': 'playback did not advance'})); raise SystemExit(1)
ts = np.array([float(f.split('_')[-1][:-4]) for f in fs])
sm = [np.asarray(Image.open(f).convert('L').resize((96, 54)), np.float32) for f in fs]
d = np.array([0] + [float(np.abs(sm[i] - sm[i-1]).mean()) for i in range(1, len(sm))])
cut = d > 40; change = d > 18
cut_t = ts[cut]; ch_t = ts[change]
import os
A = np.array(json.load(open(f"{tag}/audio.json"))) if os.path.exists(f"{tag}/audio.json") else np.zeros((10, 5)) - 99
at, rms, lo, mid, hi = A[:, 0], A[:, 1], A[:, 2], A[:, 3], A[:, 4]
q = rms < np.percentile(rms, 15)
hits = [at[i] for i in range(3, len(A)) if hi[i] - hi[i-3] > 15 and hi[i] > -62]
hh = []
for t in hits:
    if not hh or t - hh[-1] > 0.5: hh.append(t)
lows = [at[i] for i in range(3, len(A)) if lo[i] - lo[i-3] > 12 and lo[i] > -48]
ll = []
for t in lows:
    if not ll or t - ll[-1] > 0.5: ll.append(t)
sync = sum(1 for t in hh + ll if (np.abs(cut_t - t) < 0.35).any()) / max(1, len(hh + ll))
span = ts[-1] - ts[0]
m = dict(tag=tag, span=round(span, 1), hard_cuts_per_min=round(cut.sum() / span * 60, 1), changes_per_min=round(change.sum() / span * 60, 1),
         median_shot=round(float(np.median(np.diff(cut_t))) if len(cut_t) > 2 else span, 2), voice_rms_med=round(float(np.median(rms)), 1),
         gap_low=round(float(lo[q].mean()), 1), gap_mid=round(float(mid[q].mean()), 1), gap_high=round(float(hi[q].mean()), 1),
         sfx_high_hits_per_min=round(len(hh) / span * 60, 1), low_hits_per_min=round(len(ll) / span * 60, 1), hits_on_cuts=round(sync, 2),
         hits=[round(x, 1) for x in hh + ll])
json.dump(m, open(f"{tag}/metrics.json", "w"))
print(json.dumps({k: v for k, v in m.items() if k != "hits"}, ensure_ascii=False))
