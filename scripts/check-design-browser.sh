#!/usr/bin/env bash
# The design browser gate (T-1043): runs the design skills' Playwright checks that scripts/check-design.sh lists
# under SKIPS, as plugins/design/AGENTS.md › Checks describes. check-design.sh stays Playwright-free; this script
# needs a scratch Playwright project made outside the repository:
#   mkdir <scratch> && cd <scratch> && npm init -y && npm i playwright && npx playwright install chromium firefox webkit
#
# Usage: scripts/check-design-browser.sh <scratch> [--skills <dir>]
#   <scratch>          a folder with node_modules/playwright-core and its Chromium, Firefox and WebKit browsers
#   --skills <dir>     run the checks in a copy of plugins/design/skills (a scratch tree for a negative control)
# Runs, one after another:
#   explore-variants: node scripts/check.mjs <scratch>          (Chromium and WebKit)
#   fill-worksheet:   node scripts/check.mjs <scratch>          (Chromium and WebKit)
#   wireframe-review: node scripts/check-review-patterns.mjs <scratch> <engine>, once each in chromium, firefox, webkit
#   ui-kit-inspector: examples/test.mjs against examples/demo.html, the inspector-panel folder served on a free port
# Prints one line per check: "ok   <skill>: <command> (<s>s)" or "FAIL <skill>: ..." with the log tail.
# Exits 2 on bad usage (no scratch, or a scratch without Playwright), 1 when a check fails, else 0.
set -u

usage() { echo "usage: check-design-browser.sh <scratch-playwright-project> [--skills <dir>]" >&2; exit 2; }
repo="$(cd "$(dirname "$0")/.." && pwd)"
skills="$repo/plugins/design/skills"
scratch=""
while [ $# -gt 0 ]; do
  case $1 in
    --skills) [ -n "${2:-}" ] || usage; skills=$(cd "$2" && pwd) || usage; shift ;;
    -*) usage ;;
    *) [ -z "$scratch" ] || usage; scratch=$1 ;;
  esac
  shift
done
[ -n "$scratch" ] || usage
scratch=$(cd "$scratch" 2>/dev/null && pwd) || usage
pwcore="$scratch/node_modules/playwright-core/index.mjs"
[ -f "$pwcore" ] || { echo "check-design-browser.sh: no Playwright in $scratch (node_modules/playwright-core/index.mjs)" >&2; usage; }

logs=$(mktemp -d "${TMPDIR:-/tmp}/check-design-browser.XXXXXX")
server=""
cleanup() { [ -z "$server" ] || kill "$server" 2>/dev/null; rm -rf "$logs"; }
trap cleanup EXIT

start=$(date +%s)
n=0; failed=0
# report <rc> <secs> <where> <command> <log>
report() {
  n=$((n + 1))
  if [ "$1" = 0 ]; then
    echo "ok   $3: $4 (${2}s)"
  else
    echo "FAIL $3: $4 (exit $1, ${2}s)"
    { grep -E '^ *(FAIL|BAD|not ok)|Error' "$5" || tail -n 15 "$5"; } | head -n 15 | sed 's/^/     | /'
    failed=$((failed + 1))
  fi
}

for skill in explore-variants fill-worksheet; do
  t=$(date +%s)
  (cd "$skills/$skill" && exec node scripts/check.mjs "$scratch") >"$logs/$skill.log" 2>&1
  report $? $(( $(date +%s) - t )) "$skill" "node scripts/check.mjs <scratch>" "$logs/$skill.log"
done

# The four review-pattern families, rendered with the same page and asserts as the design gate's Chrome mode.
for engine in chromium firefox webkit; do
  t=$(date +%s)
  (cd "$skills/wireframe-review" && exec node scripts/check-review-patterns.mjs "$scratch" "$engine") >"$logs/review-$engine.log" 2>&1
  report $? $(( $(date +%s) - t )) "wireframe-review" "node scripts/check-review-patterns.mjs <scratch> $engine" "$logs/review-$engine.log"
done

# The inspector panel test loads demo.html over http from the inspector-panel folder itself.
panel="$skills/ui-kit-inspector/examples/inspector-panel"
where="ui-kit-inspector/examples/inspector-panel"
cmd="node examples/test.mjs http://127.0.0.1:<port>/examples/demo.html"
t=$(date +%s)
port=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')
python3 -m http.server "$port" --bind 127.0.0.1 --directory "$panel" >"$logs/server.log" 2>&1 &
server=$!
up=""
for _ in $(seq 1 50); do
  curl -fsS -o /dev/null "http://127.0.0.1:$port/examples/demo.html" 2>/dev/null && { up=1; break; }
  python3 -c 'import time; time.sleep(0.1)'
done
if [ -z "$up" ]; then
  echo "the http server on port $port did not answer" >"$logs/inspector.log"; cat "$logs/server.log" >>"$logs/inspector.log"
  report 1 $(( $(date +%s) - t )) "$where" "$cmd" "$logs/inspector.log"
else
  (cd "$panel" && PLAYWRIGHT_MODULE="$pwcore" exec node examples/test.mjs "http://127.0.0.1:$port/examples/demo.html" "$logs/inspector-out") >"$logs/inspector.log" 2>&1
  report $? $(( $(date +%s) - t )) "$where" "$cmd" "$logs/inspector.log"
fi
kill "$server" 2>/dev/null; wait "$server" 2>/dev/null; server=""

echo "design browser gate: $n checks, $failed failed, $(( $(date +%s) - start ))s"
[ "$failed" = 0 ]
