#!/usr/bin/env bash
# The design browser gate (T-1043, T-1047, T-1050, T-1136): runs the design skills' Playwright checks that
# scripts/check-design.sh lists under SKIPS, as plugins/design/AGENTS.md › Checks describes. check-design.sh stays
# Playwright-free; this script needs a scratch Playwright project made outside the repository:
#   mkdir <scratch> && cd <scratch> && npm init -y && npm i playwright && npx playwright install chromium firefox webkit
#
# Usage: scripts/check-design-browser.sh <scratch> [--skills <dir>]
#        scripts/check-design-browser.sh <scratch> --results <dir> [--only <ids>] [--window <secs>] [--skills <dir>]
#        scripts/check-design-browser.sh <scratch> --results <dir> --summary [--skills <dir>]
#        scripts/check-design-browser.sh --list [--skills <dir>]
#   <scratch>          a folder with node_modules/playwright and playwright-core and their Chromium, Firefox and WebKit
#   --skills <dir>     run the checks in a copy of plugins/design/skills (a scratch tree for a negative control)
#   --jobs <n>        run up to 1 (default), 2 or 3 checks at once. See runs_alone for exceptions.
#   --list             print the check inventory, "<id><TAB><where>: <command>" in run order, then the "left out" lines
#   --list-readers     show each repository browser check and the skills named by its script
#   --results <dir>    record each finished check in <dir> (outside the checkout) so several calls make one run
#   --changed-skills <names>  landing only: one skill per line, ignoring skills without browser checks
#   --only <ids>       run only these comma-separated check ids, groups (a skill name: every id under it) or
#                      "pending" (each id with no passing record in --results for the current inputs)
#   --window <secs>    the caller's foreground limit in seconds (4 or more), counted from the script's start: stop
#                      a running check a margin before it (15 s, or a quarter of a window under 60 s) and start no
#                      check in the margin before that. A check stopped while it ran first in the call is
#                      "over-limit" (a failure: it alone exceeds the window); one stopped after others is
#                      "interrupted" (the call ran out; the next call reruns it)
#   --reuse <dir>      seed a new run with matching passes from this earlier results directory
#   --fresh            use no earlier passes (every fifth release)
#   --summary          check --results: exactly one passing record per inventory id for this run and these inputs,
#                      and the inventory audit; prints each id's state, the outstanding ids and a retry command
# The ids, from the registrations below: explore-variants/check, fill-worksheet/check, ship-digest/check, ship-digest/day,
# wireframe-review/review-patterns:<engine>, wireframe-review/<check> for each check in WR_RUN,
# ui-kit-inspector/inspector-panel, ui-kit-inspector/check-jig, ui-kit-inspector/check-token-inventory and
# ui-kit-inspector/check-token-inventory:fixtures, then the single-skill browser checks (T-1240):
# ui-interaction-dev/check-inputs, ui-iconographer/check-type-specimen, ui-anatomy/check-rules, ui-anatomy/check-records, ui-content/check-examples-browser, ui-geometry/check-fit-browser, ui-geometry/check-conditions-browser,
# ui-frameworks/verify-kit:<geometry|shadow|sheet>, ui-frameworks/probe-hosts, ui-frameworks/check-structure, ui-materials/check-paint,
# component-variants/check-build, ui-design-system/drift-probe:<engine>, ui-design-system/press-probe,
# ui-kit-inspector/check-jig:<round-trip|view|effects>, ui-colors/browser-modes, ui-docs-site/test and creative-team/workflow:<engine>. The full run, --list, --only and --summary read the same inventory.
# The checks, one after another:
#   explore-variants: node scripts/check.mjs <scratch>          (Chromium and WebKit)
#   ship-digest: node scripts/check.mjs <scratch>               (Chromium and WebKit)
#   fill-worksheet:   node scripts/check.mjs <scratch>          (Chromium and WebKit)
#   wireframe-review: node scripts/check-review-patterns.mjs <scratch> <engine>, once each in chromium, firefox, webkit
#   wireframe-review: node scripts/<check> <playwright> <out> for each check in WR_RUN (no per-artifact input)
#   ui-kit-inspector: examples/test.mjs against inspector-panel/examples/demo.html, and scripts/check-jig.mjs against
#                     minimal-system-jig/jig.html (the example that is a jig), the examples folder served on a free port
#                     (only when one of these is selected); scripts/check-token-inventory.mjs against
#                     token-reference/index.html on that port, and --fixtures; check-jig.mjs --fixtures <group>
#   the others:       the command --list prints, in Chromium. Each script takes Playwright its own way (an argument, a
#                     flag, PW or the folder it runs in); launch() passes <scratch> in that way
# Prints one line per check: "ok   <skill>: <command> (<s>s) [<id>]" or "FAIL <skill>: ..." with the log tail, and one
# "left out" line with its reason for each wireframe-review Playwright check in WR_LEFT_OUT. A wireframe-review
# scripts/check-*.mjs that loads Playwright and is in neither list prints a FAIL line. With --results, --only or
# --window it also prints "start <id>" before each check, and "stop" for a check stopped at the window.
# Exits 2 on bad usage (no scratch, or a scratch without Playwright), 1 when a check fails, 3 when --window left
# selected checks to run (none failed), else 0. --summary exits 0 only for a complete run, else 1.
set -u

usage() {
  echo "usage: check-design-browser.sh <scratch-playwright-project> [--jobs 1|2|3] [--skills <dir>] [--changed-skills <names>] [--results <dir> [--reuse <dir> | --fresh] [--summary | --only <ids>] [--window <secs>]] | --list [--skills <dir>]" >&2
  exit 2
}
die() { echo "check-design-browser.sh: $*" >&2; exit 2; }
repo="$(cd "$(dirname "$0")/.." && pwd)"
self="$repo/scripts/$(basename "$0")"
# The one check that reads several skills lives in scripts/, not in a skill; the stub test names its own.
workflow="${DESIGN_WORKFLOW_CHECK:-$repo/scripts/check-creative-workflow.mjs}"
day=plugins/sdlc/scripts/fixtures/digest-2026-12-19.json
skills="$repo/plugins/design/skills"
jobs=1
direct_skills="" changed_skills="" scratch="" results="" only="" window="" list="" summary="" reuse="" fresh=""
while [ $# -gt 0 ]; do
  case $1 in
    --jobs) case ${2:-} in 1|2|3) jobs=$2; shift ;; *) usage ;; esac ;;
    --skills) [ -n "${2:-}" ] || usage; skills=$(cd "$2" && pwd) || usage; shift ;;
    --results) [ -n "${2:-}" ] || usage; results=$2; shift ;;
    --reuse) [ -n "${2:-}" ] || usage; reuse=$2; shift ;;
    --fresh) fresh=1 ;;
    --direct-skills) [ -n "${2:-}" ] || usage; direct_skills=$2; shift ;;
    --changed-skills) [ -n "${2:-}" ] || usage; changed_skills=$2; shift ;;
    --only) [ -n "${2:-}" ] || usage; only=$2; shift ;;
    --window) case ${2:-} in '' | *[!0-9]*) usage ;; esac; [ "$2" -ge 4 ] || usage; window=$2; shift ;;
    --list) list=1 ;;
    --list-readers) list=readers ;;
    --summary) summary=1 ;;
    -*) usage ;;
    *) [ -z "$scratch" ] || usage; scratch=$1 ;;
  esac
  shift
done
[ -z "$changed_skills" ] || [ -z "$list$summary$results$only$window" ] || usage
[ "$jobs" = 1 ] || [ -z "$list$summary" ] || usage
if [ -n "$reuse$fresh" ]; then
  [ -n "$results" ] && [ -z "$list$summary" ] || usage
  [ -z "$fresh" ] || reuse=""  # a full run overrides any prior results directory
  [ -z "$only" ] || [ "$only" = pending ] || usage
  [ -z "$reuse" ] || only=pending
fi
if [ -n "$list" ]; then
  [ -z "$results$only$window$summary" ] || usage
else
  [ -n "$scratch" ] || usage
  [ -z "$summary" ] || { [ -n "$results" ] && [ -z "$only$window" ]; } || usage
  scratch=$(cd "$scratch" 2>/dev/null && pwd) || usage
  pwcore="$scratch/node_modules/playwright-core/index.mjs"
  pwpkg="$scratch/node_modules/playwright"
  [ -f "$pwcore" ] && [ -f "$pwpkg/package.json" ] || { echo "check-design-browser.sh: no Playwright in $scratch (node_modules/playwright and playwright-core)" >&2; usage; }
fi

# The wireframe-review checks that need no per-artifact input: their only arguments are a Playwright path and an
# output dir (a new folder in the call's temp dir; the ones that take only the Playwright path ignore it). TMPDIR
# keeps the temp folders some of them make inside that temp dir.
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
examples="$skills/ui-kit-inspector/examples"

# The one ordered inventory: "<id>|<where>|<command shown>" per registered check. The full run, --list, --only and
# --summary all read it; launch() below runs an id.
inventory() {
  local s e f
  for s in explore-variants fill-worksheet ship-digest; do echo "$s/check|$s|node scripts/check.mjs <scratch>"; done
  echo "ship-digest/day|ship-digest|node scripts/check.mjs --fixture-only --input <repo>/$day <scratch>"
  # The four review-pattern families, rendered with the same page and asserts as the design gate's Chrome mode.
  for e in chromium firefox webkit; do
    echo "wireframe-review/review-patterns:$e|wireframe-review|node scripts/check-review-patterns.mjs <scratch> $e"
  done
  for f in $WR_RUN; do echo "wireframe-review/${f%.mjs}|wireframe-review|node scripts/$f <playwright> <out>"; done
  echo "ui-kit-inspector/inspector-panel|ui-kit-inspector/examples/inspector-panel|node examples/test.mjs http://127.0.0.1:<port>/inspector-panel/examples/demo.html"
  echo "ui-kit-inspector/check-jig|ui-kit-inspector|node scripts/check-jig.mjs http://127.0.0.1:<port>/minimal-system-jig/jig.html (in <scratch>)"
  echo "ui-kit-inspector/check-token-inventory|ui-kit-inspector|node scripts/check-token-inventory.mjs http://127.0.0.1:<port>/token-reference/index.html (in <scratch>)"
  echo "ui-kit-inspector/check-token-inventory:fixtures|ui-kit-inspector|node scripts/check-token-inventory.mjs --fixtures (in <scratch>)"
  echo "ui-interaction-dev/check-inputs|ui-interaction-dev|node scripts/check-inputs.mjs <scratch>"
  echo "ui-iconographer/check-type-specimen|ui-iconographer|node scripts/check-type-specimen.mjs <scratch>"
  echo "ui-anatomy/check-rules|ui-anatomy|node scripts/check-rules.mjs <scratch>"
  echo "ui-anatomy/check-records|ui-anatomy|node scripts/check-records.mjs <scratch>"
  echo "ui-content/check-examples-browser|ui-content|node scripts/check-examples-browser.mjs <scratch>"
  echo "ui-geometry/check-fit-browser|ui-geometry|node scripts/check-fit-browser.mjs --playwright <scratch>"
  echo "ui-geometry/check-conditions-browser|ui-geometry|node scripts/check-conditions-browser.mjs --playwright <scratch>"
  # verify-kit.py and check-jig.mjs --fixtures take one case a run; verify-kit.py icons needs no browser (check-design.sh).
  for e in geometry shadow sheet; do echo "ui-frameworks/verify-kit:$e|ui-frameworks|PW=<scratch> python3 scripts/verify-kit.py $e"; done
  echo "ui-frameworks/probe-hosts|ui-frameworks|node scripts/probe-hosts.mjs <scratch>"
  echo "ui-frameworks/check-structure|ui-frameworks|node scripts/check-structure.mjs <scratch>"
  echo "ui-materials/check-paint|ui-materials|node scripts/check-paint.mjs <scratch>"
  echo "component-variants/check-build|component-variants|node scripts/check-build.mjs <scratch>"
  for e in round-trip view effects; do echo "ui-kit-inspector/check-jig:$e|ui-kit-inspector|node scripts/check-jig.mjs --fixtures $e (in <scratch>)"; done
  for e in chromium firefox webkit; do echo "ui-colors/seeded:$e|ui-colors|node scripts/check.mjs --browser-seeded <scratch> $e"; done
  echo "ui-colors/browser-modes|ui-colors|node scripts/check.mjs --browser-modes <scratch>"
  for e in chromium firefox webkit; do echo "ui-design-system/drift-probe:$e|ui-design-system|node scripts/drift-probe.mjs <scratch> $e"; done
  echo "ui-design-system/press-probe|ui-design-system|node scripts/press-probe.mjs <scratch> chromium"
  echo "ui-docs-site/test|ui-docs-site|node scripts/test.mjs (in <scratch>)"
  for e in chromium firefox webkit; do echo "creative-team/workflow:$e|the repository root|node scripts/check-creative-workflow.mjs <scratch> <skills> $e"; done
}
inv=$(inventory)
all_ids=$(printf '%s\n' "$inv" | cut -d'|' -f1)

# The inventory owns the commands. Only inspect source text, never execute it.
# Select exact ids, since another check in the same group need not read the skill.
root_readers() {
  python3 - "$repo" "$skills" "$workflow" "$inv" "$1" <<'PY'
from pathlib import Path
import re, sys

repo, skills, workflow = map(Path, sys.argv[1:4])
changed = set(sys.argv[5].splitlines())
def reads(text, name, entries):
    top = '|'.join(map(re.escape, entries))
    if not top:
        return False
    pattern = rf"""(?<![\w-]){re.escape(name)}(?:/|['"`]\s*,\s*['"`])(?:{top})(?![\w.-])"""
    return bool(re.search(pattern, text))

def select(rows, files, changed, report, explain=True):
    for row in rows:
        ident, folder, command = row.split('|',2)
        if folder != 'the repository root':
            continue
        paths = re.findall(r'(?<!\S)(scripts/[\w./-]+)', command)
        if not paths:
            raise SystemExit('cannot identify root browser script for ' + ident)
        for path in paths:
            source = files(path)
            readers = sorted(name for name in changed if reads(source, name, changed[name]))
            if report:
                print(ident + ' reads ' + (', '.join(readers) or 'no skill paths') + ' via ' + path)
            elif readers:
                if explain: print('selected ' + ident + ': ' + path + ' reads ' + ', '.join(readers), file=sys.stderr)
                yield ident

def source(path):
    script = workflow if path == 'scripts/check-creative-workflow.mjs' else repo / path
    return '\n'.join(line for line in script.read_text().splitlines() if not line.lstrip().startswith('//'))

# Regression: the reader lives outside the skills and has several engines.
rows = ['creative-team/workflow:' + e + '|the repository root|node scripts/sample.mjs' for e in ('chromium','firefox','webkit')]
def fixture(_):
    return "join(skills,'explore-variants/scripts/inline.mjs')"
if not changed:
    if list(select(rows,fixture,{'explore-variants':['scripts']},False,False)) != [r.split('|')[0] for r in rows]:
        raise SystemExit('root browser reader missed an engine')
    if list(select(rows,fixture,{'variants':['scripts']},False,False)):
        raise SystemExit('root browser reader matched a partial skill name')

entries = {d.name: [p.name for p in d.iterdir()] for d in skills.iterdir()
           if d.is_dir() and (not changed or d.name in changed)}
for ident in select(sys.argv[4].splitlines(),source,entries,not changed):
    print(ident)
PY
}

# The inventory audit: a "left out" line per WR_LEFT_OUT entry, and a FAIL (counted in audit_failed) for a listed file
# that is gone, a wireframe-review check-*.mjs that loads Playwright and is in neither list, or a repeated id.
audit() {
  local f reason p d
  audit_failed=0
  while IFS='|' read -r f reason; do
    if [ -f "$wrdir/scripts/$f" ]; then
      echo "left out wireframe-review: $f: $reason"
    else
      echo "FAIL wireframe-review: $f is in WR_LEFT_OUT but not in scripts/; drop it from the list"; audit_failed=$((audit_failed + 1))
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
    audit_failed=$((audit_failed + 1))
  done
  # Other skills also have browser probes whose names do not start with check-.
  # Match entry files in the actual commands, not an id guessed from a filename.
  python3 - "$skills" "$inv" <<'PY' || audit_failed=$((audit_failed + 1))
from pathlib import Path
import re, sys

skills = Path(sys.argv[1])
run = set()
for row in sys.argv[2].splitlines():
    _, folder, command = row.split('|', 2)
    for name in re.findall(r'\bscripts/([\w.-]+\.[cm]?js)\b', command):
        run.add((folder, name))

manual = {
    'guide-probe.mjs': 'manual search and state-link regression with a trusted Playwright entry and a chosen engine',
    'journey.mjs': 'steps for a page that a caller opened; scripts/check-creative-workflow.mjs runs it',
    'package-probe.mjs': 'manual package checks from a disposable commit and server, one engine at a time',
    'probe.mjs': 'measurement helpers shared by the probes and manual browser exercises',
    'run-journey.mjs': 'takes the address and the plan of a running site; scripts/check-creative-workflow.mjs runs it',
    'style-proof.mjs': 'browser mode needs agent-contracts and ui-frameworks roots and a Playwright project',
}
# Helpers, artifact commands and headless tests which mention the browser.
support = {
    'ui-anatomy': 'check-arguments check-page compare-record draft-record page-check page-rules parts-page',
    'ui-colors': 'live-cases seed-cases',
    'ui-content': 'check',
    'ui-design-system': 'drift-browser drift package press-page press',
    'ui-frameworks': 'verify-kit-browser',
    # kit-fixture --linked calls linked-kit-parity with two external package builds.
    'ui-geometry': 'check-emit-browser conditions conditions.test linked-kit-parity neighbours neighbours.test observe peer-copies',
    'ui-kit-inspector': 'browser',
    'ui-showcase-bento': 'check-fixtures',
    'ui-style-frames': 'export-tile',
    'wireframe-review': 'attach-sheet-evidence build-sheets catalog eval-submit generate lint-artifact observe-token-fonts resolve-browser select-checks verify-acceptance verify-rendered',
}
failed = False
for path in sorted(skills.glob('*/scripts/*')):
    if path.suffix not in ('.js', '.mjs', '.cjs') or not path.is_file():
        continue
    skill, name = path.parent.parent.name, path.name
    if (skill, name) in run or (skill == 'wireframe-review' and name.startswith('check-') and path.suffix == '.mjs'):
        continue  # wireframe-review has its own audit above
    if skill == 'ui-design-system' and name in manual:
        print(f'left out {skill}: {name}: {manual[name]}')
    elif name not in {s + '.mjs' for s in support.get(skill, '').split()} and re.search(
            r'playwright|\.launch\s*\(|createRequire\(import\.meta\.url\)\(', path.read_text(), re.I):
        print(f'FAIL {skill}: {name} is an unclassified browser script')
        failed = True
sys.exit(failed)
PY
  for d in $(printf '%s\n' "$all_ids" | sort | uniq -d); do
    echo "FAIL inventory: the id $d is registered twice"; audit_failed=$((audit_failed + 1))
  done
}

if [ -n "$list" ]; then
  if [ "$list" = readers ]; then root_readers ""; exit $?; fi
  root_readers "" >/dev/null || exit 1
  printf '%s\n' "$inv" | while IFS='|' read -r id where cmd; do printf '%s\t%s: %s\n' "$id" "$where" "$cmd"; done
  audit
  [ "$audit_failed" = 0 ]; exit
fi

# Records: <results>/run.env names the run and its inputs; records/<id>.<call>.started marks a check that began and
# records/<id>.<call>.rec its result, each written to a .tmp. file and renamed, ending in "end=1". Only a .rec counts;
# a .started with no .rec is a call that ended (or was killed) while that check ran. logs/<id>.log is diagnostic only.
safe() { local s=${1//\//.}; echo "${s//:/@}"; }
put() { # <file> <lines>: write atomically
  local dir=${1%/*} base=${1##*/}
  printf '%s\nend=1\n' "$2" >"$dir/.tmp.$base" && mv -f "$dir/.tmp.$base" "$1"
}
field() { sed -n "s/^$1=//p" "$2" | head -n 1; }
# Avoid starting Perl for each digest on the way to the first check.
if command -v sha256sum >/dev/null 2>&1; then
  sha() { sha256sum | cut -c1-64; }
else
  sha() { shasum -a 256 | cut -c1-64; }
fi
version() { sed -n 's/^  "version": "\([^"]*\)".*/\1/p' "$1" 2>/dev/null | head -n 1; }
# Pin the whole run for retries and summaries. Across runs compare only the reviewed
# inputs of each check. Missing dependencies and links are never grounds for reuse.
fingerprint() {
  local bj common
  bj="$scratch/node_modules/playwright-core/browsers.json"
  common="c.runner=$(sha <"$self")
c.node=$(node -v 2>/dev/null || echo none)
c.playwright=$(version "$pwpkg/package.json")
c.playwright-core=$(version "$scratch/node_modules/playwright-core/package.json")
c.browsers=$( { [ -f "$bj" ] && sha <"$bj"; } || echo none)
c.browsers-path=${PLAYWRIGHT_BROWSERS_PATH:-default}
c.os=$(uname -sm)"
  printf '%s\n' "$inv" >"$tmp/inventory"
  parts=$(python3 - "$skills" "$tmp/inventory" "$common" "$repo/$day" <<'PY'
import hashlib, os, sys
from pathlib import Path
root, inventory, common, day = sys.argv[1:]
print(common)
print('c.inventory=' + hashlib.sha256(Path(inventory).read_bytes()).hexdigest())
skills, unsafe = {}, set()
def fail(error):
    raise error
for folder, dirs, files in os.walk(root, onerror=fail):
    dirs.sort()
    for name in sorted(dirs + files):
        path = Path(folder) / name
        rel = path.relative_to(root)
        skill = rel.parts[0]
        if path.is_symlink() or name == 'node_modules':
            unsafe.add(skill)
            if name in dirs:
                dirs.remove(name)
            continue
        if name in dirs or name == '.DS_Store':
            continue
        h = skills.setdefault(skill, hashlib.sha256())
        h.update(os.fsencode(rel) + b'\0' + hashlib.sha256(path.read_bytes()).digest())
hashes = {key: h.hexdigest() for key, h in skills.items()}
# The recorded day lives outside the skills tree. Only its own check depends on it.
day = Path(day)
if day.is_symlink() or not day.is_file():
    unsafe.add('digest-day')
else:
    hashes['digest-day'] = hashlib.sha256(day.read_bytes()).hexdigest()
print('c.skills=' + hashlib.sha256(repr((sorted(hashes.items()), sorted(unsafe))).encode()).hexdigest())
# Reviewed launchers. The Python kit verifier also depends on its host tools.
# An unclassified launcher must run until its inputs have been established.
local = set("""explore-variants/check fill-worksheet/check ship-digest/check
ui-kit-inspector/inspector-panel ui-kit-inspector/check-jig ui-kit-inspector/check-token-inventory
ui-interaction-dev/check-inputs ui-iconographer/check-type-specimen ui-anatomy/check-rules
ui-anatomy/check-records ui-content/check-examples-browser ui-geometry/check-fit-browser
ui-geometry/check-conditions-browser component-variants/check-build ui-colors/browser-modes ui-colors/seeded
ui-design-system/drift-probe ui-design-system/press-probe""".split())
peers = {'ship-digest/day': ['digest-day'],
         'ui-frameworks/probe-hosts': ['ui-geometry', 'ui-colors', 'ui-materials', 'ui-anatomy'],
         'ui-frameworks/check-structure': ['ui-geometry', 'ui-colors', 'ui-materials', 'ui-anatomy'],
         'ui-materials/check-paint': ['ui-colors', 'ui-geometry']}
if all(line.partition('=')[2] not in ('', 'none') for line in common.splitlines()) and not os.getenv('SKILLS_DIR'):
    for row in Path(inventory).read_text().splitlines():
        ident = row.split('|')[0]
        skill = ident.split('/')[0]
        job = ident.split(':')[0]
        if job not in local and job not in peers and skill != 'wireframe-review':
            continue
        keys = [skill] + peers.get(job, [])
        if any(k in unsafe or k not in hashes for k in keys):
            continue
        data = '\n'.join([common, row] + [hashes[k] for k in keys])
        print('key.' + ident + '=' + hashlib.sha256(data.encode()).hexdigest())
PY
) || die "cannot fingerprint browser inputs"
  # Pins this run only: the check that reads several skills is never carried over, so it is in no key.
  parts="$parts
c.workflow=$(sha <"$workflow")"
  input=$(printf '%s\n' "$parts" | sha | cut -c1-16)
}
# results_state <ids file> <run> <input>: one "<status><TAB><id><TAB><detail>" line per inventory id, then one per
# record for an id outside the inventory. Status: ok, failed, over-limit, interrupted, missing, stale, foreign,
# duplicate, partial or unexpected; only ok counts.
results_state() {
  python3 - "${4:-$results}/records" "$1" "$2" "$3" "${4:-}" "$results" <<'PY'
import hashlib, os, re, sys
rdir, idsf, run, inp, source, target = sys.argv[1:]
ids = [l.strip() for l in open(idsf) if l.strip()]
unsafe = lambda s: s.replace('.', '/').replace('@', ':')
NEED = {'.rec': ('id', 'status', 'exit', 'secs', 'run', 'input', 'call', 'position'),
        '.started': ('id', 'run', 'input', 'call', 'position')}
def parse(path, ext):
    try:
        lines = open(path).read().split('\n')
    except (OSError, UnicodeError):
        return None
    if lines and lines[-1] == '':
        lines.pop()
    if not lines or lines[-1] != 'end=1':
        return None
    d = {}
    for l in lines[:-1]:
        k, sep, v = l.partition('=')
        if not sep or k in d:
            return None
        d[k] = v
    return d if all(k in d for k in NEED[ext]) else None
if source:
    NEED['env'] = ('run', 'input', 'revision')
    old = parse(os.path.join(source, 'run.env'), 'env')
    new = parse(os.path.join(target, 'run.env'), 'env')
    if not old or not new or not os.path.isdir(rdir) or os.path.exists(os.path.join(source, 'lock')):
        sys.exit(0)
    parts = ''.join(k + '=' + v + '\n' for k, v in old.items() if k.startswith(('c.', 'key.')))
    if hashlib.sha256(parts.encode()).hexdigest()[:16] != old['input']:
        sys.exit(0)
    run, inp = old['run'], old['input']
    del NEED['env']
recs, marks, bad = {}, {}, {}
for f in sorted(os.listdir(rdir)):
    ext = next((e for e in NEED if f.endswith(e)), None)
    if ext is None:
        continue
    tmp = f.startswith('.tmp.')
    stem = f[5 if tmp else 0:-len(ext)]
    sid = unsafe(stem.rsplit('.', 1)[0])
    if tmp:
        bad.setdefault(sid, []).append('unfinished write ' + f)
        continue
    d = parse(os.path.join(rdir, f), ext)
    if d is None:
        bad.setdefault(sid, []).append('partial record %s (no end line or a missing field)' % f)
    elif d['id'] != sid:
        bad.setdefault(sid, []).append('record %s names %s' % (f, d['id']))
    else:
        (recs if ext == '.rec' else marks).setdefault(sid, []).append(d)
def other(d):
    if d['run'] != run:
        return ('foreign', 'recorded by run %s, not this run %s' % (d['run'], run))
    if d['input'] != inp:
        return ('stale', 'recorded for inputs %s, the inputs now are %s' % (d['input'], inp))
for i in ids:
    rs, ms, bs = recs.pop(i, []), marks.pop(i, []), bad.pop(i, [])
    if bs:
        s = ('partial', '; '.join(bs))
    elif len(rs) > 1:
        s = ('duplicate', '%d records (calls %s); exactly one may count' % (len(rs), ', '.join(r['call'] for r in rs)))
    elif rs:
        r = rs[0]
        s = other(r)
        if s:
            pass
        elif ms:
            s = ('interrupted', 'call %s started it again and left no record' % ms[-1]['call'])
        elif r['status'] == 'ok' and r['exit'] == '0':
            if source:
                key = 'key.' + i
                origin = r.get('reused', r.get('revision', ''))
                if (not old.get(key) or old[key] != new.get(key) or r.get('revision') != old['revision']
                        or not re.fullmatch('[0-9a-f]{40,64}', origin)):
                    continue
                # Preserve the original execution through several releases. A retry
                # deletes this record before launching, just like a local result.
                r.update(run=new['run'], input=new['input'], revision=new['revision'], reused=origin)
                name = i.replace('/', '.').replace(':', '@') + '.reuse.rec'
                path = os.path.join(target, 'records', name)
                with open(path + '.tmp', 'x') as f:
                    for k, v in r.items():
                        print(k + '=' + v, file=f)
                    print('end=1', file=f)
                os.replace(path + '.tmp', path)
            detail = 'reused from ' + r['reused'] if 'reused' in r else '%ss, call %s' % (r['secs'], r['call'])
            s = ('ok', detail)
        elif r['status'] == 'over-limit':
            s = ('over-limit', 'ran first in call %s and was stopped at its window after %ss: this check alone exceeds '
                 'the window, so splitting cannot help; run it where the window is longer' % (r['call'], r['secs']))
        elif r['status'] == 'interrupted':
            s = ('interrupted', 'stopped at the window of call %s after %ss as check %s of that call: the call ran out, '
                 'not this check; rerun it' % (r['call'], r['secs'], r['position']))
        else:
            s = ('failed', 'exit %s after %ss in call %s' % (r['exit'], r['secs'], r['call']))
    elif ms:
        m = ms[-1]
        s = other(m)
        if s:
            pass
        elif m['position'] == '1':
            s = ('interrupted', 'call %s ended with no record while this check ran first in it: it may exceed the '
                 'host limit alone; rerun it alone with --window <host limit> to tell' % m['call'])
        else:
            s = ('interrupted', 'call %s ended with no record while this ran as check %s of it: the call exceeded '
                 'the host limit; rerun it' % (m['call'], m['position']))
    else:
        s = ('missing', 'no record')
    print('%s\t%s\t%s' % (s[0], i, s[1]))
for i in sorted(set(recs) | set(marks) | set(bad)):
    print('unexpected\t%s\ta record for an id that is not in the inventory' % i)
PY
}

tmp=$(mktemp -d "${TMPDIR:-/tmp}/check-design-browser.XXXXXX")
server="" locked="" launching="" pending_signal=""
active=0
pids=() ids=() starts=() positions=()
cleanup() {
  if [ "$active" -gt 0 ]; then stop_checks; fi
  if [ -n "$server" ]; then kill "$server" 2>/dev/null; wait "$server" 2>/dev/null; fi
  chmod -R u+w "$tmp" 2>/dev/null; rm -rf "$tmp"
  [ -z "$locked" ] || rm -rf "$results/lock"
}
# A child and everything it started, by exact pid: TERM, a short grace, then KILL.
descendants() { local c; for c in $(pgrep -P "$1" 2>/dev/null); do descendants "$c"; echo "$c"; done; }
kill_tree() {
  local pids _
  pids="$(descendants "$1") $1"
  # shellcheck disable=SC2086
  kill -TERM $pids 2>/dev/null
  for _ in 1 2 3 4 5 6 7 8; do kill -0 "$1" 2>/dev/null || break; sleep 0.25; done
  # shellcheck disable=SC2086
  kill -KILL $pids 2>/dev/null
}
# A parallel launch has its own process group, including grandchildren.
# Give all groups the same grace period, even when a launcher exits first.
stop_checks() {
  local pid _
  if [ "$jobs" = 1 ]; then
    kill_tree "${pids[0]}"
  else
    for pid in "${pids[@]}"; do kill -TERM -- "-$pid" 2>/dev/null; done
    for _ in 1 2 3 4 5 6 7 8; do
      for pid in "${pids[@]}"; do
        if kill -0 -- "-$pid" 2>/dev/null; then sleep 0.25; continue 2; fi
      done
      break
    done
    for pid in "${pids[@]}"; do kill -KILL -- "-$pid" 2>/dev/null; done
  fi
}
on_signal() {
  # A trap can run after the fork but before $! has been registered.
  if [ -n "$launching" ]; then pending_signal=$1; return; fi
  trap '' INT TERM HUP
  local cur="" pid
  if [ "$active" -gt 0 ]; then
    cur="${ids[*]}"
    stop_checks
    for pid in "${pids[@]}"; do wait "$pid" 2>/dev/null; done
    active=0
  fi
  echo "design browser gate: stopped by SIG$1${cur:+ during $cur}" >&2
  case $1 in INT) exit 130 ;; TERM) exit 143 ;; HUP) exit 129 ;; esac
}
trap cleanup EXIT
trap 'on_signal INT' INT
trap 'on_signal TERM' TERM
trap 'on_signal HUP' HUP

run=""
if [ -n "$results" ]; then
  results=$(python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$results") || usage
  for inside in "$(cd "$repo" && pwd -P)" "$(cd "$skills" && pwd -P)"; do
    case "$results/" in "$inside/"*) die "--results $results is inside $inside; keep evidence outside the checkout" ;; esac
  done
  mkdir -p "$results/records" "$results/logs" 2>/dev/null || die "cannot make $results"
  if ! mkdir "$results/lock" 2>/dev/null; then
    other=$(cat "$results/lock/pid" 2>/dev/null)
    [ -n "$other" ] && kill -0 "$other" 2>/dev/null && die "$results is in use by pid $other; wait for that call to end"
    rm -rf "$results/lock"; mkdir "$results/lock" || die "cannot lock $results"
  fi
  echo $$ >"$results/lock/pid"; locked=1
  fingerprint
  printf '%s\n' "$all_ids" >"$tmp/ids"
  if [ -f "$results/run.env" ]; then
    [ "$(tail -n 1 "$results/run.env")" = end=1 ] || die "$results/run.env is partial; use a new --results dir"
    run=$(field run "$results/run.env")
    if [ -n "$fresh" ] && [ "$(field mode "$results/run.env")" != fresh ]; then
      die "--fresh needs a new --results directory"
    fi
    if [ "$(field input "$results/run.env")" != "$input" ] && [ -z "$summary" ]; then
      echo "check-design-browser.sh: the inputs changed since run $run in $results began:" >&2
      printf '%s\n' "$parts" | while IFS='=' read -r k v; do
        [ "$(field "$k" "$results/run.env")" = "$v" ] || echo "  $k: $(field "$k" "$results/run.env") -> $v" >&2
      done
      die "its records are stale; start over with a new --results dir"
    fi
  elif [ -n "$summary" ]; then
    echo "design browser summary: no run in $results (run.env missing); run the checks with --results first"; exit 1
  else
    run="$(date -u +%Y%m%dT%H%M%SZ)-$$"
    rev=$(git -C "$repo" rev-parse HEAD 2>/dev/null || echo none)
    dirty=$(git -C "$repo" status --porcelain -- plugins/design/skills scripts/check-design-browser.sh "$day" 2>/dev/null | head -n 1)
    put "$results/run.env" "run=$run
input=$input
revision=$rev
mode=${fresh:+fresh}
dirty=$([ -n "$dirty" ] && echo yes || echo no)
skills=$skills
created=$(date -u +%Y-%m-%dT%H:%M:%SZ)
$parts" || die "cannot write $results/run.env"
    if [ -n "$reuse" ]; then
      results_state "$tmp/ids" "$run" "$input" "$reuse" >/dev/null || die "cannot read earlier results"
    fi
  fi
fi
retry_cmd() { # <selection>
  local c
  c="bash $(printf '%q' "$self") $(printf '%q' "$scratch")"
  [ "$skills" = "$repo/plugins/design/skills" ] || c="$c --skills $(printf '%q' "$skills")"
  echo "$c --results $(printf '%q' "$results") --only $1${window:+ --window $window}$([ "$jobs" = 1 ] || echo " --jobs $jobs")"
}

if [ -n "$summary" ]; then
  echo "design browser results: run $run, revision $(field revision "$results/run.env") (uncommitted changes: $(field dirty "$results/run.env")), inputs $(field input "$results/run.env")"
  stale_inputs=""
  if [ "$(field input "$results/run.env")" != "$input" ]; then
    stale_inputs=1
    echo "stale inputs: these changed since the run began, so no record counts:"
    printf '%s\n' "$parts" | while IFS='=' read -r k v; do
      [ "$(field "$k" "$results/run.env")" = "$v" ] || echo "  $k: $(field "$k" "$results/run.env") -> $v"
    done
  fi
  results_state "$tmp/ids" "$run" "$input" >"$tmp/state" || die "cannot read the records in $results"
  while IFS="$(printf '\t')" read -r st id detail; do
    printf '%-11s %s  %s\n' "$st" "$id" "$detail"
    [ "$st" != failed ] || [ ! -f "$results/logs/$(safe "$id").log" ] || echo "            log: $results/logs/$(safe "$id").log"
  done <"$tmp/state"
  audit
  total=$(printf '%s\n' "$all_ids" | wc -l | tr -d ' ')
  oks=$(grep -c '^ok	' "$tmp/state")
  outstanding=$(grep -v -e '^ok	' -e '^unexpected	' "$tmp/state" | cut -f2 | paste -sd, -)
  bad=$(grep -c -v '^ok	' "$tmp/state")
  over=$(grep -c '^over-limit	' "$tmp/state")
  reused=$(grep -c '^ok	[^	]*	reused from ' "$tmp/state")
  echo "passing checks: $((oks - reused)) ran, $reused reused"
  echo "design browser summary: $oks of $total checks passed for run $run; $bad ids missing or bad; $audit_failed inventory failures"
  [ "$over" = 0 ] || echo "over the window: $over checks exceed the window by themselves; splitting cannot help them (see over-limit above)"
  if [ -n "$stale_inputs" ]; then
    # A real path that does not exist yet, beside the stale one, so the line runs as pasted.
    n=2; while [ -e "$results-$n" ]; do n=$((n + 1)); done
    echo "next: the inputs changed; run every check again into a new results dir: $(results="$results-$n" retry_cmd pending)"
  elif [ -n "$outstanding" ]; then
    echo "outstanding: $outstanding"
    echo "retry: $(retry_cmd "$outstanding")"
    echo "retry in calls that fit a window: $(retry_cmd pending) --window <host limit in s>, until the summary passes"
  fi
  [ "$oks" = "$total" ] && [ "$bad" = 0 ] && [ "$audit_failed" = 0 ] && [ -z "$stale_inputs" ]; exit
fi

# The landing passes one skill per line. Intersect with the inventory,
# since some skills have no browser checks. Never turn an empty set into a full run.
if [ -n "$changed_skills" ]; then
  only=$(printf '%s\n' "$all_ids" | cut -d/ -f1 | sort -u | grep -xF -e "$changed_skills" | paste -sd, -)
  # Read only the original changes. A reader of a reader is not a direct dependency.
  outside=$(root_readers "${direct_skills:-$changed_skills}") || exit 1
  if [ -n "$outside" ]; then
    only="${only:+$only,}$(printf '%s\n' "$outside" | paste -sd, -)"
  fi
  [ -n "$only" ] || { echo "design browser gate: no matching checks"; exit 0; }
fi

# The selection, in inventory order.
announce=""; [ -z "$results$only$window" ] || announce=1
if [ -z "$only" ]; then
  sel=$all_ids
else
  want=""
  for tok in $(printf '%s' "$only" | tr ',' ' '); do
    if [ "$tok" = pending ]; then
      [ -n "$results" ] || die "--only pending needs --results"
      results_state "$tmp/ids" "$run" "$input" >"$tmp/state" || die "cannot read the records in $results"
      want="$want
$(grep -v -e '^ok	' -e '^unexpected	' "$tmp/state" | cut -f2)"
    elif printf '%s\n' "$all_ids" | grep -qxF "$tok"; then
      want="$want
$tok"
    elif printf '%s\n' "$all_ids" | awk -v p="$tok/" 'index($0, p) == 1 { f = 1 } END { exit !f }'; then
      want="$want
$(printf '%s\n' "$all_ids" | awk -v p="$tok/" 'index($0, p) == 1')"
    else
      die "unknown check id or group: $tok (see --list)"
    fi
  done
  printf '%s\n' "$want" | sed '/^$/d' >"$tmp/want"
  sel=$(printf '%s\n' "$all_ids" | grep -xF -f "$tmp/want")
  [ -n "$sel" ] || { echo "design browser gate: nothing selected (every requested check has a passing record); run --summary"; exit 0; }
fi

# launch <id>: run one check, in a background subshell whose pid becomes the check's (exec).
launch() {
  local f skill=${1%%/*}
  export DESIGN_BROWSER_CHECK="$1"
  case $1 in
    explore-variants/check | fill-worksheet/check | ship-digest/check)
      cd "$skills/${1%/check}" || exit 127; exec node scripts/check.mjs "$scratch" ;;
    ship-digest/day)
      [ -f "$repo/$day" ] && [ ! -L "$repo/$day" ] || die "expected a regular file at $day"
      cd "$skills/ship-digest" || exit 127; exec node scripts/check.mjs --fixture-only --input "$repo/$day" "$scratch" ;;
    wireframe-review/review-patterns:*)
      cd "$wrdir" || exit 127; exec node scripts/check-review-patterns.mjs "$scratch" "${1#*:}" ;;
    wireframe-review/*)
      f=${1#wireframe-review/}; mkdir -p "$tmp/tmp-$f"
      cd "$wrdir" || exit 127; TMPDIR="$tmp/tmp-$f" exec node "scripts/$f.mjs" "$pwpkg" "$tmp/out-$f" ;;
    ui-kit-inspector/inspector-panel)
      cd "$examples/inspector-panel" || exit 127
      PLAYWRIGHT_MODULE="$pwcore" exec node examples/test.mjs "$base/inspector-panel/examples/demo.html" "$tmp/inspector-out" ;;
    ui-kit-inspector/check-jig)
      cd "$scratch" || exit 127; exec node "$skills/ui-kit-inspector/scripts/check-jig.mjs" "$base/minimal-system-jig/jig.html" ;;
    ui-kit-inspector/check-token-inventory)
      cd "$scratch" || exit 127; exec node "$skills/ui-kit-inspector/scripts/check-token-inventory.mjs" "$base/token-reference/index.html" ;;
    ui-kit-inspector/check-token-inventory:fixtures)
      cd "$scratch" || exit 127; exec node "$skills/ui-kit-inspector/scripts/check-token-inventory.mjs" --fixtures ;;
    ui-kit-inspector/check-jig:*)
      cd "$scratch" || exit 127; exec node "$skills/ui-kit-inspector/scripts/check-jig.mjs" --fixtures "${1#*:}" ;;
    ui-interaction-dev/check-inputs | ui-anatomy/check-rules | ui-anatomy/check-records | ui-content/check-examples-browser | ui-frameworks/probe-hosts | ui-frameworks/check-structure)
      cd "$skills/$skill" || exit 127; exec node "scripts/${1#*/}.mjs" "$scratch" ;;
    ui-materials/check-paint | component-variants/check-build | ui-iconographer/check-type-specimen)
      # Each makes a temp folder, and some keep it; here it goes with this call's.
      mkdir -p "$tmp/tmp-$skill"
      cd "$skills/$skill" || exit 127; TMPDIR="$tmp/tmp-$skill" exec node "scripts/${1#*/}.mjs" "$scratch" ;;
    ui-docs-site/test)
      # It leaves its temp folder, and takes Playwright from the folder it runs in.
      mkdir -p "$tmp/tmp-$skill"
      cd "$scratch" || exit 127; TMPDIR="$tmp/tmp-$skill" exec node "$skills/ui-docs-site/scripts/test.mjs" ;;
    ui-geometry/check-fit-browser | ui-geometry/check-conditions-browser)
      cd "$skills/ui-geometry" || exit 127; exec node "scripts/${1#*/}.mjs" --playwright "$scratch" ;;
    ui-frameworks/verify-kit:*)
      cd "$skills/ui-frameworks" || exit 127
      PW="$scratch" PYTHONDONTWRITEBYTECODE=1 exec python3 scripts/verify-kit.py "${1#*:}" ;;
    ui-colors/seeded:*)
      cd "$skills/ui-colors" || exit 127; exec node scripts/check.mjs --browser-seeded "$scratch" "${1#*:}" ;;
    ui-colors/browser-modes)
      cd "$skills/ui-colors" || exit 127; exec node scripts/check.mjs --browser-modes "$scratch" ;;
    ui-design-system/drift-probe:*)
      cd "$skills/ui-design-system" || exit 127; exec node scripts/drift-probe.mjs "$scratch" "${1#*:}" ;;
    ui-design-system/press-probe)
      cd "$skills/ui-design-system" || exit 127; exec node scripts/press-probe.mjs "$scratch" chromium ;;
    creative-team/workflow:*)
      cd "$repo" || exit 127; exec node "$workflow" "$scratch" "$skills" "${1#*:}" ;;
    *) echo "no launcher for $1" >&2; exit 127 ;;
  esac
}
# The inspector checks load their pages over http from the examples folder; check-jig.mjs and
# check-token-inventory.mjs load Playwright from the folder they run in, so they run in the scratch project. The
# server starts once, for the first selected inspector check, and stops after the last check.
base="" server_bad=""
start_server() {
  local port up _
  port=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')
  python3 -m http.server "$port" --bind 127.0.0.1 --directory "$examples" >"$tmp/server.log" 2>&1 &
  server=$!
  base="http://127.0.0.1:$port"
  up=""
  for _ in $(seq 1 50); do
    curl -fsS -o /dev/null "$base/inspector-panel/examples/demo.html" 2>/dev/null && { up=1; break; }
    python3 -c 'import time; time.sleep(0.1)'
  done
  [ -n "$up" ] || { server_bad="the http server on port $port did not answer"; cat "$tmp/server.log" >>"$tmp/server-bad.log"; }
}

start=$SECONDS
call="$(date -u +%Y%m%dT%H%M%SZ)-$$"
# --window: stop a check at the deadline (window minus a margin for the kill and the records) and start none in the
# margin before it. SECONDS counts from the script's start, as the caller's window does.
deadline="" margin=0
if [ -n "$window" ]; then
  margin=15; [ "$window" -ge 60 ] || margin=$((window / 4))
  deadline=$((window - margin))
fi
n=0; failed=0; stopped=0; pos=0; left=""
# Keep focus-sensitive input checks away from other browsers.
runs_alone() {
  case $1 in
    ui-interaction-dev/check-inputs) return 0 ;;
    *) return 1 ;;
  esac
}

# Only the parent writes records and totals. Position belongs to the launch,
# even when a faster check in a later slot finishes first.
finish() {
  local id=$1 pos=$2 t=$3 rc=$4 how=$5 s line where cmd log secs status
  s=$(safe "$id")
  if [ -n "$results" ]; then log="$results/logs/$s.log"; else log="$tmp/$s.log"; fi
  line=$(printf '%s\n' "$inv" | awk -F'|' -v id="$id" '$1 == id')
  where=$(printf '%s' "$line" | cut -d'|' -f2); cmd=$(printf '%s' "$line" | cut -d'|' -f3)
  secs=$((SECONDS - t))
  if [ "$how" = window ]; then
    if [ "$pos" = 1 ]; then status='over-limit'; else status=interrupted; fi
  elif [ "$rc" = 0 ]; then status=ok; else status=fail; fi
  case $status in
    ok) n=$((n + 1)); echo "ok   $where: $cmd (${secs}s) [$id]" ;;
    fail | over-limit)
      n=$((n + 1)); failed=$((failed + 1))
      if [ "$status" = fail ]; then
        echo "FAIL $where: $cmd (exit $rc, ${secs}s) [$id]"
      else
        echo "FAIL $where: $cmd (over the window: it ran first in this call and was stopped after ${secs}s, so it alone needs more than --window $window) [$id]"
      fi
      { grep -E '^ *(FAIL|BAD|not ok)|Error' "$log" || tail -n 15 "$log"; } | head -n 15 | sed 's/^/     | /' ;;
    interrupted)
      stopped=$((stopped + 1)); left="$left,$id"
      echo "stop $where: $cmd (stopped at the window after ${secs}s; it runs again in the next call) [$id]" ;;
  esac
  if [ -n "$results" ]; then
    put "$results/records/$s.$call.rec" "id=$id
status=$status
exit=$rc
secs=$secs
run=$run
input=$input
revision=$(field revision "$results/run.env")
call=$call
position=$pos
finished=$(date +%s)" && rm -f "$results/records/$s.$call.started"
  fi
}

# Bash 3.2 has no wait -n. Poll the occupied slots only when needed.
reap_one() {
  local k pid rc how=ran
  while :; do
    for k in "${!pids[@]}"; do
      pid=${pids[k]}
      if [ "$jobs" = 1 ] && [ -z "$deadline" ] || ! kill -0 "$pid" 2>/dev/null; then
        break 2
      fi
    done
    if [ -n "$deadline" ] && [ "$SECONDS" -ge "$deadline" ]; then
      stop_checks
      how=window
      break
    fi
    sleep 0.1
  done
  for k in "${!pids[@]}"; do
    if [ "$how" = ran ] && [ "${pids[k]}" != "$pid" ]; then continue; fi
    wait "${pids[k]}" 2>/dev/null; rc=$?
    unset 'pids[k]'
    active=$((active - 1))
    finish "${ids[k]}" "${positions[k]}" "${starts[k]}" "$rc" "$how"
    unset 'ids[k]' 'positions[k]' 'starts[k]'
  done
}
for id in $sel; do
  if runs_alone "$id"; then
    while [ "$active" -gt 0 ]; do reap_one; done
  fi
  while [ "$active" -ge "$jobs" ]; do reap_one; done
  if [ -n "$deadline" ] && [ "$SECONDS" -ge $((deadline - margin)) ]; then
    while [ "$active" -gt 0 ]; do reap_one; done
    left="$left,$id"; continue
  fi
  case $id in ui-kit-inspector/*) [ -n "$base" ] || start_server ;; esac
  pos=$((pos + 1)); s=$(safe "$id")
  if [ -n "$results" ]; then
    rm -f "$results/records/$s".*.rec "$results/records/$s".*.started "$results/records/.tmp.$s".*
    log="$results/logs/$s.log"
    put "$results/records/$s.$call.started" "id=$id
run=$run
input=$input
call=$call
position=$pos
started=$(date +%s)" || die "cannot write a start marker in $results"
  else
    log="$tmp/$s.log"
  fi
  [ -z "$announce" ] || echo "start $id"
  t=$SECONDS
  if [ -n "$server_bad" ] && [ "${id#ui-kit-inspector/}" != "$id" ]; then
    { echo "$server_bad"; cat "$tmp/server-bad.log" 2>/dev/null; } >"$log"; finish "$id" "$pos" "$t" 1 ran
  else
    slot=0
    while [ -n "${pids[slot]:-}" ]; do slot=$((slot + 1)); done
    ids[slot]=$id; positions[slot]=$pos; starts[slot]=$t
    launching=1
    [ "$jobs" = 1 ] || set -m
    launch "$id" >"$log" 2>&1 &
    pids[slot]=$!
    [ "$jobs" = 1 ] || set +m
    active=$((active + 1))
    launching=""
    [ -z "$pending_signal" ] || on_signal "$pending_signal"
    if runs_alone "$id"; then reap_one; fi
  fi
done
while [ "$active" -gt 0 ]; do reap_one; done
[ -z "$server" ] || { kill "$server" 2>/dev/null; wait "$server" 2>/dev/null; server=""; }
[ -n "$only" ] || { audit; failed=$((failed + audit_failed)); }

left=${left#,}
echo "design browser gate: $n checks, $failed failed, $((SECONDS - start))s${left:+, $(printf '%s\n' "$left" | tr ',' '\n' | wc -l | tr -d ' ') left for the next call}"
if [ -n "$left" ]; then
  [ "$pos" != 0 ] || echo "deferred: startup used the launch window"
  echo "left: $left"
  [ -z "$results" ] || echo "next: $(retry_cmd pending)"
fi
[ "$failed" = 0 ] || exit 1
[ -z "$left" ] || exit 3
exit 0
