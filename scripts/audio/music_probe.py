"""Measure music candidates so the choice is made on numbers, not on a library description (we cannot listen).

  python3 -I music_probe.py src/music/*_raw.mp3

Per file:
  dur      length after the silent tail
  LUFS     integrated loudness;  LRA  loudness range (>= 5: it breathes; < 3: flat wallpaper)
  phone    how much of the loudness survives a phone speaker (band 300 Hz - 9 kHz), in LU vs full band.
           Close to 0 = the music lives where a phone can play it (piano, plucks, strings);
           -6 or lower = mostly sub/bass, it vanishes on a phone at low volume (2026-11-06 complaint).
  low      energy below 150 Hz vs full band (LU): very heavy lows also mask the voice's warmth
  bpm      tempo estimate from the onset envelope (autocorrelation; +-1 octave errors are possible)
  pulse    how regular the onsets are (0-1): high = a steady beat to cut on, low = free / ambient
  arc      loudness every 10 s (LUFS short-term): flat, building, or with a peak
  bright   spectral centroid (Hz): < 1200 dark/warm, 1200-2500 balanced, > 2500 bright
  corr     L/R correlation (median of 1 s windows, 300 Hz - 9 kHz) and the share of seconds below 0. Most phones play
           mono or near-mono: anti-correlated (wide, phasey) music partly cancels and sounds hollow there.
           Prefer corr >= 0.2 and < 10 % negative; reject a median below 0 (2026-11-06: a story track at -0.17,
           90 % of its seconds negative, lost 4 dB summed to mono).
"""
import json, re, shutil, subprocess, sys
import numpy as np

FF = shutil.which("ffmpeg") or "ffmpeg"

def lufs(f, pre=""):
    e = subprocess.run([FF, "-hide_banner", "-nostats", "-i", f, "-af", pre + "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", e); LRA = re.findall(r"LRA:\s+([\d.]+) LU", e)
    st = [float(x) for x in re.findall(r"S:\s*(-?[\d.]+)", e)]
    return (float(I[-1]) if I else -70.0), (float(LRA[-1]) if LRA else 0.0), st

def pcm(f, sr=11025):
    raw = subprocess.run([FF, "-v", "error", "-i", f, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32), sr

def tempo(x, sr):
    hop = 256; n = len(x) // hop
    if n < 64: return 0.0, 0.0
    fr = x[: n * hop].reshape(n, hop)
    spec = np.abs(np.fft.rfft(fr * np.hanning(hop), axis=1))
    flux = np.maximum(0, np.diff(np.log1p(spec), axis=0)).sum(1)
    flux = flux - flux.mean()
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    fps = sr / hop
    lo, hi = int(fps * 60 / 170), int(fps * 60 / 60)
    k = lo + int(np.argmax(ac[lo:hi]))
    return 60 * fps / k, float(ac[k] / (ac[0] + 1e-9))

def centroid(x, sr):
    seg = x[: sr * 60]
    sp = np.abs(np.fft.rfft(seg)); fq = np.fft.rfftfreq(len(seg), 1 / sr)
    return float((sp * fq).sum() / (sp.sum() + 1e-9))

def probe(f):
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout or 0)
    I, LRA, st = lufs(f)
    Ip, _, _ = lufs(f, "highpass=f=300:poles=2,highpass=f=300:poles=2,lowpass=f=9000,")
    Il, _, _ = lufs(f, "lowpass=f=150:poles=2,lowpass=f=150:poles=2,")
    x, sr = pcm(f)
    bpm, pulse = tempo(x, sr)
    raw = subprocess.run([FF, "-v", "error", "-i", f, "-af", "highpass=f=300:poles=2,lowpass=f=9000", "-ar", "16000", "-ac", "2", "-f", "f32le", "-"], capture_output=True).stdout
    lr = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2); n1 = len(lr) // 16000
    cs = [np.corrcoef(lr[i * 16000:(i + 1) * 16000].T)[0, 1] for i in range(n1) if (lr[i * 16000:(i + 1) * 16000] ** 2).mean() > 1e-7]
    corr = float(np.median(cs)) if cs else 1.0; neg = (sum(c < 0 for c in cs) / len(cs)) if cs else 0.0
    arc = [round(np.median(st[i:i + 100])) for i in range(0, len(st), 100) if st[i:i + 100]]   # S every 0.1 s
    return dict(file=f, dur=round(d, 1), LUFS=I, LRA=LRA, phone=round(Ip - I, 1), low=round(Il - I, 1),
                bpm=round(bpm), corr=round(corr, 2), neg=round(neg * 100), pulse=round(pulse, 2), bright=round(centroid(x, sr)), arc=arc)

if __name__ == "__main__":
    rows = [probe(f) for f in sys.argv[1:]]
    for r in rows:
        print(f"{r['file'].split('/')[-1]:<22} {r['dur']:>6}s  {r['LUFS']:>6} LUFS  LRA {r['LRA']:>4}  phone {r['phone']:>5}  "
              f"low {r['low']:>5}  corr {r['corr']:>5} ({r['neg']:>2}% neg)  {r['bpm']:>3} bpm  pulse {r['pulse']:.2f}  bright {r['bright']:>5}  arc {r['arc']}")
    json.dump(rows, open("src/music/probe.json", "w"), indent=1)
