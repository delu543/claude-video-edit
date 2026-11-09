"""Mix the film's sound offline from hf/index.html (voice + bed + every sound effect, with their volumes, fades and
start times) in a few seconds, measure it, and leave an audio file the user can listen to before the long render.

  "$FT_PY" -I mix_preview.py            (in the project dir, after make.sh)

Reports, all as a phone speaker plays it - L+R summed to mono, 300 Hz - 9 kHz - unless said otherwise:
  - whole mix: integrated LUFS (full band) and true peak - the render lands within ~0.5 LU of this
  - bed vs voice while speaking / in pauses (the 2026-11-06 complaint: music inaudible on a phone at low volume)
  - each sound effect's loudest moment vs the voice around it: > 0 dB means it pokes out over the voice
  - mono compatibility of the bed: how much it loses when L and R are summed, and L/R correlation (< 0 = phase trouble)
Writes src/mix_preview.m4a and an audition pack in audition/ (v2.4, the user 2026-11-06: "手机扬声器的音频表现不能
完全依赖频谱测量 ... 支持频谱分析、单声道兼容性检查，以及短片段的实际试听"): the moments that matter most for sound -
the opening, each title card / music change, a plain talking stretch, the finale peak - cut to ~14 s each, joined with
a short gap, twice: as mixed (stereo) and through a small-speaker simulation (mono, 280 Hz high-pass, presence lift,
phone-style limiting). Numbers can't hear: the user plays these on their own phone, at normal and at low volume.
We cannot listen: say "measured", never "listened"."""
import html, os, re, shutil, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.getcwd())

FF = shutil.which("ffmpeg") or "ffmpeg"
PHONE = "highpass=f=300:poles=2,highpass=f=300:poles=2,lowpass=f=9000"
MONO = "aformat=channel_layouts=stereo,pan=mono|c0=0.5*c0+0.5*c1"
SPEAKER = ("aformat=channel_layouts=stereo,pan=mono|c0=0.5*c0+0.5*c1,highpass=f=280:poles=2,highpass=f=280:poles=2,"
           "equalizer=f=2800:t=q:w=1.2:g=3,lowpass=f=11000,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,"
           "alimiter=limit=0.8:level=false")   # a rough small phone speaker: no bass, a presence bump, its own limiter
doc = open("hf/index.html").read()
dur = float(re.search(r'data-duration="([\d.]+)"', doc[doc.index('id="captions"') - 400:]).group(1)) if 'id="captions"' in doc else None

def attrs(tag):
    return {k: html.unescape(v) for k, v in re.findall(r'([\w-]+)="([^"]*)"', tag)}

tracks = []
for tag in re.findall(r"<(?:audio|video)\b[^>]*>", doc):
    a = attrs(tag)
    if "src" not in a or a.get("id") in (None,): continue
    if tag.startswith("<video") and a.get("id") != "talk": continue
    tracks.append(a)
talk = next(t for t in tracks if t.get("id") == "talk")
DUR = float(talk.get("data-duration", dur or 0))
inputs, flt, labels = [], [], []
for k, a in enumerate(tracks):
    src = os.path.join("hf", a["src"])
    inputs += ["-i", src]
    st, d = float(a.get("data-start", 0)), float(a.get("data-duration", DUR))
    ms = float(a.get("data-media-start", 0)); vol = float(a.get("data-volume", 1))
    chain = f"[{k}:a]atrim={ms}:{ms + d},asetpts=PTS-STARTPTS,volume={vol}"
    fi, fo = float(a.get("data-fade-in", 0) or 0), float(a.get("data-fade-out", 0) or 0)
    if fi: chain += f",afade=t=in:d={fi}"
    if fo: chain += f",afade=t=out:st={max(0, d - fo):.3f}:d={fo}"
    chain += f",aresample=48000,aformat=channel_layouts=stereo,adelay={int(st * 1000)}|{int(st * 1000)}[a{k}]"
    flt.append(chain); labels.append(f"[a{k}]")
out = "src/mix_preview.wav"
fc = ";".join(flt) + ";" + "".join(labels) + f"amix=inputs={len(labels)}:normalize=0,atrim=0:{DUR:.3f}[o]"
subprocess.run([FF, "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[o]", "-ar", "48000", out], check=True)

def frames(f, pre, sr=16000, hop=0.1):
    raw = subprocess.run([FF, "-v", "error", "-i", f, "-af", pre, "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32); n = int(sr * hop); k = len(x) // n
    return 10 * np.log10((x[: k * n].reshape(k, n) ** 2).mean(1) + 1e-12)
def edb(v): return 10 * np.log10(np.mean(10 ** (v / 10)) + 1e-12)

# stems for measurement: voice alone, bed alone (same volumes and fades as the mix)
def stem(ids, name):
    sel = [k for k, a in enumerate(tracks) if a.get("id") in ids]
    fc_ = ";".join(flt[k] for k in sel) + ";" + "".join(labels[k] for k in sel) + f"amix=inputs={len(sel)}:normalize=0,atrim=0:{DUR:.3f}[o]"
    ins = sum((["-i", os.path.join("hf", tracks[k]["src"])] for k in sel), [])
    fc_ = re.sub(r"\[(\d+):a\]", lambda m_: f"[{sel.index(int(m_.group(1)))}:a]", fc_)
    p = f"src/_stem_{name}.wav"
    subprocess.run([FF, "-v", "error", "-y", *ins, "-filter_complex", fc_, "-map", "[o]", "-ar", "48000", p], check=True)
    return p
V = frames(stem({"talk"}, "voice"), MONO + "," + PHONE)
has_bed = any(a.get("id") == "bgm" for a in tracks)
bed_f = stem({"bgm"}, "bed") if has_bed else None
B = frames(bed_f, MONO + "," + PHONE)[: len(V)] if has_bed else None
speech = V > (np.percentile(V, 90) - 18)
pause = np.zeros_like(speech); i = 0
while i < len(speech):
    if not speech[i]:
        j = i
        while j < len(speech) and not speech[j]: j += 1
        if j - i >= 4: pause[i:j] = True
        i = j
    else: i += 1
e = subprocess.run([FF, "-hide_banner", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", e); TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
print(f"mix: {float(I[-1]):.1f} LUFS, true peak {float(TP[-1]):.1f} dBFS, {DUR:.1f}s")
vs = edb(V[speech])
if has_bed:
    n = min(len(B), len(V))
    print(f"bed vs voice (mono, phone band): {edb(B[:n][speech[:n]]) - vs:+.1f} dB while speaking, {edb(B[:n][pause[:n]]) - vs:+.1f} dB in pauses")
    raw = subprocess.run([FF, "-v", "error", "-i", bed_f, "-af", PHONE, "-ar", "16000", "-ac", "2", "-f", "f32le", "-"], capture_output=True).stdout
    lr = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2); k_ = len(lr) // 16000
    st_e = (lr[: k_ * 16000] ** 2).mean(1).reshape(k_, 16000).mean(1); mo_e = (((lr[: k_ * 16000, 0] + lr[: k_ * 16000, 1]) / 2) ** 2).reshape(k_, 16000).mean(1)
    loss = 10 * np.log10(st_e.sum() / max(mo_e.sum(), 1e-12))
    cor = [np.corrcoef(lr[i * 16000:(i + 1) * 16000].T)[0, 1] for i in range(k_) if st_e[i] > 1e-7]
    bad = sum(1 for c_ in cor if c_ < 0)
    print(f"bed mono compatibility: loses {loss:.1f} dB summed to mono (0 = mono, 3 = fully wide); L/R correlation "
          f"median {np.median(cor):.2f}, {bad} s below 0 {'(phase trouble: check those seconds)' if bad else '(no phase trouble)'}")
loud = []
for a in tracks:
    if not a.get("id", "").startswith("sx"): continue
    st, d = float(a["data-start"]), float(a["data-duration"])
    one = subprocess.run([FF, "-v", "error", "-i", os.path.join("hf", a["src"]), "-af", f"volume={a.get('data-volume', 1)},{PHONE}", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(one, dtype=np.float32)
    if not len(x): continue
    n_ = 1600; k_ = max(1, len(x) // n_)
    pk = 10 * np.log10(((x[: k_ * n_].reshape(k_, n_) ** 2).mean(1)).max() + 1e-12)
    loud.append((pk - vs, st, os.path.basename(a["src"])))
loud.sort(reverse=True)
print(f"{len(loud)} sound effects; loudest vs the speaking voice (phone band):")
for d_, st, nm in loud[:6]:
    print(f"   {d_:+5.1f} dB  at {st:7.2f}s  {nm}")
subprocess.run([FF, "-v", "error", "-y", "-i", out, "-c:a", "aac", "-b:a", "192k", "src/mix_preview.m4a"], check=True)
print("-> src/mix_preview.m4a (the whole mix, before the render)")

# ---- audition pack: the moments that matter, as mixed and through a small-speaker simulation
try:
    import spec, json
    from tmap import m
    marks = [(0.0, "开场")]
    if os.path.exists("src/music/changes.json"):
        marks += [(c_["t"], {"cut": "换曲（硬切）", "dip": "换曲（换气）"}.get(c_["mode"], "换曲（交叉）")) for c_ in json.load(open("src/music/changes.json"))]
    marks += [(m(cd["t0"]), "标题卡") for cd in spec.CARDS if cd["kind"] == "titlecard" and cd["t0"] > 3]
    fin = [cd for cd in spec.CARDS if cd["kind"] == "finale"]
    if fin: marks.append((m(fin[0].get("peak_t", fin[0]["rows"][0][0])), "结尾"))
    end = [cd for cd in spec.CARDS if cd["kind"] == "scene" and cd.get("fn") == "ending"]
    if end: marks.append((m(end[0]["t0"]) + 4, "结尾画面（配乐抬起）"))
    marks += [(m(a_) + 1, "配乐抬起") for a_, b_, d_ in getattr(spec, "BGM_LIFTS", [])]
    marks.sort()
    keep = []
    for t, why in marks:   # one clip per moment: merge marks closer than 12 s
        if keep and t - keep[-1][0] < 12: keep[-1] = (keep[-1][0], keep[-1][1] + " + " + why); continue
        keep.append((t, why))
    # a plain talking stretch (most of the film sounds like this): the board card furthest from every mark
    cands = [m(cd["t0"]) + 2 for cd in spec.CARDS if cd["kind"] in ("board", "hook")]
    if cands:
        t_ = max(cands, key=lambda x: min(abs(x - k_[0]) for k_ in keep)); keep.append((t_, "普通讲解段（人声 + 铺底）")); keep.sort()
    marks = keep
except Exception as e_:
    marks = [(0.0, "start"), (DUR / 2, "middle"), (max(0, DUR - 20), "end")]
os.makedirs("audition", exist_ok=True)
segs, lst = [], []
for k, (t, why) in enumerate(marks):
    a0 = max(0.0, t - 5.0); a1 = min(DUR, a0 + 14.0)
    segs.append((a0, a1, why)); lst.append(f"{k + 1}. {int(a0 // 60)}:{int(a0 % 60):02d}-{int(a1 // 60)}:{int(a1 % 60):02d}  {why}")
for tag, af in (("stereo", "anull"), ("phone", SPEAKER)):
    parts = ";".join(f"[0:a]atrim={a0:.2f}:{a1:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st={a1 - a0 - 0.3:.2f}:d=0.3,{af},"
                     f"aformat=channel_layouts=stereo,apad=pad_dur=1.2[s{k}]" for k, (a0, a1, _) in enumerate(segs))
    fc_ = parts + ";" + "".join(f"[s{k}]" for k in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1[o]"
    subprocess.run([FF, "-v", "error", "-y", "-i", out, "-filter_complex", fc_, "-map", "[o]", "-c:a", "aac", "-b:a", "192k", f"audition/试听_{tag}.m4a"], check=True)
open("audition/试听说明.txt", "w").write("两个文件内容相同：stereo 是混音原样，phone 是模拟手机小喇叭（单声道、去低频）。\n"
    "请用自己的手机外放各听一遍，再把音量调到平时一半左右听一遍：配乐是否一直听得到、是否压人声、音效是否刺耳。\n\n" + "\n".join(lst) + "\n")
print(f"-> audition/试听_stereo.m4a, audition/试听_phone.m4a ({len(segs)} moments, ~{len(segs) * 15} s): " + " | ".join(lst))

# v2.11: the whole mix, full band, the way the benchmark is measured in the browser (a bass-heavy bed can pass the phone-band number and still sit too loud)
raw_ = subprocess.run([FF, "-v", "error", "-i", "src/mix_preview.m4a", "-vn", "-ac", "1", "-ar", "44100", "-f", "f32le", "-"], capture_output=True).stdout
x_ = np.frombuffer(raw_, dtype=np.float32)
r_ = np.array([10 * np.log10((x_[i:i + 2048] ** 2).mean() + 1e-12) for i in range(0, len(x_) - 2048, 4410)]); r_ = r_[r_ > -90]
g_ = np.percentile(r_, 90) - np.percentile(r_, 5)
print(f"voice peak vs quiet floor (full band, p90 - p5): {g_:.1f} dB (benchmark: vertical 17, horizontal 22-25; below 16 means the bed is too loud)" + ("  !! too loud" if g_ < 16 else ""))
