#!/usr/bin/env bash
# The design gate: runs the design skills' own checks (T-1028) and scripts/test-design-browser.sh, the stub test of the
# design browser runner (T-1140). check.sh is the sdlc plugin's suite and selects nothing under plugins/design, so a design
# change runs this instead.
#
# Usage: scripts/check-design.sh [--changed [<base>]] [--skills <dir>] [--jobs N] [--verbose]
#   (no flag)          every check below, in parallel
#   --changed [<base>] only the skills with a path in `git diff --name-only --no-renames <base>` (a rename counts
#                      its old and new path) or an untracked file
#                      (default $SDLC_BASE_SHA when set, else HEAD, as check.sh --changed); also every
#                      other skill whose .mjs or .js code names a path inside a changed skill (git grep, no hand
#                      list: ui-frameworks' tokens.mjs names ui-colors/scripts/system.mjs); a change to this script
#                      runs every check; a change to scripts/test-check-design.sh or either *-design-browser.sh
#                      runs the @repo check; a change under plugins/design/shared/page-kit/ or to a skill's
#                      assets/feedback.css or feedback.js runs the @page-kit check; a change to the digest
#                      schema's home (skills/ship-digest/references/digest.schema.json), its copy
#                      (plugins/sdlc/scripts/fixtures/digest.schema.json) or schema-copy.mjs runs @digest-schema;
#                      a change under skills/ship-digest/ or to sdlc's digest-2026-12-19.json runs @digest-day (the
#                      skill's check on that real day); a change to any design skill, or to dev-tools' chrome-extension
#                      or browser-extension-verify, runs @peer-copies (the generated copies one skill holds of another's code);
#                      a change under plugins/context/skills/agent-contracts/ runs the ui-design-system checks,
#                      whose paired check reads that skill
#                      a change under skills/fill-worksheet/, to scripts/worksheet-bundle.mjs or to
#                      docs/references/release.md runs @worksheet-bundle (the builder as one file, T-1380; with
#                      --skills it takes the skill from the copy)
#   --skills <dir>     run the checks in a copy of plugins/design/skills (a scratch tree for a negative control;
#                      @page-kit checks the copies in it against the home in the repository, @digest-schema
#                      the home in it against the sdlc copy in the repository, @peer-copies the design sources and
#                      copies in it and the dev-tools ones in the repository);
#                      the @repo check is not a skill and does not live in the copy, so without --changed it is left
#                      out with a printed line, not run against the real repository
#   --verbose          show individual exclusions, reader selection, launch lines and script coverage
#   --jobs N           checks at once (1 to 4, default 4)
# Local --changed also runs the selected design skills’ browser checks when DESIGN_PLAYWRIGHT points to a
# Playwright project or Playwright is installed in the root. GitHub Actions leaves these to the local gate.
# Browser checks run up to three at once on 12 or more online cores, otherwise one.
# Set DESIGN_BROWSER_JOBS to 1, 2 or 3 to override this independently of --jobs.
# Prints one line per check: "ok   <skill>: <command> (<s>s)", "FAIL <skill>: ..." (with the log tail) or
# "skip <glob> (<files>): <reason>", and "skip <skill>: <command> (<s>s): <reason>" for a check that exits 0 with a line
# "skip: <reason>" because this machine lacks a tool or the network. Exits 1 when a check fails or a check script
# in git is in neither table, else 0.
set -u

repo="$(cd "$(dirname "$0")/.." && pwd)"
# On macOS /usr/bin/git only finds and starts the real Git, about 7 ms a call (T-1627). Put the program folder of that
# Git first on PATH, as Git does itself for the programs it starts. scripts/check-design.sh and check.sh hold the same rule.
if [ "$(uname -s)" = Darwin ] && [ "$(command -v git)" = /usr/bin/git ] &&
   git_folder=$(git --exec-path) && "$git_folder/git" --version >/dev/null 2>&1; then
  PATH="$git_folder:$PATH"
fi
echo "git: $(command -v git)"
skills="$repo/plugins/design/skills"
scratch=""
changed=""
jobs=4
verbose=0
while [ $# -gt 0 ]; do
  case $1 in
    --changed) changed=${SDLC_BASE_SHA:-HEAD}; case ${2:-} in "" | --*) ;; *) changed=$2; shift ;; esac ;;
    --skills) skills=$(cd "${2:?--skills takes a directory}" && pwd) || exit 2; scratch=1; shift ;;
    --verbose) verbose=1 ;;
    --jobs) jobs=${2:?--jobs takes a number}; shift ;;
    *) echo "usage: check-design.sh [--changed [<base>]] [--skills <dir>] [--jobs N] [--verbose]" >&2; exit 2 ;;
  esac
  shift
done

case $jobs in 1|2|3|4) ;; *) echo "--jobs must be 1 to 4" >&2; exit 2 ;; esac

# The checks: <skill>|<folder inside the skill>|<command>. Every one runs headless with no arguments. The skill @repo is
# the repository root: its command runs there (stubs only, no browser).
CHECKS='ui-colors|.|node scripts/check.mjs
brand-system|.|node --test scripts/brand-system.test.mjs
creative-team|.|node --test scripts/reconcile.test.mjs
ui-design-system|.|node --test
design-crit|.|python3 -m doctest tests/handoff.md
ui-design-system|.|node scripts/check-packages.mjs fixture
ui-design-system|.|node scripts/check-packages.mjs pair
ui-geometry|.|node --test
ui-geometry|.|node scripts/docs.mjs --check
ui-geometry|.|node scripts/terms.mjs --check
ui-geometry|.|node scripts/check-emit-browser.mjs
ui-geometry|.|node scripts/check-narrow-panel.mjs
ui-materials|.|node scripts/check.mjs
ui-content|.|node scripts/check.mjs
ui-interaction-dev|.|node --test
ui-anatomy|.|node scripts/check-arguments.mjs
ui-anatomy|.|node scripts/check-records.mjs
ui-showcase-bento|.|node --test
ui-docs-site|.|node scripts/test.mjs --no-browser
ui-iconographer|.|node --test evals/proof.test.mjs
ui-iconographer|.|node --test tests/decisions.test.mjs
ui-iconographer|.|node --test --test-concurrency=1 tests/icon-author-gap.test.mjs tests/icon-axes.test.mjs tests/icon-badge-placement.test.mjs tests/icon-curve-limits.test.mjs tests/icon-curves.test.mjs tests/icon-drift.test.mjs tests/icon-family-blend.test.mjs tests/icon-geometry.test.mjs tests/icon-lifecycle.test.mjs tests/icon-lookup.test.mjs tests/icon-modifiers.test.mjs tests/icon-parts.test.mjs tests/icon-record-map.test.mjs tests/icon-rules.test.mjs tests/icon-shared-parts.test.mjs tests/pickup-art.test.mjs tests/pickup-exchange.test.mjs tests/pickup.test.mjs
ui-iconographer|.|node --test tests/author.test.mjs
ui-style-frames|.|node --test evals/boards.test.mjs
ui-style-frames|.|node --test tests/tiles.test.mjs
ui-showcase-bento|.|node scripts/check-fixtures.mjs
ui-showcase-bento|.|node scripts/terms.mjs --check
ui-frameworks|.|node scripts/tokens.mjs --check
ui-frameworks|.|node scripts/manifests.mjs --check
ui-frameworks|.|node scripts/lint-recipes.mjs
ui-frameworks|.|node scripts/check-structure.mjs
ui-frameworks|.|python3 scripts/verify-kit.py icons
ui-frameworks|.|python3 scripts/verify-kit.py commands
ui-kit-inspector|examples/inspector-panel|node --test examples/geometry.test.mjs
wireframe-review|.|node scripts/generate-geometry.mjs --check
wireframe-review|.|node scripts/selftest.mjs
wireframe-review|.|node scripts/check-no-legacy.mjs
wireframe-review|.|python3 -B scripts/check-source-submission.py
wireframe-review|.|node scripts/check-token-membership.mjs
wireframe-review|.|node scripts/check-context-reader.mjs
wireframe-review|.|node scripts/check-experimental-boundary.mjs
wireframe-review|.|node scripts/check-review-ids.mjs
wireframe-review|.|node scripts/check-corpus-graph.mjs
wireframe-review|.|node scripts/check-implementation-ownership.mjs
wireframe-review|.|node scripts/check-review-patterns.mjs
component-variants|.|node scripts/check-build.mjs
fill-worksheet|.|node --test scripts/reconcile.test.mjs
ship-digest|.|node scripts/check.mjs
svg-figure-authoring|.|node --test
make-figma-agent-connector|.|node --test scripts/bridge.test.mjs
@repo|.|bash scripts/test-design-browser.sh
@linked-commands|.|node plugins/design/skills/ui-geometry/scripts/linked-commands.mjs
@page-kit|.|node plugins/design/shared/page-kit/sync.mjs --check
@voice-copy|.|node plugins/brand-design/skills/authoring-voice/scripts/copy-voice.mjs --check --and-skill
@digest-schema|.|node plugins/design/skills/ship-digest/scripts/schema-copy.mjs --check
@digest-day|.|node plugins/design/skills/ship-digest/scripts/check.mjs --input plugins/sdlc/scripts/fixtures/digest-2026-12-19.json
@worksheet-bundle|.|node scripts/worksheet-bundle.mjs selftest
@peer-copies|.|node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs --check'

# Check scripts in git that the gate does not run: <glob under skills/>|<reason>. First match wins.
SKIPS='wireframe-review/scripts/check-*.mjs|reads process.argv or loads Playwright: a scoped fixture routed by references/workflows/build-checks.md
explore-variants/scripts/check.mjs|browser check: needs a scratch Playwright project (plugins/design/AGENTS.md › Checks)
fill-worksheet/scripts/check.mjs|browser check: needs a scratch Playwright project (plugins/design/AGENTS.md › Checks)
ui-interaction-dev/scripts/check-inputs.mjs|browser check: needs a scratch Playwright project (plugins/design/AGENTS.md › Checks)
ui-anatomy/scripts/check-page.mjs|checks a page in a browser: needs a page and Playwright
ui-anatomy/scripts/check-rules.mjs|browser check: needs a scratch Playwright project (plugins/design/AGENTS.md › Checks)
ui-content/scripts/check-examples-browser.mjs|browser check: needs a scratch Playwright project (plugins/design/AGENTS.md › Checks)
ui-docs-site/scripts/check-page.mjs|checks a page in a browser: needs a page and Playwright; scripts/test.mjs runs it
ui-geometry/scripts/check-conditions-browser.mjs|browser check: needs a Playwright project (plugins/design/AGENTS.md › Checks)
ui-geometry/scripts/check-fit-browser.mjs|browser check: needs a Playwright project (plugins/design/AGENTS.md › Checks)
ui-iconographer/scripts/check-type-specimen.mjs|browser check: needs a scratch Playwright project (plugins/design/AGENTS.md › Checks)
ui-kit-inspector/scripts/check-jig.mjs|checks a jig page in Chromium: needs a page and Playwright
ui-kit-inspector/scripts/check-token-inventory.mjs|checks a token reference page in Chromium: needs a page and Playwright
ui-materials/scripts/check-paint.mjs|browser check: needs a scratch Playwright project (plugins/design/AGENTS.md › Checks)'

logs=$(mktemp -d "${TMPDIR:-/tmp}/check-design.XXXXXX") || exit 2
trap 'rm -rf "$logs"' EXIT
faults=$logs/faults
# Keep the first diagnostics for each failed job together, even across the browser gate.
show_faults() {
  if [ -s "$faults" ]; then
    echo "Design failures:"
    cat "$faults"
  fi
}

# Every check script git knows is run or skipped with a reason; a new one fails the gate until it is listed.
# Count matched files, not glob patterns. Verbose mode shows the reason for each group.
unlisted=0; skipped=""
while IFS= read -r path; do
  rel=${path#plugins/design/skills/}; skill=${rel%%/*}; inner=${rel#*/}; covered=""
  while IFS='|' read -r s dir cmd; do
    [ "$s" = "$skill" ] || continue
    case $cmd in *"${inner##*/}"*) covered=1 ;; "node --test") case $inner in *.test.mjs) covered=1 ;; esac ;; esac
  done <<EOF
$CHECKS
EOF
  if [ -z "$covered" ]; then
    k=0
    while IFS='|' read -r glob reason; do
      k=$((k + 1))
      # shellcheck disable=SC2254
      case $rel in $glob) covered=1; skipped="$skipped $k"; break ;; esac
    done <<EOF
$SKIPS
EOF
  fi
  [ -n "$covered" ] || { echo "FAIL $rel: a check script the gate neither runs nor skips; list it in scripts/check-design.sh" | tee -a "$faults"; unlisted=1; }
done < <(git -C "$repo" ls-files 'plugins/design/skills/*/scripts/check*.mjs' 'plugins/design/skills/*.test.mjs')
left_out=0; k=0
while IFS='|' read -r glob reason; do
  k=$((k + 1)); c=0
  for x in $skipped; do [ "$x" = "$k" ] && c=$((c + 1)); done
  left_out=$((left_out + c))
  [ "$verbose" = 0 ] || [ "$c" = 0 ] || echo "skip $glob ($c): $reason"
done <<EOF
$SKIPS
EOF
[ "$verbose" = 1 ] || echo "design: $left_out scripts left out of headless checks (--verbose lists reasons)"

# A lexical comparison silently skips the CLI through a symlink to the skill.
python3 - "$skills" <<'PY' || exit 1
from pathlib import Path
import os, re, sys

bad = re.compile(r'\b(?:resolve|pathToFileURL)\s*\(\s*process\.argv\s*\[\s*1\s*\]\s*\)')
failed = False
for folder, dirs, files in os.walk(sys.argv[1]):
    dirs[:] = [d for d in dirs if d not in ('node_modules', '.git')]
    for name in files:
        if not name.endswith(('.js', '.mjs', '.cjs')):
            continue
        path = Path(folder, name)
        source = path.read_text()
        if 'import.meta.url' in source and bad.search(source):
            print(f'FAIL {path}: resolve the real entry path before comparing it with the module URL')
            failed = True
sys.exit(failed)
PY

# The skills to run.
want=""
partial_audit=0
browser_skills=""
if [ -n "$changed" ]; then
  paths=$( { git -C "$repo" diff --name-only --no-renames "$changed" -- && git -C "$repo" ls-files --others --exclude-standard --full-name; } ) || exit 2
  # The recorded day is also a browser input, even when no skill file changed.
  browser_skills=$(printf '%s\n' "$paths" | sed -n '
    s#^plugins/design/skills/\([^/]*\)/.*#\1#p
    s#^plugins/sdlc/scripts/fixtures/digest-2026-12-19\.json$#ship-digest#p
  ' | sort -u)
  # Dependents: a skill B whose .mjs or .js code names a path inside a changed skill A is selected with A: A, then
  # one of A's own top-level entries, joined by "/" or as quoted join() arguments ('A', 'scripts'). A list of skill
  # names ('A', 'ui-colors') or a mention in prose is not a path. B is not followed in turn.
  direct_skills=$browser_skills
  for a in $direct_skills; do
    top=$(git -C "$repo" ls-files "plugins/design/skills/$a" | sed "s#^plugins/design/skills/$a/##" | cut -d/ -f1 | sort -u | paste -sd'|' -)
    [ -n "$top" ] || continue
    readers=$(git -C "$repo" grep -lE "(^|[^A-Za-z0-9_-])$a(/|['\"\`] *, *['\"\`])($top)" -- 'plugins/design/skills/*.mjs' 'plugins/design/skills/*.js' | sed -n 's#^plugins/design/skills/\([^/]*\)/.*#\1#p')
    for reader in $readers; do
      [ "$verbose" = 0 ] || [ "$reader" = "$a" ] || echo "selected $reader: code reads $a"
    done
    browser_skills=$(printf '%s\n%s\n' "$browser_skills" "$readers" | sed '/^$/d' | sort -u)
  done
  if printf '%s\n' "$paths" | grep -qxE 'scripts/(check-design\.sh|check-skill-tests\.py)'; then
    want=$(printf '%s\n' "$CHECKS" | cut -d'|' -f1 | sort -u)
  else
    partial_audit=1
    want=$browser_skills
    if printf '%s\n' "$paths" | grep -qxE 'scripts/((test|check)-design-browser|test-check-design)\.sh'; then
      want=$(printf '%s\n@repo\n' "$want" | sed '/^$/d' | sort -u)
    fi
    if printf '%s\n' "$paths" | grep -qE '^plugins/design/(shared/page-kit/|skills/[^/]+/assets/feedback\.(css|js)$)'; then
      want=$(printf '%s\n@page-kit\n' "$want" | sed '/^$/d' | sort -u)
    fi
    if printf '%s\n' "$paths" | grep -qxE 'plugins/design/skills/ship-digest/(references/digest\.schema\.json|scripts/schema-copy\.mjs)|plugins/sdlc/scripts/fixtures/digest\.schema\.json'; then
      want=$(printf '%s\n@digest-schema\n' "$want" | sed '/^$/d' | sort -u)
    fi
    if printf '%s\n' "$paths" | grep -qE '^plugins/(design/skills/ship-digest/|sdlc/scripts/fixtures/digest-2026-12-19\.json$)'; then
      want=$(printf '%s\n@digest-day\n' "$want" | sed '/^$/d' | sort -u)
    fi
    if printf '%s\n' "$paths" | grep -qE '^plugins/(design/skills|dev-tools/skills/(chrome-extension|browser-extension-verify))/'; then
      want=$(printf '%s\n@peer-copies\n' "$want" | sed '/^$/d' | sort -u)
    fi
    if printf '%s\n' "$paths" | grep -qE '^plugins/design/skills/[^/]+/scripts/.*\.mjs$'; then
      want=$(printf '%s\n@linked-commands\n' "$want" | sed '/^$/d' | sort -u)
    fi
    if printf '%s\n' "$paths" | grep -qE '^plugins/(brand-design/skills/authoring-voice|design/skills/ui-content)/'; then
      want=$(printf '%s\n@voice-copy\n' "$want" | sed '/^$/d' | sort -u)
    fi
    if printf '%s\n' "$paths" | grep -qE '^(plugins/design/skills/fill-worksheet/|scripts/worksheet-bundle\.mjs$|docs/references/release\.md$)'; then
      want=$(printf '%s\n@worksheet-bundle\n' "$want" | sed '/^$/d' | sort -u)
    fi
    if printf '%s\n' "$paths" | grep -q '^plugins/context/skills/agent-contracts/'; then
      want=$(printf '%s\nui-design-system\n' "$want" | sed '/^$/d' | sort -u)
    fi
  fi
  echo "changed since $changed: ${want:-no design skill}" | tr '\n' ' '; echo
else
  want=$(printf '%s\n' "$CHECKS" | cut -d'|' -f1 | sort -u)
  if [ -n "$scratch" ]; then
    want=$(printf '%s\n' "$want" | grep -vx @repo)
    echo "skip @repo: --skills $skills is a copy of the skills; @repo runs from the repository root, not from the copy (--changed selects it when the diff touches the browser scripts or check-design.sh)"
  fi
fi

# The companion skill of ui-design-system's paired check: another plugin, so not in a --skills copy.
export AGENT_CONTRACTS="${AGENT_CONTRACTS:-$repo/plugins/context/skills/agent-contracts}"

start=$(date +%s)
# T-1455: keep the trace beside each job log. A --skills copy is not the
# checkout whose files the inventory lists.
audit="$repo/scripts/check-skill-tests.py"
# Some gate tests copy the shell script alone into a minimal repository.
if [ ! -f "$repo/scripts/plugin-tests.py" ] || [ -n "$scratch" ]; then audit=""; fi
if [ -n "$audit" ]; then
  python3 "$audit" prepare "$logs" --design || exit 2
  # When the gate changes, audit the full inventory. CHECKS may have lost
  # the last row for a skill that still has tests (T-1578).
  if [ "$partial_audit" = 1 ]; then printf '%s\n' "$want" >"$logs/selected"; fi
fi
# Approximate seconds on macOS (T-1616). These only decide start order.
# Keep the original row number for the audit, logs and report.
estimate() {
  case "$1:$2" in
    @repo:*) echo 176 ;;
    ui-colors:*) echo 100 ;;
    "ui-frameworks:python3 scripts/verify-kit.py commands") echo 54 ;;
    @linked-commands:*) echo 25 ;;
    make-figma-agent-connector:*) echo 21 ;;
    "ui-showcase-bento:node --test") echo 17 ;;
    @worksheet-bundle:*) echo 12 ;;
    ui-iconographer:*proof.test.mjs) echo 9 ;;
    wireframe-review:*check-token-membership.mjs|ui-showcase-bento:*check-fixtures.mjs) echo 8 ;;
    ui-frameworks:*tokens.mjs*|svg-figure-authoring:*) echo 5 ;;
    "ui-design-system:node --test"|ui-design-system:*pair|brand-system:*|ui-geometry:*check-emit-browser.mjs|\
    ship-digest:*|@digest-day:*|@peer-copies:*) echo 4 ;;
    "ui-geometry:node --test"|ui-geometry:*check-narrow-panel.mjs|ui-docs-site:*|@voice-copy:*) echo 3 ;;
    ui-design-system:*fixture|ui-content:*|ui-anatomy:*check-arguments.mjs|wireframe-review:*check-review-patterns.mjs) echo 2 ;;
    creative-team:*|ui-materials:*|ui-anatomy:*check-records.mjs|ui-frameworks:*check-structure.mjs|\
    ui-frameworks:*icons|wireframe-review:*selftest.mjs|wireframe-review:*check-source-submission.py) echo 1 ;;
    *) echo 0 ;;
  esac
}

n=0
while IFS='|' read -r skill dir cmd; do
  printf '%s\n' "$want" | grep -qx "$skill" || continue
  n=$((n + 1))
  printf '%s|%s|%s|%s|%s\n' "$(estimate "$skill" "$cmd")" "$n" "$skill" "$dir" "$cmd"
done >"$logs/rows" <<EOF
$CHECKS
EOF
sort -t '|' -k1,1nr -k2,2n "$logs/rows" >"$logs/queue" || exit 2

running=0
launching=""
pending=""
stop_queue() {
  # An interrupt can arrive between fork and saving $!.
  if [ -n "$launching" ]; then pending=$1; return; fi
  trap '' INT TERM HUP
  local pid
  if [ "$running" -gt 0 ]; then
    for pid in "${pids[@]}"; do kill -TERM -- "-$pid" 2>/dev/null; done
    sleep 1
    for pid in "${pids[@]}"; do
      kill -KILL -- "-$pid" 2>/dev/null
      wait "$pid" 2>/dev/null
    done
  fi
  exit "$1"
}
trap 'stop_queue 130' INT
trap 'stop_queue 143' TERM
trap 'stop_queue 129' HUP

# Bash 3.2 has no wait -n. Check only the occupied slots, then collect
# the actual exit status, including a signal or a failed exec.
reap_one() {
  local k rc
  while :; do
    for k in "${!pids[@]}"; do
      if ! kill -0 "${pids[k]}" 2>/dev/null; then
        wait "${pids[k]}" 2>/dev/null; rc=$?
        echo "$rc|$((SECONDS - starts[k]))|${rows[k]}" >"$logs/$k.rc" || stop_queue 2
        unset 'pids[k]'
        running=$((running - 1))
        return
      fi
    done
    sleep 0.05
  done
}

while IFS='|' read -r _ i skill dir cmd; do
  while [ "$running" -ge "$jobs" ]; do reap_one; done
  case $skill in @*) here=$repo ;; *) here=$skills/$skill/$dir ;; esac
  case $skill in
    @page-kit | @digest-schema | @peer-copies | @worksheet-bundle) cmd="$cmd --skills $skills" ;;
    @digest-day) cmd="node $skills/ship-digest/${cmd#*/ship-digest/}" ;;
  esac
  rows[i]="$skill|$dir|$cmd"
  starts[i]=$SECONDS
  # A separate process group lets an interrupt stop the check and its children.
  launching=1
  set -m
  (
    if [ "$skill" = @linked-commands ]; then export DESIGN_LINK_SKILLS="$skills"; fi
    if [ -n "$audit" ] && [ "${skill#@}" = "$skill" ]; then
      export SKILL_TRACE="$logs/$i.seen" PYTHONPATH="$logs${PYTHONPATH:+:$PYTHONPATH}"
      export NODE_OPTIONS="--require=\"$logs/trace.cjs\"${NODE_OPTIONS:+ $NODE_OPTIONS}"
    fi
    # Refresh Bash's cached environment so _ does not name the polling sleep.
    export AGENT_CONTRACTS
    # shellcheck disable=SC2086
    cd "$here" && exec $cmd
  ) </dev/null >"$logs/$i.log" 2>&1 &
  pids[i]=$!
  set +m
  running=$((running + 1))
  launching=""
  [ -z "$pending" ] || stop_queue "$pending"
done <"$logs/queue"
while [ "$running" -gt 0 ]; do reap_one; done
trap - INT TERM HUP

failed=0
i=1
while [ "$i" -le "$n" ]; do
  IFS='|' read -r rc secs skill dir cmd <"$logs/$i.rc"
  where=$skill; [ "$dir" = . ] || where="$skill/$dir"
  if [ "$rc" = 0 ] && grep -q '^skip: ' "$logs/$i.log"; then
    echo "skip $where: $cmd (${secs}s): $(sed -n 's/^skip: //p' "$logs/$i.log" | head -n 1)"
  elif [ "$rc" = 0 ]; then
    echo "ok   $where: $cmd (${secs}s)"
  else
    echo "FAIL $where: $cmd (exit $rc, ${secs}s)" | tee -a "$faults"
    if [ "$verbose" = 1 ]; then
      { grep -E '^ *(FAIL|fail|not ok|✖)|Error' "$logs/$i.log" || tail -n 15 "$logs/$i.log"; } | head -n 15 | sed 's/^/     | /'
    fi
    {
      { grep -E '^ *(FAIL|fail|not ok|✖)|Error' "$logs/$i.log" || cat "$logs/$i.log"; } | head -n 5 | sed 's/^/     | /'
      case $skill in @*) here=$repo ;; *) here=$skills/$skill/$dir ;; esac
      printf 'retry: (cd %q && ' "$here"
      case "$skill:$cmd" in
        @linked-commands:*) printf 'DESIGN_LINK_SKILLS=%q ' "$skills" ;;
        "ui-design-system:node scripts/check-packages.mjs pair") printf 'AGENT_CONTRACTS=%q ' "$AGENT_CONTRACTS" ;;
      esac
      read -r -a words <<<"$cmd"
      printf '%q ' "${words[@]}"
      echo ')'
    } >>"$faults"
    failed=$((failed + 1))
  fi
  i=$((i + 1))
done

if [ -n "$audit" ]; then
  python3 "$audit" report "$logs" --design >"$logs/report" || unlisted=1
  if [ "$verbose" = 1 ]; then
    cat "$logs/report"
  else
    # Drop only the path-to-job rows and timing. Never truncate an audit failure.
    awk '!(/^plugins\/design\/skills\// && /\t/) && !/^skill-tests: .* added work /' "$logs/report"
  fi
  grep '^FAIL ' "$logs/report" >>"$faults" || :
fi
# Releases exercise the full browser suite separately.
if [ -n "$browser_skills" ] && [ "${GITHUB_ACTIONS:-}" != true ]; then
  pw=${DESIGN_PLAYWRIGHT:-$repo}
  if [ ! -f "$pw/node_modules/playwright/package.json" ] || [ ! -f "$pw/node_modules/playwright-core/index.mjs" ]; then
    echo "skip design browser checks: Playwright unavailable. Set DESIGN_PLAYWRIGHT to the scratch project."
  else
    if [ "${DESIGN_BROWSER_JOBS+x}" = x ]; then
      case $DESIGN_BROWSER_JOBS in
        1|2|3) browser_jobs=$DESIGN_BROWSER_JOBS; reason=DESIGN_BROWSER_JOBS ;;
        *) echo "DESIGN_BROWSER_JOBS must be 1, 2 or 3" >&2; show_faults; exit 2 ;;
      esac
    else
      cores=$(getconf _NPROCESSORS_ONLN 2>/dev/null) || cores=""
      if [ "$cores" -ge 12 ] 2>/dev/null; then
        browser_jobs=3; reason="$cores cores, at least 12"
      elif [ "$cores" -gt 0 ] 2>/dev/null; then
        browser_jobs=1; reason="$cores cores, fewer than 12"
      else
        browser_jobs=1; reason="core count unavailable"
      fi
    fi
    echo "design browser jobs: $browser_jobs ($reason)"
    browser="$repo/scripts/check-design-browser.sh"
    bash "$browser" "$pw" --skills "$skills" --changed-skills "$browser_skills" --direct-skills "$direct_skills" --jobs "$browser_jobs" 2>&1 | tee "$logs/browser" |
      while IFS= read -r line; do
        case $line in
          "start "*|"selected "*|"     | "*) [ "$verbose" = 1 ] || continue ;;
        esac
        echo "$line"
      done
    if [ "${PIPESTATUS[0]}" != 0 ]; then
      # Each browser failure ends in the inventory id understood by --only.
      while IFS= read -r line; do
        case $line in
          "FAIL "*)
            echo "$line"
            id=${line##*\[}
            if [ "$id" != "$line" ]; then
              printf 'retry: bash %q %q --skills %q --only %q\n' "$browser" "$pw" "$skills" "${id%\]}"
            fi ;;
          "     | "*) echo "$line" ;;
        esac
      done <"$logs/browser" >>"$faults"
      # The browser gate used to exit here without a result line. Count
      # its failing checks, or the gate itself for a launch error.
      browser_failed=$(grep -c '^FAIL ' "$logs/browser")
      [ "$browser_failed" -gt 0 ] || browser_failed=1
      failed=$((failed + browser_failed))
      n=$((n + browser_failed))
    fi
    n=$((n + $(grep -c '^ok   ' "$logs/browser")))
  fi
fi

show_faults
echo "design gate: $n checks, $failed failed, $(( $(date +%s) - start ))s"
[ "$failed" = 0 ] && [ "$unlisted" = 0 ]
