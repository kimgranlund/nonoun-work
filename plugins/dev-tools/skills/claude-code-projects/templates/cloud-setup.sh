#!/usr/bin/env bash
# Prepare a Claude Code cloud session. Idempotent; safe to run locally.
# Keep only the sections the project needs. Every capability is probed by
# using it, and every failure prints the fix the user must make.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
log() { echo "[cloud-setup] $*"; }
FAILED=()
fail() { log "WARNING: $*"; FAILED+=("$*"); }

# System packages (the cloud VM runs setup as root on Ubuntu).
SUDO=""
[ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null && SUDO="sudo -n"
if command -v apt-get >/dev/null; then
  missing=()
  # command -v pdftotext >/dev/null || missing+=(poppler-utils)
  if [ ${#missing[@]} -gt 0 ]; then
    log "apt install ${missing[*]}"
    $SUDO apt-get update -qq && DEBIAN_FRONTEND=noninteractive $SUDO apt-get install -y -qq "${missing[@]}" \
      || fail "apt install failed: ${missing[*]}"
  fi
fi

# Python: the entry file names .venv/bin/python, so create it even for stdlib-only repos.
[ -x .venv/bin/python ] || { log "creating .venv"; python3 -m venv .venv || fail "python3 -m venv failed"; }
[ -f requirements.txt ] && { .venv/bin/python -m pip install -q -r requirements.txt || fail "pip install failed"; }

# Node: check each package the root package.json requires, not the node_modules folder.
# Prints the unresolved names. An ESM-only package without a CommonJS entry counts as
# resolved, and so does a linked workspace that is not built yet.
node_unresolved() {
  node -e '
    const fs = require("fs"), path = require("path");
    const read = f => JSON.parse(fs.readFileSync(f, "utf8"));
    const pkg = read("package.json"), optional = pkg.optionalDependencies || {};
    const names = Object.keys({ ...pkg.dependencies, ...pkg.devDependencies }).filter(n => !(n in optional));
    const bad = names.filter(name => {
      const dir = path.resolve("node_modules", name);
      try {
        const own = read(path.join(dir, "package.json"));
        if ((own.main || own.exports) && !fs.lstatSync(dir).isSymbolicLink()) require.resolve(own.exports ? name : dir);
        return false;
      } catch (e) { return e.code !== "ERR_PACKAGE_PATH_NOT_EXPORTED"; }
    });
    if (bad.length) { console.log(bad.join(" ")); process.exit(1); }
  ' 2>&1
}
if [ -f package.json ]; then
  if ! node_unresolved >/dev/null || [ ! -d node_modules ]; then
    log "npm ci"
    # --include=dev: devDependencies are checked too, even under NODE_ENV=production.
    if npm ci --silent --include=dev; then
      unresolved="$(node_unresolved)" || fail "still unresolved after npm ci: $unresolved; fix package.json and package-lock.json, then rerun this script"
    else
      unresolved="$(node_unresolved)"
      fail "npm ci failed (missing or stale package-lock.json, or registry not reachable?); fix it and rerun this script; unresolved: ${unresolved:-none}"
    fi
  fi
fi

# Playwright browser: probe a real launch; a preinstalled build may be the wrong version.
playwright_package() {  # the declared or installed package that provides the browser
  local name
  for name in playwright @playwright/test; do
    if [ -d "node_modules/$name" ] || node -e '
      const pkg = require("./package.json");
      process.exit(process.argv[1] in { ...pkg.dependencies, ...pkg.devDependencies } ? 0 : 1);
    ' "$name" 2>/dev/null; then echo "$name"; return; fi
  done
}
PLAYWRIGHT="$(playwright_package)"
if [ -n "$PLAYWRIGHT" ]; then
  browser_ok() { node -e 'require(process.argv[1]).chromium.launch().then(b => b.close())' "$PLAYWRIGHT" >/dev/null 2>&1; }
  if ! node -e 'require(process.argv[1])' "$PLAYWRIGHT" >/dev/null 2>&1; then
    # npx would download some other version here, so stop at the real cause.
    fail "Playwright is declared or installed but $PLAYWRIGHT does not load; run npm ci, then rerun this script"
  elif ! browser_ok; then
    log "playwright install chromium"
    if [ "$(id -u)" -eq 0 ]; then npx playwright install --with-deps chromium || true; else npx playwright install chromium || true; fi
    browser_ok || fail "Chromium cannot launch; allow cdn.playwright.dev and playwright.download.prss.microsoft.com in the environment's network access"
  fi
fi

# Git hooks do not travel with a clone.
[ -d .githooks ] && git config core.hooksPath .githooks

# Companion repository (e.g. private data), ignored by this repo.
# COMPANION_DIR=private; COMPANION_REPO=OWNER/REPO
# if [ ! -d "$COMPANION_DIR/.git" ]; then
#   log "cloning $COMPANION_REPO into $COMPANION_DIR/"
#   git clone -q "https://github.com/$COMPANION_REPO.git" "$COMPANION_DIR" \
#     || fail "could not clone $COMPANION_REPO; add it to the cloud environment's repositories"
# else
#   git -C "$COMPANION_DIR" pull -q --ff-only || fail "$COMPANION_DIR pull failed; resolve manually"
# fi

if [ ${#FAILED[@]} -gt 0 ]; then
  log "FAILED (${#FAILED[@]}):"; printf '  - %s\n' "${FAILED[@]}"; exit 1
fi
log "done"
