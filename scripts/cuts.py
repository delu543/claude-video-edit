"""Keep ranges for the rough cut: trim the head/tail to the speech, compress long pauses.
Reads src/silences.txt, src/asr.json, src/audio48k.wav; writes src/keeps.json. Run inside the project dir.
RECIPE=vlog keeps breathing room (only pauses > 1.2 s are shortened, to 0.45 s) so ambience and reactions survive."""
import json, os, wave

FPS = 30
VLOG = os.environ.get("RECIPE") == "vlog"
with wave.open("src/audio48k.wav") as w:
    DURATION = w.getnframes() / w.getframerate()

sil, cur = [], None
for line in open("src/silences.txt"):
    p = line.split()
    if p[0] == "S": cur = float(p[1])
    elif cur is not None: sil.append((cur, float(p[1])))
r = json.load(open("src/asr.json"))
words = [w for s in r["segments"] for w in s["words"]]
LEAD = 0.6 if VLOG else 0.15
START = max(0.0, words[0]["start"] - LEAD)
head_sil = next(((a, b) for a, b in sil if a <= START < b), None)
if head_sil: START = max(START, head_sil[1] - LEAD)   # Whisper starts early: begin just before the voice, no 2-frame sliver

# Ending: Whisper's last word end is unreliable, so find where the voice really stops from the silence map,
# then keep a full beat after it. The pause after the last word is never compressed (it used to be, and both
# 2026-11-03 films stopped on the last syllable, which plays as "cut off before the sentence was finished").
TAIL = float(os.environ.get("TAIL_PAD", 1.5 if VLOG else 1.0))
last, last_start = words[-1]["end"], words[-1]["start"]
# first silence that swallows the last word's end or starts after the last word began (Whisper often stretches
# the final word over the closing silence: "谢谢大家" ended at 315.84 s, the voice stopped at 314.82 s)
tail_sil = next(((a, b) for a, b in sil if a < last < b or a >= last_start), None)
speech_end = tail_sil[0] if tail_sil else DURATION
END = min(DURATION, speech_end + TAIL)
if tail_sil and tail_sil[1] < END:                # another sound (reaching for the camera) starts inside the tail
    END = max(speech_end + 0.5, tail_sil[1] - 0.1)

cuts = []
for a, b in sil:
    if b <= START or a >= speech_end - 0.05: continue   # head is trimmed by START; the tail pause stays whole
    a, b = max(a, START), min(b, END)
    d = b - a
    if VLOG:
        if d < 1.2: continue
        keep = 0.45
    else:
        keep = 0.14 if d < 0.6 else 0.22
        if d - keep < 0.12: continue
    cuts.append((a + keep * 0.55, b - keep * 0.45))   # a little more tail after speech than lead-in before it

snap = lambda t: round(t * FPS) / FPS
keeps, t = [], START
for a, b in cuts:
    keeps.append((snap(t), snap(a))); t = b
keeps.append((snap(t), snap(END)))
keeps = [(a, b) for a, b in keeps if b - a >= 1 / FPS]
cut_len = sum(b - a for a, b in keeps)
json.dump({"fps": FPS, "keeps": keeps, "voice_end": round(cut_len - (keeps[-1][1] - min(speech_end, keeps[-1][1])), 3)},
          open("src/keeps.json", "w"), indent=0)
print(len(keeps), "segments, edited length %.2f s (src %.2f)" % (sum(b - a for a, b in keeps), END - START), "vlog" if VLOG else "talking-head",
      "| voice ends %.2f s, tail %.2f s after it" % (speech_end, END - speech_end))
