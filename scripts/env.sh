#!/bin/zsh
# Resolve local tools. Source this file: `source "$SKILL/scripts/env.sh"`.
# Every value can be overridden by exporting it before sourcing.

SKILL="${SKILL:-${0:A:h:h}}"
CACHE="${THAE_CACHE:-$HOME/.cache/talking-head-autoedit}"
mkdir -p "$CACHE/bin"
# machine-local overrides (tool paths that only exist on one computer); never committed
LOCAL_ENV="${THAE_LOCAL_ENV:-$HOME/.config/talking-head-autoedit/env.local.sh}"
[[ -f "$LOCAL_ENV" ]] && { source "$LOCAL_ENV" || true; }

# ffmpeg + ffprobe (HyperFrames render/audio checks need both on PATH)
if [[ -z "$FFBIN" ]]; then
  if command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null; then FFBIN="$(dirname "$(command -v ffmpeg)")"
  elif [[ -x /opt/homebrew/bin/ffprobe ]]; then FFBIN=/opt/homebrew/bin
  else echo "!! ffmpeg/ffprobe not found: install with brew install ffmpeg, or export FFBIN=<dir>" >&2; fi
fi
export FFBIN; export PATH="$FFBIN:$PATH"

# Node's built-in fetch ignores HTTPS_PROXY unless told to; without this the HeyGen sign-in and
# music search fail with "could not reach the authorization server" behind a proxy (2026-11-03).
export NODE_USE_ENV_PROXY=1
# HeyGen helpers from the media-use skill (music search / download)
export MEDIA_USE_AUDIO="${MEDIA_USE_AUDIO:-$HOME/.claude/skills/media-use/audio/scripts}"

# Python with mlx-whisper (Apple-silicon local ASR)
if [[ -z "$ASR_PY" ]]; then
  p="$CACHE/asr-venv/bin/python"
  if [[ -x "$p" ]] && "$p" -c "import mlx_whisper" 2>/dev/null; then ASR_PY="$p"
  else echo "!! mlx-whisper not found: run zsh $SKILL/scripts/setup.sh (or export ASR_PY=<python with mlx_whisper>)" >&2; fi
fi
export ASR_PY
# whisper large-v3-turbo weights (MLX). Falls back to the HF repo id (downloads once).
if [[ -z "$WHISPER_MODEL" ]]; then
  WHISPER_MODEL="mlx-community/whisper-large-v3-turbo"   # Hugging Face repo id; setup.sh downloads it once
fi
export WHISPER_MODEL

# Python with fonttools/pillow/numpy (font subsetting, OCR helpers)
if [[ -z "$FT_PY" ]]; then
  FT_PY="$CACHE/ft-venv/bin/python"
  if ! [[ -x "$FT_PY" ]] || ! "$FT_PY" -c "import fontTools, brotli, PIL, numpy" 2>/dev/null; then
    /usr/bin/python3 -m venv "$CACHE/ft-venv" && "$CACHE/ft-venv/bin/pip" -q install fonttools brotli pillow numpy >/dev/null 2>&1
  fi
fi
export FT_PY

# Chromium for Playwright news screenshots (reuse an existing ms-playwright build)
if [[ -z "$PW_CHROME" ]]; then
  PW_CHROME="$(ls -d "$HOME"/Library/Caches/ms-playwright/chromium-*/chrome-mac*/*.app/Contents/MacOS/* 2>/dev/null | tail -1)"
fi
export PW_CHROME
if [[ -z "$PW_CORE" ]]; then
  PW_CORE="$(ls -d "$CACHE"/node/node_modules/playwright-core "$HOME"/.npm/_npx/*/node_modules/playwright-core 2>/dev/null | head -1)"
fi
export PW_CORE

# Compile the Swift helpers (Vision face tracking / OCR / person matte) once
for t in face ocr ocrdump seg lift; do
  if [[ ! -x "$CACHE/bin/$t" || "$SKILL/scripts/$t.swift" -nt "$CACHE/bin/$t" ]]; then
    swiftc -O "$SKILL/scripts/$t.swift" -o "$CACHE/bin/$t" 2>/dev/null || echo "!! swiftc failed for $t" >&2
  fi
done
export THAE_BIN="$CACHE/bin"
