#!/usr/bin/env bash
# The design browser gate (T-1043, T-1047, T-1050): runs the design skills' Playwright checks that scripts/check-design.sh
# lists under SKIPS, as plugins/design/AGENTS.md › Checks describes. check-design.sh stays Playwright-free; this script
# needs a scratch Playwright project made outside the repository:
#   mkdir <scratch> && cd <scratch> && npm init -y && npm i playwright && npx playwright install chromium firefox webkit
#
# Usage: scripts/check-design-browser.sh <scratch> [--skills <dir>]
#   <scratch>          a folder with node_modules/playwright and playwright-core and their Chromium, Firefox and WebKit
#   --skills <dir>     run the checks in a copy of plugins/design/skills (a scratch tree for a negative control)
# Runs, one after another:
#   explore-variants: node scripts/check.mjs <scratch>          (Chromium and WebKit)
#   fill-worksheet:   node scripts/check.mjs <scratch>          (Chromium and WebKit)
#   wireframe-review: node scripts/check-review-patterns.mjs <scratch> <engine>, once each in chromium, firefox, webkit
#   wireframe-review: node scripts/<check> <playwright> <out> for each check in WR_RUN (no per-artifact input)
#   ui-kit-inspector: examples/test.mjs against inspector-panel/examples/demo.html, and scripts/check-jig.mjs against
#                     minimal-system-jig/jig.html (the example that is a jig), the examples folder served on a free port;
#                     scripts/check-token-inventory.mjs against token-reference/index.html on that port, and --fixtures
# Prints one line per check: "ok   <skill>: <command> (<s>s)" or "FAIL <skill>: ..." with the log tail, and one
# "left out" line with its reason for each wireframe-review Playwright check in WR_LEFT_OUT. A wireframe-review
# scripts/check-*.mjs that loads Playwright and is in neither list prints a FAIL line.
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
pwpkg="$scratch/node_modules/playwright"
[ -f "$pwcore" ] && [ -f "$pwpkg/package.json" ] || { echo "check-design-browser.sh: no Playwright in $scratch (node_modules/playwright and playwright-core)" >&2; usage; }

logs=$(mktemp -d "${TMPDIR:-/tmp}/check-design-browser.XXXXXX")
server=""
cleanup() { [ -z "$server" ] || kill "$server" 2>/dev/null; chmod -R u+w "$logs" 2>/dev/null; rm -rf "$logs"; }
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

# The wireframe-review checks that need no per-artifact input: their only arguments are a Playwright path and an
# output dir (a new folder in the logs dir; the ones that take only the Playwright path ignore it). TMPDIR keeps the
# temp folders some of them make inside the logs dir.
WR_RUN='check-acceptance.mjs
check-authoring-starter.mjs
check-composition-specimens.mjs
check-compound-save.mjs
check-control-boundary-contrast.mjs
check-declarations.mjs
check-delivery-integration.mjs
check-delivery-remediation.mjs
check-extended-controller.mjs
check-focus-replacement.mjs
check-generation-pipeline.mjs
check-native-patterns.mjs
check-preventive-lint.mjs
check-product-foundation.mjs
check-proposal-count.mjs
check-select-contract.mjs
check-shell-fallback.mjs
check-shell.mjs
check-style-contract.mjs
check-transfer-drift.mjs
check-workflow-controller.mjs'
# Each wireframe-review check that loads Playwright and is not run here, as "<file>|<reason>".
WR_LEFT_OUT='check-blank-frame-regression.mjs|needs two built sheet folders (OLD NEW PLAYWRIGHT REPORT)
check-choice-context-parity.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT REPORT)
check-color-popovers.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT)
check-component-catalog.mjs|needs a built and a baseline sheets folder (NEW BASELINE PLAYWRIGHT REPORT)
check-component-review-routing.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT REPORT)
check-component-static-fallback.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT REPORT)
check-composition-source.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT REPORT)
check-demo-suite.mjs|needs a built demo suite folder (SUITE PLAYWRIGHT)
check-demonstration-guidance.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT REPORT)
check-extended-generated.mjs|needs a generated artifact folder (GENERATED PLAYWRIGHT REPORT)
check-gaps-delivery.mjs|needs an output folder and a work register (OUTPUT REGISTER PLAYWRIGHT REPORT)
check-generation-history.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT REPORT)
check-index-source-chain.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT REPORT)
check-page-rhythm.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT)
check-runtime-startup.mjs|needs a manifest and its artifact (MANIFEST HTML PLAYWRIGHT REPORT)
check-semantic-colors.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT REPORT)
check-sheet-fallback.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT REPORT)
check-sheet-link-switch.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT REPORT)
check-sheets.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT)
check-staged-focus.mjs|needs a generated artifact folder (GENERATED PLAYWRIGHT REPORT)
check-static-select.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT)
check-token-rhythm.mjs|needs a built sheets folder (SHEETS PLAYWRIGHT REPORT)
check-workflow-generated.mjs|needs a generated artifact folder (GENERATED PLAYWRIGHT REPORT)'

wrdir="$skills/wireframe-review"
for f in $WR_RUN; do
  t=$(date +%s); name=${f%.mjs}
  mkdir -p "$logs/tmp-$name"
  (cd "$wrdir" && TMPDIR="$logs/tmp-$name" exec node "scripts/$f" "$pwpkg" "$logs/out-$name") >"$logs/$name.log" 2>&1
  report $? $(( $(date +%s) - t )) "wireframe-review" "node scripts/$f <playwright> <out>" "$logs/$name.log"
done
while IFS='|' read -r f reason; do
  if [ -f "$wrdir/scripts/$f" ]; then
    echo "left out wireframe-review: $f: $reason"
  else
    echo "FAIL wireframe-review: $f is in WR_LEFT_OUT but not in scripts/; drop it from the list"; failed=$((failed + 1))
  fi
done <<LIST
$WR_LEFT_OUT
LIST
# A check script that loads Playwright (names it, requires a module path, or launches a browser) is run or left out.
for p in "$wrdir"/scripts/check-*.mjs; do
  f=$(basename "$p")
  grep -qiE 'playwright|createRequire\(import\.meta\.url\)\(|\.launch\(' "$p" || continue
  [ "$f" = check-review-patterns.mjs ] && continue
  printf '%s\n' "$WR_RUN" | grep -qxF "$f" && continue
  printf '%s\n' "$WR_LEFT_OUT" | cut -d'|' -f1 | grep -qxF "$f" && continue
  echo "FAIL wireframe-review: $f loads Playwright but is neither run nor left out; add it to WR_RUN or WR_LEFT_OUT in scripts/check-design-browser.sh"
  failed=$((failed + 1))
done

# The inspector panel test loads demo.html, the jig check jig.html and the token inventory check token-reference/index.html,
# over http from the examples folder. check-jig.mjs and check-token-inventory.mjs load Playwright from the folder they run
# in, so they run in the scratch project; the token fixtures run from temporary copies as files.
examples="$skills/ui-kit-inspector/examples"
t=$(date +%s)
port=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')
python3 -m http.server "$port" --bind 127.0.0.1 --directory "$examples" >"$logs/server.log" 2>&1 &
server=$!
base="http://127.0.0.1:$port"
up=""
for _ in $(seq 1 50); do
  curl -fsS -o /dev/null "$base/inspector-panel/examples/demo.html" 2>/dev/null && { up=1; break; }
  python3 -c 'import time; time.sleep(0.1)'
done
if [ -z "$up" ]; then
  echo "the http server on port $port did not answer" >"$logs/inspector.log"; cat "$logs/server.log" >>"$logs/inspector.log"
  report 1 $(( $(date +%s) - t )) "ui-kit-inspector/examples" "python3 -m http.server <port>" "$logs/inspector.log"
else
  (cd "$examples/inspector-panel" && PLAYWRIGHT_MODULE="$pwcore" exec node examples/test.mjs "$base/inspector-panel/examples/demo.html" "$logs/inspector-out") >"$logs/inspector.log" 2>&1
  report $? $(( $(date +%s) - t )) "ui-kit-inspector/examples/inspector-panel" "node examples/test.mjs http://127.0.0.1:<port>/inspector-panel/examples/demo.html" "$logs/inspector.log"
  t=$(date +%s)
  (cd "$scratch" && exec node "$skills/ui-kit-inspector/scripts/check-jig.mjs" "$base/minimal-system-jig/jig.html") >"$logs/jig.log" 2>&1
  report $? $(( $(date +%s) - t )) "ui-kit-inspector" "node scripts/check-jig.mjs http://127.0.0.1:<port>/minimal-system-jig/jig.html (in <scratch>)" "$logs/jig.log"
  t=$(date +%s)
  (cd "$scratch" && exec node "$skills/ui-kit-inspector/scripts/check-token-inventory.mjs" "$base/token-reference/index.html") >"$logs/tokens.log" 2>&1
  report $? $(( $(date +%s) - t )) "ui-kit-inspector" "node scripts/check-token-inventory.mjs http://127.0.0.1:<port>/token-reference/index.html (in <scratch>)" "$logs/tokens.log"
  t=$(date +%s)
  (cd "$scratch" && exec node "$skills/ui-kit-inspector/scripts/check-token-inventory.mjs" --fixtures) >"$logs/token-fixtures.log" 2>&1
  report $? $(( $(date +%s) - t )) "ui-kit-inspector" "node scripts/check-token-inventory.mjs --fixtures (in <scratch>)" "$logs/token-fixtures.log"
fi
kill "$server" 2>/dev/null; wait "$server" 2>/dev/null; server=""

echo "design browser gate: $n checks, $failed failed, $(( $(date +%s) - start ))s"
[ "$failed" = 0 ]
