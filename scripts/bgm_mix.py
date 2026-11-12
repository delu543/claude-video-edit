"""Turn the joined music into the finished bed: shaped for small speakers, ducked under the voice, levelled by measurement.
Run inside the project dir:  "$FT_PY" -I bgm_mix.py src/music/joined.wav [--speech -11] [--duck 5.5]

Why (2026-11-06, the user: "现在声音稍微有点小，我手机扬声器声音要是放小一点，就听不到 BGM 了；但声音也别盖过人声"):
the v2.0 bed was set 10 LU under the voice on the full-band meter, then a static carve cut its 160 Hz - 2.5 kHz bands
by 7-15 dB during speech. A phone speaker plays almost nothing below ~300 Hz, so what was left on a phone was the
carved mids: about 17 dB under the voice, inaudible once the phone is turned down. Fix, from broadcast practice:
  1. tone  - high-pass 45 Hz, -3 dB low shelf (bass a phone cannot play only masks the voice's warmth on headphones),
             a 3 dB dip around 2.6 kHz (room for consonants), gentle 2.2:1 compression so quiet passages of the track
             do not vanish at low volume;
  2. duck  - a sidechain compressor keyed by the voice: the bed dips ~5 dB while the presenter speaks and swells back
             in pauses, gradual (60 ms attack, 700 ms release) so it breathes rather than pumps;
  3. level - measured where a phone hears it (L+R summed to mono, 300 Hz - 9 kHz): the bed sits --speech dB under the voice while speaking
             (default -11) and comes up to about -5 in the pauses. Judged by numbers, never "by ear" (we cannot listen).
  4. lifts - v2.5 (2026-11-06, the user after v2: "BGM 声音稍微有点大……和人声听起来差不多大了"; "在结尾或者某些重点的地方
             会把声音调大一点……正常的时候还是以人声为主"): defaults moved to -14 under the voice while speaking and a
             smaller swell in pauses (duck 4 dB), and the bed is LIFTED only at the moments that carry the film: title
             cards (+4 dB), music changes (+3), the ending (+5), plus any spec BGM_LIFTS = [(src_t0, src_t1, dB)]. Each
             lift ramps up over 1 s and down over 1.5 s.
Writes hf/assets/bgm/bed.m4a and prints the spec BGM line (volume 1.0, carve 0: the bed is already mixed)."""
import os, re, shutil, subprocess, sys
import numpy as np

FF = shutil.which("ffmpeg") or "ffmpeg"
args = sys.argv[1:]
if not args: sys.exit(__doc__)
src = args[0]
opt = lambda k, d: float(args[args.index(k) + 1]) if k in args else d
SPEECH, DUCK = opt("--speech", -20.0), opt("--duck", 4.5)   # v2.11: measured against the benchmark, full band, see mix_preview
VOICE = "hf/assets/talk.mp4"
TMP = os.path.join("src", "music", "_mix"); os.makedirs(TMP, exist_ok=True)
TONE = ("highpass=f=90:poles=2,lowshelf=f=220:g=-9,equalizer=f=2600:t=q:w=1.1:g=-3,"   # v2.11: bass-heavy pads were as loud as ever on headphones while the phone band measured quiet
        "acompressor=threshold=-26dB:ratio=2.2:attack=30:release=400:makeup=1")
PHONE = "highpass=f=300:poles=2,highpass=f=300:poles=2,lowpass=f=9000"
# L+R summed to mono, the way one phone speaker plays it: wide, decorrelated music loses up to 3 dB against a centred
# voice (2026-11-06: measured -10.9 dB per channel but -14.0 dB summed; the user asked for a mono check)
MONO = "aformat=channel_layouts=stereo,pan=mono|c0=0.5*c0+0.5*c1"

def run(*a): subprocess.run([FF, "-v", "error", "-y", *a], check=True)
def frames(f, sr=16000, hop=0.1):
    """phone-band energy per 100 ms, in dB"""
    raw = subprocess.run([FF, "-v", "error", "-i", f, "-af", MONO + "," + PHONE, "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32); n = int(sr * hop); k = len(x) // n
    e = (x[: k * n].reshape(k, n) ** 2).mean(1)
    return 10 * np.log10(e + 1e-12)
def edb(v): return 10 * np.log10(np.mean(10 ** (v / 10)) + 1e-12)   # energy average of dB values

voice = os.path.join(TMP, "voice.wav"); run("-i", VOICE, "-vn", "-ar", "48000", voice)
tone = os.path.join(TMP, "tone.wav"); run("-i", src, "-af", TONE, "-ar", "48000", "-ac", "2", tone)
BED_DUR = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", tone], capture_output=True, text=True).stdout)
V = frames(voice)
speech = V > (np.percentile(V, 90) - 18)                     # frames where the presenter is talking
# pauses: runs of >= 0.4 s without speech (the bed should be heard there)
pause = np.zeros_like(speech)
i = 0
while i < len(speech):
    if not speech[i]:
        j = i
        while j < len(speech) and not speech[j]: j += 1
        if j - i >= 4: pause[i:j] = True
        i = j
    else: i += 1

def duck(ratio):
    out = os.path.join(TMP, f"duck_{ratio}.wav")
    run("-i", tone, "-i", voice, "-filter_complex",
        f"[1:a]highpass=f=150,lowpass=f=4000,apad[k];[0:a][k]sidechaincompress=threshold=0.012:ratio={ratio}:"
        f"attack=60:release=700:knee=6:detection=rms:link=average[o]", "-map", "[o]", "-t", f"{BED_DUR:.3f}", "-ar", "48000", "-ac", "2", out)
    B = frames(out)[: len(V)]; n = min(len(B), len(V))
    return out, B[:n], edb(B[:n][speech[:n]]) , edb(B[:n][pause[:n]])

T = frames(tone)[: len(V)]; n0 = min(len(T), len(V))
base_gap = edb(T[:n0][pause[:n0]]) - edb(T[:n0][speech[:n0]])   # the music's own level difference between those frames
best = None
for ratio in (1.6, 2.0, 2.5, 3.0, 4.0, 5.0):
    out, B, bs, bp = duck(ratio)
    depth = (bp - bs) - base_gap
    if best is None or abs(depth - DUCK) < abs(best[4] - DUCK): best = (ratio, out, bs, bp, depth)
    if depth > DUCK + 1.5: break
ratio, out, bs, bp, depth = best
vs = edb(V[speech])
gain = SPEECH - (bs - vs)
# ---- lifts: where the film wants the music forward (cut-timeline seconds)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.getcwd())
lifts = []
try:
    import spec, json
    from tmap import m as tm
    for cd in spec.CARDS:
        if cd["kind"] == "titlecard": lifts.append((tm(cd["t0"]) - 0.3, tm(cd["t1"]), 2.0))
        if cd["kind"] == "finale": lifts.append((tm(cd.get("t_end", cd["t0"])), 1e9, 3.0))
        if (cd["kind"] == "scene" and cd.get("fn") == "ending") or cd["kind"] == "recap": lifts.append((tm(cd["t0"]), 1e9, 3.0))   # v2.8: the recap card is the ending
    lifts += [(tm(a_), tm(b_), d_) for a_, b_, d_ in getattr(spec, "BGM_LIFTS", [])]
except Exception as e_:
    print("no lifts:", e_)
rate = 100
n_ = int(BED_DUR * rate) + 1
tt = np.arange(n_) / rate
curve = np.zeros(n_)
for a_, b_, d_ in lifts:
    up = np.clip((tt - (a_ - 1.0)) / 1.0, 0, 1); down = np.clip(1 - (tt - b_) / 1.5, 0, 1)
    curve = np.maximum(curve, d_ * np.minimum(up, down))
# v2.12: attention at the film's joints. BGM_NODES = [src_t, ...]: the bed takes a short breath just before a new step and comes back a touch forward;
# BGM_DROPS = [(src_a, src_b), ...]: the bed steps back under a key line, so the sentence stands alone. Small, and only where the structure earns it.
try:
    for src_t in getattr(spec, "BGM_NODES", []):
        t_ = tm(src_t)
        dip = np.clip((tt - (t_ - .62)) / .22, 0, 1) * np.clip((t_ + .04 - tt) / .1, 0, 1)
        back = np.clip((tt - t_) / .12, 0, 1) * np.clip(1 - (tt - t_ - .6) / 1.6, 0, 1)
        curve = curve - 16 * dip + 2 * back
    for a_, b_ in getattr(spec, "BGM_DROPS", []):
        ta, tb = tm(a_), tm(b_)
        curve = curve - 9 * np.clip((tt - (ta - .3)) / .3, 0, 1) * np.clip(1 - (tt - tb) / .7, 0, 1)
    # v2.14: under an inserted real clip the clip's own sound leads; the bed steps well back (the voice track is silent
    # there, so without this the bed would rise to its pause level)
    from tmap import INS as _INS, ins_at as _ins_at
    for at_, d_ in _INS:
        ta = _ins_at(at_); tb = ta + d_
        bed_db = next((it.get("bed", -10) for it in getattr(spec, "INSERTS", []) if abs(it.get("at", -1) - at_) < 1.5), -10)
        curve = curve + bed_db * np.clip((tt - (ta - .25)) / .25, 0, 1) * np.clip(1 - (tt - tb) / .5, 0, 1)
except NameError:
    pass
lifted = os.path.join(TMP, "lifted.wav")
raw = subprocess.run([FF, "-v", "error", "-i", out, "-f", "f32le", "-ac", "2", "-ar", "48000", "-"], capture_output=True).stdout
x = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()
g_ = 10 ** (np.interp(np.arange(len(x)) / 48000, tt, curve) / 20)
x *= g_[:, None]
subprocess.run([FF, "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", "48000", "-i", "-", lifted], input=x.astype(np.float32).tobytes(), check=True)
final = "hf/assets/bgm/bed.m4a"; os.makedirs(os.path.dirname(final), exist_ok=True)
run("-i", lifted, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.7:level=false", "-c:a", "aac", "-b:a", "256k", final)
lift_fr = np.interp(np.arange(len(V)) / 10, tt, curve) > 0.5
F = frames(final)[: len(V)]; n = min(len(F), len(V))
base = ~lift_fr[:n]
rs, rp = edb(F[:n][speech[:n] & base]) - vs, edb(F[:n][pause[:n] & base]) - vs
rl = edb(F[:n][lift_fr[:n]]) - vs if lift_fr[:n].any() else float("nan")
lu = re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run([FF, "-hide_banner", "-nostats", "-i", final, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)
print(f"duck ratio {ratio}: dips {depth:.1f} dB while speaking | gain {gain:+.1f} dB")
print(f"phone band, vs the voice: {rs:+.1f} dB while speaking, {rp:+.1f} dB in pauses (target {SPEECH:+.0f} / about {SPEECH + DUCK:+.0f})")
print(f"lifted moments: {len(lifts)} ({sum(1 for a_, b_, d_ in lifts if b_ > 1e8)} to the end), bed there {rl:+.1f} dB vs the speaking voice")
print(f"{final}: {float(lu[-1]) if lu else 0:.1f} LUFS full band")
print('spec.py:  BGM = dict(src="assets/bgm/bed.m4a", volume=1.0, start=0, carve=0)   # mixed by bgm_mix.py')
