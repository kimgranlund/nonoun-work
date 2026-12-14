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

# Node
if [ -f package.json ]; then
  [ -d node_modules ] || { log "npm ci"; npm ci --silent || fail "npm ci failed (missing or stale package-lock.json?)"; }
fi

# Playwright browser: probe a real launch; a preinstalled build may be the wrong version.
if [ -d node_modules/playwright ]; then
  browser_ok() { node -e "require('playwright').chromium.launch().then(b => b.close())" >/dev/null 2>&1; }
  browser_ok || {
    log "playwright install chromium"
    if [ "$(id -u)" -eq 0 ]; then npx playwright install --with-deps chromium || true; else npx playwright install chromium || true; fi
    browser_ok || fail "Chromium cannot launch; allow cdn.playwright.dev and playwright.download.prss.microsoft.com in the environment's network access"
  }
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
