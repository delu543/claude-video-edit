#!/bin/zsh
# One-time setup for a new Mac. Safe to re-run: every step checks first and skips what is already there.
#   zsh ~/.claude/skills/talking-head-autoedit/scripts/setup.sh          # install what is missing
#   zsh ~/.claude/skills/talking-head-autoedit/scripts/setup.sh --check  # only report, change nothing
# Needs: macOS on Apple silicon (Vision face tracking + mlx-whisper), Homebrew, Node >= 18, Xcode command line tools.
set -u
CHECK=0; [[ "${1:-}" == "--check" ]] && CHECK=1
SKILL="${0:A:h:h}"
CACHE="${THAE_CACHE:-$HOME/.cache/talking-head-autoedit}"
FONTS="$HOME/.cache/hyperframes/fonts"
ok()   { print -P "%F{green}✓%f $1"; }
bad()  { print -P "%F{red}✗%f $1"; MISSING=$((MISSING+1)); }
step() { print -P "\n%F{cyan}== $1%f"; }
MISSING=0
mkdir -p "$CACHE"
LOCAL_ENV="${THAE_LOCAL_ENV:-$HOME/.config/talking-head-autoedit/env.local.sh}"
[[ -f "$LOCAL_ENV" ]] && { source "$LOCAL_ENV"; print "using machine-local overrides: $LOCAL_ENV"; }
[[ -n "${FFBIN:-}" ]] && export PATH="$FFBIN:$PATH"

step "System"
[[ "$(uname)" == Darwin ]] && ok "macOS $(sw_vers -productVersion)" || bad "macOS required (Vision face tracking, VideoToolbox encoding)"
[[ "$(uname -m)" == arm64 ]] && ok "Apple silicon" || bad "Apple silicon required for mlx-whisper transcription"
xcode-select -p >/dev/null 2>&1 && command -v swiftc >/dev/null && ok "swiftc (Xcode command line tools)" || { bad "swiftc missing"; (( CHECK )) || xcode-select --install; }

step "ffmpeg / Node / HyperFrames"
if command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null; then ok "ffmpeg $(ffmpeg -version | head -1 | awk '{print $3}')"
elif (( ! CHECK )) && command -v brew >/dev/null; then brew install ffmpeg && ok "ffmpeg installed"
else bad "ffmpeg missing: brew install ffmpeg"; fi
if command -v node >/dev/null && [[ "$(node -p 'process.versions.node.split(".")[0]')" -ge 18 ]]; then ok "node $(node -v)"
else bad "Node >= 18 missing: brew install node"; fi
if command -v npx >/dev/null; then
  v=$(npx -y hyperframes --version 2>/dev/null | tail -1); [[ -n "$v" ]] && ok "hyperframes CLI $v" || bad "npx hyperframes failed"
  for s in hyperframes hyperframes-core hyperframes-cli media-use hyperframes-audio; do
    if [[ -d "$HOME/.claude/skills/$s" ]]; then ok "skill /$s"
    elif (( ! CHECK )); then npx -y hyperframes skills update $s >/dev/null 2>&1 && ok "skill /$s installed" || bad "skill /$s: run npx hyperframes skills update $s"
    else bad "skill /$s missing: npx hyperframes skills update $s"; fi
  done
fi

step "Transcription (mlx-whisper large-v3-turbo)"
ASR="${ASR_PY:-$CACHE/asr-venv/bin/python}"
if [[ -x "$ASR" ]] && "$ASR" -c "import mlx_whisper" 2>/dev/null; then ok "mlx-whisper venv"
elif (( ! CHECK )); then /usr/bin/python3 -m venv "$CACHE/asr-venv" && "$CACHE/asr-venv/bin/pip" -q install mlx-whisper && ok "mlx-whisper installed" || bad "mlx-whisper install failed"
else bad "mlx-whisper missing"; fi
if [[ -x "$ASR" ]]; then
  if [[ -n "${WHISPER_MODEL:-}" && -d "${WHISPER_MODEL:-}" ]]; then ok "whisper model (local: $WHISPER_MODEL)"
  elif "$ASR" -c "from huggingface_hub import try_to_load_from_cache as t; import sys; sys.exit(0 if t('mlx-community/whisper-large-v3-turbo','config.json') else 1)" 2>/dev/null; then ok "whisper model cached"
  elif (( ! CHECK )); then "$ASR" -c "from huggingface_hub import snapshot_download; snapshot_download('mlx-community/whisper-large-v3-turbo')" >/dev/null 2>&1 && ok "whisper model downloaded (~1.6 GB)" || bad "model download failed"
  else bad "whisper model not downloaded yet"; fi
fi

step "Python for fonts / images (fonttools, pillow, numpy)"
FT="$CACHE/ft-venv/bin/python"
if [[ -x "$FT" ]] && "$FT" -c "import fontTools, brotli, PIL, numpy" 2>/dev/null; then ok "ft-venv"
elif (( ! CHECK )); then /usr/bin/python3 -m venv "$CACHE/ft-venv" && "$CACHE/ft-venv/bin/pip" -q install fonttools brotli pillow numpy && ok "ft-venv installed" || bad "ft-venv install failed"
else bad "ft-venv missing"; fi

step "Fonts (Noto Sans SC / Noto Serif SC, SIL OFL, from @fontsource)"
fetch_font() {   # $1 package, $2 cache folder, $3.. weights
  local pkg=$1 dir="$FONTS/$2"; shift 2
  mkdir -p "$dir"
  for w in "$@"; do
    if ls "$dir"/$w-normal-*.woff2 >/dev/null 2>&1; then ok "$pkg $w"; continue; fi
    (( CHECK )) && { bad "$pkg $w not cached"; continue; }
    local n=0
    for i in $(seq 0 119); do
      curl -sf --max-time 30 -o "$dir/$w-normal-fs$i.woff2" "https://cdn.jsdelivr.net/npm/@fontsource/$pkg@5.3.1/files/$pkg-$i-$w-normal.woff2" && n=$((n+1)) || rm -f "$dir/$w-normal-fs$i.woff2"
    done
    (( n > 0 )) && ok "$pkg $w ($n files)" || bad "$pkg $w download failed"
  done
}
fetch_font noto-sans-sc noto-sans-sc 500 600 700 800 900
fetch_font noto-serif-sc noto-serif-sc 500 600 700 800 900   # v2.7: headlines, recap, labels

step "Chromium for source screenshots (Playwright)"
PWC="$(ls -d "$CACHE"/node/node_modules/playwright-core "$HOME"/.npm/_npx/*/node_modules/playwright-core 2>/dev/null | head -1)"
if [[ -n "$PWC" ]]; then ok "playwright-core"
elif (( ! CHECK )); then npm i -s --prefix "$CACHE/node" playwright-core@1.48.2 >/dev/null 2>&1 && ok "playwright-core installed" || bad "playwright-core install failed"
else bad "playwright-core missing"; fi
if ls -d "$HOME"/Library/Caches/ms-playwright/chromium-* >/dev/null 2>&1; then ok "Chromium"
elif (( ! CHECK )); then npx -y playwright@1.48.2 install chromium >/dev/null 2>&1 && ok "Chromium installed" || bad "Chromium install failed"
else bad "Chromium missing: npx playwright install chromium"; fi

step "Swift helpers (Vision face / OCR / person matte / subject lift)"
if (( ! CHECK )); then source "$SKILL/scripts/env.sh" >/dev/null 2>&1; fi
for t in face ocr ocrdump seg lift; do [[ -x "$CACHE/bin/$t" ]] && ok "$t" || bad "$t not compiled (source scripts/env.sh compiles them)"; done

step "HeyGen sign-in (music library; free)"
if npx -y hyperframes auth status 2>/dev/null | grep -qi "account"; then ok "signed in"
else print "  not signed in: run  NODE_USE_ENV_PROXY=1 npx hyperframes auth login --device  and approve in the browser"; fi

step "MiniMax key for optional concept art (art_assets.py)"
if [[ -n "${MINIMAX_API_KEY:-}" ]] || grep -q "^MINIMAX_API_KEY" "${MINIMAX_ENV_FILE:-$HOME/.config/minimax/api_key.env}" 2>/dev/null; then ok "key found"
else print "  no key (optional): set MINIMAX_API_KEY or MINIMAX_ENV_FILE to use art_assets.py; everything else works without it"; fi
if [[ -n "${OPENAI_API_KEY:-}" ]] || grep -q "^OPENAI_API_KEY" "${OPENAI_ENV_FILE:-$HOME/.config/openai/api_key.env}" 2>/dev/null; then ok "OpenAI image key"
else print "  no OpenAI key (optional): set OPENAI_API_KEY or OPENAI_ENV_FILE for hero subjects in art_assets.py (provider: openai)"; fi

print ""
(( MISSING == 0 )) && print -P "%F{green}All set.%f" || print -P "%F{yellow}$MISSING item(s) missing.%f Re-run without --check to install, or follow the hints above."
