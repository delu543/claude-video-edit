// Upgrade a project's sound effects to a quieter, better-made set (v2.4, 2026-11-06).
// The user: "包括 BGM 的切换，还有一些动效音，整体要更优质一些". The bundled library is 21 generic UI sounds; several of
// them read as cheap next to the restrained chalk look (a glitch for questions, an error buzz for strike-throughs,
// a keyboard click for the highlighter). This keeps every name build.py already uses and swaps the file behind it:
//   whoosh / swipe-digital / whoosh-cinematic  soft airy whooshes (layout moves, title lead-in)
//   impact-bass-2  a low cinematic boom (title card, finale peak)      impact-bass-1  a deep muffled thud
//   pop            a soft muted tap (rows, ticks)                       ping  one short bell (a number lands)
//   glitch-1       a low muffled whoosh (questions)                    riser  a 3.4 s breathy riser (finale)
//   error          a pen stroke on paper (strike-through: what you see is a pen)
//   key-press      a marker stroke (news highlighter)                  + new: chalk (a line being drawn), pen-circle
// Sources: HeyGen's sound-effects library (retrieval, via the HyperFrames sign-in) and Freesound CC0 previews.
// Every file is trimmed, filtered (rumble and hiss out) and loudness-matched to the sound it replaces, so the
// volumes written in build.py keep their meaning. Files are written into the PROJECT (hf/assets/sfx), never into
// the skill repo: library sounds are licensed for use in videos, not for redistribution.
//   usage (in the project dir, after source env.sh):  node $SKILL/scripts/audio/sfx_pack.mjs
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync, copyFileSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { skillPath } from "../skill-path.mjs";

const lib = join(process.env.MEDIA_USE_AUDIO || skillPath("media-use/audio/scripts"), "lib/heygen.mjs");
const { searchSounds, heygenAuthHeaders, downloadTo } = await import(pathToFileURL(lib));
const LIBDIR = skillPath("media-use/audio/assets/sfx");
const OUT = "hf/assets/sfx", RAW = "src/sfx_raw";
mkdirSync(OUT, { recursive: true }); mkdirSync(RAW, { recursive: true });
const SKILL = join(import.meta.dirname, "..");
// the rest of the library still backs every other name (make.sh copies it only when the folder is new)
for (const f of readdirSync(LIBDIR).filter((x) => x.endsWith(".mp3") || x === "CREDITS.md"))
  if (!existsSync(join(OUT, f))) copyFileSync(join(LIBDIR, f), join(OUT, f));
for (const f of ["swipe-digital.mp3", "shutter.mp3"]) if (!existsSync(join(OUT, f))) copyFileSync(join(SKILL, "assets/sfx", f), join(OUT, f));
const ff = (n) => (process.env.FFBIN ? join(process.env.FFBIN, n) : n);

// name -> source, filter, loudness offset vs the sound it replaces (dB), reference loudness if it is new
const PACK = {
  "whoosh":           { heygen: ["soft airy whoosh transition", "Short airy whoosh"], hp: 150, lp: 11000, off: -2 },
  "swipe-digital":    { heygen: ["soft airy whoosh transition", "Quick Whoosh"], hp: 150, lp: 11000, off: -2 },
  "whoosh-cinematic": { heygen: ["soft airy whoosh transition", "Fast airy whoosh"], hp: 120, lp: 11000, off: -1 },
  "impact-bass-2":    { heygen: ["soft deep cinematic boom hit", "Low cinematic boom"], hp: 32, lp: 9000, off: -4 },   // -4: its sub-bass took the mix to 0 dBFS at title cards
  "impact-bass-1":    { heygen: ["soft low thud impact", "Deep Muffled Thud"], hp: 35, lp: 8000, off: -2 },
  "pop":              { heygen: ["soft wooden tap", "Soft muted tap"], hp: 160, lp: 9000, off: -2 },
  "ping":             { heygen: ["soft glass chime short", "High pitched chime"], hp: 300, lp: 7000, off: -4 },
  "glitch-1":         { heygen: ["soft low whoosh with muffled thud", "Low Muffled Whoosh"], hp: 60, lp: 9000, off: -3 },
  "riser":            { heygen: ["soft airy whoosh transition", "Deep whoosh riser"], hp: 60, lp: 11000, off: -1 },
  "error":            { url: "https://cdn.freesound.org/previews/428/428338_8617763-hq.mp3", credit: "\"Underlining Stroke on Paper\", Freesound #428338, CC0", hp: 250, lp: 10000, off: 0 },
  "key-press":        { url: "https://cdn.freesound.org/previews/321/321137_2816253-hq.mp3", credit: "\"Sharpie marker drawing circle 01\", Freesound #321137, CC0", hp: 250, lp: 10000, off: -2 },
  "pen-circle":       { url: "https://cdn.freesound.org/previews/321/321137_2816253-hq.mp3", credit: "\"Sharpie marker drawing circle 01\", Freesound #321137, CC0", hp: 250, lp: 10000, ref: -32 },
  "chalk":            { url: "https://cdn.freesound.org/previews/447/447925_9159316-hq.mp3", credit: "\"Write/Draw with chalk on board\", Freesound #447925, CC0", hp: 300, lp: 9000, ref: -32 },
};

function maxM(f) {   // loudest 100 ms RMS (dBFS, mono). EBU momentary loudness needs 400 ms and misreads a 0.26 s tap by ~16 dB
  const raw = execFileSync(ff("ffmpeg"), ["-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], { maxBuffer: 1 << 28 });
  const x = new Float32Array(raw.buffer, raw.byteOffset, Math.floor(raw.length / 4));
  let best = 1e-12;
  for (let i = 0; i + 1600 <= x.length; i += 400) { let e = 0; for (let j = i; j < i + 1600; j++) e += x[j] * x[j]; best = Math.max(best, e / 1600); }
  if (x.length < 1600) { let e = 0; for (const v of x) e += v * v; best = Math.max(best, e / 1600); }
  return 10 * Math.log10(best);
}
const dur = (f) => Number(execFileSync(ff("ffprobe"), ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).toString().trim());

const credits = [];
const cache = {};
for (const [name, s] of Object.entries(PACK)) {
  const raw = join(RAW, `${name}.src`);
  try {
    if (s.heygen) {   // credit is looked up every run (cheap search); the file is downloaded once
      const [q, title] = s.heygen;
      cache[q] ??= await searchSounds(q, "sound_effects", heygenAuthHeaders(), { limit: 8, minScore: 0.35 });
      const hit = cache[q].find((r) => r.name === title) || cache[q][0];
      if (!existsSync(raw)) await downloadTo(hit.audio_url, raw);
      s.credit = `"${hit.name}", HeyGen sound-effects library (retrieved with the HyperFrames sign-in): ${hit.description || ""}`;
    }
    if (!existsSync(raw)) {
      {
        const r = await fetch(s.url, { headers: { "User-Agent": "Mozilla/5.0" } });
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        writeFileSync(raw, Buffer.from(await r.arrayBuffer()));
      }
    }
    // reference: the library sound this replaces (keeps build.py's volumes meaningful), or a fixed level for new names
    const libf = join(LIBDIR, `${name}.mp3`), skf = join(SKILL, "assets/sfx", `${name}.mp3`);
    const target = s.ref ?? (existsSync(libf) ? maxM(libf) : existsSync(skf) ? maxM(skf) : -24) + (s.off || 0);
    const tmp = join(RAW, `${name}.wav`);
    execFileSync(ff("ffmpeg"), ["-v", "error", "-y", "-i", raw, "-af",
      `silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.01,highpass=f=${s.hp}:poles=2,lowpass=f=${s.lp},` +
      `areverse,silenceremove=start_periods=1:start_threshold=-60dB:start_silence=0.05,afade=t=in:d=0.04,areverse,afade=t=in:d=0.004`,
      "-ar", "48000", "-ac", "2", tmp]);
    const g = target - maxM(tmp);
    execFileSync(ff("ffmpeg"), ["-v", "error", "-y", "-i", tmp, "-af", `volume=${g.toFixed(2)}dB,alimiter=limit=0.89:level=false`, "-c:a", "libmp3lame", "-b:a", "192k", join(OUT, `${name}.mp3`)]);
    credits.push({ file: `assets/sfx/${name}.mp3`, credit: s.credit, duration: Number(dur(join(OUT, `${name}.mp3`)).toFixed(3)), loudness_max_m: Number(target.toFixed(1)) });
    console.log(`${name.padEnd(17)} ${dur(join(OUT, `${name}.mp3`)).toFixed(2)}s  ${target.toFixed(1)} dBFS (loudest 100 ms RMS)  <- ${s.credit}`);
  } catch (e) {
    console.log(`${name.padEnd(17)} kept the library sound (${e.message || e})`);
  }
}
writeFileSync(join(OUT, "PACK.json"), JSON.stringify({ pack: "v2.4 soft", date: new Date().toLocaleDateString("sv"), sounds: credits }, null, 1));
console.log(`-> ${OUT}/PACK.json (durations are read by build.py; credits go in the delivery notes)`);
