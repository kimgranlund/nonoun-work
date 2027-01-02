#!/usr/bin/env bash
# Plugin checks: level-table and agent consistency, the generated Claude and Codex agent definitions (claude_roles.py, codex_roles.py) and the claude_roles.py selftest, the dispatch.py selftest (prepare parity with the run.sh dry run, gate refusals, attempt records; record parity with a stub-claude run.sh run, invalid and failed results, strays, cleanup), the coverage_check, roots.py, tickets.py, ticket_issues.py (the issue store: a fake gh on PATH, roots sharing a fake remote, mutation tests), board.py,
# results.py, evals.py, proposals.py, steps.py, redck.py, order.py, task_paths.py (the /ask sweep and /dig resolver in three layouts), fanout.py, gate_lock.py, lanes.py, onboard.py, traces.py, messages.py, footprint.py, fleet_collect.py, session_record.py, solo_stats.py, fleet_detect.py, daily_report.py (a fake gh; a dedupe and a redaction mutant must fail), digest.py (a synthetic repo and a fake gh, one case per learning source and a negative control per rule, gh unavailable, and the committed 2026-12-19 sample), fleet_config.py, fleet_status.py, issue_sweep.py (offline, a fake gh on PATH), report.py, specgate.py, cite_check.py, verify_scope.py, prompt_lint.py (prompt references, one negative per rule), reply_lint.py (reply rules, one observed-red fixture per rule), plan_check.py (the plan-doc rules, one observed mutant per rule), compaction_handoff.py (the compaction handoff section: its three write refusals, replace, clear, and stale status), plan_doc.py, plan_done.py (the plan-doc stop condition, one case per truth-table row), loosened.py (the signs of a loosened check: one case and one removed rule each), settings_check.py (every reader of the project settings goes through roots.py: one case per command, one reader at a time put back), and supervisor.py selftests (fanout: throwaway repos and a stub driver, no model
# call), the budget.py selftest (per-ticket budget meter), the changelog.py selftest (one entry file per change; every rule removed once), the solo_run.py selftest (solo cost capture; stub claude), the run.sh selftest (result numbering, stream-json result pick, Bash timeout env; stub claude, no model call), the hook selftest
# (block-background.sh with Bash, Agent, and Monitor fixtures, block-publish.sh, block-pattern-kill.sh, block-stray-worktree.sh, block-repo-format.sh, block-disk-scan.sh, block-role-write.sh, block-role-rm.sh, close-role-stdin.sh, warn-risky-change.sh, and block-role-spawn.sh on fixture JSON, with the _role.sh resolver), the
# hook live probe selftest
# (hook-live-probe.sh --selftest: offline, a stub claude; the live probe spends a model call and
# never runs here), the check_pool.py selftest, the wtroot.py selftest (worktree root, owner markers, crash sweep) and the
# migrate-worktrees.sh selftest (the legacy .worktrees/ and .claude/worktrees/ to sibling-root migration on a fixture repo), the skill proofs
# (checks-that-bite rollback_proof.py and cache_probe.py gate, architect resource_budget_example.py --self-test, and in this repository the
# dev-tools app-as-cli recording_proof.py, stale_target_proof.py, halfway_save_proof.py and test_check_app.py, the input-request test_input_request.py and all tests of model-gateway), the fleet_doctor.py selftest, the release fixture archive selftest
# (release-fixture-selftest.py), and in this repository the test commands of scripts/plugin-tests.json and of each skill's own plugin-tests.json (T-1350), scripts/check-packaging.py (it runs the static part of scripts/check_skill_independence.py), its selftest (T-1315) and the
# selftest of check_skill_independence.py (T-1289), the selftest of scripts/release-check-local.py (T-1352), a shellcheck pass,
# plugin manifest validation.
# Usage: check.sh [--fast] [--changed [<base>]] [--rerun] [--jobs N]. The jobs run in parallel through check_pool.py (--jobs N, else SDLC_CHECK_JOBS,
# else the core count), each job's output printed whole in list order, then the failed jobs with the first one named.
# --fast runs only the jobs tagged fast (structure, generated-file parity, the quick selftests): the builder and CI tier.
# --changed [<base>] runs only the jobs check_select.py picks for `git diff --name-only --no-renames <base>` (both paths of a rename) (default $SDLC_BASE_SHA when set, else HEAD) plus
# untracked files: the incremental tier during a ticket. Its separate .changed record is only for --rerun.
# --fast --changed <base> is the land gate of this repository (T-1351): the fast jobs known to read what the landing changes, and every fast job for a
# new path, or one it does not know or cannot prove (the docstring of check_select.py, Landing). When selecting fails, either form runs every fast job.
# What it leaves out, the full jobs included, runs at a release: the full run, every job.
# A full or --fast run writes the run record .sdlc/runtime/check-last.json (head sha, a tree hash of the tracked, dirty and
# untracked files, each job's exit code, seconds and optional not_run reason). A run here always runs its jobs: check.sh reads no gate receipt, so a release proves its own tree (T-1269). --rerun reruns the record's failed and not run jobs plus the ones check_select.py
# picks for the paths changed since the recorded tree, and merges the results back into the record. Jobs are listed slowest first so the long ones start at once.
# The fanout.py, dispatch.py, lanes.py and ticket_issues.py selftests run as shard jobs (`selftest --shard i/n`, shards.py); the shards-closure
# job fails when a case is in no shard job or in two.
set -uo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
# On macOS /usr/bin/git only finds and starts the real Git, about 7 ms a call (T-1627). Put the program folder of that
# Git first on PATH, as Git does itself for the programs it starts. scripts/check-design.sh and check.sh hold the same rule.
if [ "$(uname -s)" = Darwin ] && [ "$(command -v git)" = /usr/bin/git ] &&
   git_folder=$(git --exec-path) && "$git_folder/git" --version >/dev/null 2>&1; then
  PATH="$git_folder:$PATH"
fi
tier=full
fallback=${SDLC_CHECK_FALLBACK:-}
unset SDLC_CHECK_FALLBACK
jobs=""
changed=""
rerun=""
while [ $# -gt 0 ]; do
  case $1 in
    --fast) tier=fast ;;
    --jobs) jobs=${2:-}; shift ;;
    --changed) changed=${SDLC_BASE_SHA:-HEAD}; case ${2:-} in "" | --*) ;; *) changed=$2; shift ;; esac ;;
    --rerun) rerun=1 ;;
    *) echo "usage: check.sh [--fast] [--changed [<base>]] [--rerun] [--jobs N]" >&2; exit 2 ;;
  esac
  shift
done
if [ -n "$rerun" ] && [ "$tier" = fast ]; then
  echo "usage: check.sh --rerun takes no --fast; it reruns the record's own tier" >&2
  exit 2
fi
broken=0  # 1 when a job is missing from the list, which turns a green run red
list="$(mktemp -d "${TMPDIR:-/tmp}/sdlc-check.XXXXXX")" || exit 2
results="$(mktemp "${TMPDIR:-/tmp}/sdlc-check-results.XXXXXX")" || exit 2
trace=""
trap 'rm -rf "$list" "$results" ${trace:+"$trace"}' EXIT
# A plugin copy may have only a few repository scripts. A checkout must
# keep the scripts it shipped, even after a staged deletion.
repo_script() {
  local name=$1 file=$2 repo="$root/../.." rel="scripts/${2##*/}"
  if [ -e "$repo/.git" ]; then
    [ -f "$file" ] && return 0
    if [ -f "$repo/scripts/check-design.sh" ] || git -C "$repo" cat-file -e "HEAD:$rel" 2>/dev/null ||
       { [ "$rel" = scripts/plugin-tests.py ] && [ -f "$repo/scripts/plugin-tests.json" ]; }; then
      echo "check.sh: $name missing $rel" >&2
      broken=1
      return 1
    fi
  fi
  echo "skip: $name ($rel requires a repository checkout with the script)"
  return 1
}

excluded=""  # Only explicit platform and repository guards can omit a selected batch job.
n=0
job() { # job <fast|full> <name> <command...>: queue one job; --fast leaves out the full ones
  local t=$1
  shift
  [ "$tier" = fast ] && [ "$t" = full ] && return 0
  local arg
  for arg in "$@"; do
    case "$arg" in
      "$root"/../../scripts/*) repo_script "$1" "$arg" || return 0 ;;
    esac
  done
  n=$((n + 1))
  printf '%s\0' "$@" >"$list/$(printf '%03d' "$n")"
}
job full fanout-1 python3 "$root/scripts/fanout.py" selftest --shard 1/4
job full fanout-2 python3 "$root/scripts/fanout.py" selftest --shard 2/4
job full fanout-3 python3 "$root/scripts/fanout.py" selftest --shard 3/4
job full fanout-4 python3 "$root/scripts/fanout.py" selftest --shard 4/4
job full traces python3 "$root/scripts/traces.py" selftest
job full dispatch-1 python3 "$root/scripts/dispatch.py" selftest --shard 1/3
job full dispatch-2 python3 "$root/scripts/dispatch.py" selftest --shard 2/3
job full dispatch-3 python3 "$root/scripts/dispatch.py" selftest --shard 3/3
job full run-selftest bash "$root/scripts/run-selftest.sh"
# T-1631: 10 lanes jobs share the same pool. Case weights are measured seconds rounded to at least one.
job full lanes-1 python3 "$root/scripts/lanes.py" selftest --shard 1/10
job full lanes-2 python3 "$root/scripts/lanes.py" selftest --shard 2/10
job full lanes-3 python3 "$root/scripts/lanes.py" selftest --shard 3/10
job full lanes-4 python3 "$root/scripts/lanes.py" selftest --shard 4/10
job full lanes-5 python3 "$root/scripts/lanes.py" selftest --shard 5/10
job full lanes-6 python3 "$root/scripts/lanes.py" selftest --shard 6/10
job full lanes-7 python3 "$root/scripts/lanes.py" selftest --shard 7/10
job full lanes-8 python3 "$root/scripts/lanes.py" selftest --shard 8/10
job full lanes-9 python3 "$root/scripts/lanes.py" selftest --shard 9/10
job full lanes-10 python3 "$root/scripts/lanes.py" selftest --shard 10/10
job full messages python3 "$root/scripts/messages.py" selftest
job full supervisor python3 "$root/scripts/supervisor.py" selftest
job full tickets python3 "$root/scripts/tickets.py" selftest
job full ticket_issues-1 python3 "$root/scripts/ticket_issues.py" selftest --shard 1/7
job full ticket_issues-2 python3 "$root/scripts/ticket_issues.py" selftest --shard 2/7
job full ticket_issues-3 python3 "$root/scripts/ticket_issues.py" selftest --shard 3/7
job full ticket_issues-4 python3 "$root/scripts/ticket_issues.py" selftest --shard 4/7
job full ticket_issues-5 python3 "$root/scripts/ticket_issues.py" selftest --shard 5/7
job full ticket_issues-6 python3 "$root/scripts/ticket_issues.py" selftest --shard 6/7
job full ticket_issues-7 python3 "$root/scripts/ticket_issues.py" selftest --shard 7/7
job full gate_lock python3 "$root/scripts/gate_lock.py" selftest
# The test commands of the plugins without a gate of their own (T-1350), all fast: scripts/plugin-tests.json and each
# skill's own plugin-tests.json name them. Guard the queue builder as well as its jobs.
if repo_script plugin-tests "$root/../../scripts/plugin-tests.py"; then
  job fast plugin-tests python3 "$root/../../scripts/plugin-tests.py" check
  job fast plugin-tests-selftest python3 "$root/../../scripts/plugin-tests.py" selftest
  queued="$(python3 "$root/../../scripts/plugin-tests.py" queue "$list" "$n")" && n=$((n + queued)) || {
    echo "check.sh: plugin-tests.py queue failed, so the test commands of the other plugins do not run: this run is red" >&2
    broken=1
  }
fi
job fast steps python3 "$root/scripts/steps.py" selftest
job fast codex-selftest python3 "$root/scripts/codex-selftest.py"
job fast hook-selftest bash "$root/scripts/hook-selftest.sh"
job fast reorg python3 "$root/scripts/reorg.py" selftest
job fast solo_run python3 "$root/scripts/solo_run.py" selftest
job fast fleet_status python3 "$root/scripts/fleet_status.py" selftest
job fast report python3 "$root/scripts/report.py" selftest
job fast hook-live-probe bash "$root/scripts/hook-live-probe.sh" --selftest
job fast rule_proofs python3 "$root/scripts/rule_proofs.py" selftest
job fast redck python3 "$root/scripts/redck.py" selftest
job fast lifecycle-selftest python3 "$root/scripts/lifecycle-selftest.py"
job fast onboard python3 "$root/scripts/onboard.py" selftest
job fast roots python3 "$root/scripts/roots.py" selftest
job fast check.py python3 "$root/scripts/check.py" "$root"
job fast verify_scope python3 "$root/scripts/verify_scope.py" selftest
job fast docs_check python3 "$root/scripts/docs_check.py" selftest
job fast specgate python3 "$root/scripts/specgate.py" selftest
job fast proposals python3 "$root/scripts/proposals.py" selftest
job fast board python3 "$root/scripts/board.py" selftest
job fast inventory python3 "$root/scripts/inventory.py" selftest
job fast evals python3 "$root/scripts/evals.py" selftest
job fast fleet_collect python3 "$root/scripts/fleet_collect.py" selftest
job fast session_record python3 "$root/scripts/session_record.py" selftest
job fast plan_done python3 "$root/scripts/plan_done.py" selftest
job fast plan_check python3 "$root/scripts/plan_check.py" selftest
job fast results python3 "$root/scripts/results.py" selftest
job fast rename_refs python3 "$root/scripts/rename_refs.py" selftest
job fast prompt_lint python3 "$root/scripts/prompt_lint.py" selftest
job fast order python3 "$root/scripts/order.py" selftest
job fast task_paths-ask python3 "$root/scripts/task_paths.py" selftest ask
job fast task_paths-dig python3 "$root/scripts/task_paths.py" selftest dig
job fast footprint python3 "$root/scripts/footprint.py" selftest
job fast fleet_detect python3 "$root/scripts/fleet_detect.py" selftest
job fast daily_report python3 "$root/scripts/daily_report.py" selftest
job fast digest python3 "$root/scripts/digest.py" selftest "$root/scripts/fixtures/digest-2026-12-19.json"
job fast cost_estimate python3 "$root/scripts/cost_estimate.py" selftest
job fast compaction_handoff python3 "$root/skills/plan/scripts/compaction_handoff.py" selftest
job fast solo_stats python3 "$root/scripts/solo_stats.py" selftest
job fast issue_sweep python3 "$root/scripts/issue_sweep.py" selftest
job fast reply_lint python3 "$root/scripts/reply_lint.py" selftest
job fast promote python3 "$root/scripts/promote.py" selftest
job fast plan_doc python3 "$root/scripts/plan_doc.py" selftest
job fast fleet_config python3 "$root/scripts/fleet_config.py" selftest
job fast coverage_check python3 "$root/skills/decompose/scripts/coverage_check.py" selftest
job fast codex_roles-generate python3 "$root/scripts/codex_roles.py" generate --check
job fast claude_roles python3 "$root/scripts/claude_roles.py" selftest
job fast claude_roles-generate python3 "$root/scripts/claude_roles.py" generate --check
job fast cite_check python3 "$root/scripts/cite_check.py" selftest
job fast changelog python3 "$root/scripts/changelog.py" selftest
job fast settings_check python3 "$root/scripts/settings_check.py" selftest
job fast loosened python3 "$root/scripts/loosened.py" selftest
job fast budget python3 "$root/scripts/budget.py" selftest
job fast removal-sites python3 -B "$root/scripts/removal_sites.py"
job fast gate_receipt python3 "$root/scripts/gate_receipt.py" selftest
job fast check_select python3 "$root/scripts/check_select.py" selftest
job fast check_pool python3 "$root/scripts/check_pool.py" selftest
job fast shards python3 "$root/scripts/shards.py" selftest
job fast shards-closure python3 "$root/scripts/shards.py" check "$root/scripts/check.sh"
job fast wtroot python3 "$root/scripts/wtroot.py" selftest
job fast migrate-worktrees bash "$root/scripts/migrate-worktrees.sh" --selftest
job fast rollback_proof python3 "$root/skills/checks-that-bite/scripts/rollback_proof.py"
job fast cache_probe python3 "$root/skills/checks-that-bite/scripts/cache_probe.py" gate
job fast resource_budget_example python3 "$root/skills/architect/references/resource_budget_example.py" --self-test
job fast grill-example bash -c 'cd "$1" && python3 -B -m doctest tests/records.md' grill-example "$root/skills/grill"
job fast onboard-example bash -c 'cd "$1" && python3 -B -m doctest tests/onboard.md' onboard-example "$root/skills/onboard"
job fast checking-rules-example bash -c 'cd "$1" && python3 -B -m doctest tests/proof.md' checking-rules-example "$root/skills/checking-rules"
job fast checks-that-bite-example bash -c 'cd "$1" && python3 -B -m doctest tests/control.md' checks-that-bite-example "$root/skills/checks-that-bite"
job fast plan-verification-example bash -c 'cd "$1" && python3 -B -m doctest tests/measure.md' plan-verification-example "$root/skills/plan-verification"
job fast fleet-doctor-example bash -c 'cd "$1" && python3 -B -m doctest tests/records.md' fleet-doctor-example "$root/skills/fleet-doctor"
job fast fleet-retro-example bash -c 'cd "$1" && python3 -B -m doctest tests/records.md' fleet-retro-example "$root/skills/fleet-retro"
job fast review-traces-example bash -c 'cd "$1" && python3 -B -m doctest tests/records.md' review-traces-example "$root/skills/review-traces"
job fast clarify-example bash -c 'cd "$1" && python3 -B -m doctest tests/shop.md' clarify-example "$root/skills/clarify"
job fast decompose-example bash -c 'cd "$1" && python3 -B -m doctest tests/shop.md' decompose-example "$root/skills/decompose"
job fast ticket-example bash -c 'cd "$1" && python3 -B -m doctest tests/shop.md' ticket-example "$root/skills/ticket"
job fast handoff-format-example bash -c 'cd "$1" && python3 -B -m doctest tests/steps.md' handoff-format-example "$root/skills/handoff-format"
job fast report-example bash -c 'cd "$1" && python3 -B -m doctest tests/records.md' report-example "$root/skills/report"
job fast board-example bash -c 'cd "$1" && python3 -B -m doctest tests/records.md' board-example "$root/skills/board"
job fast fleet-status-example bash -c 'cd "$1" && python3 -B -m doctest tests/records.md' fleet-status-example "$root/skills/fleet-status"
job fast fanout-example bash -c 'cd "$1" && python3 -B -m doctest tests/lanes.md' fanout-example "$root/skills/fanout"
job fast run-plan-example bash -c 'cd "$1" && python3 -B -m doctest tests/resume.md' run-plan-example "$root/skills/run-plan"
job fast scout-launchers bash -c 'python3 -B "$1/tests/test_launchers.py"' scout-launchers "$root/skills/scout" "$root/skills/dig" "$root/skills/research" "$root/skills/architect"
job fast fix-retry bash -c 'python3 -B "$1/tests/test_retry.py"' fix-retry "$root/skills/fix"
job fast chain-ask bash -c 'python3 -B "$1/tests/test_ask.py"' chain-ask "$root/skills/chain" "$root/skills/ask" "$root/skills/agent"
job fast bench-setup bash -c 'python3 -B "$1/tests/test_setup.py"' bench-setup "$root/skills/bench"
# The dev-tools app-as-cli proofs (T-1140): this repository only; an installed sdlc plugin has no dev-tools beside it.
# The guard is the sibling's manifest, not the proof files (T-1146): a deleted proof keeps its job, which then fails
# naming the missing path, instead of silently dropping out of the list.
if [ -f "$root/../dev-tools/.claude-plugin/plugin.json" ]; then
  job fast recording_proof python3 "$root/../dev-tools/skills/app-as-cli/scripts/recording_proof.py"
  job fast stale_target_proof python3 "$root/../dev-tools/skills/app-as-cli/scripts/stale_target_proof.py"
  job fast halfway_save_proof python3 "$root/../dev-tools/skills/app-as-cli/scripts/halfway_save_proof.py"
  # The checker, its reference and the example files are named for the same reason as below (T-1333).
  job fast app_as_cli_checker python3 -B "$root/../dev-tools/skills/app-as-cli/scripts/test_check_app.py" "$root/../dev-tools/skills/app-as-cli/scripts/check_app.py" "$root/../dev-tools/skills/app-as-cli/references/checker.md" "$root/../dev-tools/skills/app-as-cli/examples/sound/app.json" "$root/../dev-tools/skills/app-as-cli/examples/sound/todo.py" "$root/../dev-tools/skills/app-as-cli/examples/sound/store.py" "$root/../dev-tools/skills/app-as-cli/examples/faulty/app.json" "$root/../dev-tools/skills/app-as-cli/examples/faulty/board.py" "$root/../dev-tools/skills/app-as-cli/examples/faulty/files.py" "$root/../dev-tools/skills/app-as-cli/references/language.md" "$root/../dev-tools/skills/app-as-cli/references/the-doors.md" "$root/../dev-tools/skills/app-as-cli/scripts/stale_target_proof.py"
  # The script, template and saved issue are named so that --changed runs the test when one of them changes (T-1324).
  job fast input_request python3 "$root/../dev-tools/skills/input-request/scripts/test_input_request.py" "$root/../dev-tools/skills/input-request/scripts/input_request.py" "$root/../dev-tools/skills/input-request/templates/issue.md" "$root/../dev-tools/skills/input-request/scripts/fixtures/issue-696.json" "$root/../dev-tools/skills/input-request/SKILL.md"
  # All tests of the skill, also later ones (T-1347). --changed picks the job by the skill folder it names. Without a
  # test it fails here, because `node --test` calls that a success.
  job fast model_gateway bash -c '[ -n "$(find "$1" -name "*.test.ts")" ] || { echo "no *.test.ts in $1" >&2; exit 1; }; node --test "$1/**/*.test.ts"' model_gateway "$root/../dev-tools/skills/model-gateway"
else
  excluded="recording_proof stale_target_proof halfway_save_proof app_as_cli_checker input_request model_gateway"
fi
# The repository gate: docs/ conforms to docs/layout.md (this repository only; a consumer install has no docs/layout.md beside it).
if [ -f "$root/../../docs/layout.md" ] && [ -e "$root/../../.git" ]; then job fast docs-repo python3 "$root/scripts/docs_check.py" --root "$root/../.."; else excluded="$excluded docs-repo"; fi
# The repository's own changelog.d/ entries: well formed, none left over from a release (T-1272; this repository only, as above).
if [ -f "$root/../../CHANGELOG.md" ] && [ -e "$root/../../.git" ]; then job fast changelog-repo python3 "$root/scripts/changelog.py" check --root "$root/../.."; else excluded="$excluded changelog-repo"; fi
# The context-review probe gate (T-1174): every model-invocable skill has 2 positive and 1 near-miss probe in
# scripts/context_review_probes.json (this repository only; an installed sdlc plugin has no repo-level scripts/ beside it).
job fast context_review python3 "$root/../../scripts/context_review.py" selftest
# The packaging gate (T-1233): the marketplace catalogs, manifests, skill size and description limits (this repository only;
# an installed sdlc plugin has no repo-level scripts/ beside it, so the job is skipped there and the run says so).
job fast packaging python3 "$root/../../scripts/check-packaging.py"
job fast packaging-selftest python3 "$root/../../scripts/check-packaging.py" --selftest
# Each skill works from its own folder (T-1289): the check's own selftest; its static part runs in the packaging job.
job fast skill-independence python3 "$root/../../scripts/check_skill_independence.py" selftest
# The local release check (T-1352): its selftest runs stand-ins, never this script or the design gate. This repository only, as above.
job fast release-check-local python3 "$root/../../scripts/release-check-local.py" selftest
job fast prepare-release python3 -B "$root/../../scripts/test_prepare_release.py"
job fast join-prs python3 -B "$root/../../scripts/test_join_prs.py"
job fast check-handover python3 -B "$root/../../scripts/test_check_handover.py"
job fast process-groups python3 -B "$root/../../scripts/test_process_groups.py"
job fast python-warnings python3 "$root/../../scripts/check-python-warnings.py" --quick
# Name the standalone skill folders and shared parser so --changed selects the date cases.
job fast iso-dates python3 -B "$root/../../scripts/test_iso_dates.py" --inputs "$root/../context/skills/classify-and-resolve" "$root/../context/skills/evaluation-system" "$root/../context/skills/context-fog-of-war" "$root/../dev-tools/skills/product-metadata" "$root/scripts/iso_dates.py" "$root/scripts/gate_lock.py"
job fast coordination-look python3 -B "$root/../../scripts/test_coordination_look.py"
job fast read-release-back python3 -B "$root/../../scripts/test_read_release_back.py"
job fast fill-release-report python3 -B "$root/../../scripts/test_fill_release_report.py"
job fast spelling python3 "$root/../../scripts/check_spelling.py"
job fast settle-prs python3 -B "$root/../../scripts/test_settle_prs.py"
job fast file-tickets python3 -B "$root/../../scripts/test_file_tickets.py"
job fast ticket-costs python3 -B "$root/../../scripts/test_ticket_costs.py"
job fast python-limits python3 -B "$root/../../scripts/test_python_limits.py" "$root/../context/skills/cross-repo-review" "$root/../dev-tools/skills/product-metadata" "$root/scripts/json_limits.py" "$root/../dev-tools/skills/skill-report-card/scripts/json_limits.py"
# Each Node.js command of a skill asks for the version its guide names (T-1652). A file of another plugin selects it.
job fast node-limits node "$root/../../scripts/test_node_limits.mjs"
job fast fleet_doctor python3 "$root/scripts/fleet_doctor.py" selftest
job fast release-fixture python3 "$root/scripts/release-fixture-selftest.py" archive --fixture "$root/skills/handoff-format/references/release-fixture.py"
if command -v shellcheck >/dev/null; then
  job fast shellcheck shellcheck --severity=warning "$root"/scripts/*.sh "$root"/hooks/*.sh
else
  excluded="$excluded shellcheck"
  echo "skip: shellcheck not installed"
fi
job fast plugin-validate claude plugin validate "$root"
echo "git: $(command -v git)"
# T-1455: observe skill jobs in this checkout only, never installed copies.
audit="$root/../../scripts/check-skill-tests.py"
# A joined batch has its own private run, including observations from an
# interrupted pool. Never pass its directory down to nested checks.
batch=${SDLC_BATCH_DIR:-}
batch_retry=${batch:+${SDLC_BATCH_RETRY:-}}
unset SDLC_BATCH_DIR SDLC_BATCH_RETRY
if repo_script check-skill-tests "$audit" && [ -z "$batch" ]; then
  trace="$(mktemp -d "${TMPDIR:-/tmp}/skill-tests.XXXXXX")" || exit 2
fi
if [ -n "$batch" ]; then
  [ -n "$changed" ] && [ -z "$rerun$fallback" ] && [ "$tier" = full ] && [ -f "$audit" ] || exit 2
  python3 "$root/../../scripts/release-check-local.py" _batch_queue "$batch" "$list" "$excluded" || exit 2
  base_sha="$changed"
  trace="$batch/audit"
  trap 'rm -rf "$list" "$results"' EXIT
elif [ -n "$changed" ] && [ -z "$rerun" ]; then
  base_sha=$(git -C "$root" rev-parse --verify --end-of-options "$changed^{commit}" 2>/dev/null)
  landing=""
  [ "$tier" = fast ] && landing=--landing
  SKILL_SELECTION=${trace:+"$trace/selected"} python3 "$root/scripts/check_select.py" prune "$list" "$changed" ${landing:+"$landing"}
  rc=$?
  [ "$rc" = 3 ] && exit "$broken"
  if [ "$rc" != 0 ]; then
    echo "changed: selecting the jobs failed (exit $rc), so every fast job runs"
    rm -rf "$list" "$results" ${trace:+"$trace"}
    export SDLC_CHECK_FALLBACK=1
    exec bash "$root/scripts/check.sh" --fast ${jobs:+--jobs "$jobs"}
  fi
fi
if [ -n "$rerun" ]; then
  SKILL_SELECTION=${trace:+"$trace/selected"} python3 "$root/scripts/check_select.py" rerun "$list" "$results" "$changed"
  rc=$?
  # Pin the scope before running: a simultaneous whole run must never receive partial results.
  if grep -qx changed "$results"; then tier=changed; fi
  [ "$rc" = 3 ] && exit "$broken"
  [ "$rc" = 0 ] || exit "$rc"
fi
if [ -n "$trace" ]; then
  python3 "$audit" prepare "$trace" --queue "$list" || exit 2
fi
state=""
[ -z "$fallback$batch_retry" ] && state="$(python3 "$root/scripts/check_select.py" snapshot 2>/dev/null)"
set --
record="$results"
if [ -n "$batch" ]; then
  record="$batch/final"
  set -- --checkpoint "$batch/plan" "$batch/results"
fi
python3 "$root/scripts/check_pool.py" run "$list" ${jobs:+--jobs "$jobs"} --results "$record" "$@"
rc=$?
# Do not save a green run record for a tree with an unobserved test.
if [ -n "$trace" ]; then python3 "$audit" report "$trace" || exit 1; fi
# A fresh batch still supplies the ordinary --changed record for check.sh
# --rerun. A retry's shorter queue must never replace it.
if [ -n "$state" ] && [ -s "$record" ]; then
  set --
  if [ -n "$changed" ] && [ -z "$rerun" ]; then
    set -- --changed "$changed" "$base_sha"
  elif [ -n "$rerun" ]; then
    set -- --merge
  fi
  # shellcheck disable=SC2086 # state is `<sha> <tree>`, two words by design
  python3 "$root/scripts/check_select.py" record "$record" "$tier" $state "$@" ||
    echo "check: warning: the run record was not written" >&2
elif [ -z "$state" ] && [ -z "$fallback$batch_retry" ]; then
  echo "check: no run record (not a git checkout)"
fi
[ "$rc" = 0 ] && rc=$broken
exit "$rc"
