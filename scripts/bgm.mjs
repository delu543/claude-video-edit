// Background music from HeyGen's music library (retrieval, not generation), looped to the film length.
// usage (in the project dir, after `source $SKILL/scripts/env.sh` and `npx hyperframes auth login --device`):
//   node $SKILL/scripts/bgm.mjs "<mood words in English>"            list candidates (score, length, description)
//   node $SKILL/scripts/bgm.mjs "<mood>" --pick k [--dur s] [--start s] [--out hf/assets/bgm/track.mp3]
//     downloads candidate k, crossfade-loops it (3 s seams) to --dur (default: length of hf/assets/talk.mp4)
//     plus a 2 s tail, writes hf/assets/bgm/CREDITS.json and prints the BGM line for spec.py.
// The same query returns the same ranking, so list first, choose by description/length, then --pick.
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { pathToFileURL } from "node:url";
import { skillPath } from "./skill-path.mjs";

const args = process.argv.slice(2);
const opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const query = args.find((a, i) => !a.startsWith("--") && !(i > 0 && args[i - 1].startsWith("--")));
if (!query) { console.error('usage: bgm.mjs "<mood>" [--pick k] [--dur s] [--start s] [--out path]'); process.exit(2); }
const lib = join(process.env.MEDIA_USE_AUDIO || skillPath("media-use/audio/scripts"), "lib/heygen.mjs");
const { searchSounds, heygenAuthHeaders, heygenMessage, downloadTo } = await import(pathToFileURL(lib));
const ff = (n) => (process.env.FFBIN ? join(process.env.FFBIN, n) : n);

let results;
try {
  for (let k = 0; ; k++) {           // the proxy sometimes drops one request ("fetch failed"): retry twice
    try { results = await searchSounds(query, "music", heygenAuthHeaders(), { limit: 8 }); break; }
    catch (e) { if (k >= 2 || e?.status) throw e; await new Promise((r) => setTimeout(r, 1500)); }
  }
} catch (e) {
  console.error("HeyGen music search failed:", heygenMessage(e));
  console.error("Not signed in? Ask the user to approve `npx hyperframes auth login --device` (see audio.md).");
  process.exit(1);
}
if (!results.length) { console.error("no match: try other mood words"); process.exit(1); }

const pick = opt("--pick");
if (pick == null) {
  results.forEach((r, i) => console.log(`${i}  score ${(r.score ?? 0).toFixed(2)}  ${Math.round(r.duration || 0)}s  ${r.name}  |  ${r.description || ""}`));
  console.log("\nchoose one that fits the topic (instrumental, steady, no strong hook), then rerun with --pick k");
  process.exit(0);
}

const r = results[Number(pick)];
const out = opt("--out", "hf/assets/bgm/track.mp3");
const raw = out.replace(/\.mp3$/, "_raw.mp3");
mkdirSync(dirname(out), { recursive: true });
await downloadTo(r.audio_url, raw);

const probe = (f) => Number(execFileSync(ff("ffprobe"), ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).toString().trim());
// trim silent head/tail first: library tracks often end in 3-4 s of silence, which would leave a dip at every loop seam
const total = probe(raw);
const log = spawnSync(ff("ffmpeg"), ["-hide_banner", "-i", raw, "-af", "silencedetect=noise=-45dB:d=0.3", "-f", "null", "-"], { encoding: "utf8" }).stderr || "";
const starts = [...log.matchAll(/silence_start: ([\d.]+)/g)].map((x) => Number(x[1]));
const ends = [...log.matchAll(/silence_end: ([\d.]+)/g)].map((x) => Number(x[1]));
let head = 0, tail = total;
if (starts.length && starts[0] < 0.05 && ends.length) head = Math.max(0, ends[0] - 0.05);
if (starts.length && (ends.length < starts.length || ends[ends.length - 1] > total - 0.1)) tail = Math.min(total, starts[starts.length - 1] + 0.3);
const start = Number(opt("--start", head));
const len = tail - start;
const dur = Number(opt("--dur", existsSync("hf/assets/talk.mp4") ? probe("hf/assets/talk.mp4") : len)) + 2;
const X = 3;                                     // crossfade at each loop seam
const n = Math.max(1, Math.ceil((dur - X) / (len - X)));
const ins = [], parts = [];
for (let i = 0; i < n; i++) { ins.push("-ss", String(start), "-t", len.toFixed(3), "-i", raw); parts.push(`[${i}:a]`); }
let fc = "", last = parts[0];
for (let i = 1; i < n; i++) { fc += `${last}${parts[i]}acrossfade=d=${X}:c1=tri:c2=tri[x${i}];`; last = `[x${i}]`; }
fc += `${last}atrim=0:${dur.toFixed(2)},asetpts=N/SR/TB[a]`;
execFileSync(ff("ffmpeg"), ["-hide_banner", "-loglevel", "error", "-y", ...ins, "-filter_complex", fc, "-map", "[a]", "-c:a", "libmp3lame", "-b:a", "256k", out]);

const credits = join(dirname(out), "CREDITS.json");
const list = existsSync(credits) ? JSON.parse(readFileSync(credits, "utf8")) : [];
list.push({ file: out, source: "HeyGen music library (retrieval via HyperFrames sign-in)", name: r.name, description: r.description, query, picked: Number(pick), loops: n, date: new Date().toLocaleDateString("sv") });
writeFileSync(credits, JSON.stringify(list, null, 1));
console.log(`${out}  ${probe(out).toFixed(1)}s  (${n} loop${n > 1 ? "s" : ""} of ${len.toFixed(1)}s, ${X}s crossfades; trimmed silence: head ${start.toFixed(2)}s, tail ${(total - tail).toFixed(2)}s)`);
console.log(`spec.py:  BGM = dict(src="${out.replace(/^hf\//, "")}", volume=0.12, start=0)`);
