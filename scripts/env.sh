#!/bin/zsh
# Resolve local tools. Source this file: `source "$SKILL/scripts/env.sh"`.
# Every value can be overridden by exporting it before sourcing.

SKILL="${SKILL:-${0:A:h:h}}"
CACHE="${THAE_CACHE:-$HOME/.cache/talking-head-autoedit}"
mkdir -p "$CACHE/bin"

# ffmpeg + ffprobe (HyperFrames render/audio checks need both on PATH)
if [[ -z "$FFBIN" ]]; then
  if command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null; then FFBIN="$(dirname "$(command -v ffmpeg)")"
  elif [[ -x "/Users/a543/Documents/ChatGPT/AI数字人项目/product/数字人工作流/.runtime/bin/ffprobe" ]]; then FFBIN="/Users/a543/Documents/ChatGPT/AI数字人项目/product/数字人工作流/.runtime/bin"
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
  for p in "$CACHE/asr-venv/bin/python" "/Users/a543/Documents/转录平台/.codex/task-state/20260904-1740-xuesheng-course-archive/asr-env/bin/python"; do
    [[ -x "$p" ]] && "$p" -c "import mlx_whisper" 2>/dev/null && { ASR_PY="$p"; break; }
  done
fi
export ASR_PY
# whisper large-v3-turbo weights (MLX). Falls back to the HF repo id (downloads once).
if [[ -z "$WHISPER_MODEL" ]]; then
  WHISPER_MODEL="/Users/a543/Documents/转录平台/.codex/task-state/20260904-1740-xuesheng-course-archive/models/whisper-large-v3-turbo"
  [[ -d "$WHISPER_MODEL" ]] || WHISPER_MODEL="mlx-community/whisper-large-v3-turbo"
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
  PW_CORE="$(ls -d "$HOME"/.npm/_npx/*/node_modules/playwright-core 2>/dev/null | head -1)"
fi
export PW_CORE

# Compile the Swift helpers (Vision face tracking / OCR / person matte) once
for t in face ocr ocrdump seg; do
  if [[ ! -x "$CACHE/bin/$t" || "$SKILL/scripts/$t.swift" -nt "$CACHE/bin/$t" ]]; then
    swiftc -O "$SKILL/scripts/$t.swift" -o "$CACHE/bin/$t" 2>/dev/null || echo "!! swiftc failed for $t" >&2
  fi
done
export THAE_BIN="$CACHE/bin"
