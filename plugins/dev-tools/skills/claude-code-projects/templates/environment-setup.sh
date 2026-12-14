#!/bin/bash
# Paste into the cloud environment's setup script (Claude Code: the environment's
# settings). Runs as root on Ubuntu 24.04 before the session, within 5 minutes,
# with no environment variables yet; the result is cached for about two days.
# It is the only setup that runs in project threads and multi-repo sessions.
# Keep it independent of the repository: the docs do not say whether the repo is
# cloned yet when it runs. Project setup (venv, npm ci, companion clone) stays in
# the repository's scripts/cloud-setup.sh.
set -x
apt-get update -qq || true
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
  poppler-utils \
  || true
# Pinned browser for Playwright: match the version in the repo's package.json.
# npx -y playwright@X.Y.Z install --with-deps chromium || true
