#!/bin/zsh
# Stage 3: spec.py -> HyperFrames project (cards, captions, camera, SFX), bundled fonts, footage grade.
# usage (from anywhere): make.sh <project_dir>
set -eo pipefail
P="${1:A}"; SKILL="${0:A:h:h}"; source "$SKILL/scripts/env.sh"
cd "$P"
mkdir -p hf/assets/sfx
if SFX_DIR=$(node "$SKILL/scripts/skill-path.mjs" media-use/audio/assets/sfx 2>/dev/null); then
  # Resume interrupted copies without overwriting a project's own sound design.
  for f in "$SFX_DIR"/*.mp3 "$SFX_DIR/CREDITS.md"; do
    [[ -f "hf/assets/sfx/${f:t}" ]] || cp "$f" hf/assets/sfx/
  done
elif [[ ! -f hf/assets/sfx/whoosh.mp3 ]]; then
  print -u2 "Missing sound effects. Install the media-use skill or set THAE_SKILLS_DIR."
  exit 1
fi
for x in swipe-digital shutter; do [[ -f hf/assets/sfx/$x.mp3 ]] || cp "$SKILL/assets/sfx/$x.mp3" hf/assets/sfx/; done
"$FT_PY" -I "$SKILL/scripts/build.py"            # pass 1: text exists now (FT_PY: PIL for media fills)
"$FT_PY" -I "$SKILL/scripts/editing/fonts.py" hf >/dev/null # bundle only the glyphs used
"$FT_PY" -I "$SKILL/scripts/build.py"            # pass 2: with @font-face
cd hf && npx hyperframes media-treatment --selector "#talk" --grading '{"preset":"skin-soft","intensity":0.58,"adjust":{"contrast":0.05,"highlights":-0.14,"shadows":0.07,"temperature":0.01,"vibrance":0.03},"details":{"vignette":0.03}}' --apply --json > /dev/null
# v2.7: stock footage gets one house look so it sits with the presenter (no bright, punchy stock colour): a little less
# saturation, lifted blacks pulled down, warm highlights, soft vignette
if grep -q 'class="clip bv' compositions/*.html 2>/dev/null; then
  for f in compositions/*.html; do
    grep -q '<video id="[^"]*" class="clip bv' "$f" && npx hyperframes media-treatment --file "$f" --selector "video.bv" --grading '{"preset":"neutral","intensity":0.6,"adjust":{"contrast":0.06,"saturation":-0.12,"shadows":-0.04,"highlights":-0.08,"temperature":0.04},"details":{"vignette":0.12}}' --apply --json > /dev/null 2>&1 || echo "!! stock grade not applied in $f"
  done
fi
# music bed: louder than before, and carved out of the voice's bands wherever the presenter speaks (v2.0,
# a quiet fixed bed reads as "no music"). Re-applied on every build because build.py rewrites index.html.
if grep -q 'id="bgm"' index.html; then
  CARVE=$(cd "$P" && python3 -I -c "import sys;sys.path.insert(0,'.');import spec;print((getattr(spec,'BGM',{}) or {}).get('carve',0.8))")
  # v2.4: carve 0 = the bed was already ducked and levelled by bgm_mix.py (phone-speaker safe); no second carve
  if [[ "$CARVE" != "0" && "$CARVE" != "0.0" ]]; then
    CARVER=$(node "$SKILL/scripts/skill-path.mjs" media-use/audio/scripts/carve.mjs hyperframes-audio/scripts/carve.mjs)
    [[ -d node_modules/@hyperframes/core ]] || npm i -D @hyperframes/core
    node "$CARVER" --comp index.html --bed bgm --voice talk --strength "$CARVE" | tail -2
  fi
fi
echo "built $P/hf"
