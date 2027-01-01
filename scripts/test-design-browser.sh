#!/usr/bin/env bash
# shellcheck disable=SC2034  # variables read inside check()'s eval strings
# Fast deterministic test of scripts/check-design-browser.sh (T-1136), with no browser: a disposable --skills tree whose
# every registered check is one stub script, and a fake scratch holding the two files the usage check looks for. The
# stub reads DESIGN_BROWSER_CHECK, logs each start to exec.log (and, with its time, to starts), advances a progress file
# while it sleeps, and sleeps or fails as plan says ("<id> sleep <s>" or "<id> fail"; default: no sleep). A short host
# window is simulated by sending TERM to the call, as a foreground limit does. Prints "ok - ..." or "not ok - ..." per
# case and a "# evidence: ..." line per host call (T-1162); exits 1 on any not ok.
# Usage: bash scripts/test-design-browser.sh [--output|--landing|--inventory]   (about two minutes; needs node, python3, curl)
set -u

repo="$(cd "$(dirname "$0")/.." && pwd)"
gate="$repo/scripts/check-design-browser.sh"
T=$(mktemp -d "${TMPDIR:-/tmp}/test-design-browser.XXXXXX")
T=$(cd "$T" && pwd)  # a TMPDIR that ends in a slash (macOS) would leave // in the expected paths
trap 'rm -rf "$T"' EXIT
fails=0
ok() { echo "ok - $1"; }
no() { echo "not ok - $1"; fails=$((fails + 1)); }
check() { if eval "$2"; then ok "$1"; else no "$1"; [ -z "${3:-}" ] || sed 's/^/    | /' "$3" | tail -n 30; fi; }
# A group of cases beside others: ( fails=0; <group> ) >"$T/<name>.cases" & with its own files and control folder.
# collect <pid> waits for it and adds its failures; the caller prints the file in the group's place.
collect() { wait "$1"; fails=$((fails + $?)); }

# The fake scratch and the stub tree, from the real inventory (--list) and the real wireframe-review script names.
mkdir -p "$T/scratch/node_modules/playwright" "$T/scratch/node_modules/playwright-core"
echo '{ "name": "playwright",' >"$T/scratch/node_modules/playwright/package.json"
printf '%s\n' '  "version": "0.0.0-stub"' '}' >>"$T/scratch/node_modules/playwright/package.json"
cp "$T/scratch/node_modules/playwright/package.json" "$T/scratch/node_modules/playwright-core/package.json"
echo 'export {};' >"$T/scratch/node_modules/playwright-core/index.mjs"
echo '{"browsers": []}' >"$T/scratch/node_modules/playwright-core/browsers.json"
cat >"$T/stub.mjs" <<'JS'
// Stub check for scripts/test-design-browser.sh; it loads no browser, so the gate's audit does not classify it.
import fs from 'node:fs';
const id = process.env.DESIGN_BROWSER_CHECK, ctl = process.env.STUB_CTL;
fs.appendFileSync(`${ctl}/exec.log`, `${id}\n`);
fs.appendFileSync(`${ctl}/starts`, `${Date.now()} ${id}\n`);
if (fs.existsSync(`${ctl}/children`)) {
  const { spawn } = await import('node:child_process');
  // macOS can hide /bin/sleep's environment. Use the same runtime as the stub.
  const child = spawn(process.execPath, ['-e', 'setTimeout(() => {}, 60000)']);
  fs.appendFileSync(`${ctl}/children`, child.pid + '\n');
}
fs.appendFileSync(`${ctl}/events`, `begin ${id} ${process.pid}\n`);
process.on('exit', () => fs.appendFileSync(`${ctl}/events`, `end ${id} ${process.pid}\n`));
const url = process.argv.find((a) => a.startsWith('http://'));
if (url) {
  fs.appendFileSync(`${ctl}/urls`, `${url}\n`);
  const res = await fetch(url).catch((e) => ({ ok: false, status: String(e) }));
  if (!res.ok) { console.log(`FAIL stub: ${url} answered ${res.status}`); process.exit(1); }
}
let act = 'sleep 0';
for (const l of (fs.existsSync(`${ctl}/plan`) ? fs.readFileSync(`${ctl}/plan`, 'utf8') : '').split('\n')) {
  const [k, ...rest] = l.trim().split(/\s+/);
  if (k === id) act = rest.join(' ');
}
// A fast failure can otherwise finish before a sibling has logged its start.
if (act === 'fail-with-peers') {
  for (let i = 0; i < 100; i++) {
    const events = fs.readFileSync(`${ctl}/events`, 'utf8');
    if (events.match(/^begin creative-team\//gm)?.length === 3) break;
    await new Promise(resolve => setTimeout(resolve, 20));
  }
  act = 'fail';
}
if (act === 'fail') { console.log(`FAIL stub ${id}: planned failure`); process.exit(1); }
const secs = Number(act.split(' ')[1] || 0), progress = `${ctl}/progress-${id.replace(/[/:]/g, '_')}`;
let n = 0;
const tick = () => fs.writeFileSync(progress, String(++n));
tick();
const timer = setInterval(tick, 100);
setTimeout(() => { clearInterval(timer); console.log(`stub ${id}: ok`); }, secs * 1000);
JS
S="$T/skills"
mkdir -p "$S/wireframe-review/scripts" "$S/ui-kit-inspector/scripts" "$S/ui-kit-inspector/examples/inspector-panel/examples" \
  "$S/ui-kit-inspector/examples/minimal-system-jig" "$S/ui-kit-inspector/examples/token-reference" \
  "$S/explore-variants/scripts" "$S/fill-worksheet/scripts" "$S/ship-digest/scripts" "$S/ui-interaction-dev/scripts" "$S/ui-anatomy/scripts" "$S/ui-content/scripts" \
  "$S/ui-geometry/scripts" "$S/ui-frameworks/scripts" "$S/ui-materials/scripts" "$S/component-variants/scripts" "$S/ui-colors/scripts" "$S/ui-iconographer/scripts" "$S/ui-docs-site/scripts"
for f in explore-variants/scripts/check.mjs fill-worksheet/scripts/check.mjs ship-digest/scripts/check.mjs wireframe-review/scripts/check-review-patterns.mjs \
  ui-kit-inspector/examples/inspector-panel/examples/test.mjs ui-kit-inspector/scripts/check-jig.mjs ui-kit-inspector/scripts/check-token-inventory.mjs \
  ui-interaction-dev/scripts/check-inputs.mjs ui-anatomy/scripts/check-rules.mjs ui-anatomy/scripts/check-records.mjs ui-content/scripts/check-examples-browser.mjs ui-geometry/scripts/check-fit-browser.mjs ui-geometry/scripts/check-conditions-browser.mjs \
  ui-frameworks/scripts/probe-hosts.mjs ui-frameworks/scripts/check-structure.mjs ui-materials/scripts/check-paint.mjs component-variants/scripts/check-build.mjs ui-colors/scripts/check.mjs ui-iconographer/scripts/check-type-specimen.mjs ui-docs-site/scripts/test.mjs; do
  cp "$T/stub.mjs" "$S/$f"
done
mkdir -p "$S/ui-design-system/scripts"; cp "$T/stub.mjs" "$S/ui-design-system/scripts/drift-probe.mjs"; cp "$T/stub.mjs" "$S/ui-design-system/scripts/press-probe.mjs"
# verify-kit.py is python: its stub becomes the node stub.
cp "$T/stub.mjs" "$S/ui-frameworks/scripts/stub.mjs"
echo 'import os, sys; os.execvp("node", ["node", "scripts/stub.mjs"] + sys.argv[1:])' >"$S/ui-frameworks/scripts/verify-kit.py"
for p in "$repo"/plugins/design/skills/wireframe-review/scripts/check-*.mjs; do cp "$T/stub.mjs" "$S/wireframe-review/scripts/$(basename "$p")"; done
for f in inspector-panel/examples/demo.html minimal-system-jig/jig.html token-reference/index.html; do echo '<!doctype html><title>stub</title>' >"$S/ui-kit-inspector/examples/$f"; done
export STUB_CTL="$T/ctl" DESIGN_WORKFLOW_CHECK="$T/stub.mjs"
# The runner exports DESIGN_BROWSER_CHECK only to checks. Both it and
# STUB_CTL survive in their children, even after reparenting or a relative
# launch. A recycled process number alone never identifies a check.
unset DESIGN_BROWSER_CHECK
cat >"$T/workers.py" <<'PYTHON'
import os, re, signal, subprocess, sys, time

def rows(options):
    # BSD ps flags on macOS and Linux. Never print a command or environment.
    try:
        output = subprocess.check_output(['ps', options, '-o', 'pid=,command='])
    except (OSError, subprocess.CalledProcessError):
        sys.exit('cannot verify processes with ps')
    for line in output.splitlines():
        fields = line.split(None, 1)
        if len(fields) == 2 and fields[0].isdigit():
            yield int(fields[0]), fields[1]

def stubs():
    ctl = b' STUB_CTL=' + os.environb[b'STUB_CTL'] + b' '
    found = {}
    for pid, row in rows('axeww'):
        row = b' ' + row + b' '
        if ctl not in row:
            continue
        check = re.search(rb' DESIGN_BROWSER_CHECK=([a-zA-Z0-9_./:-]+) ', row)
        if check:
            found[pid] = check[1].decode()
    return found

def runners(script, scratch):
    # macOS can hide the environment of /bin/bash. Match the actual script
    # and this test's private scratch argument, shared by all parallel calls.
    args = re.escape(os.fsencode(script + ' ' + scratch))
    command = re.compile(rb'^(?:\S*/)?bash ' + args + rb'(?: |$)')
    return [pid for pid, row in rows('axww') if command.match(row)]

if len(sys.argv) == 1:
    # Probe with the same runtime and markers as both the stub and its child.
    with subprocess.Popen(['node', '-e', 'process.stdin.resume()'], stdin=subprocess.PIPE,
                          env=dict(os.environ, DESIGN_BROWSER_CHECK='probe')) as probe:
        live = stubs()
        if live.pop(probe.pid, None) != 'probe':
            sys.exit('cannot verify stub identity with ps')
    for pid, name in live.items():
        print(f'    | still running: {name} (pid {pid})')
    sys.exit(bool(live))

owner, script, scratch = sys.argv[1:]
if owner == 'probe':
    with subprocess.Popen(['bash', script, scratch], stdin=subprocess.PIPE) as probe:
        if probe.pid not in runners(script, scratch):
            sys.exit('cannot verify runner identity with ps')
    sys.exit(0)

# If the test shell alone dies, ask its runners to clean up their own
# checks and inspector servers. This works even after an untrappable KILL.
while os.getppid() == int(owner):
    time.sleep(0.2)
for pid in runners(script, scratch):
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
PYTHON
no_stubs() { python3 "$T/workers.py"; }
# Confirm both kinds of process are visible before starting any runners.
# Both probes exit when Python closes their stdin.
no_stubs || exit 1
echo 'read -r _' >"$T/check-design-browser.sh"
python3 "$T/workers.py" probe "$T/check-design-browser.sh" "$T/scratch" || exit 1
# Keep the watcher out of the two bare waits below.
python3 "$T/workers.py" "$$" "$gate" "$T/scratch" &
disown "$!"

reset_ctl() { rm -rf "$STUB_CTL"; mkdir -p "$STUB_CTL"; : >"$STUB_CTL/exec.log"; : >"$STUB_CTL/starts"; }
reset_ctl
# A shell waiting on a foreground command can defer INT until it finishes.
# wait on a background job instead so a signal to the test alone ends it.
trap 'exit 130' INT
trap 'exit 143' TERM
gate() {
  # A background group such as widths must not start another runner after
  # the main test shell has died. Bash keeps $$ across these subshells.
  kill -0 "$$" 2>/dev/null || exit 1
  bash "$gate" "$T/scratch" --skills "$S" "$@" &
  wait "$!"
}
# Exercise the actual landing command in a tiny repository. Keep the browser
# stubs out of the tracked script audit. Headless checks have no real pages.
landing="$T/landing"
tree="$landing/plugins/design/skills"
mkdir -p "$landing/scripts" "$tree/explore-variants/scripts" "$tree/ui-interaction-dev/scripts" "$tree/ui-geometry/scripts"
cp "$repo/scripts/check-design.sh" "$gate" "$landing/scripts/"
: >"$tree/ui-geometry/scripts/peer-copies.mjs"
echo input >"$tree/explore-variants/scripts/input.txt"
echo '// explore-variants/scripts/input.txt' >"$tree/ui-interaction-dev/scripts/reader.js"
cp "$T/stub.mjs" "$tree/explore-variants/scripts/check.mjs"
cp "$T/stub.mjs" "$tree/ui-interaction-dev/scripts/check-inputs.mjs"
git -C "$landing" init -q && git -C "$landing" add scripts plugins/design/skills/explore-variants/scripts/input.txt plugins/design/skills/ui-interaction-dev/scripts/reader.js &&
  git -C "$landing" -c user.name=Test -c user.email=test@example.org commit -qm base || exit 1
unset DESIGN_BROWSER_JOBS
land_test() {
  GITHUB_ACTIONS=${2:-false} DESIGN_PLAYWRIGHT="$1" bash "$landing/scripts/check-design.sh" --changed HEAD >"${3:-$T/land.out}" 2>&1
}
echo "*.mjs" >>"$landing/.git/info/exclude"
touch "$landing/README.md"
land_test "$T/scratch"; rc=$?
check "outside design skills starts no browser" '[ "$rc" = 0 ] && [ ! -s "$STUB_CTL/exec.log" ]' "$T/land.out"
echo changed >>"$tree/explore-variants/scripts/input.txt"
DESIGN_BROWSER_JOBS=bad land_test "$T/missing"; rc=$?
check "no Playwright is an explicit skip" '[ "$rc" = 0 ] && grep -q "skip.*browser.*Playwright" "$T/land.out" && [ ! -s "$STUB_CTL/exec.log" ]' "$T/land.out"
# Keep the ordinary landing intact while exercising several faults in one run.
output_cases() (
  landing="$T/output cases"
  cp -R "$T/landing" "$landing"
  tree="$landing/plugins/design/skills"
  git -C "$landing" add -f plugins/design/skills/explore-variants/scripts/check.mjs
  touch "$landing/scripts/plugin-tests.py"
  cat >"$landing/scripts/check-skill-tests.py" <<'PY'
import sys
from pathlib import Path
if sys.argv[1] == 'prepare':
    (Path(sys.argv[2]) / 'trace.cjs').touch()
else:
    print('plugins/design/skills/example/scripts/example.test.mjs\tnone')
    if Path('audit-error').exists():
        print('FAIL skill-tests: plugins/design/skills/example/scripts/example.test.mjs: no job ran this script and no reason is listed')
        sys.exit(1)
    print('skill-tests: 1 scripts, 0 observed, 0 errors')
PY
  git -C "$landing" add scripts/check-skill-tests.py
  git -C "$landing" -c user.name=Test -c user.email=test@example.org commit -qm "audit fixture" || exit 1
  output_gate() {
    (cd "$landing" && GITHUB_ACTIONS=false DESIGN_PLAYWRIGHT="$T/missing" bash scripts/check-design.sh --changed HEAD "$@") >"$T/output" 2>&1
  }
  output_gate; rc=$?
  check "compact coverage and stable release result" '[ "$rc" = 0 ] && grep -q "^design: 1 scripts left out" "$T/output" && ! grep -Eq "^(skip explore|selected |plugins/design/skills/)" "$T/output" && tail -1 "$T/output" | grep -Eq "^design gate: 2 checks, 0 failed, [0-9]+s$"' "$T/output"
  output_gate --verbose; rc=$?
  check "verbose retains skip reasons, selection and script rows" '[ "$rc" = 0 ] && grep -q "^skip explore-variants/scripts/check.mjs (1): browser check" "$T/output" && grep -q "^selected ui-interaction-dev:" "$T/output" && grep -q "^plugins/design/skills/example/" "$T/output"' "$T/output"
  touch "$landing/audit-error"
  output_gate; rc=$?
  check "an unstarted script still fails in full" '[ "$rc" = 1 ] && [ "$(grep -cxF "FAIL skill-tests: plugins/design/skills/example/scripts/example.test.mjs: no job ran this script and no reason is listed" "$T/output")" = 2 ]' "$T/output"
  touch "$tree/explore-variants/scripts/check-unlisted.mjs"
  git -C "$landing" add -f plugins/design/skills/explore-variants/scripts/check-unlisted.mjs
  git -C "$landing" -c user.name=Test -c user.email=test@example.org commit -qm "unlisted fixture" || exit 1
  echo 'console.error("FAIL peer detail"); process.exit(1)' >"$tree/ui-geometry/scripts/peer-copies.mjs"
  echo 'throw Error("input detail")' >"$tree/ui-interaction-dev/input.test.mjs"
  output_gate; rc=$?
  sed '1,/^Design failures:$/d' "$T/output" >"$T/end"
  check "all faults together before the final result" '[ "$rc" = 1 ] && grep -q "^FAIL explore-variants/scripts/check-unlisted.mjs: a check script the gate neither runs nor skips" "$T/end" && grep -q "^FAIL skill-tests:" "$T/end" && grep -q "peer detail" "$T/end" && grep -q "input detail" "$T/end" && tail -1 "$T/end" | grep -Eq "^design gate: 2 checks, 2 failed, [0-9]+s$"' "$T/output"
  sed -n 's/^retry: //p' "$T/end" >"$T/retries"
  head -1 "$T/retries" | bash >"$T/first" 2>&1
  tail -1 "$T/retries" | bash >"$T/second" 2>&1
  check "pasted commands reproduce one failure each, including a path with spaces" '[ "$(wc -l <"$T/retries")" -eq 2 ] && grep -q "input detail" "$T/first" && ! grep -q "peer detail" "$T/first" && grep -q "peer detail" "$T/second" && ! grep -q "input detail" "$T/second"' "$T/output"
  # The gate supplies this path. A pasted pair command runs in a fresh shell.
  unset AGENT_CONTRACTS
  mkdir -p "$tree/ui-design-system/scripts"
  touch "$tree/ui-design-system/input.txt"
  cat >"$tree/ui-design-system/scripts/check-packages.mjs" <<'JS'
if (process.argv[2] === 'pair') {
  console.error('FAIL pair: ' + process.env.AGENT_CONTRACTS);
  process.exit(1);
}
JS
  output_gate
  sed -n '/^retry: .*check-packages.mjs pair/s/^retry: //p' "$T/output" | bash >"$T/pair" 2>&1; rc=$?
  check "pasted pair command keeps the default companion path" '[ "$rc" = 1 ] && grep -qxF "FAIL pair: $landing/plugins/context/skills/agent-contracts" "$T/pair"' "$T/output"
  exit "$fails"
)
# T-1578: test.mjs is visible to the execution audit but not the check*.mjs
# or *.test.mjs globs. Keep that audit real in a two-row gate.
removed_row() (
  mkdir -p "$T/row/scripts" && cd "$T/row" || exit 1
  cp "$repo/scripts/"{check-design.sh,check-design-browser.sh,check-skill-tests.py,plugin-tests.py} scripts/ || exit 1
  python3 - <<'PY' || exit 1
from pathlib import Path
import runpy

gate = Path('scripts/check-design.sh')
before, table = gate.read_text().split("CHECKS='", 1)
_, after = table.split("'", 1)
gate.write_text(before + "CHECKS='@repo|.|true\nexample|.|node scripts/test.mjs'" + after)
# The audit requires every listed exception to exist, even for partial runs.
for name, _ in runpy.run_path('scripts/check-skill-tests.py')['exceptions'](True):
    path = Path(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
PY
  skill=plugins/design/skills/example
  mkdir -p "$skill/scripts" && touch "$skill/scripts/test.mjs" "$skill/SKILL.md" || exit 1
  git init -q && git add . && git -c user.name=Test -c user.email=test@example.org commit -qm base || exit 1
  row_gate() { GITHUB_ACTIONS=true bash scripts/check-design.sh --jobs 1 "$@" >"$T/row.out" 2>&1; }
  row_gate; rc=$?
  check "the only row runs the skill test" '[ "$rc" = 0 ] && grep -q "^ok   example:" "$T/row.out"' "$T/row.out"
  sed "/^example|/d; /^CHECKS='/s/$/'/" scripts/check-design.sh >"$T/gate"
  mv "$T/gate" scripts/check-design.sh || exit 1
  for mode in full changed; do
    if [ "$mode" = full ]; then row_gate; else row_gate --changed HEAD; fi
    rc=$?
    check "$mode audit names the skill after its last row is removed" '[ "$rc" = 1 ] && grep -qF "FAIL skill-tests: $skill/scripts/test.mjs: no job ran" "$T/row.out"' "$T/row.out"
  done
  git rm -q "$skill/scripts/test.mjs" || exit 1
  row_gate --changed HEAD; rc=$?
  check "skill without tests needs no row" '[ "$rc" = 0 ]' "$T/row.out"
  git rm -q "$skill/SKILL.md" || exit 1
  row_gate --changed HEAD; rc=$?
  check "deleted skill needs no row" '[ "$rc" = 0 ]' "$T/row.out"
  exit "$fails"
)
# Three groups with a tree each. The queue test sends INT, which a background job ignores, so it stays in front.
( fails=0; output_cases ) >"$T/output.cases" & output=$!
( fails=0; removed_row ) >"$T/row.cases" & row=$!
"$BASH" "$repo/scripts/test-check-design.sh" >"$T/queue.cases" 2>&1 || no "headless design queue" >>"$T/queue.cases"
collect "$output"; collect "$row"
cat "$T/output.cases" "$T/row.cases" "$T/queue.cases"
if [ "${1:-}" = --output ]; then exit "$fails"; fi
echo 'ui-interaction-dev/check-inputs fail' >"$STUB_CTL/plan"
land_test "$T/scratch"; rc=$?
check "a broken reader page blocks landing by check id" '[ "$rc" = 1 ] && grep -q "FAIL.*ui-interaction-dev/check-inputs" "$T/land.out"' "$T/land.out"
check "only the changed skill and its reader ran" '[ "$(sort "$STUB_CTL/exec.log" | paste -sd, -)" = "explore-variants/check,ui-interaction-dev/check-inputs" ]' "$T/land.out"
check "browser failure details precede a release-format result" 'grep -q "planned failure" "$T/land.out" && tail -1 "$T/land.out" | grep -Eq "^design gate: [0-9]+ checks, 1 failed, [0-9]+s$"' "$T/land.out"
sed -n 's/^retry: //p' "$T/land.out" >"$T/browser-retry"
reset_ctl
bash "$T/browser-retry" >"$T/replayed" 2>&1; rc=$?
check "browser retry runs only the failed id" '[ "$rc" = 0 ] && [ "$(cat "$STUB_CTL/exec.log")" = ui-interaction-dev/check-inputs ]' "$T/land.out"
reset_ctl

DESIGN_BROWSER_JOBS=bad land_test "$T/scratch" true; rc=$?
check "GitHub Actions starts no browser" '[ "$rc" = 0 ] && [ ! -s "$STUB_CTL/exec.log" ]' "$T/land.out"
land_test "$T/scratch"; rc=$?
check "repaired pages let the landing continue" '[ "$rc" = 0 ] && grep -q "design browser gate: 2 checks, 0 failed" "$T/land.out"' "$T/land.out"
reset_ctl
gate --changed-skills no-browser-check >"$T/empty.out" 2>&1; rc=$?
check "an empty intersection never runs the full inventory" '[ "$rc" = 0 ] && [ ! -s "$STUB_CTL/exec.log" ]' "$T/empty.out"
# Exercise the real landing and scheduler with a controlled online CPU count.
mkdir -p "$T/cpu" "$tree/creative-team/scripts"
printf '%s\n' '#!/bin/sh' 'echo "$TEST_CORES"' >"$T/cpu/getconf"
chmod +x "$T/cpu/getconf"
touch "$tree/creative-team/scripts/reconcile.test.mjs" "$tree/creative-team/input.txt"
# These calls only read the landing tree, so they run side by side, each with its own output and status.
k=0
for bad in '' 0 4 02 '1 2' auto; do
  k=$((k + 1))
  { DESIGN_BROWSER_JOBS="$bad" land_test "$T/scratch" false "$T/bad$k.out"; echo $? >"$T/bad$k.rc"; } &
done
wait
k=0
for bad in '' 0 4 02 '1 2' auto; do
  k=$((k + 1)); rc=$(cat "$T/bad$k.rc")
  check "browser jobs '$bad' refused before launch" '[ "$rc" = 2 ] && grep -q "DESIGN_BROWSER_JOBS.*1, 2 or 3" "$T/bad$k.out" && [ ! -s "$STUB_CTL/exec.log" ]' "$T/bad$k.out"
done

landing_width() {
  local cores=$1 width=$2 why="$1 cores" rc
  reset_ctl
  printf 'creative-team/workflow:%s sleep 0.5\n' chromium firefox webkit >"$STUB_CTL/plan"
  if [ -n "${3:-}" ]; then
    local DESIGN_BROWSER_JOBS=$3
    export DESIGN_BROWSER_JOBS
    why=DESIGN_BROWSER_JOBS
  fi
  if [ "$cores" = 12 ] && [ "$width" = 3 ]; then
    printf 'creative-team/workflow:%s sleep 2\n' chromium firefox >"$STUB_CTL/plan"
    echo 'creative-team/workflow:webkit fail-with-peers' >>"$STUB_CTL/plan"
  fi
  PATH="$T/cpu:$PATH" TEST_CORES=$cores land_test "$T/scratch"; rc=$?
  check "browser jobs set to $width from $why" 'grep -q "browser jobs: $width .*$why" "$T/land.out"' "$T/land.out"
  check "peak $width, input check alone ($why)" 'awk -v want="$width" '\''
    $1=="begin" { n++; if (n>peak) peak=n; if ($2=="ui-interaction-dev/check-inputs") solo++ }
    solo && n!=1 { bad=1 }
    $1=="end" { n--; if ($2=="ui-interaction-dev/check-inputs") solo-- }
    END { exit bad || n || peak!=want || NR!=10 }
  '\'' "$STUB_CTL/events"' "$T/land.out"
  if [ "$cores" = 12 ] && [ "$width" = 3 ]; then
    check "parallel failure blocks landing by id and leaves no workers" '[ "$rc" = 1 ] && grep -q "^FAIL .*\[creative-team/workflow:webkit\]" "$T/land.out" && no_stubs' "$T/land.out"
  else
    check "landing passed ($width from $why)" '[ "$rc" = 0 ]' "$T/land.out"
  fi
}
landing_width 11 1
landing_width 12 3
landing_width 12 1 1
landing_width 11 2 2
landing_width 11 3 3
reset_ctl
if [ "${1:-}" = --landing ]; then exit "$fails"; fi
# The command audit covers new entry points, not only the fixed list of linked commands.
echo 'if (path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) run()' >"$tree/explore-variants/scripts/broken.mjs"
land_test "$T/scratch"; rc=$?
check "a lexical start test fails the design gate" '[ "$rc" = 1 ] && grep -q "broken.mjs: resolve the real entry path" "$T/land.out"' "$T/land.out"
rm "$tree/explore-variants/scripts/broken.mjs"
bash "$gate" --list >"$T/inventory.out" 2>&1; rc=$?
check "guide-probe is left out with a reason" '[ "$rc" = 0 ] && grep -q "^left out ui-design-system: guide-probe.mjs: ." "$T/inventory.out"' "$T/inventory.out"
echo "import { chromium } from 'playwright'" >"$S/ui-design-system/scripts/new-probe.mjs"
gate --list >"$T/missing.out" 2>&1; rc=$?
check "unlisted browser probe fails the inventory" '[ "$rc" = 1 ] && grep -q "^FAIL ui-design-system: new-probe.mjs" "$T/missing.out"' "$T/missing.out"
rm "$S/ui-design-system/scripts/new-probe.mjs"
if [ "${1:-}" = --inventory ]; then exit "$fails"; fi

# mid_stub <from>: true when the newest stub started after line <from> of exec.log (so by this call) is mid-run: at
# least two progress ticks (0.1 s in) and at least 0.5 s short of its planned sleep, so a TERM sent now lands inside it
# whatever the gate's per-check overhead was. Lines from earlier calls never count.
mid_stub() {
  local id f n secs
  id=$(tail -n +"$(($1 + 1))" "$STUB_CTL/exec.log" 2>/dev/null | tail -n 1); [ -n "$id" ] || return 1
  f="$STUB_CTL/progress-$(printf '%s' "$id" | tr '/:' '__')"; [ -f "$f" ] || return 1
  n=$(cat "$f" 2>/dev/null); [ -n "$n" ] || return 1
  secs=$(awk -v id="$id" '$1 == id && $2 == "sleep" { s = $3 } END { print s + 0 }' "$STUB_CTL/plan" 2>/dev/null)
  awk -v n="$n" -v s="${secs:-0}" 'BEGIN { exit !(n >= 2 && n <= s * 10 - 5) }'
}
# host <secs> <out> <args...>: the gate under a foreground window; returns the gate's status when it ends inside the
# window, else 124. The window is a sleep timer started with the gate, so it lasts the stated seconds to 0.1 s at any
# launch phase. Once it ends, TERM waits for a stub this call started to be mid-run, so the kill lands inside a check,
# but never more than HOST_BOUND seconds: then TERM goes anyway. HOST_END names the path that ended the call ("stub
# mid-run", "fallback", or "gate exited during the wait", which is still 124: the call overran its window; empty when
# the gate ended inside the window), and host appends a "host:" line naming it to <out>.
# A window of 0 sends TERM as soon as a stub is mid-run; HOST_BOUND is then the whole time a slow start may take.
HOST_BOUND=5
GATE=$gate
ms() { python3 -c 'import time; print(int(time.time() * 1000))'; }
ids_of() { sed -n "s/^$1 .*\[\(.*\)\]\$/\1/p" "$2" | paste -sd, -; }
host() {
  local secs=$1 out=$2 p t b="" from froms st="" t0 first; shift 2
  from=$(wc -l <"$STUB_CTL/exec.log" | tr -d ' '); froms=$(wc -l <"$STUB_CTL/starts" | tr -d ' ')
  HOST_END=""; t0=$(ms)
  bash "$GATE" "$T/scratch" --skills "$S" "$@" >"$out" 2>&1 &
  p=$!; sleep "$secs" & t=$!
  while [ -z "$st" ] && kill -0 "$p" 2>/dev/null; do
    if ! kill -0 "$t" 2>/dev/null; then
      [ -n "$b" ] || { sleep "$HOST_BOUND" & b=$!; }
      if mid_stub "$from"; then HOST_END="stub mid-run"; elif ! kill -0 "$b" 2>/dev/null; then HOST_END=fallback; fi
      if [ -n "$HOST_END" ]; then
        kill "$b" 2>/dev/null; wait "$b" 2>/dev/null; kill -TERM "$p"; wait "$p"
        echo "host: TERM after the $secs s window ($HOST_END)" >>"$out"; st=124
      fi
    fi
    [ -n "$st" ] || sleep 0.05
  done
  if [ -z "$st" ]; then
    wait "$p"; st=$?
    if kill -0 "$t" 2>/dev/null; then
      kill "$t" 2>/dev/null; wait "$t" 2>/dev/null
    else
      [ -z "$b" ] || { kill "$b" 2>/dev/null; wait "$b" 2>/dev/null; }
      HOST_END="gate exited during the wait"
      echo "host: the gate exited with $st after the $secs s window, during the wait for a stub (counted as 124)" >>"$out"; st=124
    fi
  fi
  # The call's evidence line: real elapsed time, status, how the host ended it, how long the first stub took to
  # start (a startup delay), the ids it started, passed and stopped, and what it left.
  first=$(tail -n +"$((froms + 1))" "$STUB_CTL/starts" | head -n 1 | cut -d' ' -f1)
  if [ -n "$first" ]; then first="$((first - t0)) ms after launch"; else first="none (the call started no check)"; fi
  echo "evidence: exit $st after $(($(ms) - t0)) ms; host: ${HOST_END:-ended inside the $secs s window};" \
    "first start: $first;" \
    "started: $(tail -n +"$((from + 1))" "$STUB_CTL/exec.log" | paste -sd, -);" \
    "passed: $(ids_of ok "$out"); stopped: $(ids_of stop "$out"); $(grep '^left: ' "$out" || echo 'left: none')" >>"$out"
  echo "# $(tail -n 1 "$out")"
  return "$st"
}
count() { grep -cxF "$1" "$STUB_CTL/exec.log"; }
# recover <results> <tag> [first startup file]: $T/s.out must hold the current summary of <results>. "--only pending --window 8" calls, each under a 10 s host, until one exits 0. Allow one
# startup deferral per pending id. A second in a row stalls, as does any other call passing no new id.
# A host timeout, an unexpected exit or a spent budget still fails immediately.
# $T/<tag>.calls keeps each call's evidence line and the reason it ended; $T/<tag>.stopped lists each id a call
# stopped at the window (it runs again); $T/<tag>.pending ends with the ids still pending.
recover() {
  local res=$1 ev="$T/$2.calls" pend="$T/$2.pending" i=0 budget rc new deferred=0 startup=${3:-}
  : >"$ev"; : >"$T/$2.stopped"
  awk '$1 == "ok" { print $2 }' "$T/s.out" >"$T/$2.ok"
  grep -vxFf "$T/$2.ok" "$T/ids" >"$pend"
  budget=$(wc -l <"$pend" | tr -d ' ')
  echo "recover: $budget ids pending, so at most $((2 * budget)) calls" >>"$ev"
  budget=$((2 * budget))
  while [ -s "$pend" ]; do
    i=$((i + 1))
    [ "$i" -le "$budget" ] || { echo "recover: budget spent after $budget calls; pending: $(paste -sd, - <"$pend")" >>"$ev"; return 1; }
    BASH_ENV="${startup:-${BASH_ENV:-}}" host 10 "$T/$2.out" --results "$res" --only pending --window 8; rc=$?
    startup=""
    echo "call $i: $(grep '^evidence: ' "$T/$2.out")" >>"$ev"
    sed -n 's/^stop .*\[\(.*\)\]$/\1/p' "$T/$2.out" >>"$T/$2.stopped"
    sed -n 's/^ok .*\[\(.*\)\]$/\1/p' "$T/$2.out" >"$T/$2.new"
    new=$(grep -xFf "$T/$2.new" "$pend" | wc -l)
    grep -vxFf "$T/$2.new" "$pend" >"$pend.next"; mv "$pend.next" "$pend"
    if [ "$rc" = 3 ] && [ "$deferred" = 0 ] && [ ! -s "$T/$2.new" ] &&
        grep -qx "deferred: startup used the launch window" "$T/$2.out" &&
        ! grep -Eq '^(start|stop) ' "$T/$2.out"; then
      echo "recover: startup deferred on call $i" >>"$ev"
      deferred=1
      continue
    fi
    deferred=0
    case $rc in
      0 | 3) [ "$new" -gt 0 ] || { echo "recover: stall: call $i exited $rc and passed no pending id" >>"$ev"; return 1; }
        [ $rc != 3 ] || [ -s "$pend" ] || { echo "recover: call $i exited 3 with no ids pending" >>"$ev"; return 1; }
        [ $rc = 3 ] || [ ! -s "$pend" ] || { echo "recover: call $i exited 0 with ids still pending" >>"$ev"; return 1; } ;;
      *) echo "recover: call $i exited $rc (124: the host ended it; want 0 or 3)" >>"$ev"; return 1 ;;
    esac
  done
  echo "recover: done in $i calls" >>"$ev"
}
leftout=$(awk "/^WR_LEFT_OUT='/{f=1} f{n++} f&&/'\$/{exit} END{print n+0}" "$gate")

# 1. One inventory: --list ids are unique and the same for the real and the stub tree; the full invocation runs each once.
# inventory.out holds the real tree's --list from above.
gate --list >"$T/list.out"
grep -v '^left out' "$T/inventory.out" | cut -f1 >"$T/ids.real"
grep -v '^left out' "$T/list.out" | cut -f1 >"$T/ids"
total=$(wc -l <"$T/ids" | tr -d ' ')
check "--list ids are unique ($total)" '[ "$total" -gt 0 ] && [ -z "$(sort "$T/ids" | uniq -d)" ]'
check "--list gives the same ids for the stub tree" 'cmp -s "$T/ids" "$T/ids.real"'
check "--list holds the ui-anatomy proof of the records beside that of the rules (T-1327)" '[ "$(grep -cxE "ui-anatomy/check-(rules|records)" "$T/ids")" = 2 ]'
check "--list holds the kit's components against their parts records (T-1328)" 'grep -qx "ui-frameworks/check-structure" "$T/ids"'
check "--list holds the type specimen of the icon proof (T-1344)" 'grep -qx "ui-iconographer/check-type-specimen" "$T/ids"'
check "--list holds the comparison of a guide with a product, once per engine (T-1371)" '[ "$(grep -cxE "ui-design-system/drift-probe:(chromium|firefox|webkit)" "$T/ids")" = 3 ]'
check "--list holds the press of every control of a guide, once (T-1372)" '[ "$(grep -cx "ui-design-system/press-probe" "$T/ids")" = 1 ]'
check "--list holds the pages under difficult conditions (T-1374)" 'grep -qx "ui-geometry/check-conditions-browser" "$T/ids"'
check "--list holds the cross-skill workflow cases, once per engine" '[ "$(grep -cxE "creative-team/workflow:(chromium|firefox|webkit)" "$T/ids")" = 3 ]'
check "--list prints a left out line per WR_LEFT_OUT entry ($leftout)" '[ "$leftout" -gt 0 ] && [ "$(grep -c "^left out wireframe-review: " "$T/list.out")" = "$leftout" ]'
gate >"$T/full.out" 2>&1; rc=$?
check "full invocation exits 0 with one ok line per id" '[ $rc = 0 ] && [ "$(grep -c "^ok   " "$T/full.out")" = "$total" ]' "$T/full.out"
check "full invocation runs every id exactly once" '[ "$(sort "$STUB_CTL/exec.log")" = "$(sort "$T/ids")" ]'
grep '^ok   ' "$T/full.out" | sed 's/.*\[\(.*\)\]$/\1/' >"$T/ids.full"
# The audit still guards the inventory: a new wireframe-review check that loads Playwright in neither list fails.
echo "import { chromium } from 'playwright';" >"$S/wireframe-review/scripts/check-zz-unlisted.mjs"
gate --list >"$T/a.out" 2>&1; rc=$?
check "an unclassified Playwright check fails --list (negative control)" '[ $rc = 1 ] && grep -q "^FAIL wireframe-review: check-zz-unlisted.mjs loads Playwright" "$T/a.out"' "$T/a.out"
rm "$S/wireframe-review/scripts/check-zz-unlisted.mjs"
check "full invocation prints no start lines and keeps its final line" '! grep -q "^start " "$T/full.out" && grep -q "^design browser gate: $total checks, 0 failed" "$T/full.out"'

# 2. Invalid arguments: exit 2 with a usage line, as before; new misuse is refused the same way.
for args in "" "--bogus" "$T --only x"; do
  # shellcheck disable=SC2086
  bash "$gate" $args >"$T/u.out" 2>&1; rc=$?
  args=${args//$T/<tmp>}
  check "bad usage '${args:-no argument}' exits 2 with a usage line" '[ $rc = 2 ] && grep -q "^usage: check-design-browser.sh" "$T/u.out"' "$T/u.out"
done
for args in "--summary" "--window 3" "--results $repo/.design-browser-results" "--only nosuch --results $T/r-bad" "--only pending"; do
  # shellcheck disable=SC2086
  gate $args >"$T/u.out" 2>&1; rc=$?
  args=${args//$T/<tmp>}; args=${args//$repo/<repo>}
  check "misuse '$args' exits 2" '[ $rc = 2 ]' "$T/u.out"
done
check "a results dir inside the checkout is not made" '[ ! -e "$repo/.design-browser-results" ]'

# 3. Short-window control: six 2 s checks overrun a 5 s window that each fits alone; the window ends the call
# while a stub advances, with no launch or dependency error; separate calls then finish the same work.
reset_ctl
six=$(sed -n '6,11p' "$T/ids" | paste -sd, -)
for i in $(sed -n '6,11p' "$T/ids"); do echo "$i sleep 2" >>"$STUB_CTL/plan"; done
host 5 "$T/w.out" --results "$T/r1" --only "$six"; rc=$?
ran=$(wc -l <"$STUB_CTL/exec.log" | tr -d ' ')
livid=$(tail -n 1 "$STUB_CTL/exec.log"); live=$(printf '%s' "$livid" | tr '/:' '__')
check "the 5 s window ends the call (124) after $ran of 6 starts" '[ $rc = 124 ] && [ "$ran" -ge 1 ] && [ "$ran" -lt 6 ]' "$T/w.out"
check "the window ended it while a stub advanced" '[ "$HOST_END" = "stub mid-run" ] && [ "$(cat "$STUB_CTL/progress-$live")" -ge 2 ]' "$T/w.out"
p1=$(cat "$STUB_CTL/progress-$live"); sleep 0.5
check "the interrupted stub stopped with the call" '[ "$(cat "$STUB_CTL/progress-$live")" = "$p1" ] && no_stubs'
check "no usage, launch or dependency error" '! grep -qiE "usage:|cannot find|not found|ERR_MODULE" "$T/w.out"' "$T/w.out"
gate --results "$T/r1" --summary >"$T/s.out" 2>&1; rc=$?
check "summary after the window: exit 1, the killed check interrupted, the rest missing" '[ $rc = 1 ] && grep -q "^interrupted .*ended with no record" "$T/s.out" && grep -q "^missing " "$T/s.out"' "$T/s.out"
# The interrupted stub has stopped, so its 2 s delay can go: recovery then measures the runner, not the plan.
: >"$STUB_CTL/plan"
# Negative control: a gate that exits 3 and passes nothing (pending unchanged) fails the recovery at its first call.
printf '%s\n' '#!/usr/bin/env bash' 'echo "design browser gate: 0 checks, 0 failed, 0s"' 'echo "left: stalled"' 'exit 3' >"$T/stall-gate.sh"
GATE="$T/stall-gate.sh"; recover "$T/r1" stall 2>"$T/stall.err"; rc=$?; GATE=$gate
check "a stalled recovery (exit 3, nothing passed) fails at its first call with diagnostics" '[ $rc = 1 ] && grep -q "^recover: stall: call 1 exited 3" "$T/stall.calls" && [ "$(grep -c "^call " "$T/stall.calls")" = 1 ] && grep -q "^call 1: evidence: exit 3 .*first start: none" "$T/stall.calls" && cmp -s "$T/stall.pending" <(grep -vxFf "$T/stall.ok" "$T/ids")' "$T/stall.calls"
check "no new ids is a numeric zero" '[ ! -s "$T/stall.new" ] && [ ! -s "$T/stall.err" ]' "$T/stall.err"
# Even a genuine startup deferral may happen only once without progress.
sed '/^exit 3/i\
echo "deferred: startup used the launch window"
' "$T/stall-gate.sh" >"$T/busy-gate.sh"
GATE="$T/busy-gate.sh"; recover "$T/r1" busy; rc=$?; GATE=$gate
check "repeated startup deferrals stall on call two" '[ $rc = 1 ] && grep -q "^recover: stall: call 2 exited 3" "$T/busy.calls" && [ "$(grep -c "^call " "$T/busy.calls")" = 2 ]' "$T/busy.calls"
# Negative control: a gate that passes every pending id and still exits 3 (more work, none left) fails the recovery at its
# first call, with no second call.
printf '%s\n' '#!/usr/bin/env bash' "while read -r id; do echo \"ok   stub (0s) [\$id]\"; done <\"$T/spurious.pending\"" 'exit 3' >"$T/spurious-gate.sh"
( GATE="$T/spurious-gate.sh"; recover "$T/r1" spurious ); rc=$?
check "a spurious exit 3 with no ids pending fails at its first call" '[ $rc = 1 ] && grep -q "^recover: call 1 exited 3 with no ids pending" "$T/spurious.calls" && [ "$(grep -c "^call " "$T/spurious.calls")" = 1 ] && [ ! -s "$T/spurious.pending" ]' "$T/spurious.calls"
# Delay only the first windowed Bash invocation. Its own SECONDS clock includes BASH_ENV.
# Bash 3.2 reads the startup file before setting positional arguments.
echo 'sleep 4' >"$T/slow-start"
recover "$T/r1" w "$T/slow-start"; rc=$?
check "a slow first start defers everything, then recovery finishes" '[ $rc = 0 ] && grep -q "^call 1: evidence: exit 3 .*first start: none" "$T/w.calls" && grep -q "^recover: startup deferred on call 1$" "$T/w.calls"' "$T/w.calls"
check "calls with --window finish the pending work, within the bounded startup allowance" '[ $rc = 0 ]' "$T/w.calls"
gate --results "$T/r1" --summary >"$T/s.out" 2>&1; rc=$?
check "the summary then passes: $total of $total" '[ $rc = 0 ] && grep -q "^design browser summary: $total of $total checks passed" "$T/s.out"' "$T/s.out"
check "the summary's ok ids are the --list inventory" '[ "$(awk "\$1 == \"ok\" { print \$2 }" "$T/s.out" | sort)" = "$(sort "$T/ids")" ]' "$T/s.out"
dup=0; for i in $(cat "$T/ids"); do
  want=$((1 + $(grep -cxF "$i" "$T/w.stopped"))); [ "$i" != "$livid" ] || want=$((want + 1))
  [ "$(count "$i")" = "$want" ] || { dup=1; echo "    | $i ran $(count "$i") times, want $want" >>"$T/w.calls"; }
done
check "each id ran once across the calls, plus once per recorded interruption" '[ $dup = 0 ]' "$T/w.calls"

# 4. Equivalent coverage: the whole inventory in four group calls passes the summary with the full run's ids.
reset_ctl
r="$T/r2"
group() { gate --jobs 3 --results "$r" --only "$@"; }
group explore-variants,fill-worksheet,ship-digest >"$T/g1.out" 2>&1 && group wireframe-review >"$T/g2.out" 2>&1 && group ui-kit-inspector >"$T/g3.out" 2>&1 &&
  group ui-interaction-dev,ui-anatomy,ui-content,ui-geometry,ui-frameworks,ui-materials,component-variants,ui-colors,ui-iconographer,ui-design-system,ui-docs-site,creative-team >"$T/g4.out" 2>&1; rc=$?
check "four group calls exit 0" '[ $rc = 0 ]' "$T/g4.out"
gate --results "$r" --summary >"$T/s.out" 2>&1; rc=$?
grep '^ok ' "$T/s.out" | awk '{print $2}' >"$T/ids.parts"
check "summary passes: $total of $total" '[ $rc = 0 ] && grep -q "^design browser summary: $total of $total checks passed" "$T/s.out"' "$T/s.out"
check "partitioned ids equal the full run's ids" 'cmp -s "$T/ids.parts" "$T/ids.full"'
check "each id ran once across the calls" '[ "$(sort "$STUB_CTL/exec.log")" = "$(sort "$T/ids")" ]'
no_server() {
  local url
  [ -s "$STUB_CTL/urls" ] || return 1
  while read -r url; do
    if curl -sS -o /dev/null "$url" 2>/dev/null; then echo "    | still answering: $url"; return 1; fi
  done <"$STUB_CTL/urls"
  return 0
}
check "no server left after the inspector group" 'no_server'
check "the summary prints the left out lines" 'grep -q "^left out wireframe-review: " "$T/s.out"'

# Cross-release reuse. The record must keep the commit that actually ran the
# check, even when the next release carries the same pass forward again.
prior=$(git -C "$repo" rev-parse HEAD)
reset_ctl
echo changed >"$S/ui-geometry/new-input"
echo '// changed' >>"$S/fill-worksheet/scripts/check.mjs"
gate --results "$T/release" --reuse "$r" >"$T/reuse.out" 2>&1; rc=$?
check "a skill edit repeats both of its browser checks" '[ "$rc" = 0 ] && [ "$(count ui-geometry/check-fit-browser)" = 1 ] && [ "$(count ui-geometry/check-conditions-browser)" = 1 ]' "$T/reuse.out"
check "a peer edit repeats a dependent check" '[ "$(count ui-frameworks/probe-hosts)" = 1 ]' "$T/reuse.out"
check "editing the check itself repeats it" '[ "$(count fill-worksheet/check)" = 1 ]' "$T/reuse.out"
check "a check without reviewed inputs runs even unchanged" '[ "$(count ui-frameworks/verify-kit:geometry)" = 1 ]' "$T/reuse.out"
check "no launch for an unaffected pass" '[ "$(count explore-variants/check)" = 0 ]' "$T/reuse.out"
gate --results "$T/release" --summary >"$T/reuse-summary" 2>&1; rc=$?
ran=$(wc -l <"$STUB_CTL/exec.log" | tr -d ' ')
check "the summary identifies and counts every reused pass" '[ "$rc" = 0 ] && [ "$ran" -lt "$total" ] && [ "$(grep -c "reused from $prior" "$T/reuse-summary")" = "$((total - ran))" ] && grep -q "^passing checks: $ran ran, $((total - ran)) reused$" "$T/reuse-summary"' "$T/reuse-summary"
rm "$S/ui-geometry/new-input"
sed -i.bak '$d' "$S/fill-worksheet/scripts/check.mjs"; rm "$S/fill-worksheet/scripts/check.mjs.bak"

# Exercise each runtime input independently. Count the actual launches. Three at once: the start lines give the
# launch order, and the stubs' own log, sorted, gives what ran.
repeat_all() {
  local what=$1 status
  shift
  reset_ctl
  gate --jobs 3 --results "$T/repeat-$what" --reuse "$r" "$@" >"$T/repeat.out" 2>&1; status=$?
  sed -n 's/^start //p' "$T/repeat.out" >"$T/repeat.ids"
  check "$what: every check runs" '[ "$status" = 0 ] && cmp -s "$T/ids" "$T/repeat.ids" && [ "$(sort "$STUB_CTL/exec.log")" = "$(sort "$T/ids")" ]' "$T/repeat.out"
}
repeat_all forced --fresh
mkdir "$T/bin"
printf '%s\n' '#!/bin/sh' 'if [ "$1" = -v ]; then echo v99-test; else exec "$REAL_NODE" "$@"; fi' >"$T/bin/node"
chmod +x "$T/bin/node"
REAL_NODE=$(command -v node) PATH="$T/bin:$PATH" repeat_all node
for package in playwright playwright-core; do
  pkg="$T/scratch/node_modules/$package/package.json"
  sed -i.bak 's/0.0.0-stub/0.0.1-stub/' "$pkg"
  repeat_all "$package"
  mv "$pkg.bak" "$pkg"
done
bj="$T/scratch/node_modules/playwright-core/browsers.json"
cp "$bj" "$bj.bak"; echo '{"browsers":[{"revision":"new"}]}' >"$bj"
repeat_all browser
mv "$bj.bak" "$bj"

# 5. Rejections. Each case works on a copy of the complete run r2.
case_dir() { rm -rf "$T/c"; cp -R "$r" "$T/c"; rm -rf "$T/c/lock"; }
one=$(sed -n 3p "$T/ids"); onef=$(printf '%s' "$one" | tr '/:' '.@')
case_dir; rm "$T/c/records/$onef".*.rec
gate --results "$T/c" --summary >"$T/s.out" 2>&1; rc=$?
check "a dropped id fails the summary with its retry command" '[ $rc = 1 ] && grep -qF "missing     $one" "$T/s.out" && grep -q "^retry: .* --only $one\$" "$T/s.out"' "$T/s.out"
# Four bad kinds of record, each alone in its own copy, so each one makes its summary fail by itself. The summaries
# only read, so they run side by side.
for kind in duplicate partial unfinished foreign; do
  case_dir; mv "$T/c" "$T/c-$kind"; f=$(ls "$T/c-$kind/records/$onef".*.rec)
  case $kind in
    duplicate) cp "$f" "$T/c-$kind/records/$onef.20990101T000000Z-1.rec" ;;
    partial) sed -i.bak '$d' "$f"; rm -f "$f.bak" ;;
    unfinished) cp "$f" "$T/c-$kind/records/.tmp.${f##*/}" ;;
    foreign) sed -i.bak 's/^run=.*/run=20000101T000000Z-1/' "$f"; rm -f "$f.bak" ;;
  esac
  { gate --results "$T/c-$kind" --summary >"$T/$kind.out" 2>&1; echo $? >"$T/$kind.rc"; } &
done
wait
rejects() { [ "$(cat "$T/$1.rc")" = 1 ] && grep -qF "$2" "$T/$1.out"; }
check "a duplicate id fails the summary" 'rejects duplicate "duplicate   $one"' "$T/duplicate.out"
check "a partial record (no end line) fails the summary" 'rejects partial "partial     $one  partial record"' "$T/partial.out"
check "an unfinished write fails the summary" 'rejects unfinished "partial     $one  unfinished write"' "$T/unfinished.out"
check "a record from another run fails the summary" 'rejects foreign "foreign     $one"' "$T/foreign.out"
case_dir; echo "// changed" >>"$S/fill-worksheet/scripts/check.mjs"
gate --results "$T/c" --summary >"$T/s.out" 2>&1; rc=$?
check "changed input at the same HEAD fails the summary as stale" '[ $rc = 1 ] && grep -q "^stale inputs" "$T/s.out" && grep -q "c.skills" "$T/s.out" && [ "$(grep -c "^stale " "$T/s.out")" -gt 1 ]' "$T/s.out"
gate --results "$T/c" --only pending >"$T/s.out" 2>&1; rc=$?
check "a call on changed input is refused (exit 2)" '[ $rc = 2 ] && grep -q "inputs changed" "$T/s.out"' "$T/s.out"
# The stale summary's next: command, pasted as printed from the checkout root, runs every check into a new dir.
gate --results "$T/c" --summary >"$T/s.out" 2>&1
sed -n 's/^next: .*into a new results dir: //p' "$T/s.out" >"$T/paste.sh"
(cd "$repo" && bash "$T/paste.sh") >"$T/p.out" 2>&1; rc=$?
newdir=$(sed -n 's/.* --results \([^ ]*\) --only pending$/\1/p' "$T/paste.sh")
check "the stale-inputs next: line runs as pasted (exit 0) into a new dir that then passes" '[ -s "$T/paste.sh" ] && [ $rc = 0 ] && [ -n "$newdir" ] && gate --results "$newdir" --summary >/dev/null 2>&1' "$T/p.out"
sed -i.bak '$d' "$S/fill-worksheet/scripts/check.mjs"; rm -f "$S/fill-worksheet/scripts/check.mjs.bak"
gate --results "$r" --summary >/dev/null 2>&1
check "restoring the input restores the pass" '[ $? = 0 ]'

# 6. A real failure, retried after the fix; unrelated results keep their records and nothing passing runs again.
reset_ctl; case_dir
echo "$one fail" >"$STUB_CTL/plan"
gate --results "$T/c" --only "$one" >"$T/f.out" 2>&1; rc=$?
check "a failing check exits 1 with its FAIL line and log tail" '[ $rc = 1 ] && grep -q "^FAIL .*\[$one\]" "$T/f.out" && grep -q "planned failure" "$T/f.out"' "$T/f.out"
gate --results "$T/c" --summary >"$T/s.out" 2>&1; rc=$?
check "the summary keeps the failure, with its log and the retry command" '[ $rc = 1 ] && grep -qF "failed      $one" "$T/s.out" && grep -q "log: " "$T/s.out" && grep -q -- "--only $one\$" "$T/s.out"' "$T/s.out"
: >"$STUB_CTL/plan"; : >"$STUB_CTL/exec.log"
gate --results "$T/c" --only pending >"$T/f.out" 2>&1; rc=$?
check "--only pending reruns only the failed id" '[ $rc = 0 ] && [ "$(cat "$STUB_CTL/exec.log")" = "$one" ]' "$T/f.out"
gate --results "$T/c" --summary >/dev/null 2>&1; rc=$?
check "the summary passes after the retry" '[ $rc = 0 ]'
check "the other records are unchanged" '[ "$(find "$T/c/records" -name "*.rec" ! -name "$onef.*" | sort | xargs cat | shasum)" = "$(find "$r/records" -name "*.rec" ! -name "$onef.*" | sort | xargs cat | shasum)" ]'

# 7. Window outcomes: a check over the window by itself is a failure that stays; a call that runs out interrupts the
# check it ran after others, and the next call retries only that and the rest.
reset_ctl; r3="$T/r3"; cp -R "$r" "$r3"
a=$(sed -n 12p "$T/ids"); b=$(sed -n 13p "$T/ids"); c=$(sed -n 14p "$T/ids")
# T-1459. Compare stable fields only: run ids, clocks and call ids differ.
widths() (
  STUB_CTL="$T/ctl-widths"
  for width in 1 2 3; do
    reset_ctl
    printf '%s sleep 1\n%s fail\n%s sleep 1\n' "$a" "$b" "$c" >"$STUB_CTL/plan"
    gate --jobs "$width" --results "$T/p$width" --only "$a,$b,$c,ui-interaction-dev/check-inputs,ui-iconographer/check-type-specimen" >"$T/p.out" 2>&1; rc=$?
    check "$width at once: only the planned failure" '[ "$rc" = 1 ] && grep -q "^FAIL .*\[$b\]" "$T/p.out" && [ "$(grep -c "^ok   " "$T/p.out")" = 4 ]' "$T/p.out"
    for rec in "$T/p$width/records/"*.rec; do grep -E '^(id|exit|status|position)=' "$rec"; done >"$T/records$width"
    check "$width at once: same records as serial" 'cmp -s "$T/records1" "$T/records$width"'
    check "$width at once: input check alone" 'awk '\''$1=="begin"{n++} $2=="ui-interaction-dev/check-inputs" && n!=1{bad=1} $1=="end"{n--} END{exit bad || n!=0}'\'' "$STUB_CTL/events"'
  done
  exit "$fails"
)
# The next two calls only wait for their window. The width cases and the parallel deadline of T-1459 mostly wait too,
# so they run beside them, each with its own control folder and results; they are printed in their place below.
( fails=0; widths ) >"$T/widths.cases" & widths=$!
mkdir "$T/ctl-window2"
printf '%s sleep 60\n%s sleep 60\n' "$a" "$b" >"$T/ctl-window2/plan"
STUB_CTL="$T/ctl-window2" bash "$gate" "$T/scratch" --skills "$S" --jobs 2 --results "$T/window2" --only "$a,$b,$c" --window 12 >"$T/window2.out" 2>&1 &
window2=$!
printf '%s sleep 20\n' "$a" >"$STUB_CTL/plan"
host 12 "$T/o.out" --results "$r3" --only "$a,$b" --window 8; rc=$?
check "an overlong check alone: exit 1, FAIL over the window, the next check left" '[ $rc = 1 ] && grep -q "^FAIL .*over the window.*\[$a\]" "$T/o.out" && grep -q "^left: $b" "$T/o.out"' "$T/o.out"
gate --results "$r3" --summary >"$T/s.out" 2>&1; rc=$?
check "the summary names it over-limit and says splitting cannot help" '[ $rc = 1 ] && grep -qF "over-limit  $a" "$T/s.out" && grep -q "splitting cannot help" "$T/s.out"' "$T/s.out"
# The first check finishes at once, so the second starts well before the deadline and runs past it.
printf '%s sleep 20\n' "$b" >"$STUB_CTL/plan"; : >"$STUB_CTL/exec.log"
host 12 "$T/o.out" --results "$r3" --only "$a,$b,$c" --window 8; rc=$?
check "launch order: the first check, then the second, and the third never started" '[ "$(paste -sd, - <"$STUB_CTL/exec.log")" = "$a,$b" ]' "$T/o.out"
check "a suite over the window: exit 3, the check after others stopped, the rest left" '[ $rc = 3 ] && grep -q "^ok .*\[$a\]" "$T/o.out" && grep -q "^stop .*\[$b\]" "$T/o.out" && grep -q "^left: $b,$c" "$T/o.out" && grep -q "^next: .*--only pending" "$T/o.out"' "$T/o.out"
wait "$window2"; window2=$?
collect "$widths"
gate --results "$r3" --summary >"$T/s.out" 2>&1
check "the summary names it interrupted (the call ran out), not over-limit" 'grep -qF "interrupted $b" "$T/s.out" && grep -q "the call ran out" "$T/s.out" && ! grep -q "^over-limit" "$T/s.out"' "$T/s.out"
printf '%s sleep 0.5\n%s sleep 0.5\n' "$b" "$c" >"$STUB_CTL/plan"
gate --results "$r3" --only pending --window 8 >"$T/o.out" 2>&1; rc=$?
check "the retry of the interrupted call passes" '[ $rc = 0 ]' "$T/o.out"
check "the retry did not run the check that had passed" '[ "$(count "$a")" = 1 ]'
# The same split without --window: a host kill while one check runs first in its call reads as "may exceed alone".
: >"$STUB_CTL/children"
printf '%s sleep 20\n' "$c" >"$STUB_CTL/plan"
HOST_BOUND=7 host 0 "$T/o.out" --results "$r3" --only "$c"; rc=$?
gate --results "$r3" --summary >"$T/s.out" 2>&1
check "a host kill while a check runs first reads as 'may exceed the host limit alone'" '[ $rc = 124 ] && grep -qF "interrupted $c" "$T/s.out" && grep -q "ran first in it: it may exceed" "$T/s.out"' "$T/s.out"
check "no stub left running after the host kill" 'no_stubs && [ -s "$STUB_CTL/children" ]'

# 8. The inspector server: a host kill during an inspector check leaves no server behind.
reset_ctl
printf '%s sleep 20\n' ui-kit-inspector/inspector-panel >"$STUB_CTL/plan"
HOST_BOUND=8 host 0 "$T/k.out" --results "$T/r4" --only ui-kit-inspector; rc=$?
check "a host kill during an inspector check stops its server" '[ $rc = 124 ] && no_server && no_stubs' "$T/k.out"

# 9. host's own paths: a gate that ends while host waits for a stub after the window is a 124 that says so, and a stub
# line from an earlier call (a fake one here, which looks mid-run) never counts as this call's.
reset_ctl
d=$(sed -n 15p "$T/ids"); e=$(sed -n 16p "$T/ids"); z=$(sed -n 17p "$T/ids")
printf '%s sleep 0.4\n%s sleep 0.4\n%s sleep 20\n' "$d" "$e" "$z" >"$STUB_CTL/plan"
echo "$z" >>"$STUB_CTL/exec.log"; echo 3 >"$STUB_CTL/progress-$(printf '%s' "$z" | tr '/:' '__')"
host 0.2 "$T/h.out" --results "$T/r5" --only "$d,$e"; rc=$?
check "a gate that exits during host's wait: 124, named, an earlier call's stub ignored" '[ $rc = 124 ] && [ "$HOST_END" = "gate exited during the wait" ] && grep -q "^host: the gate exited with 0 after" "$T/h.out"' "$T/h.out"

cat "$T/widths.cases"
for width in 2 3; do
  reset_ctl
  : >"$STUB_CTL/children"
  for i in "$a" "$b" "$c"; do echo "$i sleep 60" >>"$STUB_CTL/plan"; done
  bash "$gate" "$T/scratch" --skills "$S" --jobs "$width" --results "$T/kill$width" --only "$a,$b,$c" >"$T/kill.out" 2>&1 &
  parent=$!
  for _ in $(seq 1 300); do
    [ "$(grep -c '^begin ' "$STUB_CTL/events" 2>/dev/null)" = "$width" ] && break
    sleep 0.1
  done
  kill -TERM "$parent" 2>/dev/null
  wait "$parent"; rc=$?
  live=0
  while read -r event name pid; do
    if [ "$event" = begin ]; then
      if ! grep -qF "$name" "$T/kill.out"; then live=1; fi
    fi
  done <"$STUB_CTL/events"
  check "stop $width live checks: every id named, every pid gone" '[ "$rc" = 143 ] && [ "$live" = 0 ] && [ "$(wc -l <"$STUB_CTL/events")" -eq "$width" ] && [ ! -e "$T/kill$width/lock" ] && no_stubs && [ "$(wc -l <"$STUB_CTL/children")" -eq "$width" ]' "$T/kill.out"
  gate --results "$T/kill$width" --summary >"$T/after.out" 2>&1
  check "summary names $width interrupted checks" '[ "$(grep -c "^interrupted " "$T/after.out")" = "$width" ]' "$T/after.out"
done
check "a parallel deadline names the first failure, the interruption and the deferred check" '[ "$window2" = 1 ] && grep -q "^FAIL .*\[$a\]" "$T/window2.out" && grep -q "^stop .*\[$b\]" "$T/window2.out" && grep -q "^left: $b,$c" "$T/window2.out"' "$T/window2.out"
gate --jobs 4 --only "$a" >"$T/bad.out" 2>&1; rc=$?
check "a fourth worker is refused" '[ "$rc" = 2 ]'

echo "test-design-browser: $fails failed"
[ "$fails" = 0 ]
