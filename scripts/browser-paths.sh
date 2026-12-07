# Sourced by setup.sh and env.sh after loading machine-local overrides.
if [[ -z "${PW_CORE:-}" ]]; then
  _thae_modules=("$CACHE"/node/node_modules/playwright-core(N/) "${npm_config_cache:-$HOME/.npm}"/_npx/*/node_modules/playwright-core(N/))
  PW_CORE="${_thae_modules[1]:-}"
fi
if [[ -z "${PW_CHROME:-}" ]]; then
  _thae_browsers=("${PLAYWRIGHT_BROWSERS_PATH:-$HOME/Library/Caches/ms-playwright}"/chromium-*/chrome-mac*/*.app/Contents/MacOS/*(N*nOn))
  PW_CHROME="${_thae_browsers[1]:-}"
  if [[ -z "$PW_CHROME" && -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]]; then
    PW_CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
  fi
fi
export PW_CORE PW_CHROME
unset _thae_modules _thae_browsers
