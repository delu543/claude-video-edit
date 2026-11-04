#!/bin/zsh
# Stage 3: spec.py -> HyperFrames project (cards, captions, camera, SFX), bundled fonts, footage grade.
# usage (from anywhere): make.sh <project_dir>
set -e
P="${1:A}"; SKILL="${0:A:h:h}"; source "$SKILL/scripts/env.sh"
cd "$P"
mkdir -p hf/assets/sfx
[[ -f hf/assets/sfx/whoosh.mp3 ]] || cp "$HOME/.claude/skills/media-use/audio/assets/sfx/"*.mp3 "$HOME/.claude/skills/media-use/audio/assets/sfx/CREDITS.md" hf/assets/sfx/
for x in swipe-digital shutter; do [[ -f hf/assets/sfx/$x.mp3 ]] || cp "$SKILL/assets/sfx/$x.mp3" hf/assets/sfx/; done
"$FT_PY" -I "$SKILL/scripts/build.py"            # pass 1: text exists now (FT_PY: PIL for media fills)
"$FT_PY" -I "$SKILL/scripts/fonts.py" hf >/dev/null # bundle only the glyphs used
"$FT_PY" -I "$SKILL/scripts/build.py"            # pass 2: with @font-face
cd hf && npx hyperframes media-treatment --selector "#talk" --grading '{"preset":"skin-soft","intensity":0.58,"adjust":{"contrast":0.05,"highlights":-0.14,"shadows":0.07,"temperature":0.01,"vibrance":0.03},"details":{"vignette":0.03}}' --apply --json > /dev/null
echo "built $P/hf"
