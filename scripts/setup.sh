#!/bin/zsh
# One-time setup for a new Mac. Safe to re-run: every step checks first and skips what is already there.
#   zsh scripts/setup.sh          # install missing tools
#   zsh scripts/setup.sh --check  # inspect installed tools without downloading dependencies
# Needs: macOS on Apple silicon, Node >= 22.19, npm and Xcode command line tools.
set -u
case "${1:-}" in
  "") CHECK=0 ;;
  --check) CHECK=1 ;;
  *) print -u2 "usage: zsh scripts/setup.sh [--check]"; exit 2 ;;
esac
SKILL="${0:A:h:h}"
CACHE="${THAE_CACHE:-$HOME/.cache/talking-head-autoedit}"
FONTS="$HOME/.cache/hyperframes/fonts"
ok()   { print -P "%F{green}✓%f $1"; }
bad()  { print -P "%F{red}✗%f $1"; MISSING=$((MISSING+1)); }
step() { print -P "\n%F{cyan}== $1%f"; }
MISSING=0
LOCAL_ENV="${THAE_LOCAL_ENV:-$HOME/.config/talking-head-autoedit/env.local.sh}"
[[ -f "$LOCAL_ENV" ]] && { source "$LOCAL_ENV"; print "using machine-local overrides: $LOCAL_ENV"; }
[[ -n "${FFBIN:-}" ]] && export PATH="$FFBIN:$PATH"
source "$SKILL/scripts/browser-paths.sh"
PYTHON_BIN="${THAE_PYTHON:-python3}"

step "System"
[[ "$(uname)" == Darwin ]] && ok "macOS $(sw_vers -productVersion)" || bad "macOS required (Vision face tracking, VideoToolbox encoding)"
[[ "$(uname -m)" == arm64 ]] && ok "Apple silicon" || bad "Apple silicon required for mlx-whisper transcription"
xcode-select -p >/dev/null 2>&1 && command -v swiftc >/dev/null && ok "swiftc (Xcode command line tools)" || { bad "swiftc missing"; (( CHECK )) || xcode-select --install; }

step "ffmpeg / Node / HyperFrames"
if command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null; then ok "ffmpeg $(ffmpeg -version | head -1 | awk '{print $3}')"
elif (( ! CHECK )) && command -v brew >/dev/null; then brew install ffmpeg && ok "ffmpeg installed"
else bad "ffmpeg missing: brew install ffmpeg"; fi
if command -v node >/dev/null && node -e 'const [m,n]=process.versions.node.split(".").map(Number); process.exit(m>22 || (m===22 && n>=19) ? 0 : 1)'; then
  ok "node $(node -v)"
else bad "Node >= 22.19 required: brew install node"; fi
hf=(npx -y hyperframes)
(( CHECK )) && hf=(npx --offline --yes=false -- hyperframes)
lookup=(node "$SKILL/scripts/skill-path.mjs")
if command -v npx >/dev/null && v=$("${hf[@]}" --version 2>/dev/null); then
  ok "hyperframes CLI $v"
  for s in hyperframes hyperframes-cli media-use; do
    if ! "${lookup[@]}" "$s/SKILL.md" >/dev/null 2>&1 && (( ! CHECK )); then
      "${hf[@]}" skills update "$s" || true
    fi
    "${lookup[@]}" "$s/SKILL.md" >/dev/null 2>&1 && ok "skill $s" || bad "missing $s: npx hyperframes skills update $s"
  done
  "${lookup[@]}" media-use/audio/assets/sfx/whoosh.mp3 >/dev/null 2>&1 && ok "sound effects" || bad "missing media-use sound effects"
  "${lookup[@]}" media-use/audio/scripts/carve.mjs hyperframes-audio/scripts/carve.mjs >/dev/null 2>&1 && ok "voiceover carve" || bad "missing voiceover carve tool"
else bad "npm / HyperFrames CLI missing: install Node and run setup.sh"; fi

step "Transcription (mlx-whisper large-v3-turbo)"
ASR="${ASR_PY:-$CACHE/asr-venv/bin/python}"
if [[ -x "$ASR" ]] && "$ASR" -c "import mlx_whisper" 2>/dev/null; then ok "mlx-whisper venv"
elif [[ -n "${ASR_PY:-}" ]]; then bad "ASR_PY must point to Python with mlx_whisper"
elif (( ! CHECK )); then "$PYTHON_BIN" -m venv "$CACHE/asr-venv" && "$CACHE/asr-venv/bin/pip" -q install mlx-whisper && ok "mlx-whisper installed" || bad "mlx-whisper install failed"
else bad "mlx-whisper missing"; fi
if [[ -x "$ASR" ]]; then
  model="${WHISPER_MODEL:-mlx-community/whisper-large-v3-turbo}"
  if "$ASR" - "$model" <<'PYMODEL'
from pathlib import Path
import sys
from huggingface_hub import try_to_load_from_cache
target = sys.argv[1]
folder = Path(target)
def available(name):
    if folder.is_dir():
        path = folder / name
    else:
        try:
            cached = try_to_load_from_cache(target, name)
        except ValueError:
            return False
        if not isinstance(cached, str):
            return False
        path = Path(cached)
    return path.is_file() and path.stat().st_size > 0
sys.exit(0 if available("config.json") and any(available(w) for w in ("weights.safetensors", "weights.npz")) else 1)
PYMODEL
  then ok "whisper model ready ($model)"
  elif (( ! CHECK )) && [[ "$model" != /* && ! -d "$model" ]]; then
    "$ASR" -c 'import sys; from huggingface_hub import snapshot_download; snapshot_download(sys.argv[1])' "$model" && ok "whisper model downloaded" || bad "model download failed"
  else bad "whisper model missing config or weights: $model"; fi
fi

step "Python for fonts / images (fonttools, pillow, numpy)"
FT="${FT_PY:-$CACHE/ft-venv/bin/python}"
if [[ -x "$FT" ]] && "$FT" -c "import fontTools, brotli, PIL, numpy" 2>/dev/null; then ok "ft-venv"
elif [[ -n "${FT_PY:-}" ]]; then bad "FT_PY must point to Python with fontTools, brotli, PIL and numpy"
elif (( ! CHECK )); then "$PYTHON_BIN" -m venv "$CACHE/ft-venv" && "$CACHE/ft-venv/bin/pip" -q install fonttools brotli pillow numpy && ok "ft-venv installed" || bad "ft-venv install failed"
else bad "ft-venv missing"; fi

step "Fonts (Noto Sans SC / Noto Serif SC, SIL OFL, from @fontsource)"
fetch_font() {   # $1 package, $2 cache folder, $3.. weights
  local pkg=$1 dir="$FONTS/$2"; shift 2
  (( CHECK )) || mkdir -p "$dir"
  for w in "$@"; do
    local files=("$dir"/$w-normal-*.woff2(N.))
    if (( ${#files} )); then ok "$pkg $w"; continue; fi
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
if [[ -f "${PW_CORE:-}/package.json" && -n "${PW_CORE:-}" ]]; then ok "playwright-core"
elif (( ! CHECK )); then npm i -s --prefix "$CACHE/node" playwright-core@1.48.2 >/dev/null 2>&1 && ok "playwright-core installed" || bad "playwright-core install failed"
else bad "playwright-core missing"; fi
if [[ -x "${PW_CHROME:-}" ]]; then ok "Chromium / Chrome"
elif (( ! CHECK )); then npx -y playwright@1.48.2 install chromium >/dev/null 2>&1 && ok "Chromium installed" || bad "Chromium install failed"
else bad "Chromium missing: npx playwright install chromium"; fi

step "Swift helpers (Vision face / OCR / person matte / subject lift)"
if (( ! CHECK )); then source "$SKILL/scripts/env.sh" >/dev/null 2>&1; fi
for t in face ocr ocrdump seg lift; do [[ -x "$CACHE/bin/$t" ]] && ok "$t" || bad "$t not compiled (source scripts/env.sh compiles them)"; done

step "HeyGen sign-in (music library; free)"
if (( CHECK )); then print "  optional: npx hyperframes auth status"
elif npx -y hyperframes auth status 2>/dev/null | grep -qi "account"; then ok "signed in"
else print "  not signed in: run  NODE_USE_ENV_PROXY=1 npx hyperframes auth login --device  and approve in the browser"; fi

step "MiniMax key for optional concept art (art_assets.py)"
if [[ -n "${MINIMAX_API_KEY:-}" ]] || grep -q "^MINIMAX_API_KEY" "${MINIMAX_ENV_FILE:-$HOME/.config/minimax/api_key.env}" 2>/dev/null; then ok "key found"
else print "  no key (optional): set MINIMAX_API_KEY or MINIMAX_ENV_FILE to use art_assets.py; everything else works without it"; fi
if [[ -n "${OPENAI_API_KEY:-}" ]] || grep -q "^OPENAI_API_KEY" "${OPENAI_ENV_FILE:-$HOME/.config/openai/api_key.env}" 2>/dev/null; then ok "OpenAI image key"
else print "  no OpenAI key (optional): set OPENAI_API_KEY or OPENAI_ENV_FILE for hero subjects in art_assets.py (provider: openai)"; fi

print ""
if (( MISSING )); then
  print -P "%F{yellow}$MISSING item(s) missing.%f Run setup.sh or follow the hints above."
  exit 1
fi
print -P "%F{green}All set.%f"
