#!/usr/bin/env python3
"""The pre-launch half of run.sh for Claude sub-agent dispatch (Python 3.9+).

  dispatch.py lane-brief <lane> --goal "<what the change is for>" [--solo-model MODEL]
  dispatch.py prepare [--dry-run] [--approved "<who: why>"] <role> <level> <handoff.md>
  dispatch.py record [--no-result] [--agent-id ID] [--tokens N] [--tool-uses N] [--duration-ms N] <dispatch.json>
                                          run again after an exit 3 (invalid result) once the role corrected its report file: it closes the same
                                          attempt completed and replaces its runs.jsonl row; an unchanged file exits 2 (T-1252)
                                          run again for a completed attempt whose resumed agent used more tokens: the same agent's row
                                          takes the higher cost, usage and duration, no second row; else exit 2 (T-1296)
                                          a completed verifier whose report changed since record is priced the same way, then exit 2: the new
                                          report is not recorded and a new verdict needs a new verifier run (T-1314)
                                          for a solo_run.py dispatch (no attempt file) record prices the solo row, clears the live marker
                                          and, the first time, removes the run's scratch folder; recorded again, it keeps it (T-1318)
  dispatch.py record --update <dispatch.json>   re-record a completed attempt whose agent was resumed by SendMessage and rewrote its
                                          report (a ui-designer changes-required review; builder, ui-designer and solo only): re-add the header, validate, store the new
                                          result_sha256, and for a builder rewrite end-sha so the verifier's Diff range ends at the fix;
                                          no new runs.jsonl line (T-0714), its row repriced as above (T-1296). Exit 0 ok, 2 an attempt not completed or no result file, 3 invalid
  dispatch.py advance [record flags] <dispatch.json>   record, then drop a pruned role from the queue (prints TaskStop task_id=<name>),
                                          then steps.py next on its step dir: prepare the next builder or verifier and print its
                                          dispatch JSON, or print `stop: <action> <reason>` (T-0645); a ticket-level completion (T-0688):
                                          an L2 or L3 solo prepares the ticket verifier and prints its JSON, a solo whose report says blocked
                                          prints `stop: blocked <report>: <line>` and prepares nothing (T-0760), one that says `already fixed: ...` prints the close line with
                                          `--reason` and prepares nothing (T-0810), an L1 solo or a verifier pass
                                          prints `next: close <task dir> (...)`, a verifier fail `stop: fail <result>; ...`, a ui-designer
                                          review `next: <verdict> <result>` or `stop: changes-required <result>; ... record --update ...`; any other role `next: <hint>`
                                          (T-0732) a pre_verify_role in .sdlc/config whose pre_verify_paths the build touches: steps.py next
                                          prints review and advance prepares that role on a generated pre-verify.md before the verifier
  dispatch.py started --agent-id ID <dispatch.json>   store the spawned sub-agent's id in its running attempt, so status can show its last activity (T-0476)
  dispatch.py ui-mode < <hook input>      the mode, report path and, with no mode, the reason for the ui-designer run that made this tool call,
                                          for hooks/block-role-write.sh (T-1301): see ui_mode
  dispatch.py prune [--root DIR] [--done NAME | --add NAME | --forget-stale | --all]   the queue of finished sub-agents to stop (T-0368); --done also closes the agent's host lane (T-0453)
  dispatch.py status <handoff dir>        each attempt: running, completed, failed, orphaned (also a running one whose ticket is done or dropped,
                                          T-0796), or interrupted; a running one with a stored agent id and a
                                          transcript also shows `last activity <age>`, and `silent` after 30 minutes without a write (T-0476);
                                          a running one past its role's time budget ends `over-budget <age> (budget <n>m)` (T-0555)
  dispatch.py wait [--timeout S] <dispatch.json>   block until the result file is non-empty or the attempt leaves running, then print
                                          its status line (exit 0); exit 1 with a `wait: timeout` line after S seconds (T-0733)
  dispatch.py recover <handoff dir>       mark orphaned attempts interrupted (run_lifecycle.py's recovery text), then one `over-budget:` line per
                                          running attempt past its role's time budget, naming the check (a stdin wait, a stall) and the person
  dispatch.py recover --root DIR [--open] the same for every attempt under DIR/.sdlc, with each orphan's prepare command (T-0414);
                                          --open skips closed (done or dropped) ticket folders, so history is not rewritten (T-0438)
  dispatch.py resume [--root DIR] <name>  the ladder for an orphan: SendMessage by name, by id, then a new attempt
  dispatch.py resume --limit <name>       mark a running attempt that stopped on a spend or session limit `limit-stopped`, write
                                          <role>-<level>.limit with the resume call (SendMessage by name keeps its context) and the
                                          prepare command; refused for an attempt that is not running or has a result (T-0537).
                                          A limit-stopped attempt can still be recorded once the resumed agent reports.
  dispatch.py settle-held <verifier result> --by <owner> --evidence <repo-relative path> [--ref <ref>]...
                                          append `## Settled by owner` to a `deferred: <owner>` held fail, one line per held ref, so
                                          steps.py open, fanout.py land and tickets.py close read the refs as pass (T-0684); exit 2 and
                                          nothing written for any other result, another owner, a missing or absolute evidence path, or a
                                          review record whose Verdict is not pass or pass-with-notes
  dispatch.py selftest [--shard i/n] [--list]

prepare runs every gate and decision run.sh makes before it launches a role and prints a dispatch JSON the
factory passes to the Agent tool (design: docs/planning/sdlc/subagent-mode.md sections 1 to 3). It launches
nothing and never edits run.sh. Order, as in run.sh: row lookup, preflight, family rules, mailbox notice,
goal precheck, unfilled-handoff gate, replan cap, link check, lane gate, spec gate, budget gate, time gate, lane guidance
check, then the one write section.
Records dir (T-0540): every record prepare and record write (result, attempt, dispatch record, .running, .limit,
base-sha, end-sha, runs.jsonl) goes in order.records_dir of the handoff dir, <nearest .sdlc>/runtime/tasks/<task>/ (a legacy
task dir that already holds records keeps them in place), in the checkout that owns them (owned_records: the handoff dir
at the same path in wtroot.owner_tree, the ticket's lane when one exists, else the execution tree; T-0750), so a
--tree <lane> prepare for a main-checkout handoff records in the lane; the brief's Artifacts dir line names it. The handoff gates
read the handoff dir, and skips.md stays in the task folder (order.task_dir; steps.skips_path, the lane twin of a main-checkout
task folder a lane owns, T-0787). status and recover map a task or step
dir to its records dir; status reads the owner tree's twin of it when that holds attempts (T-0755).

  row lookup   role:level must be a pipeline row of adapters/claude/levels.json (solo is dispatched by
               T-0284); agents/<role>-<level>.md must exist and every skill its role file declares must exist.
  preflight    the handoff exists and the current directory is a git work tree with a commit.
  family       a verifier never runs on the newest build's model family (a Fable or Sonnet build moves it to
               Opus, an Opus build moves it to Sonnet, same effort); a plan-reviewer never on the newest
               planner's (an Opus planner moves it to Fable, a Fable planner to Opus, same effort; a Sonnet
               planner or none keeps the row, Fable high). Both read the first model=<[a-z]*> token of the newest result by order.py (a dir with no builder result reads its newest `role solo` runs.jsonl record: a Sonnet solo gets an Opus verifier, an Opus solo a Sonnet one); a
               verifier whose dir holds no builder result reads the highest-numbered live step-<n>/ that
               holds one (step-<n>.superseded-<k>/ is left out).
  row change   (T-0537) the row's model or effort differs from the last runs.jsonl line of the same role and
               level in the handoff dir: one stderr line `row changed: <role> <level> was <m>/<e>, now <m>/<e>`.
  goal         planner or plan-reviewer on a task handoff: steps.py precheck.        Refusal exit 2.
  unfilled     any role on a task handoff.md whose front matter type has a ticket template (T-0399): a line copied
               from that template (tickets.unfilled_line, the rule tickets.py check warns with), or the template's
               own Goal text under ## Goal, refuses with one line naming file:line. Exit 2. A handoff with no
               ticket front matter passes.
  replan       (T-0553) planner: when the records dir already holds two planner results (the first plan and the one
               replan), prepare refuses, exit 2, with two `dispatch.py: replan cap:` lines naming the count and
               --approved "<who: why>" (the person's call: split the ticket, approve one more replan, or drop scope).
               --approved, else SDLC_REPLAN_APPROVED, lets planner run <n+1> through and, once the attempt is written,
               appends `replan approved: planner run <n+1>: <who: why>` once to the task's skips.md; a dry run writes
               nothing. Each further planner run needs its own approval. Step handoffs are not planner results.
  links        builder or verifier on a step handoff: steps.py lint <step dir> (T-0379). Every cited .sdlc path
               must exist, and a report of the step's own prior attempt must name its step-<n>.superseded-<k>
               folder. Refusal exit 2.
  lane         planner, builder, plan-reviewer on a solo-lane ticket: steps.py lane --check, exit 5, unless
               SDLC_LANE_OVERRIDE="<reason>" (appended once to skips.md, carried as lane_override).
  specgate     plan-reviewer: specgate.py check, exit 2, unless SDLC_SPECGATE=off (carried as specgate).
  budget       budget.py report: warn or over with no ack, exit 4. No budget or no ticket proceeds.
  time         (T-0555) any role on a ticket whose `size:` has a time budget (TICKET_MINUTES: L1 60m, L2 120m, L3 420m,
               L4 840m, L5 1680m of agent time). Used time is each runs.jsonl row's duration_ms, else its closed attempt
               record's started_at to finished_at, over the ticket's records dir and folder, once per attempt_id. At or past
               the ceiling prepare refuses, exit 2, with two `dispatch.py: time budget:` lines (check the last role for a stdin
               wait or a stall, ask the person; a headless lane stops the ticket as blocked). --approved "<who: why>", else
               SDLC_TIME_APPROVED, lets the role through and appends `time budget approved: <used>m of <ceiling>m: <who: why>`
               to the ticket folder's skips.md; each such line raises the ceiling to <used> plus one budget. A dry run writes
               nothing. No ticket or no size proceeds. The refusal and status include check queue minutes from
               retained gate_lock receipts for the charged attempt ids, counting overlaps once (T-1643). Missing
               records mean unknown. Waiting is always charged in full.
  guidance     (T-0655) any role whose execution tree is a linked (lane) worktree: each backticked repo-relative path in the
               handoff that ends in SKILL.md, AGENTS.md, CLAUDE.md or CONTEXT.md (T-0919) or starts with .agents/ or .claude/skills/ must exist in
               that tree but held by the main checkout or the lane's .lane.json `into` branch, else exit 5 with one `guidance
               missing in lane: <path> (present on <branch> at <sha7>)` line each; a path held nowhere does not refuse
               (T-0674), nor one the lane's diff since its recorded base deleted or renamed (T-0794); no record is written. An
               AGENTS.md or CLAUDE.md that differs from the main checkout's prints `lane guidance differs: <file>` on stderr
               and adds a Guidance line to the brief. The main checkout is never checked.
  lock         replaces run_lifecycle.py's directory lock. Under a brief file lock, every running attempt
               record in the records dir whose parent pid is dead is marked interrupted and recovered; one
               whose parent is alive refuses, exit 2. A second prepare therefore cannot start while a
               dispatched role is unrecorded. A refusal writes no new file (a dead-parent recovery
               before the refusal still marks that old record interrupted).

Names. The result stem is <role>-<level>, or <role>-<level>-<k> for the lowest free k >= 2, where a stem is
taken when any file <stem>.* sits in the records dir (run_lifecycle.py's rule, a superset of run.sh's
.md and .request.json check, so an interrupted attempt's record bumps k and is never overwritten). The
Agent name is <ticket number>[-s<n>]-<role>-<level>[-<k>] (T-0363: what differs comes first, the attempt last; a
task with no ticket id uses its dir name, cut to fit 64 characters, in place of the number; s<n> marks a step dir).
The prompt's first line is a title of at most 50 characters (`T-0153 harness coverage | builder L3 | try 2`), line 2 is
the Handoff line, and the description is the ticket id, role, level and first title words (3 to 5 words), per
docs/references/subagent-list-style.md. Records are keyed by the stem: <stem>.attempt.json and <stem>.dispatch.json, beside the handoff.

Records. <stem>.attempt.json holds run_lifecycle.py's keys with status running, transport subagent, and
parent_pid (SDLC_DISPATCH_PARENT_PID, else the first ancestor process named claude, else the first ancestor
that is not a shell or python; never the short-lived tool shell). <stem>.dispatch.json holds subagent_type,
name, model, effort, prompt (the brief), result, tmp_prefix, base_sha, and what T-0278 needs to write the
runs.jsonl line (lane_override, specgate, handoff_sha256, routing_reason). Both records carry plugin_version, the
running plugin manifest version (plugin_min.running, T-0678), which record compares. A builder or verifier also writes
base-sha as run.sh does. prepare also writes the running marker <role>-<level>.running (the epoch start in whole
seconds, as run.sh writes it) beside the handoff, so warn-handoff-edit.sh freezes the handoff while the attempt
runs; record clears it when it closes the attempt completed or failed (a no-result record leaves it), and recover
clears it when it marks the attempt interrupted (T-0505). --dry-run prints the JSON and writes nothing (no marker
either), takes no lock, and skips recovery.

Brief. The run.sh prompt (Handoff, Artifacts dir), then a Report file line and a one-line pointer line (T-0646), then a Tree line, a
throwaway-worktree prefix line (<worktree root>/tmp/<Agent name>, wtroot.py root), a scratch line
($TMPDIR/sdlc/<repo key>/<Agent name>), the search scope line (SEARCH_SCOPE, T-0702), and for builder and verifier a Base sha line,
since a sub-agent cannot read SDLC_BASE_SHA from its environment; the line tells it to run a command naming
$SDLC_BASE_SHA after `export SDLC_BASE_SHA=<base> &&` (T-0735). A verifier for a ticket with a ready ref
(refs/sdlc/ready/<id>, lanes.py ready, T-0590) also gets `Review sha: <its sha>`, stored as review_sha, and takes Base sha
from the `Lane-Base:` line of that snapshot commit when it is an ancestor and the handoff names no base (T-0717); prepare says so on stderr when the tree has
moved since the pin (stale). With `write_areas: on` in .sdlc/config prepare first pins the ticket's lane as it stands,
uncommitted work included, unless the ref already holds that state (T-1287, lanes.pin_review; a dry run pins nothing), and
lanes.py finish lands only the content its newest pass judged; the verifier's prompt also asks for a `## Loosened checks` section
(T-1297, results.LOOSENED_NOTE), which finish reads. A verifier whose records dir holds end-sha (written by record for a completed builder: the
tree's HEAD when clean, else a tree hash built with a temporary index, T-0661) also gets `Diff range: <base>..<end>`
(`git diff <base> <tree>` for a tree hash; base..Review sha when it has one), stored as diff_range. A verifier at L1 or L2 for a solo
ticket of size L1 or L2 whose every acceptance criterion holds a command span gets the SCOPE_DIFF line (`Scope: diff`, T-0799;
diff_scoped) only under an uncommented `verifier_scope: diff` line in .sdlc/config (off by default, T-0812), unless its newest verifier result starts For the next attempt with `escalate: full`. Every brief carries a Report file line (a verifier's since T-0330, every role's since T-0646):
the result path the role writes with the Write tool before it ends; record fails the run with a message naming that path when it is missing,
also when stdin is only the pointer. The line also says the file carries no header (record adds it, T-0538) and names
`results.py validate <file> --role <role> --headerless`. The pointer line asks for a final message of one line, `<role> <status> <path>`.
The prefix line says rm of scratch output under that prefix is allowed and refused elsewhere (hooks/block-role-rm.sh).
A builder whose step scope names a path a folder contract (AGENTS.md or CONTEXT.md) routes to a repo skill (steps.routed_skills against Tree, T-0648) also
gets `Repo skills for this step: <path>, ...` (repo_skills_line; solo_run.py adds the same line to a solo brief); a repo with
no routing lines gets no such line.
A role whose Tree is a lane worktree whose AGENTS.md or CLAUDE.md differs from the main checkout's gets one line per file,
`Guidance: read <Tree>/<file>; it overrides the auto-attached main checkout copy` (T-0655), since the host auto-attaches
the main checkout copy.
The last line is the role's wall-clock budget (T-0555), `Time budget: <n>m wall clock for <role> <level>`, from ROLE_MINUTES
(3x the median recorded duration of that role and level, floor 10 minutes; 60 for a row with no record); prepare stores it
as time_budget_min in the dispatch and the attempt, and status and recover flag a running or completed attempt past it. Nothing is killed.

Exit codes as run.sh: 0 ok, 2 usage, preflight, goal, replan cap, time budget, spec gate, or a running attempt, 4 budget, 5 lane.

record is the post-launch half (T-0278, design section 3). It takes <stem>.dispatch.json and the sub-agent's
result: the file the role wrote at the dispatch's result path, else stdin when that file is missing or empty,
else (with --transcript) the transcript's last assistant message; a max_tokens stop is refused as truncated (T-0343)
(stdin with a "## " heading line is a result, any other stdin is the sub-agent's error text, except a one-line placeholder under 40
characters with no error word, which yields to a complete transcript result, T-0685). record never waits on stdin: a tty, a closed
stdin, or a pipe that shows no data or EOF within about a second reads as empty (T-0774), so a non-interactive tool call that leaves
stdin open reaches the transcript. In run.sh's order
it then does the following.
  header       writes <!-- role= level= model= effort= --> from the dispatch over any header the role wrote, then
               the body, to the result path.
  cleanup      removes the worktrees and directory under the dispatch's tmp prefix (only a path under
               the tmp root, <worktree root>/tmp/, or a legacy one: <main checkout>/.claude/worktrees/tmp/,
               <main checkout>/.worktrees/tmp/ or <tree>/.worktrees/tmp/), edited and detached ones too, but keeps the
               prefix and prints `kept <prefix>: <why>` when it holds a locked worktree, one in use, or a checkout this
               repository does not register (T-1283), removes the
               scratch dir, runs the wtroot.py crash sweep (a dead owner past the limit goes, an unmarked folder and one it
               keeps for its content are reported), then reports strays: worktrees and local branches that appeared since
               prepare (its snapshot sits in the attempt record) under a tmp root or on a branch named with the
               role's agent name, the own prefix left out; peers' worktrees and branches, and the
               host-owned trees (~/.codex/worktrees/*, Claude Code's .claude/worktrees/agent-*), are not reported. Report only.
  stale        a handoff sha256 that differs from the one prepare stored prints "stale input: <handoff> changed
               while <role> ran" and sets stale_input. The exit code is unchanged by cleanup, strays, and stale.
  tree_changed (T-1300) for a role of SDLC_READONLY_ROLES (hooks/_role.sh): prepare stores tree_before, the head commit and a tree
               hash of the tracked and untracked files of Tree, in the attempt record; record compares, stores tree_changed
               ({head, files}) there and says on stderr which files changed during the run, the first 10 and a count, and
               a moved head. It names no writer, leaves out the attempt's own records and scratch, and changes no exit code.
               Recorded again, it repeats the stored answer.
  result_sha256 (T-0388) the sha256 of the result file as accepted, after the header write, stored in the attempt
               record and the runs.jsonl line; a later edit no longer matches it. Old records lack the field.
  runs.jsonl   one line with the key set run.sh writes, plus agent_id and cost_reason, with transport subagent;
               loaded_context is {"status":"log absent"} (a sub-agent leaves no stream-json log).
  earlier_fails (T-1176) a verifier resumed by SendMessage from a fail to a pass (--transcript or a found --agent-id transcript, the result
               reading pass): each turn that ended `verifier fail <path>` after a Write of the result has that text saved as
               <role>-<level>-fail-<k>.md beside the result and named as {file, ts} in this field on the one runs.jsonl row, which digest.py's
               verifier source reads as a fail before the pass. A one-turn verifier, one that never failed, or a fresh second attempt has no field.
               cost_usd is estimated from the notice tokens by cost_estimate.py (cost_estimated true, cost_basis
               "tokens x blended"); with no tokens it is null with cost_reason "subagent usage not priced", never zero, the row holds unpriced true and stderr
               says `unpriced: <name> has no cost row; pass --transcript <jsonl>` (T-0402);
               usage holds the notice's subagent_tokens and tool_uses when --tokens or --tool-uses is given; --transcript <jsonl>
               replaces the token count with the transcript's summed usage fields, priced per field (T-0328); with --agent-id and no
               --transcript, the one file <projects>/*/*/subagents/agent-<id>.jsonl is used (T-0446; none or several: unpriced as above).
  validate     results.py validate --role <role>. A defect prints "dispatch.py: <role> result <reason>; see
               <file>", exit 3, and keeps the file and the line; the attempt is failed with exit_code 3. A legacy
               result (T-0678) is the exception: when the attempt's plugin_version is missing or differs from the running
               version and the result has a "## " heading, the defect is a schema change between prepare and record, so
               record prints "legacy-format: <role> result <reason>; prepared under <version or an older plugin>,
               recorded as completed", stores legacy_format: <reason> in the attempt and the runs.jsonl line, and exits 0.
  no result yet  no result file, empty stdin, and no transcript result: record prints `no result yet at <path>; the
               attempt stays running` to stderr and exits 2, writing no log, runs.jsonl line, limit marker, or delivery
               and not closing the attempt; record again once the role writes the file, or pass --no-result (T-0412).
  failed       no result file and no result on stdin: the stdin text is saved as <stem>.log, the attempt is failed
               with exit_code 1 and the text, and no runs.jsonl line is written, as run.sh. --no-result closes an
               attempt with nothing at all this way, with the error `no result file at <path>`; on a solo dispatch (no attempt file)
               it prints `solo failed; live marker cleared` and exits 1 (T-0719). A 429 or session-limit
               text writes <role>-<level>.limit with the prepare command to resume; a later success removes it.
  success      the attempt is completed, the result path is printed, exit 0.
Prune (T-0368). The host keeps a finished sub-agent as an idle, addressable teammate until it is stopped. prepare writes
"prune": true into the dispatch for a one-shot role (scout, researcher, architect, archaeologist, planner, plan-reviewer,
verifier, filer, ui-designer) and false for builder, whose failed run may be resumed (solo and the messenger are false too); --prune and
--no-prune override it. record on exit 0 with prune true prints `prune: <agent name>` and appends {name, agent_id, role,
level, recorded_at, session} to <project>/.sdlc/runtime/prune.json, unless another attempt of that agent is still open or the
result's ## Follow-ups section is not None (a filer is queued either way: its follow-ups are its output, which tickets.py
close consumes, T-0531). `dispatch.py prune` lists the queue with the stop call per entry
(`TaskStop task_id=<name>`, and for a solo, which may be a background agent that already finished, a note that a `No task found` failure is then safe to ignore, T-0746); `--done NAME` removes an entry once stopped; `--add NAME` queues a landed builder or solo
(`fanout.py land` does it for a merged solo, under the newest solo dispatch's name or id, skipping an unnamed solo without an id). The queue
lives in the main checkout, also when the call runs in a linked worktree, and session is CLAUDE_CODE_SESSION_ID (a
sub-agent shares its parent's). See prune --help for automatic cleanup. Above 20 eligible entries it shows the newest
20 first and counts the rest (--all shows all). In a Claude session it shows only that session's entries and includes
`prune: <n> from other sessions not listed; drop them: dispatch.py prune --forget-stale` when others exist;
`--forget-stale` removes those and prints `forgot: <name>` per entry (T-0601). The listing adds `; lane open <path>` to an entry whose host lane (lanes.py) still
exists, and `--done NAME` then closes that lane through lanes.close_lane and prints `closed lane <path> (<reason>)` or
`lane still open: <path> (<reason>)` (T-0453); without a lane it prints nothing more.
Exit codes: 0 ok, 1 failed sub-agent, 2 unreadable dispatch or attempt, an attempt that is not running, or a result
path outside the artifacts dir, 3 invalid result.
Not carried over: the .nvmrc PATH change (a sub-agent inherits the parent's environment) and the skill
appending (the generated definition's skills: list loads them).
"""
import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

if __name__ == '__main__' and sys.argv[1:2] == ['lane-brief']:
    sys.dont_write_bytecode = True  # the plugin itself may be in the checkout

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parent
sys.path.insert(0, str(HERE))
import budget  # noqa: E402
import claude_roles  # noqa: E402
import cost_estimate  # noqa: E402
import iso_dates
import order  # noqa: E402
import plugin_min  # noqa: E402
import results  # noqa: E402
import roots  # noqa: E402
import tickets  # noqa: E402
import run_lifecycle  # noqa: E402
import shards  # noqa: E402
import wtroot  # noqa: E402

SHELLS = ('sh', 'bash', 'zsh', 'dash', 'fish', 'ksh', 'env', 'sudo', 'timeout', 'tmux', 'login')
NAME_MAX = 64
GATES = ('preflight', 'plugin_min', 'goal', 'replan', 'links', 'lane', 'specgate', 'budget', 'time', 'lock')
APPROVAL_RE = re.compile(r'[^:]*[^\s:][^:]*:\s*\S')  # "<who: why>", the rule steps.py lint --approved checks
NAME_RE = re.compile(r'[a-z0-9]+(-[a-z0-9]+)*')
ID_RE = re.compile(r'[0-9]{8}T[0-9]{12}Z-[a-z0-9]+(-[a-z0-9]+)*')
PRUNE_ROLES = ('scout', 'researcher', 'architect', 'archaeologist', 'planner', 'plan-reviewer', 'verifier', 'filer', 'ui-designer')


class Refuse(Exception):
    """A gate refused; rc is the run.sh exit code and lines go to stderr."""

    def __init__(self, rc, *lines):
        super().__init__('\n'.join(lines))
        self.rc = rc
        self.lines = lines


def say(msg):
    print('dispatch.py: ' + msg, file=sys.stderr)


def script(name, *args, cwd=None):
    return subprocess.run([sys.executable, str(HERE / name)] + [str(a) for a in args],
                          capture_output=True, text=True, cwd=cwd)


def git(*args, cwd=None):
    return subprocess.run(['git'] + list(args), capture_output=True, text=True, cwd=cwd)


def model_of(path):
    """The first model=<[a-z]*> token of a result file, as run.sh's grep -o does."""
    m = re.search(r'model=([a-z]*)', Path(path).read_text(encoding='utf-8', errors='replace'))
    return m.group(1) if m else ''


def step_build(directory):
    """Newest builder result of the highest-numbered live step-<n>/ under directory's records dir that holds one."""
    best, built = -1, None
    for sd in order.records_dir(directory).glob('step-*'):
        m = re.fullmatch(r'step-(\d+)', sd.name)
        if not m or not sd.is_dir() or int(m.group(1)) <= best:
            continue
        found = order.newest(str(sd), 'builder')
        if found:
            best, built = int(m.group(1)), found
    return built


def solo_model(directory):
    """The model of the newest `role solo` record in directory/runs.jsonl, else ''."""
    got = [r.get('model') for _, r in order.records(directory) if r.get('role') == 'solo']
    return got[-1] if got and isinstance(got[-1], str) else ''


AGENT_ALIASES = ('sonnet', 'opus', 'haiku', 'fable')


def agent_alias(model):
    """The Agent tool accepts only an alias; map a pinned id such as claude-haiku-5-5 to its family alias.
    On a Max login the alias haiku has resolved to Sonnet 5.5 (docs/reports/haiku-alias-2026-09-30.md), so the
    transcript model field, not this alias, says which model ran."""
    if model in AGENT_ALIASES:
        return model
    m = re.match(r'claude-(sonnet|opus|haiku|fable)(-|$)', model or '')
    return m.group(1) if m else model


def verifier_family(model, other):
    if model == other and model in ('fable', 'sonnet'):
        return 'opus'
    if model == other and model == 'opus':
        return 'sonnet'  # T-0519: an Opus build gets a Sonnet verifier, same effort
    return model


def family(role, model, directory, solo=''):
    if role == 'verifier':
        built = order.newest(str(directory), 'builder') or step_build(directory)
        # a solo ticket has no builder result: its newest runs.jsonl solo record holds the family (T-0284);
        # a sub-agent lane worktree holds none, so fanout.py prep passes --solo-model (T-0356)
        other = model_of(built) if built else (solo_model(directory) or solo)
        return verifier_family(model, other)
    elif role == 'plan-reviewer':
        planned = order.newest(str(directory), 'planner')
        if planned and model == model_of(planned) and model == 'opus':
            return 'fable'
        if planned and model == model_of(planned) and model == 'fable':
            return 'opus'  # T-0519: the row is Fable high, so a Fable planner moves the review to Opus
    return model


def parent_pid():
    """(pid, source): the session that owns this dispatch, so a dead one marks the attempt orphaned."""
    forced = os.environ.get('SDLC_DISPATCH_PARENT_PID', '')
    if forced.isdigit():
        return int(forced), 'env'
    pid, seen, fallback = os.getppid(), 0, None
    while pid > 1 and seen < 32:
        out = subprocess.run(['ps', '-o', 'ppid=,comm=', '-p', str(pid)], capture_output=True, text=True).stdout.strip()
        if not out:
            break
        ppid, _, comm = out.partition(' ')
        name = os.path.basename(comm.strip())
        if 'claude' in comm.lower():
            return pid, 'claude'
        if fallback is None and name and not name.startswith('python') and name.lstrip('-') not in SHELLS:
            fallback = pid
        pid, seen = int(ppid) if ppid.strip().isdigit() else 0, seen + 1
    if fallback:
        return fallback, 'ancestor'
    return os.getppid(), 'ppid'


def slug_of(directory):
    d, step = Path(directory), ''
    m = re.fullmatch(r'step-(\d+)', d.name)
    if m:
        step, d = '-s' + m.group(1), d.parent
    d = order.task_dir(d) or d  # a records dir under runtime/tasks names its task folder
    return (re.sub(r'[^a-z0-9]+', '-', d.name.lower()).strip('-') or 'task'), step


def ticket_label(directory):
    """(id, title) of the ticket that owns directory, ('', '') when it has none (T-0363)."""
    folder = budget.ticket_of(directory)
    meta = (budget.front(folder / 'handoff.md') if folder else None) or {}
    return str(meta.get('id') or '').strip(), re.sub(r'\s+', ' ', str(meta.get('title') or '')).strip()


def agent_name(role, level, directory, k):
    """<ticket number>[-s<n>]-<role>-<level>[-<k>], or <slug>[-s<n>]-<role>-<level>[-<k>] with no ticket: what differs
    between rows comes first, the attempt last, where the host's 24-character cut keeps it (T-0363, subagent-list-style.md)."""
    slug, step = slug_of(directory)
    tid = ticket_label(directory)[0]
    tail = '-%s-%s' % (role, level) + ('-%d' % k if k > 1 else '')
    head = re.sub(r'[^0-9A-Za-z]+', '', tid[2:]) if tid.upper().startswith('T-') and tid[2:].isdigit() else ''
    if not head:
        head = slug[:max(1, NAME_MAX - len(tail) - len(step))].strip('-') or 'task'
    return head + step + tail


def handoff_locator(path):
    """The value of a prompt's `Handoff:` line (T-0504). A path with whitespace is double-quoted so the spawn gate
    (hooks/block-role-spawn.sh) reads it whole; a plain path stays bare, and the gate then reads its first token."""
    path = str(path)
    return '"%s"' % path if re.search(r'\s', path) and '"' not in path else path


def ports_line(tree):
    """The brief's `Ports:` line, with a trailing newline, when tree is a lane that holds a port (lanes.port_of, T-0693); else ''."""
    try:
        import lanes  # local like host_lanes: lanes imports this module only inside a function
        port = lanes.port_of(tree)[0]
    except Exception:  # not a lane, or lanes unreadable: the brief stays as it was
        return ''
    return ('Ports: SDLC_LANE_PORT=%d (this lane\'s own port; start any server on it or on a port derived from it, never a fixed one)\n' % port
            if port else '')


def list_title(directory, role, level, k, limit=50):
    """The first prompt line, at most limit characters: `T-0153 harness coverage | builder L3 | try 2`."""
    tid, title = ticket_label(directory)
    slug, step = slug_of(directory)
    head = ((tid or slug) + (' s' + step[2:] if step else ''))
    tail = ' | %s %s' % (role, level) + (' | try %d' % k if k > 1 else '')
    head = head[:max(1, limit - len(tail))].rstrip('-')
    room = limit - len(head) - len(tail) - 1
    cut = title[:room] if tid and room > 0 else ''
    if cut and len(title) > room and title[room] != ' ' and ' ' in cut:
        cut = cut.rsplit(' ', 1)[0]  # cut at a word, not inside one
    cut = cut.rstrip(' ,.;:-')
    return (head + (' ' + cut if cut else '') + tail)[:limit]


def list_description(directory, role, level):
    """Three to five words: the ticket id, the role and level, then the first title words."""
    tid, title = ticket_label(directory)
    return ' '.join(([tid or slug_of(directory)[0], role, level] + title.split())[:5])


def next_stem(directory, role, level):
    stem, k = '%s-%s' % (role, level), 1
    while any(Path(directory).glob(stem + '.*')):
        k += 1
        stem = '%s-%s-%d' % (role, level, k)
    return stem, k


def repo_skills_line(top, handoff):
    """T-0648: 'Repo skills for this step: <path>, ...' for the skills an AGENTS.md under top routes the handoff's file
    scope to (steps.routed_skills), else ''. The scope is a step handoff's scope_entries, else the existing repo-relative
    paths in code spans under a ticket handoff's ## Intent and ## Context."""
    import steps  # same scripts/ dir
    handoff = Path(handoff)
    paths = steps.scope_entries(handoff.read_text(encoding='utf-8'))
    if paths is None:
        paths = []
        for heading in ('Intent', 'Context'):
            for line in steps.section(handoff, heading) or []:
                for m in steps.SPAN_RE.finditer(line):
                    p = steps.trim_path_token(m.group(2).strip())
                    if p and not os.path.isabs(p) and '..' not in Path(p).parts and (Path(top) / p).exists():
                        paths.append(p)
    skills = steps.routed_skills(top, paths) if paths else []
    return 'Repo skills for this step: ' + ', '.join(skills) if skills else ''


def exec_tree(directory):
    """The tree a build runs in: the handoff dir, except a handoff in the main checkout dispatched from inside an
    owned linked (lane) worktree of the same repo, where it is that worktree (T-0381)."""
    def dirs(where):
        gd = git('rev-parse', '--git-dir', cwd=where).stdout.strip()
        common = git('rev-parse', '--git-common-dir', cwd=where).stdout.strip()
        if not gd or not common:
            return None
        return os.path.realpath(os.path.join(str(where), gd)), os.path.realpath(os.path.join(str(where), common))
    hd = dirs(directory)
    if not hd or hd[0] != hd[1]:
        return directory
    top = git('rev-parse', '--show-toplevel').stdout.strip()
    cd = dirs(top) if top else None
    return top if cd and cd[0] != cd[1] and cd[1] == hd[1] else directory


def fork_ref(directory):
    """The ref a lane worktree's fork floor is taken against, as (ref, label): SDLC_BASE_REF when set, else the
    into branch its lane record names when that resolves (#86, T-0869: a lane that merged its integration branch
    keeps that branch's other tickets out of its diff), else the main checkout HEAD; ('', '') when none."""
    ref = os.environ.get('SDLC_BASE_REF', '').strip()
    if ref:
        return ref, 'SDLC_BASE_REF ' + ref
    top = git('rev-parse', '--show-toplevel', cwd=directory).stdout.strip()
    into = str(wtroot.lane_record(top, top).get('into') or '').strip() if top else ''
    if into and git('rev-parse', '-q', '--verify', into + '^{commit}', cwd=directory).stdout.strip():
        return into, "the lane's into branch " + into
    m = re.search(r'^HEAD ([0-9a-f]{7,64})$', git('worktree', 'list', '--porcelain', cwd=directory).stdout, re.M)
    return (m.group(1), 'the main checkout HEAD') if m else ('', '')


def fork_floor(directory):
    """In a linked (lane) worktree, the commit the lane forked from: git merge-base HEAD <fork_ref> (SDLC_BASE_REF,
    else the lane record's into branch, else the main checkout HEAD). '' in the main checkout or when git cannot say
    (T-0376)."""
    gd = git('rev-parse', '--git-dir', cwd=directory).stdout.strip()
    common = git('rev-parse', '--git-common-dir', cwd=directory).stdout.strip()
    if not gd or not common or os.path.realpath(os.path.join(str(directory), gd)) == os.path.realpath(os.path.join(str(directory), common)):
        return ''
    ref = fork_ref(directory)[0]
    return git('merge-base', 'HEAD', ref, cwd=directory).stdout.strip() if ref else ''


def lane_record_base(tree):
    """base_sha of a lane worktree's fanout record (.lane.json at its top, else its host record under the lanes root,
    wtroot.lane_record: T-0745, T-0750), else ''."""
    top = git('rev-parse', '--show-toplevel', cwd=tree).stdout.strip()
    return str(wtroot.lane_record(top, top).get('base_sha') or '').strip() if top else ''


def owned_records(directory, tree=None, kind='records', create=False):
    """The records dir of directory in the checkout that owns kind (records, base-sha or end-sha) for its ticket,
    wtroot.owner_tree from the execution tree (tree, else exec_tree): directory at the same path in that checkout, so
    prepare, record and a later prepare write and read one tree (T-0750; #55, #49). directory as given when it is
    outside its checkout, missing, or no owner is found."""
    if not os.path.isdir(str(directory)):
        return order.records_dir(directory, create=create)
    owner = wtroot.owner_tree(kind, ticket_label(directory)[0] or None, tree or exec_tree(directory))
    src = git('rev-parse', '--show-toplevel', cwd=directory).stdout.strip()
    rel = os.path.relpath(os.path.realpath(str(directory)), os.path.realpath(src)) if src else '..'
    return order.records_dir(Path(owner) / rel if owner is not None and not rel.startswith('..') else directory, create=create)


def lane_start(tree, floor=''):
    """The commit a lane worktree started from: base_sha of its fanout or host record (lane_record_base), else the fork floor."""
    return lane_record_base(tree) or floor


def host_fork(tree):
    """T-0757: in a host worktree (<main checkout>/.claude/worktrees/<leaf>), the commit the host cut it from: its merge
    base with the remote default branch the host cuts from (fanout.remote_default), which may be older or newer than
    prep's base; '' elsewhere or when the repo has no such branch."""
    import fanout  # local like lanes: fanout imports this module inside its functions
    top = git('rev-parse', '--show-toplevel', cwd=tree).stdout.strip()
    common = git('rev-parse', '--path-format=absolute', '--git-common-dir', cwd=tree).stdout.strip()
    if not top or not common or os.path.realpath(os.path.dirname(top)) != os.path.realpath(
            os.path.join(os.path.dirname(common), fanout.HOST_WORKTREES)):
        return ''
    ref = fanout.remote_default(top)
    return git('merge-base', 'HEAD', 'refs/remotes/' + ref, cwd=tree).stdout.strip() if ref else ''


def build_base(directory, records=None, tree=None, role=None):
    """The build-start commit run.sh stores in base-sha (T-0381), in this order: (1) a base named at first dispatch (a line
    `base: <sha>`), else (2) the sha recorded at the step's first dispatch, kept valid, else (3) HEAD of the execution
    tree, never the main checkout's HEAD. A supplied SDLC_BASE_SHA that resolves to another commit is refused and the
    pick kept; a named base that is not an ancestor of HEAD raises Refuse. Git runs in the execution tree (tree when
    given, as prepare --tree settles it, else the handoff's own tree, or the lane worktree a main-checkout handoff is
    run from), and in a lane worktree a recorded sha older than the lane's fork point is stale (T-0376). Returns
    (stored, base, named), named true for a base the handoff names. base-sha and the dispatch records are read in records
    (default owned_records, the owner tree's records dir: for a handoff dir in another checkout than the execution tree,
    its twin there, T-0717, T-0750); a base the handoff names is also read from the twin's handoffs. A verifier with nothing named or recorded in a lane gets the lane start (lane_start), not the lane HEAD,
    which after a resumed driver is its own WIP commit (T-0546); it says so only for a guessed fork point, not a fanout record (T-0745). When the lane merged main after its start or its
    recorded base, a verifier gets the lane's merge point with main instead, so the diff holds the lane's work and none of main's (T-0748). A verifier
    in a host worktree with nothing named gets the commit the host cut it from (host_fork, T-0757). A solo dispatch's base_sha counts only in the tree it was recorded in (its
    tree, else the handoff's checkout): one recorded in the main checkout is not a lane tree's base (T-0578)."""
    cwd = tree if tree else exec_tree(directory)
    records = Path(records) if records is not None else owned_records(directory, cwd, 'base-sha')
    # T-0717: a handoff in another checkout than the execution tree (prepare --tree <lane> for a main-checkout handoff) has
    # a twin dir at the same path in that tree, whose handoff the lane's worker may have written (its base-sha is records)
    twin = None
    src_top = git('rev-parse', '--show-toplevel', cwd=directory).stdout.strip()
    run_top = git('rev-parse', '--show-toplevel', cwd=cwd).stdout.strip()
    if src_top and run_top and os.path.realpath(src_top) != os.path.realpath(run_top):
        rel = os.path.relpath(os.path.realpath(str(directory)), os.path.realpath(src_top))
        twin = Path(run_top) / rel if not rel.startswith('..') else None
    stored = ''
    f = records / 'base-sha'
    if f.is_file():
        lines = f.read_text(encoding='utf-8', errors='replace').splitlines()
        stored = re.sub(r'\s', '', lines[0]) if lines else ''
    if not stored:  # a solo lane has no run.sh: its dispatch file recorded the pre-build HEAD (T-0366)
        here = os.path.realpath(git('rev-parse', '--show-toplevel', cwd=cwd).stdout.strip() or cwd)
        for df in sorted(records.glob('*.dispatch.json')):  # <ticket>-solo-<level> now, solo-<level>-<slug> before T-0363
            try:
                rec = json.loads(df.read_text(encoding='utf-8'))
                stored = str(rec.get('base_sha') or '').strip() if rec.get('role') == 'solo' else ''
                where = rec.get('tree') or git('rev-parse', '--show-toplevel', cwd=directory).stdout.strip() if stored else ''
            except (OSError, ValueError, AttributeError):
                stored = ''
            if stored and where and os.path.realpath(where) != here:
                say('solo base %s was recorded in %s, not this tree %s: not used as its base' % (stored[:12], where, here))
                stored = ''
            if stored:
                break
    floor = fork_floor(cwd)

    def commit(sha):
        return git('rev-parse', '-q', '--verify', sha + '^{commit}', cwd=cwd).stdout.strip() if sha else ''

    def ancestor(sha):
        return bool(commit(sha)) and git('merge-base', '--is-ancestor', sha, 'HEAD', cwd=cwd).returncode == 0

    import steps
    base, why = '', ''
    hf = Path(directory) / 'handoff.md'
    m = steps.NAMED_BASE_RE.search(hf.read_text(encoding='utf-8', errors='replace')) if hf.is_file() else None
    if not m:  # a step handoff in the records dir names none: the task handoff may, then the twin's handoff and task handoff
        task = order.task_dir(records)
        cands = [task / 'handoff.md' if task is not None else None]
        if twin is not None:
            ttask = order.task_dir(order.records_dir(twin))
            cands += [twin / 'handoff.md', ttask / 'handoff.md' if ttask is not None else None]
        for tf in cands:
            if tf is not None and tf.is_file() and tf.resolve() != hf.resolve():
                m = steps.NAMED_BASE_RE.search(tf.read_text(encoding='utf-8', errors='replace'))
                if m:
                    hf = tf
                    break
    fixed = steps.named_at_start(records)
    if fixed:
        if not ancestor(fixed):
            raise Refuse(2, 'dispatch.py: SDLC_BASE_SHA refused: first dispatch base %s is not an ancestor of HEAD in %s'
                         % (fixed, cwd))
        base, why = fixed, 'named in the handoff'
    elif m and fixed is None:
        if not ancestor(m.group(1)):
            raise Refuse(2, 'dispatch.py: SDLC_BASE_SHA refused: %s names base %s, which is not a commit that is an ancestor of HEAD in %s'
                         % (hf, m.group(1), cwd))
        base, why = commit(m.group(1)), 'named in the handoff'
    def below_floor(sha):  # an ancestor of HEAD older than the lane's merge point with main: the lane merged main since
        return bool(floor) and ancestor(sha) and git('merge-base', '--is-ancestor', floor, sha, cwd=cwd).returncode != 0

    if not base and role == 'verifier':  # T-0757: a host lane starts where the host cut it, not at prep's recorded base
        base = host_fork(cwd)
        why = 'the host worktree cut point' if base else ''

    if not base and ancestor(stored) and not below_floor(stored):
        base, why = commit(stored), 'recorded at the first dispatch (base-sha)'
        merges = git('rev-list', '--first-parent', '--merges', base + '..HEAD', cwd=cwd).stdout.split()
        if merges and base != floor:  # T-0748: the merge point already keeps main out; moving to the merge drops the pre-merge lane work
            base, why = merges[0], 'newest resync merge since the recorded base-sha'
    if not base:
        base, why = git('rev-parse', 'HEAD', cwd=cwd).stdout.strip(), 'HEAD of the execution tree (nothing named or recorded)'
        # T-0748: a verifier whose recorded base predates a main merge gets the lane start too, never HEAD (an empty diff)
        start = lane_start(cwd, floor) if role == 'verifier' and (not stored or below_floor(stored)) else ''
        if start and below_floor(start):  # the lane merged main after it started: its merge point with main keeps main's changes out
            say('the lane merged %s after its start %s: Base sha is its merge point with it %s' % (fork_ref(cwd)[1] or 'main', start[:12], floor[:12]))
            start = floor
        if start and start != base and ancestor(start):  # a lane resumed after its driver died: HEAD is its WIP commit (T-0546)
            if not lane_record_base(cwd):  # T-0745: a fanout record names the lane start, the expected base; only a fork-point guess is ambiguous
                say('nothing recorded for this step: Base sha is the lane start %s, not its HEAD %s; name another with a line \'base: <sha>\''
                    % (start[:12], base[:12]))
            base, why = commit(start), 'the lane start (nothing named or recorded)'
    if m and fixed is not None and (not fixed or commit(m.group(1)) != fixed):
        steps.refuse_late_base('dispatch.py', m.group(1), base)
    supplied = re.sub(r'\s', '', os.environ.get('SDLC_BASE_SHA', ''))
    if supplied and commit(supplied) != base:
        say("SDLC_BASE_SHA refused: %s (supplied) differs from the step base %s (%s); name a base before first dispatch"
            % (supplied, base[:12], why))
    return stored, base, why == 'named in the handoff'


READY_REFS = 'refs/sdlc/ready/'  # lanes.py READY_REFS
# T-0702: every role brief bounds its file searches; hooks/block-disk-scan.sh enforces it on Claude only
def base_export(base):
    """The sentence every brief carries beside its Base sha (T-0735, T-0753): a sub-agent's shell has no SDLC_BASE_SHA."""
    return ('Your shell has no SDLC_BASE_SHA: run a criterion or command that names $SDLC_BASE_SHA as written, after '
            '`export SDLC_BASE_SHA=%s &&` in the same Bash call' % base)


SEARCH_SCOPE = ('Search only inside Tree (the checkout you run in when the brief has no Tree line) and the Artifacts dir; never '
                'search /, a home folder, or the whole disk (find /, bfs /, mdfind without -onlyin), which can run for hours.')
LANE_BASE_RE = re.compile(r'^Lane-Base: ([0-9a-f]{40}(?:[0-9a-f]{24})?)$', re.M)


def ready_review(directory, tree, base, named=False, pin=False):
    """(review sha, base, pinned) for a verifier (T-0590): when refs/sdlc/ready/<ticket> exists for the ticket that owns
    directory, review its sha, and take the base from the `Lane-Base:` line of its snapshot commit (lanes.py pin) when
    that is an ancestor of the sha and base was not named in the handoff (named, T-0717), else keep base; says so when tree no longer holds the pinned state. ('', base, False)
    with no ready ref. pin (T-1287; not in a dry run) first pins the ticket's lane as it stands when .sdlc/config has write_areas: on
    (lanes.pin_review), and pinned is true when it did or the ref already held that state."""
    tid = ticket_label(directory)[0]
    import lanes  # local like host_lanes: lanes imports this module only inside a function
    try:
        lane = lanes.pin_review(tree, tid, base) if tid and pin else None
    except lanes.LaneError as e:
        raise Refuse(2, 'dispatch.py: cannot pin the lane of %s for its verifier: %s' % (tid, e))
    if lane:
        tree, base = lane[0], base if named else lane[1]
    sha = git('rev-parse', '-q', '--verify', READY_REFS + tid + '^{commit}', cwd=tree).stdout.strip() if tid else ''
    if not sha:
        return '', base, False
    m = LANE_BASE_RE.search(git('log', '-1', '--format=%B', sha, cwd=tree).stdout)
    if m and not named and git('merge-base', '--is-ancestor', m.group(1), sha, cwd=tree).returncode == 0:
        base = m.group(1)
    try:
        stale = lanes.snapshot(tree) != lanes.ready_state(tree, sha)
    except lanes.LaneError:
        stale = True
    if stale:
        say('%s%s is stale: %s has moved since lanes.py ready pinned %s; the verifier reviews the pinned sha'
            % (READY_REFS, tid, tree, sha[:12]))
    return sha, base, bool(lane)


def areas_on(tree):
    """True with `write_areas: on` in the .sdlc/config lanes.py finish reads, the main checkout's (T-1297)."""
    import lanes  # local as in ready_review
    try:
        return lanes.Ctx(tree).cfg['write_areas']
    except lanes.LaneError:
        return False


def build_end(tree):
    """Where a build ended (T-0661): HEAD of tree when it is clean, else the hash of its working tree, built with a
    temporary index (GIT_INDEX_FILE), never git stash or the shared index. '' when git cannot say."""
    st = git('status', '--porcelain', cwd=tree)
    head = git('rev-parse', '-q', '--verify', 'HEAD^{commit}', cwd=tree).stdout.strip()
    if st.returncode != 0 or not head:
        return ''
    if not st.stdout.strip():
        return head
    with tempfile.TemporaryDirectory() as td:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(td, 'index'))
        for args in (['read-tree', 'HEAD'], ['add', '-A']):
            if subprocess.run(['git'] + args, cwd=tree, env=env, capture_output=True).returncode != 0:
                return ''
        p = subprocess.run(['git', 'write-tree'], cwd=tree, env=env, capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else ''


def reader(role):
    """True for a role that never edits the project: the SDLC_READONLY_ROLES line of hooks/_role.sh (T-1300)."""
    line = re.search(r'^SDLC_READONLY_ROLES="([^"]*)"', (PLUGIN / 'hooks' / '_role.sh').read_text(encoding='utf-8'), re.M)
    return role in line.group(1).split()


def handoff_mode(text):
    """The mode a ui-designer handoff names: its one `mode:` line when that is plan, review or generate, else '' (T-1301)."""
    found = [v.strip() for v in re.findall(r'^mode:(.*)$', text, re.M)]
    return found[0] if len(found) == 1 and found[0] in ('plan', 'review', 'generate') else ''


def ui_mode(call, headless):
    """(mode, report path, why there is no mode) of the ui-designer run that made the tool call `call`, a hook's input (T-1301).
    The run is known by its first message, the prompt its parent sent, in the transcript the host keeps. A sub-agent's prompt
    names the report path, and the dispatch record beside that holds the mode prepare read from the handoff, so a later edit
    of the handoff changes nothing. headless is a run.sh session (SDLC_ROLE set): it has no such record, and its prompt
    names the handoff. A sub-agent it starts gets the session's mode, never one from a prompt the role wrote itself."""
    result = ''
    try:
        path = call['transcript_path']
        if not headless:
            path = '%s/subagents/agent-%s.jsonl' % (path[:-len('.jsonl')], call['agent_id'])
        with open(path, encoding='utf-8') as f:
            prompt = next(r for r in map(json.loads, f) if r.get('type') == 'user')['message']['content']
        line = re.search(r'^Handoff: (.+)$' if headless else r'^Report file: (.+?)\.md \(', prompt, re.M)
        if not line:
            raise ValueError('its first message has no `%s:` line' % ('Handoff' if headless else 'Report file'))
        if headless:
            source = line.group(1)
            mode = handoff_mode(Path(source).read_text(encoding='utf-8'))
        else:
            result, source = line.group(1) + '.md', line.group(1) + '.dispatch.json'
            mode = json.loads(Path(source).read_text(encoding='utf-8')).get('mode', '')
    except Exception as e:  # whatever is missing or malformed on the way, the hook refuses the edit and says it
        return '', result, 'its dispatch cannot be read: %s' % (' '.join(str(e).split()) or type(e).__name__)
    return mode, result, '' if mode else ('%s names no mode: the handoff needs exactly one line `mode: plan`, `mode: review` or '
                                          '`mode: generate` before the run is prepared' % source)


def tree_state(tree, before=None):
    """[head, tree hash] of tree as it stands (check_select.snapshot: tracked and untracked files through a copy of the index,
    ignored files left out); with before, an earlier one, (that state, the paths that differ). None, said on stderr, when git
    cannot tell. Writes objects, never the index, a file or a ref (T-1300)."""
    import check_select  # same scripts/ dir
    try:
        now = list(check_select.snapshot(tree))
        if before is None:
            return now
        out = subprocess.run(['git', 'diff-tree', '-r', '-z', '--name-only', before[1], now[1]], cwd=tree, check=True,
                             capture_output=True).stdout
        return now, [os.fsdecode(f) for f in out.split(b'\0') if f]
    except (OSError, subprocess.CalledProcessError) as e:
        say('cannot tell whether files change while the role runs in %s: %s' % (tree, ' '.join(os.fsdecode(getattr(e, 'stderr', None) or str(e)).split())[:300]))
        return None


def tree_changed(d, attempt):
    """Say what changed in a reader's Tree since prepare (T-1300). It proves no writer: another may work in the same tree. The
    first call stores the answer in attempt['tree_changed'] ({head: [old, new] or None, files}, None when git could not tell), and a
    later one repeats it. The attempt's own records, tmp prefix and scratch never count."""
    if not attempt.get('tree_before'):
        return
    if 'tree_changed' not in attempt:
        before, records = attempt['tree_before'], os.path.realpath(d['artifacts_dir'])
        top, stem, row = os.path.realpath(d['tree']), Path(d['result']).stem, '%s-%s' % (d['role'], d['level'])

        def own(f):
            path = os.path.join(top, f)  # by name, not by where a link points
            where, name = os.path.split(path)
            return (where == records and (name.startswith(stem + '.') or name in (row + '.running', row + '.limit'))
                    or any(path.startswith(os.path.realpath(p) + os.sep) for p in (d['tmp_prefix'], d['scratch'])))
        after = tree_state(d['tree'], before)
        attempt['tree_changed'] = after and dict(head=[before[0], after[0][0]] if before[0] != after[0][0] else None,
                                                 files=[f for f in after[1] if not own(f)])
    c = attempt['tree_changed']
    if not c or not (c['head'] or c['files']):
        return
    what, n = ['head moved %s to %s' % tuple(h[:12] for h in c['head'])] if c['head'] else [], len(c['files'])
    if n:
        names = ', '.join(re.sub(r'[\x00-\x1f\x7f]', '?', f) for f in c['files'][:CHANGED_LISTED])
        what.append('%d file%s: %s%s' % (n, '' if n == 1 else 's', names, ' and %d more' % (n - CHANGED_LISTED) if n > CHANGED_LISTED else ''))
    say('changed in the tree while %s ran, by it or by another writer: %s' % (attempt.get('agent_name') or d['role'], '; '.join(what)))


CHANGED_LISTED = 10  # the changed files tree_changed names before it only counts the rest


def step_end(records, tree):
    """(end, kind) from the end-sha a recorded builder left in records: kind is commit or tree; ('', '') when absent
    or when tree no longer holds the object."""
    f = Path(records) / 'end-sha'
    lines = f.read_text(encoding='utf-8', errors='replace').split() if f.is_file() else []
    end = lines[0] if lines else ''
    kind = git('cat-file', '-t', end, cwd=tree).stdout.strip() if re.fullmatch(r'[0-9a-f]{7,64}', end) else ''
    return (end, kind) if kind in ('commit', 'tree') else ('', '')


def lane_gate(role, directory, plugin):
    """None to proceed, else the (lane_dir, level) of a solo-lane ticket that needs the solo agent: its size as a
    level (tickets.parse reads a deprecated alias size as its level), L2 when unreadable."""
    lane_dir = order.task_dir(directory)
    handoff = lane_dir / 'handoff.md' if lane_dir is not None else None
    if handoff is None or not handoff.is_file() or not re.search(r'^id: *T-[0-9]+', handoff.read_text(encoding='utf-8', errors='replace'), re.M):
        return None
    import steps  # same scripts/ dir
    skips = steps.skips_read_path(lane_dir)
    if skips.is_file():
        recorded = [l for l in skips.read_text(encoding='utf-8', errors='replace').splitlines() if re.match(r'(- )?lane: ', l, re.I)]
        if recorded and not re.match(r'(- )?lane: *solo', recorded[-1], re.I):
            return None
    lane = (script('steps.py', 'lane', '--check', lane_dir).stdout.splitlines() or [''])[0]
    if lane != 'solo':
        return None
    size = (tickets.parse(handoff.read_text(encoding='utf-8', errors='replace')) or {}).get('size')
    return lane_dir, size if size in ('L1', 'L2', 'L3') else 'L2'


SCOPE_DIFF = ('Scope: diff (T-0799: a solo ticket at L1 or L2 whose criteria are all commands): (1) run each acceptance criterion '
              'command as written; (2) read only the diff from Base sha to Review sha (the Diff range when one is given) and the files '
              'it touches, nothing wider; (3) confirm each failing-first claim in the Outcome by reverting the fix in a throwaway '
              'worktree, for at most one case beside the Rule proofs sample; (4) when the diff touches a file outside the handoff\'s named scope or a criterion '
              'cannot run, do not judge: the Verdict is fail and `## For the next attempt` starts with `escalate: full: <why>`, '
              'so the next verifier gets the full brief.')
ESCALATE_RE = re.compile(r'^## For the next attempt\s*\n\s*escalate: full', re.M)


def verifier_scope_diff(path):
    """T-0812: True when the nearest .sdlc/config above path has an uncommented `verifier_scope: diff` line. The diff brief
    saved no verifier cost or wall against the full brief (T-0801, T-0812), so a repo without the line gets the full brief."""
    for parent in Path(os.path.abspath(path)).parents:
        state = parent / '.sdlc'
        if roots.settings_path(state).is_file():
            try:
                return any(re.fullmatch(r'verifier_scope:\s*diff\s*(#.*)?', ln.strip()) for ln in roots.read_config(state).splitlines())
            except (OSError, ValueError):
                return False
    return False


def diff_scoped(directory, handoff, level):
    """T-0799: True when a verifier at level L1 or L2 checks a solo ticket handoff (ticket front matter, size L1 or L2, no
    builder result) whose every `## Acceptance criteria` list item holds a command span, unless the newest verifier result
    escalated with `escalate: full`. Off unless .sdlc/config opts in (verifier_scope_diff, T-0812)."""
    if level not in ('L1', 'L2') or not verifier_scope_diff(handoff) or order.newest(str(directory), 'builder') or step_build(directory):
        return False
    last = order.newest(str(directory), 'verifier')
    if last and ESCALATE_RE.search(Path(last).read_text(encoding='utf-8', errors='replace')):
        return False  # the diff-scoped verifier escalated: this one gets the full brief
    text = handoff.read_text(encoding='utf-8', errors='replace')
    if (tickets.parse(text) or {}).get('size') not in ('L1', 'L2') or not re.search(r'^id: *T-[0-9]+', text, re.M):
        return False
    import steps  # same scripts/ dir
    items, inside, fenced = [], False, False
    for line in text.splitlines():
        if line.startswith('## '):
            inside, fenced = line.rstrip() == '## Acceptance criteria', False
        elif line.lstrip().startswith('```'):
            fenced = not fenced
        elif inside and not fenced and re.match(r'\s*([-*]|\d+[.)]) ', line):
            items.append(line)
    return bool(items) and all(steps.line_spans(line) for line in items)


GUIDANCE_FILES = ('AGENTS.md', 'CLAUDE.md')
GUIDANCE_NAMES = ('SKILL.md',) + GUIDANCE_FILES + ('CONTEXT.md', 'INDEX.md', 'INSTRUCTIONS.md', 'CONTRIBUTING.md')  # backticked paths the lane refusal checks (T-0919)


def lane_guidance(top, handoff):
    """T-0655: for a linked (lane) worktree top, (differing, missing): the GUIDANCE_FILES whose bytes differ from the main
    checkout's copy, and one refusal line per backticked repo-relative guidance path in the handoff (a SKILL.md, AGENTS.md,
    CLAUDE.md or CONTEXT.md (GUIDANCE_NAMES), or a path under .agents/ or .claude/skills/) absent from top but held by the main checkout or the lane's
    `into` branch (.lane.json), naming that branch; a path held nowhere, or one the lane's diff since its recorded base
    deleted or renamed (T-0794), is skipped. ([], []) in the main checkout."""
    gd = git('rev-parse', '--git-dir', cwd=top).stdout.strip()
    common = git('rev-parse', '--git-common-dir', cwd=top).stdout.strip()
    if not gd or not common:
        return [], []
    common = os.path.realpath(os.path.join(top, common))
    if os.path.realpath(os.path.join(top, gd)) == common:
        return [], []
    main_top = Path(os.path.dirname(common))
    top = Path(top)

    def read(p):
        try:
            return p.read_bytes()
        except OSError:
            return None
    differing = [f for f in GUIDANCE_FILES if read(top / f) != read(main_top / f)]
    import steps  # same scripts/ dir
    paths = []
    for m in steps.SPAN_RE.finditer(Path(handoff).read_text(encoding='utf-8', errors='replace')):
        p = re.sub(r'^(?:\./)+|:\d+$', '', m.group(2).strip())  # not steps.trim_path_token: it strips the leading dot
        if (p and not os.path.isabs(p) and '..' not in Path(p).parts and not re.search(r'[\s*<>?$]', p) and p not in paths
                and (p.rsplit('/', 1)[-1] in GUIDANCE_NAMES or p.startswith(('.agents/', '.claude/skills/')))):
            paths.append(p)
    try:
        into = json.loads((top / '.lane.json').read_text(encoding='utf-8')).get('into') or ''
    except (OSError, ValueError, AttributeError):
        into = ''
    base = lane_record_base(top)  # T-0794: a path the lane's own diff since its base deleted or renamed is not drift
    removed = set(git('diff', '--name-only', '--no-renames', '--diff-filter=D', base, '--', cwd=top).stdout.split('\n')) if base else set()
    missing = []
    for p in paths:
        if (top / p).exists() or p in removed:
            continue
        where = ''
        if (main_top / p).exists():
            branch = git('rev-parse', '--abbrev-ref', 'HEAD', cwd=main_top).stdout.strip()
            where = (branch, git('rev-parse', '--short=7', 'HEAD', cwd=main_top).stdout.strip())
        elif into and git('cat-file', '-e', '%s:%s' % (into, p), cwd=top).returncode == 0:
            where = (into, git('rev-parse', '--short=7', into, cwd=top).stdout.strip())
        if where:  # T-0674: a path held nowhere is not lane drift (a plugin-relative spelling), so it does not refuse
            missing.append('guidance missing in lane: %s (present on %s at %s)' % ((p,) + where))
    return differing, missing


def mailbox(role):
    total = 0
    for who in (role, 'claude'):
        p = script('messages.py', 'count', '--receiver', who)
        if p.returncode == 0 and p.stdout.strip().isdigit():
            total += int(p.stdout.strip())
    if total > 0:
        say('%d new message(s) for %s; read with messages.py' % (total, role))


RECOVERY = 'Owner lock released without a terminal record. Inspect artifacts and working tree before a new attempt.'


def read_attempt(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except ValueError:
        raise Refuse(2, 'dispatch.py: unreadable attempt record, inspect it first: ' + str(path))
    return data if isinstance(data, dict) else {}


def proc_start_epoch(pid):
    """Start time of pid in epoch seconds from `ps -o lstart=` (as fleet_status.py reads it), or None when it cannot be read."""
    try:
        out = subprocess.run(['env', 'LC_ALL=C', 'ps', '-o', 'lstart=', '-p', str(pid)], capture_output=True, text=True, timeout=5).stdout
        return time.mktime(time.strptime(' '.join(out.split()), '%a %b %d %H:%M:%S %Y'))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def pid_reused(pid, started_at):
    """True when pid started after started_at (an ISO time): the host gave a dead parent's pid to a newer process.
    A start time that cannot be read on either side keeps today's answer (False)."""
    try:
        began = iso_dates.timestamp(started_at).timestamp()
    except (TypeError, ValueError):
        return False
    seen = proc_start_epoch(pid)
    return seen is not None and seen > began


def attempt_state(data):
    """running, completed, failed, or orphaned (running, claude backend, parent pid dead or reused); else the recorded status."""
    status = data.get('status')
    if status != 'running':
        return status or 'unknown'
    pid = data.get('parent_pid') or data.get('owner_pid')
    if data.get('backend', 'claude') == 'claude' and isinstance(pid, int) and (not wtroot.pid_alive(pid) or pid_reused(pid, data.get('started_at'))):
        return 'orphaned'
    return 'running'


def attempt_state_at(path, data):
    """attempt_state, and orphaned for a running attempt whose ticket (the task folder of its dir) is done or dropped (T-0796)."""
    state = attempt_state(data)
    if state == 'running':
        task = order.task_dir(Path(path).parent)
        if task is not None and ticket_closed(task):
            return 'orphaned'
    return state


def recover_orphans(directory, dry_run=False, own=None):
    """Mark orphaned attempts interrupted with run_lifecycle.py's recovery text; return (recovered, live) names.
    A running attempt whose recorded pid is own (the calling session) is neither recovered nor live (T-0371)."""
    live, recovered = [], []
    for path in sorted(Path(directory).glob('*.attempt.json')):
        data = read_attempt(path)
        state = attempt_state_at(path, data)
        if state == 'orphaned' and results.attempt_reported(path, data.get('role')):
            continue  # T-0445: its result file holds a verdict; never mark it interrupted (status shows report-unrecorded)
        if state == 'orphaned':
            if not dry_run:
                data.update(status='interrupted', finished_at=run_lifecycle.now(), recovery=RECOVERY)
                run_lifecycle.write(path, data)
                (Path(directory) / ('%s-%s.running' % (data.get('role'), data.get('level')))).unlink(missing_ok=True)
            recovered.append(path.name)
        elif state == 'running' and (data.get('parent_pid') or data.get('owner_pid')) != own:
            live.append('%s (pid %s)' % (path.name, data.get('parent_pid') or data.get('owner_pid')))
    return recovered, live


SWEEP_SKIP = ('.git', '.worktrees', 'node_modules')


def ticket_closed(folder):
    """True when folder holds a handoff.md whose status is done or dropped (a closed ticket: its attempt files are history)."""
    try:
        meta = tickets.parse((Path(folder) / 'handoff.md').read_text(encoding='utf-8')) or {}
    except OSError:
        return False
    return meta.get('status') in ('done', 'dropped')


def attempt_dirs(root, open_only=False):
    """Every folder under root/.sdlc that holds a *.attempt.json, sorted; .git, .worktrees and node_modules are not entered.
    With open_only, a ticket folder whose status is done or dropped is not entered either (T-0438)."""
    found = []
    for here, dirs, files in os.walk(str(Path(root) / '.sdlc')):
        dirs[:] = sorted(d for d in dirs if d not in SWEEP_SKIP)
        if open_only and 'handoff.md' in files and ticket_closed(here):
            dirs[:] = []
            continue
        if open_only and 'handoff.md' not in files:  # a records dir under runtime/tasks: its task folder decides
            task = order.task_dir(here)
            if task is not None and Path(task).resolve() != Path(here).resolve() and ticket_closed(task):
                dirs[:] = []
                continue
        if any(f.endswith('.attempt.json') for f in files):
            found.append(here)
    return found


def recover_root(root, open_only=False):
    """Restart sweep (T-0414): mark every orphaned attempt under root/.sdlc interrupted. One 'recovered:' line and its
    'resume:' prepare command per orphan, one 'running:' line per live attempt, else 'no orphaned attempts'.
    With open_only, closed (done or dropped) ticket folders are left untouched: no rewrite of history (T-0438)."""
    lines, me = [], Path(__file__).resolve()
    for directory in attempt_dirs(root, open_only):
        before = {p.name: read_attempt(p) for p in Path(directory).glob('*.attempt.json')}
        recovered, live = recover_orphans(directory)
        for name in recovered:
            data = before[name]
            lines += ['recovered: %s' % (Path(directory) / name),
                      '  resume: python3 %s prepare %s %s %s' % (me, data.get('role'), data.get('level'), data.get('handoff'))]
        lines += ['running: %s' % (Path(directory) / entry) for entry in live]
        lines += over_budget_lines(directory)
    return lines or ['no orphaned attempts']


def running_attempt(root, name):
    """The path of an attempt record under root/.sdlc for agent name that attempt_state_at reads as running, else None."""
    for directory in attempt_dirs(root):
        for path in sorted(Path(directory).glob('*.attempt.json')):
            data = read_attempt(path)
            if name in (data.get('agent_name'), data.get('name')) and attempt_state_at(path, data) == 'running':
                return path
    return None


def handoff_records(directory):
    """The records dir for a status or recover argument that holds handoff.md or is a step-<n> dir; any other dir as given,
    so a dir with no .sdlc ancestor never maps outside the project."""
    d = Path(directory)
    if (d / 'handoff.md').is_file() or re.fullmatch(r'step-\d+(\.superseded-\d+)?', d.name):
        return str(order.records_dir(d))
    return directory


def settle(directory, dry_run):
    """Refuse while a dispatched attempt in directory is alive; mark dead-parent ones interrupted."""
    recovered, live = recover_orphans(directory, dry_run, own=parent_pid()[0])
    if live:
        raise Refuse(2, 'dispatch.py: an attempt is still running in %s: %s; record it, or wait for it, before dispatching another role. If its spawn was denied or never started, recover it: python3 %s %s' % (directory, ', '.join(live), Path(run_lifecycle.__file__).resolve().with_name('run_lifecycle.py'), 'recover "%s"' % directory))
    return recovered


SILENT_SECONDS = 30 * 60


def age_text(seconds):
    """Whole seconds as 45s, 12m, 2h, or 3d (the largest unit that fits)."""
    seconds = max(0, int(seconds))
    for unit, size in (('d', 86400), ('h', 3600), ('m', 60)):
        if seconds >= size:
            return '%d%s' % (seconds // size, unit)
    return '%ds' % seconds


# T-0555 wall-clock budgets, in minutes. A role row is 3x the median recorded duration_ms of that role and level in this
# repo's runs.jsonl records (2026-10-14, 128 timed runs), rounded up to 5 minutes, floor 10; a row with no record gets
# ROLE_MINUTES_DEFAULT. A ticket's budget is its total agent time by size (L2 median 0.4 h, L3 median 2.3 h on that date).
ROLE_MINUTES = {('architect', 'L1'): 40, ('builder', 'L1'): 10, ('builder', 'L2'): 15, ('builder', 'L3'): 45, ('builder', 'L4'): 240,
                ('filer', 'L1'): 10, ('plan-reviewer', 'L1'): 45, ('planner', 'L2'): 50, ('planner', 'L3'): 55, ('solo', 'L2'): 140,
                ('verifier', 'L1'): 10, ('verifier', 'L2'): 25, ('verifier', 'L3'): 50}
ROLE_MINUTES_DEFAULT = 60
TICKET_MINUTES = {'L1': 60, 'L2': 120, 'L3': 420, 'L4': 840, 'L5': 1680}
TIME_APPROVED_RE = re.compile(r'time budget approved: (\d+)m of \d+m: ')


def role_minutes(role, level):
    return ROLE_MINUTES.get((role, level), ROLE_MINUTES_DEFAULT)


def iso_epoch(text):
    """Epoch seconds of an ISO time (a trailing Z allowed), else None."""
    try:
        return iso_dates.timestamp(str(text).replace('Z', '+00:00')).timestamp()
    except (TypeError, ValueError):
        return None


def over_budget(data):
    """(elapsed seconds, budget minutes) of an attempt past its role's wall-clock budget (the attempt's time_budget_min,
    else role_minutes), else None. A running attempt is timed to now, a completed one to its finished_at (T-0811)."""
    began = iso_epoch(data.get('started_at'))
    if began is None:
        return None
    budget = data.get('time_budget_min')
    budget = budget if isinstance(budget, int) and budget > 0 else role_minutes(data.get('role'), data.get('level'))
    if data.get('status') == 'completed':
        ended = iso_epoch(data.get('finished_at'))
        if ended is None:
            return None
    else:
        ended = time.time()
    elapsed = ended - began
    return (elapsed, budget) if elapsed >= budget * 60 else None


def over_budget_lines(directory):
    """One `over-budget:` line per running attempt in directory past its role's budget, with the check to make, and one
    per completed attempt that overran, naming role, wall and budget (T-0811)."""
    lines = []
    for path in sorted(Path(directory).glob('*.attempt.json')):
        data = read_attempt(path)
        state = attempt_state_at(path, data)
        hit = over_budget(data) if state in ('running', 'completed') else None
        if not hit:
            continue
        stem = path.name[:-len('.attempt.json')]
        if state == 'completed':
            lines.append('over-budget: %s completed in %s, budget %dm (%s)' % (stem, age_text(hit[0]), hit[1], path))
        else:
            lines.append('over-budget: %s running %s, budget %dm: check the role for a stdin wait or a stall, then ask the person (%s)'
                         % (stem, age_text(hit[0]), hit[1], path))
    return lines


def ticket_minutes(ticket, tree=None, charged=None):
    """Agent minutes a ticket folder has used: each runs.jsonl row's duration_ms, else its closed (completed or failed)
    attempt record's started_at to finished_at, over its records dir, the records dir prepare writes from tree
    (owned_records, T-0750) and the ticket folder, once per attempt_id. For reporting, collect the charged
    seconds and any known wall-clock bounds per id. Never subtract a queue wait from this sum."""
    roots = {order.records_dir(ticket).resolve(), owned_records(ticket, tree).resolve(), Path(ticket).resolve()}
    seen, total = set(), 0.0
    for f in sorted({f.resolve() for r in roots if r.is_dir() for f in r.rglob('runs.jsonl')}):
        for line in f.read_text(encoding='utf-8', errors='replace').splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            ms = rec.get('duration_ms') if isinstance(rec, dict) else None
            aid = rec.get('attempt_id') if isinstance(rec, dict) else None
            if not isinstance(ms, (int, float)) or isinstance(ms, bool) or ms <= 0 or aid in seen:
                continue
            total += ms / 60000
            if charged is not None:
                charged[aid] = (ms / 1000, 0, float('inf'))
            if aid:
                seen.add(aid)
    for f in sorted({f.resolve() for r in roots if r.is_dir() for f in r.rglob('*.attempt.json')}):
        try:
            data = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict) or data.get('status') not in ('completed', 'failed'):
            continue
        aid = data.get('attempt_id')
        began, ended = iso_epoch(data.get('started_at')), iso_epoch(data.get('finished_at'))
        if aid in seen:
            # The run already supplied its duration. Only narrow the window for matching receipts.
            if charged is not None:
                seconds, lower, upper = charged[aid]
                charged[aid] = (seconds, max(lower, began) if began is not None else lower,
                                min(upper, ended) if ended is not None else upper)
            continue
        if began is not None and ended is not None and ended > began:
            total += (ended - began) / 60
            if charged is not None:
                charged[aid] = (ended - began, began, ended)
            if aid:
                seen.add(aid)
    return total


def wait_seconds(intervals):
    """Length of the union, including simultaneous checks by different roles."""
    seconds = end = 0
    for start, stop in sorted(intervals):
        seconds += max(0, stop - max(start, end))
        end = max(end, stop)
    return seconds


def queue_wait(ticket, charged):
    """Report only retained receipts for charged attempts. A shared checkout or session alone proves nothing."""
    import gate_lock
    import gate_receipt
    unknown = 'check queue wait unknown'
    intervals = {}
    try:
        receipts = gate_receipt.stored(gate_lock.state_root())
    except (gate_lock.GateError, OSError, ValueError, RecursionError):
        return unknown
    repo = gate_lock.repo_identity(ticket)
    now = time.time()
    for row in receipts:
        aid = row.get('attempt_id')
        if not isinstance(aid, str) or not aid or aid not in charged or row.get('repo') != repo:
            continue
        start, end = row.get('enqueued_at'), row.get('queue_end')
        _, began, ended = charged[aid]
        if (all(type(t) in (float, int) and 0 < t <= now for t in (start, end, row['finished_at']))
                and began <= start <= end <= min(ended, row['finished_at'])):
            intervals.setdefault(aid, []).append((start, end))
    waits = []
    for aid, spans in intervals.items():
        if wait_seconds(spans) <= charged[aid][0]:
            waits.extend(spans)
    if not waits:
        return unknown
    seconds = wait_seconds(waits)
    minutes = '<1m' if 0 < seconds < 60 else '%dm' % (seconds / 60)
    return 'recorded check queue wait %s (unrecorded time unknown)' % minutes


def ticket_time(ticket, tree=None, charged=None):
    """(used minutes, ceiling minutes, budget minutes, size) for a ticket folder with a size budget, else None. Each
    `time budget approved: <n>m of ...` line in its skips.md raises the ceiling to n plus one budget."""
    meta = budget.front(Path(ticket) / 'handoff.md') or {}
    size = tickets.size_level(meta.get('size', ''))
    if size not in TICKET_MINUTES:
        return None
    try:
        import steps  # same scripts/ dir
        approved = [int(m.group(1)) for m in TIME_APPROVED_RE.finditer(steps.skips_read_path(ticket).read_text(encoding='utf-8'))]
    except OSError:
        approved = []
    return ticket_minutes(ticket, tree, charged), max(approved, default=0) + TICKET_MINUTES[size], TICKET_MINUTES[size], size


def status(directory, orphans_only=False):
    """One line per attempt: stem, state, role-level, parent pid; orphans_only keeps the orphaned ones.
    Attempts in the dir's `step-*/` folders are listed too, stem prefixed `step-<n>/`; a dir with none prints `no attempts in <dir>` and its records dir when that differs (T-0690).
    `report-unrecorded` (one token, T-0705) is added when a report file exists and the attempt is running or orphaned (T-0383), or is any state but completed or failed with the report newer than its attempt record (T-0703).
    A running attempt with a stored agent id and one sub-agent transcript adds `last activity <age>` (the transcript's mtime) and `silent` at 30 minutes or more (T-0476)."""
    lines = []
    base = Path(directory)
    found = sorted(base.glob('*.attempt.json')) + sorted(base.glob('step-*/*.attempt.json'))  # T-0690: a task's step attempts too
    for path in found:
        data = read_attempt(path)
        state = attempt_state_at(path, data)
        if orphans_only and state != 'orphaned':
            continue
        sub = path.parent.name + '/' if path.parent != base else ''
        stem = sub + path.name[:-len('.attempt.json')]
        line = '%s %s %s-%s parent_pid=%s' % (stem, state, data.get('role'), data.get('level'), data.get('parent_pid') or data.get('owner_pid'))
        if state == 'completed':
            hit = over_budget(data)  # T-0811: an attempt that finished past its budget is named once more here
            if hit:
                line += ' over-budget %s (budget %dm)' % (age_text(hit[0]), hit[1])
        if state == 'running':
            transcript = find_subagent_transcript(data.get('agent_id'))
            try:
                idle = time.time() - Path(transcript).stat().st_mtime if transcript else None
            except OSError:
                idle = None
            if idle is not None:
                line += ' last activity %s' % age_text(idle) + (' silent' if idle >= SILENT_SECONDS else '')
            hit = over_budget(data)
            if hit:
                line += ' over-budget %s (budget %dm)' % (age_text(hit[0]), hit[1])
        report = path.parent / (path.name[:-len('.attempt.json')] + '.md')
        if report.is_file() and report.stat().st_size and (state in ('running', 'orphaned') or (state not in ('completed', 'failed') and report.stat().st_mtime > path.stat().st_mtime)):
            line += ' report-unrecorded'  # T-0383/T-0703/T-0705: a report exists and nobody recorded it, so no verdict was delivered; one token for a running or orphaned attempt (T-0383) and any unrecorded one with a newer report (T-0703)
        lines.append(line)
        sent = path.parent / (path.name[:-len('.attempt.json')] + '.delivery.json')
        if sent.is_file():
            try:
                dv = json.loads(sent.read_text(encoding='utf-8'))
            except ValueError:
                dv = {}
            if dv.get('state') != 'sent':
                lines.append('%s verdict-delivery-%s to %s%s' % (stem, dv.get('state', 'unreadable'), dv.get('receiver'), ': ' + dv['error'] if dv.get('error') else ''))
    if not orphans_only:
        for path in sorted(base.glob('*.dispatch.json')):
            solo = solo_dispatch(path)
            if solo and solo.get('unnamed_for_teams') and 'name' not in solo:
                target = solo.get('agent_id') or 'pending'
                row = next((r for _, r in order.records(solo['artifacts_dir']) if r.get('attempt_id') == solo['attempt_id']), {})
                state = 'failed' if row.get('status') == 'failed' else 'recorded' if row.get('recorded') else 'unrecorded'
                lines.append('solo-%s %s agent_id=%s' % (solo.get('tier'), state, target))
    if not lines and not orphans_only:
        where = order.records_dir(base)
        lines.append('no attempts in %s' % directory + ('; try %s' % where if where != Path(os.path.abspath(directory)) else ''))
        lines.append('status lists only *.attempt.json files. For run history, including solo runs, see %s' % (where / 'runs.jsonl'))
    return lines


def wait(dispatch_file, timeout=None, interval=2.0):
    """T-0733 (GitHub #63): poll until the dispatch's result file is non-empty or its attempt leaves running, then print the
    attempt's status() line and return 0; past timeout seconds print `wait: timeout ...` on stderr and return 1. Run it as a
    background Bash call after a spawn, so the session wakes on the file and not on a completion notice that can come late."""
    try:
        d = json.loads(Path(dispatch_file).read_text(encoding='utf-8'))
        result = Path(d['result'])
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Refuse(2, 'dispatch.py: cannot read the dispatch file %s: %s' % (dispatch_file, e))
    attempt = Path(d['attempt_file']) if d.get('attempt_file') else None  # a solo_run.py dispatch has none: wait on the result alone
    deadline = None if timeout is None else time.monotonic() + timeout
    while True:
        state = attempt_state_at(attempt, read_attempt(attempt)) if attempt and attempt.is_file() else 'running'  # T-0979: a closed ticket's running attempt is orphaned
        if (result.is_file() and result.stat().st_size) or state != 'running':
            stem = attempt.name[:-len('.attempt.json')] if attempt else result.stem
            line = next((l for l in status(attempt.parent) if l.split(' ', 1)[0] == stem), None) if attempt else None
            print(line or '%s %s result %s' % (stem, state, result))
            return 0
        if deadline is not None and time.monotonic() >= deadline:
            print('wait: timeout after %gs; %s is still running with no result at %s' % (timeout, Path(dispatch_file).name, result), file=sys.stderr)
            return 1
        time.sleep(interval)


def inner_loop(path):
    """True when the nearest .sdlc/config above path declares `profile: inner-loop` (T-0514); a repo without it sees no change."""
    for parent in Path(os.path.abspath(path)).parents:
        state = parent / '.sdlc'
        if roots.settings_path(state).is_file():
            try:
                return any(re.fullmatch(r'profile:\s*inner-loop\s*(#.*)?', ln.strip()) for ln in roots.read_config(state).splitlines())
            except (OSError, ValueError):
                return False
    return False


def solo_by_id(root, agent_id, ticket_ids=None):
    """An unnamed solo has no pipeline attempt. A host lane also needs a matching ticket."""
    for path in Path(root).rglob('*.dispatch.json'):
        if '.git' in path.parts or '.worktrees' in path.parts:
            continue
        if ticket_ids is not None and not any(path.name == '%s-solo.dispatch.json' % tid for tid in ticket_ids):
            continue
        d = solo_dispatch(path)
        if (d and d.get('unnamed_for_teams') and 'name' not in d and d.get('agent_id') == agent_id
                and (ticket_ids is None or d.get('ticket') in ticket_ids)):
            return d
    return None


def limit_stop(name, root='.'):
    """T-0537: a running attempt whose sub-agent ended on a spend or session limit becomes limit-stopped, with the
    <role>-<level>.limit marker naming the resume call. Refused (exit 2) for an attempt that is not running or has a result."""
    for path in sorted(Path(root).glob('**/*.attempt.json')):
        if '.git' in path.parts or '.worktrees' in path.parts:
            continue
        data = read_attempt(path)
        if name not in (data.get('name'), data.get('agent_name')):
            continue
        report = path.with_name(path.name[:-len('.attempt.json')] + '.md')
        if data.get('status') != 'running':
            raise Refuse(2, 'dispatch.py: %s is %s, not running; nothing to mark limit-stopped' % (name, data.get('status')))
        if report.is_file() and report.stat().st_size:
            raise Refuse(2, 'dispatch.py: %s has a result at %s; record it instead of marking it limit-stopped' % (name, report))
        agent = data.get('agent_name') or data.get('name')
        send = 'SendMessage({to: "%s", message: "The limit has reset; continue your work."})' % agent
        again = 'python3 %s prepare %s %s %s' % (HERE / 'dispatch.py', data.get('role'), data.get('level'), data.get('handoff'))
        data.update(status='limit-stopped', limit_stopped_at=run_lifecycle.now())
        run_lifecycle.write(path, data)
        path.parent.joinpath('%s-%s.running' % (data.get('role'), data.get('level'))).unlink(missing_ok=True)
        marker = path.parent / ('%s-%s.limit' % (data.get('role'), data.get('level')))
        marker.write_text(json.dumps(dict(ts=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), role=data.get('role'), level=data.get('level'),
                                          handoff=data.get('handoff'), resume=send, prepare=again, evidence='marked by resume --limit'),
                                     separators=(',', ':')) + '\n', encoding='utf-8')
        return ['limit-stopped: %s' % path,
                '1. %s   # by name, keeps its context; then record the dispatch as usual' % send,
                '2. %s   # new attempt, only if the agent is gone' % again]
    raise Refuse(2, 'dispatch.py: no attempt named %s under %s' % (name, root))


# T-0703: a resumed agent's idle notice may never reach the factory, so the resume message asks it to report back itself.
RESUME_MESSAGE = ("Continue your interrupted work. When you finish, SendMessage to 'main' with your one-line pointer "
                  "('%s-%s <status> <path>') so the factory records it.")


def resume(name, root='.'):
    """The resume ladder for an orphaned or interrupted attempt found by stem or Agent name under root.
    Under `profile: inner-loop` a running attempt with a stored agent id whose transcript is silent (SILENT_SECONDS) also gets it (T-0514)."""
    for path in sorted(Path(root).glob('**/*.attempt.json')):
        if '.git' in path.parts or '.worktrees' in path.parts:
            continue
        data = read_attempt(path)
        if name not in (data.get('name'), data.get('agent_name')):
            continue
        state = attempt_state_at(path, data)  # T-0979
        silent = False
        if state == 'running' and inner_loop(path):
            transcript = find_subagent_transcript(data.get('agent_id'))
            try:
                silent = bool(transcript) and time.time() - Path(transcript).stat().st_mtime >= SILENT_SECONDS
            except OSError:
                silent = False
        if state not in ('orphaned', 'interrupted', 'limit-stopped') and not silent:
            raise Refuse(2, 'dispatch.py: %s is %s, not orphaned, interrupted, or limit-stopped; nothing to resume' % (name, state))
        agent = data.get('agent_name') or data.get('name')
        aid = data.get('agent_id') or 'unknown'
        transcript = data.get('transcript') or 'the sub-agent transcript for %s under ~/.claude/projects/' % (aid if aid != 'unknown' else agent)
        addendum = ('Resume note: attempt %s was interrupted before it reported. First step: run git status, then read its transcript at %s; '
                    'continue from what is on disk and never replay an old report.' % (data.get('name'), transcript))
        nudge = RESUME_MESSAGE % (data.get('role'), data.get('level'))
        return ['1. SendMessage({to: "%s", message: "%s"})   # by name' % (agent, nudge),
                '2. SendMessage({to: "%s", message: "%s"})   # by id' % (aid, nudge),
                '3. python3 dispatch.py prepare %s %s %s   # new attempt; add to its brief: %s'
                % (data.get('role'), data.get('level'), data.get('handoff'), addendum)]
    solo = solo_by_id(root, name)
    if solo:
        nudge = RESUME_MESSAGE % ('solo', solo['tier'])
        return ['SendMessage({to: %s, message: %s})   # by id' % (json.dumps(name), json.dumps(nudge))]
    raise Refuse(2, 'dispatch.py: no attempt named %s under %s' % (name, root))


def worktrees(tree):
    """[(path, branch)] of every registered worktree; branch is '' for a detached one."""
    out, found, path, branch = git('worktree', 'list', '--porcelain', cwd=tree).stdout, [], '', ''
    for line in out.splitlines() + ['']:
        if line.startswith('worktree '):
            path, branch = line[len('worktree '):], ''
        elif line.startswith('branch '):
            branch = line[len('branch '):]
            branch = branch[len('refs/heads/'):] if branch.startswith('refs/heads/') else branch
        elif not line and path:
            found.append((path, branch))
            path, branch = '', ''
    return found


def branches(tree):
    return git('for-each-ref', '--format=%(refname:short)', 'refs/heads', cwd=tree).stdout.split()


def under(path, prefix):
    """True when path is prefix or below it, by physical path (macOS reports /private/var for /var)."""
    real, base = os.path.realpath(path), os.path.realpath(prefix)
    return real == base or real.startswith(base + os.sep)


def row_before(directory, role, level):
    """(model, effort) of the last runs.jsonl line for role and level in directory's records dir, else None (T-0537)."""
    for _, row in reversed(order.records(directory)):
        if isinstance(row, dict) and row.get('role') == role and row.get('level') == level and row.get('model'):
            return row.get('model'), row.get('effort')
    return None


def spending_line(ticket):
    """Only an explicit ticket limit can allow paid calls, including for a step handoff."""
    deny = 'Spending limit: no paid calls'
    if ticket is None:
        return deny
    from inventory import strip_fences
    try:
        text = (ticket / 'handoff.md').read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        return deny
    text = strip_fences(re.sub(r'<!--.*?(?:-->|\Z)', ' ', text, flags=re.S))
    parts = re.split(r'^## Constraints[ \t]*$', text, flags=re.M)
    if len(parts) != 2:
        return deny
    body = re.split(r'^## ', parts[1], maxsplit=1, flags=re.M)[0]
    lines = [line for line in body.splitlines() if line.lstrip().startswith('- Spending limit:')]
    if len(lines) != 1 or not re.fullmatch(r'- Spending limit: \$(?:0|[1-9][0-9]*)\.[0-9]{2}', lines[0]):
        return deny
    return lines[0][2:] if lines[0] != '- Spending limit: $0.00' else deny


def judged_sections(path):
    """Keep repeated sections and literal examples. A lane's build base and verifier pin are routing metadata."""
    sections = {}
    current = fence = None
    text = re.sub(r'\A---\n.*?^---[ \t]*$', '', path.read_text(encoding='utf-8'), count=1, flags=re.S | re.M)
    for line in text.splitlines():
        if fence:
            if line.strip().startswith(fence) and not line.strip().rstrip(fence[0]):
                fence = None
        elif marker := re.match(r' {0,3}(`{3,}|~{3,})', line):
            fence = marker[1]
        elif heading := re.match(r'^##[ \t]+(.+)', line):
            name = heading[1].strip().lower()
            current = None
            if name in ('goal', 'intent', 'context', 'acceptance criteria', 'constraints', 'answers'):
                current = []
                sections.setdefault(name.capitalize(), []).append(current)
            continue
        elif re.fullmatch(r'(?:base: [0-9a-f]{40,64}|verifier: L3)\s*', line):
            continue
        if current is not None:
            current.append(line)
    return {name: ['\n'.join(lines).strip('\n') for lines in bodies] for name, bodies in sections.items()}


def ticket_age(main, lane, rel):
    """Order the commits that touched the ticket, never the checkout tips or their wall clocks."""
    commits = []
    for root in (main, lane):
        if git('diff', '--quiet', 'HEAD', '--', rel, cwd=root).returncode:
            return 'newer copy unknown'
        sha = git('log', '-1', '--format=%H', '--', rel, cwd=root).stdout.strip()
        if not sha:
            return 'newer copy unknown'
        commits.append(sha)
    a, b = commits
    if a != b:
        for older, newer, label in ((a, b, 'workspace'), (b, a, 'main')):
            if git('merge-base', '--is-ancestor', older, newer, cwd=main).returncode == 0:
                return '%s is newer (commit %s)' % (label, newer[:12])
    return 'newer copy unknown'


def verifier_workspace(handoff, tree):
    """T-1551: find both copies even when advance already selected the lane handoff."""
    top = git('rev-parse', '--show-toplevel', cwd=handoff.parent).stdout.strip()
    if not top:
        return
    lane = git('rev-parse', '--show-toplevel', cwd=tree).stdout.strip()
    listed = worktrees(top)
    if not listed or lane not in {p for p, _ in listed[1:]}:
        return
    main, branch = listed[0]
    if not branch and wtroot.bare_parent(top):
        # A bare repository has no primary checkout. Only the sender can supply one.
        if top == lane:
            return lane
        main, branch = top, dict(listed)[top]
    rel = handoff.relative_to(top)
    if re.fullmatch(r'step-\d+', rel.parent.name):
        rel = rel.parent.parent / 'handoff.md'
    paths = Path(main) / rel, Path(lane) / rel
    if all(p.is_file() for p in paths):
        left, right = map(judged_sections, paths)
        changed = sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k))
        if changed:
            ref = branch or git('rev-parse', 'HEAD', cwd=main).stdout.strip()
            raise Refuse(2, 'dispatch.py: %s differs between main and workspace in %s. %s.' %
                         (rel, ', '.join(changed), ticket_age(main, lane, rel)),
                         'Reconcile both copies before verification. To bring main into the workspace: ' +
                         shlex.join(['git', '-C', lane, 'merge', ref]))
    return lane


def prepare(role, level, handoff, plugin=PLUGIN, dry_run=False, skip=(), solo='', prune=None, notify='', notify_re='', tree='', sender=None):
    """Run the gates and write the records; returns the dispatch dict. skip names gates to disable (selftest only);
    solo is the model of a solo ticket whose runs.jsonl record is not in this tree (--solo-model); prune overrides the
    role's default prune flag (True, False, or None for the default); notify names the mailbox receiver that gets the
    verdict message when record closes the attempt (T-0383), notify_re the message id it answers; tree (--tree) names
    the execution tree, a worktree of the handoff's repository, for a build run in a lane worktree whose handoff lives
    in the primary checkout (T-0413)."""
    plugin = Path(plugin)
    if os.environ.get('SDLC_BACKEND', 'claude') != 'claude':
        raise Refuse(2, 'dispatch.py prepare is the Claude host path; Codex dispatches through run.sh')
    try:
        rows = claude_roles.table(plugin)
    except claude_roles.TableError as e:
        raise Refuse(2, 'dispatch.py: ' + str(e))
    if role == 'solo' or level not in rows.get(role, {}):
        raise Refuse(2, 'usage: dispatch.py prepare <role> <level> <handoff.md>  (no pipeline row %s:%s in adapters/claude/levels.json)' % (role, level)
                     + ('\nsolo is not a pipeline row: start a solo ticket with python3 %s run --task-dir <dir> --tier L2 --no-worktree, or python3 %s prep for a lane'
                        % (HERE / 'solo_run.py', HERE / 'fanout.py') if role == 'solo' else ''))
    model, effort = rows[role][level]
    if notify and not NAME_RE.fullmatch(notify) or notify_re and not (notify and ID_RE.fullmatch(notify_re)):
        raise Refuse(2, 'dispatch.py: --notify takes a receiver name (lowercase letters, digits, hyphens); --notify-re takes a message id and needs --notify')
    handoff = Path(os.path.abspath(handoff))
    directory = handoff.parent
    if 'preflight' not in skip:
        if not handoff.is_file():
            raise Refuse(2, 'handoff not found: ' + str(handoff))
        if git('rev-parse', '--is-inside-work-tree').returncode != 0:
            raise Refuse(2, 'not a git repo: run git init and commit first')
        if git('rev-parse', '--verify', '-q', 'HEAD').returncode != 0:
            raise Refuse(2, 'git repo has no commit: commit first')
    if 'plugin_min' not in skip:  # T-0593: the repo's plugin_min: line against this plugin's own manifest
        msg = plugin_min.refusal(directory, plugin, 'claude')
        if msg:
            raise Refuse(2, msg)
    if tree:  # T-0413: refused before the lock, so no record is written
        known = {os.path.realpath(p) for p, _ in worktrees(git('rev-parse', '--show-toplevel', cwd=directory).stdout.strip() or os.getcwd())}
        if os.path.realpath(tree) not in known:
            raise Refuse(2, 'dispatch.py: --tree %s is not a worktree of this repository' % tree)
    # The execution tree, settled once: Tree, the tmp prefix, the worktree and branch snapshot, and the Base sha all follow it.
    run_tree = os.path.realpath(tree) if tree else exec_tree(directory)
    if role == 'verifier':
        verifier_workspace((sender or handoff).resolve(), run_tree)
    definition = plugin / 'agents' / ('%s-%s.md' % (role, level))
    if not definition.is_file():
        raise Refuse(2, 'no generated definition %s; run: python3 %s generate' % (definition, HERE / 'claude_roles.py'))
    try:
        for sk in claude_roles.source(plugin, role)[1]:
            if not (plugin / 'skills' / sk / 'SKILL.md').is_file():
                raise Refuse(2, 'agent %s declares missing skill: %s' % (role, sk))
    except claude_roles.TableError as e:
        raise Refuse(2, 'dispatch.py: ' + str(e))

    # The records dir (order.records_dir): results, attempts, dispatch records, markers, base-sha and runs.jsonl. The
    # handoff gates above and below keep the handoff dir; skips.md stays in the task folder (order.task_dir).
    # T-0750: in the checkout that owns records for the ticket (wtroot.owner_tree), the twin of a handoff dir in another tree
    records = owned_records(directory, run_tree)  # made (create=True) only once every gate has passed, just before the lock
    model = agent_alias(family(role, model, directory, solo))
    prev = row_before(records, role, level)
    if prev and prev != (model, effort):
        say('row changed: %s %s was %s/%s on the previous attempt, now %s/%s' % (role, level, prev[0], prev[1], model, effort))
    if not dry_run:
        mailbox(role)

    task_handoff = handoff.name == 'handoff.md' and not directory.name.startswith('step-')
    if 'goal' not in skip and role in ('planner', 'plan-reviewer') and task_handoff:
        p = script('steps.py', 'precheck', directory)
        if p.returncode != 0:
            raise Refuse(2, (p.stdout + p.stderr).rstrip('\n'),
                         'dispatch.py: steps.py precheck refused the task handoff in %s; add a ## Goal section' % directory)

    if 'unfilled' not in skip and task_handoff:
        root = directory.parent
        if not (root / '_templates').is_dir() and (root.parent / '_templates').is_dir():
            root = root.parent  # ticket_root: tickets layout
        try:
            hit = tickets.unfilled_line(root, handoff.read_text(encoding='utf-8'))
        except (OSError, UnicodeDecodeError):
            hit = None
        if hit:
            raise Refuse(2, 'dispatch.py: %s:%d is unfilled template text %r; fill in the ticket before dispatching %s'
                         % (handoff, hit[0], hit[1].strip()[:60], role))

    replan_approved = ''
    if 'replan' not in skip and role == 'planner':  # T-0553: the first plan and one replan, then the person decides
        n = len(order.ordered(records, 'planner'))
        if n >= 2:
            replan_approved = ' '.join(os.environ.get('SDLC_REPLAN_APPROVED', '').split())
            if not replan_approved:
                raise Refuse(2, 'dispatch.py: replan cap: %s already holds %d planner results (the first plan and the one replan); '
                                'planner run %d needs the person\'s approval' % (records, n, n + 1),
                             'dispatch.py: replan cap: ask the person (split the ticket, approve one more replan, or drop scope), '
                             'then rerun prepare with --approved "<who: why>"')
            if not APPROVAL_RE.match(replan_approved):
                raise Refuse(2, 'dispatch.py: replan cap: --approved takes "<who: why>": who approved, a colon, and why')
            replan_approved = 'replan approved: planner run %d: %s' % (n + 1, replan_approved)

    if 'links' not in skip and role in ('builder', 'verifier') and handoff.name == 'handoff.md' and re.fullmatch(r'step-\d+', directory.name):
        p = script('steps.py', 'lint', directory)
        if p.returncode != 0:
            raise Refuse(2, (p.stdout + p.stderr).rstrip('\n'),
                         'dispatch.py: steps.py lint refused the links in %s; fix the cited paths (rewrite them to the step-<n>.superseded-<k> folder) before dispatching' % handoff)

    lane_override = ''
    if 'lane' not in skip and role in ('planner', 'builder', 'plan-reviewer'):
        solo = lane_gate(role, directory, plugin)
        if solo:
            lane_dir, size = solo
            lane_override = os.environ.get('SDLC_LANE_OVERRIDE', '')
            if not lane_override:
                raise Refuse(5, 'dispatch.py: lane solo for %s: use the solo agent: python3 %s run --task-dir %s --tier %s --brief "<brief>"'
                             % (lane_dir, HERE / 'solo_run.py', lane_dir, size),
                             'dispatch.py: or set SDLC_LANE_OVERRIDE="<reason the chain is needed>" to dispatch %s anyway (recorded in skips.md)' % role)

    specgate = ''
    if role == 'plan-reviewer' and 'specgate' not in skip:
        if os.environ.get('SDLC_SPECGATE') == 'off':
            say('SDLC_SPECGATE=off: spec gate skipped')
            specgate = 'off'
        else:
            p = script('specgate.py', 'check', directory)
            if p.returncode != 0:
                out = (p.stdout + p.stderr).rstrip('\n')
                raise Refuse(2, *([out] if out else []),
                             'dispatch.py: specgate.py check refused the plan in %s; replan, or set SDLC_SPECGATE=off' % directory)

    ticket = budget.ticket_of(handoff)
    if 'budget' not in skip:
        rep = budget.report(ticket) if ticket is not None else None
        if rep and rep['state'] != 'ok':
            raise Refuse(4, 'dispatch.py: budget %s%%: ask the user; budget.py ack' % rep['percent'])

    time_approved, time_ticket = '', None
    if 'time' not in skip:  # T-0555: a ticket past its agent-time budget waits for the person
        time_ticket = ticket
        charged = {}
        tt = ticket_time(time_ticket, run_tree, charged) if time_ticket is not None else None
        if tt and tt[0] >= tt[1]:
            time_approved = ' '.join(os.environ.get('SDLC_TIME_APPROVED', '').split())
            if not time_approved:
                raise Refuse(2, 'dispatch.py: time budget: %s has used %dm of agent time, past its %dm (size %s, %dm per approval), %s; %s %s needs the person\'s approval'
                                % (time_ticket, tt[0], tt[1], tt[3], tt[2], queue_wait(time_ticket, charged), role, level),
                             'dispatch.py: time budget: check the last role (a stdin wait, a stall), ask the person (go on, split the ticket, or drop scope), '
                             'then rerun prepare with --approved "<who: why>"; a headless lane stops the ticket as blocked')
            if not APPROVAL_RE.match(time_approved):
                raise Refuse(2, 'dispatch.py: time budget: --approved takes "<who: why>": who approved, a colon, and why')
            time_approved = 'time budget approved: %dm of %dm: %s' % (tt[0], tt[1], time_approved)

    guidance_differs = []
    if 'guidance' not in skip:  # T-0655: a lane role reads the lane's guidance; refused before the lock, so no record is written
        lane_top = git('rev-parse', '--show-toplevel', cwd=run_tree).stdout.strip()
        guidance_differs, missing = lane_guidance(lane_top, handoff) if lane_top else ([], [])
        if missing:
            raise Refuse(5, *missing, 'dispatch.py: sync the guidance into the lane (fanout.py sync --paths) or fix the handoff, then rerun prepare')
        for f in guidance_differs:
            say('lane guidance differs: ' + f)

    lock = None
    try:
        if not dry_run:
            records = owned_records(directory, run_tree, create=True)
            try:
                lock = run_lifecycle.lock(records)
            except ValueError as e:
                raise Refuse(2, 'dispatch.py: ' + str(e))
            if 'lock' not in skip:
                recovered = settle(records, dry_run)
                if recovered:
                    say('recovered stale attempt(s) before this dispatch: ' + ', '.join(recovered))
        stem, k = next_stem(records, role, level)
        name = agent_name(role, level, directory, k)
        result = records / (stem + '.md')
        # the execution tree's toplevel: a lane worktree handoff, a --tree lane, or a main-checkout handoff run from a lane all get the lane as Tree
        toplevel = git('rev-parse', '--show-toplevel', cwd=run_tree).stdout.strip() or git('rev-parse', '--show-toplevel').stdout.strip() or os.getcwd()
        # T-0550, T-0563: the prefix sits under <worktree root>/tmp (the sibling <main checkout>.wt), never nested in a
        # lane; scratch goes to $TMPDIR
        tmp_prefix = str((wtroot.tmp_root(toplevel) or wtroot.default_root(toplevel) / 'tmp') / name)
        scratch = str(wtroot.scratch_dir(name, toplevel))

        base, review, pinned, diff_range, range_line = None, '', False, None, ''
        if role in ('builder', 'verifier'):
            stored, base, named = build_base(directory, records, run_tree, role)
            if role == 'verifier':
                review, base, pinned = ready_review(directory, toplevel, base, named, pin=not dry_run)
                # T-0661: the end a recorded builder left in end-sha bounds the diff, so later steps or merges stay out of it
                end, kind = step_end(owned_records(directory, run_tree, 'end-sha'), toplevel)
                if review and end:
                    diff_range = '%s..%s' % (base, review)
                    range_line = ('Diff range: %s (the Review sha wins over the end this step\'s builder recorded, %s; '
                                  'later commits in Tree are not this step\'s)' % (diff_range, end))
                elif kind == 'commit' and git('merge-base', '--is-ancestor', base, end, cwd=toplevel).returncode == 0:
                    diff_range = '%s..%s' % (base, end)
                    range_line = ('Diff range: %s (where this step\'s build ended, recorded by its builder\'s record: '
                                  'git diff %s; later commits in Tree are not this step\'s)' % (diff_range, diff_range))
                elif kind == 'tree':
                    diff_range = '%s %s' % (base, end)
                    range_line = ('Diff range: git diff %s (the build ended uncommitted: %s is a tree hash of its working tree, '
                                  'recorded by its builder\'s record; later edits in Tree are not this step\'s)' % (diff_range, end))
                elif end:
                    say('end-sha %s is not a descendant of Base sha %s: no Diff range line' % (end[:12], base[:12]))
            elif not dry_run:
                (owned_records(directory, run_tree, 'end-sha') / 'end-sha').unlink(missing_ok=True)  # a new build: the last attempt's end is stale
            if not dry_run and base != stored:
                (owned_records(directory, run_tree, 'base-sha') / 'base-sha').write_text(base + '\n', encoding='utf-8')

        # T-0646: every role writes its result to the Report file and ends with a one-line pointer, so the completion notice stays short
        prompt = ('%s\nHandoff: %s\nArtifacts dir: %s\nReport file: %s (before you end, write your result to exactly this path with the Write '
                  'tool: exactly the output format your instructions define, starting with its first heading, with nothing before it and nothing '
                  'after the last section, and no <!-- role=... --> header line: dispatch.py record adds it, so check the file with python3 %s '
                  'validate <file> --role %s --headerless; dispatch.py record reads the file, and a missing one fails the run)\n'
                  'End with one line: `%s <status> %s` (status is your Status or Verdict value, else done), nothing else.\n'
                  'Tree: %s (run every Bash call as cd %s && ...; the shell keeps no working directory between calls)\n'
                  '%sThrowaway worktrees only under %s (git worktree add --detach "%s/<name>" HEAD creates the parents). '
                  'dispatch.py record removes this prefix and the scratch dir after the run, so do not remove them yourself (a git worktree remove of a worktree you made is fine). '
                  'Write each worktree and rm path literally as the full path under the prefix this line names, never through a shell variable such as $T, $S or $SDLC_TMP_WORKTREES: '
                  'the guard hooks cannot read it and refuse the command.\n'
                  'Scratch files that are not worktrees (probe files, mutated copies) only under %s, never in the repo.\n%s'
                  % (list_title(directory, role, level, k), handoff_locator(handoff), handoff_locator(records), result,
                     shlex.quote(str(HERE / 'results.py')), role, role, result,
                     toplevel, shlex.quote(toplevel), ports_line(toplevel), tmp_prefix, tmp_prefix, scratch, SEARCH_SCOPE))
        if role == 'verifier':
            # T-0591: run rules every verifier gets, so the factory stops adding them by hand
            prompt += ('\n' + ('Diff only the Diff range below, not Base sha against HEAD.' if range_line else
                                'The build may be uncommitted: diff against Base sha, not HEAD.') + ' Run every command in the foreground with an explicit '
                       'Bash timeout under 600000 ms; never run_in_background or Monitor. Never run the full check.sh; run the checks the '
                       'criteria name. Never use git stash; the stash stack is shared across sessions.')
            if diff_scoped(directory, handoff, level):
                prompt += '\n' + SCOPE_DIFF
            if areas_on(toplevel):  # T-1297: lanes.py finish reads the section this asks for
                prompt += '\n' + results.LOOSENED_NOTE
        if base:
            # T-0735: a sub-agent's shell has no SDLC_BASE_SHA (run.sh exported it), and a criterion naming it expands to ''
            prompt += '\nBase sha: %s (the commit this build started from; diff scope criteria against it). %s' % (base, base_export(base))
        if range_line:
            prompt += '\n' + range_line
        if review:
            prompt += ('\nReview sha: %s (%s%s, the state %s: review that commit; when Tree '
                       'no longer holds it, check it out under the throwaway prefix above)' % (
                           review, READY_REFS, ticket_label(directory)[0], 'of the lane when this verifier was prepared, uncommitted work included, '
                           'and the only one your verdict counts for' if pinned else 'the worker marked ready with lanes.py ready'))
        skills = repo_skills_line(toplevel, handoff) if role == 'builder' else ''
        if skills:
            prompt += '\n' + skills
        for f in guidance_differs:
            prompt += '\nGuidance: read %s; it overrides the auto-attached main checkout copy' % os.path.join(toplevel, f)
        if not dry_run:
            attempt_id = uuid.uuid4().hex
            prompt += '\nPrefix gate_lock.py run --receipt commands with SDLC_ATTEMPT_ID=%s to record check queue time.' % attempt_id
        minutes = role_minutes(role, level)
        prompt += '\n' + spending_line(ticket)
        prompt += ('\nTime budget: %dm wall clock for %s %s; past it, dispatch.py status flags this attempt and the factory checks on you'
                   % (minutes, role, level))

        sha = hashlib.sha256(handoff.read_bytes()).hexdigest()
        reason = os.environ.get('SDLC_ROUTING_REASON', '').strip()
        pid, source = parent_pid()
        dispatch = dict(subagent_type='sdlc:%s-%s' % (role, level), name=name,
                        description=list_description(directory, role, level),
                        model=model, effort=effort, prompt=prompt,
                        run_in_background=os.environ.get('SDLC_HEADLESS') != '1',
                        prune=role in PRUNE_ROLES if prune is None else bool(prune),
                        role=role, level=level, result_name=stem, result=str(result), tmp_prefix=tmp_prefix, scratch=scratch,
                        base_sha=base, review_sha=review or None, diff_range=diff_range, tree=toplevel, handoff=str(handoff), artifacts_dir=str(records),
                        handoff_sha256=sha, shared_with_builder=False, lane_override=lane_override, specgate=specgate, time_budget_min=minutes,
                        routing_reason=reason or 'Caller selected this role and level; no task-specific rationale supplied.',
                        attempt_file=str(records / (stem + '.attempt.json')), plugin_version=plugin_min.running(PLUGIN, 'claude')[0],
                        dispatch_file=str(records / (stem + '.dispatch.json')), dry_run=dry_run)
        if base:
            dispatch['base_named'] = named
        if role == 'ui-designer':  # T-1301: what hooks/block-role-write.sh holds the run to
            dispatch['mode'] = handoff_mode(handoff.read_text(encoding='utf-8', errors='replace'))
        if notify:
            dispatch.update(notify=notify, notify_re=notify_re)
        if dry_run:
            return dispatch
        if notify:
            unregistered_receiver(notify, toplevel)
        import steps  # same scripts/ dir
        for line in (['lane override: ' + lane_override] if lane_override else []) + ([replan_approved] if replan_approved else []):
            skips = steps.skips_path(order.task_dir(directory) or directory)
            if line not in (skips.read_text(encoding='utf-8').splitlines() if skips.is_file() else []):
                with skips.open('a', encoding='utf-8') as f:
                    f.write(line + '\n')
        if time_approved:  # in the ticket folder, where ticket_time reads it
            with steps.skips_path(time_ticket).open('a', encoding='utf-8') as f:
                f.write(time_approved + '\n')
        attempt = dict(attempt_id=attempt_id, name=stem, agent_name=name, role=role, level=level, backend='claude',
                       transport='subagent', model=model, effort=effort, routing_reason=dispatch['routing_reason'],
                       reason_source='caller' if reason else 'fallback', status='running', started_at=run_lifecycle.now(),
                       project=os.getcwd(), handoff=str(handoff), plugin_version=dispatch['plugin_version'], parent_pid=pid, parent_pid_source=source, handoff_sha256=sha, time_budget_min=minutes,
                       worktrees_before=[p for p, _ in worktrees(toplevel)], branches_before=branches(toplevel))
        if reader(role):  # T-1300: what record compares the tree with
            attempt['tree_before'] = tree_state(toplevel)
        dispatch['attempt_id'] = attempt['attempt_id']
        run_lifecycle.write(Path(dispatch['attempt_file']), attempt)
        run_lifecycle.write(Path(dispatch['dispatch_file']), dispatch)
        # T-0505: the running marker warn-handoff-edit.sh, board.py and fleet_status.py read; keyed by role and level, as record and recover unlink it
        running = records / ('%s-%s.running' % (role, level))
        running.write_text('%d\n' % int(time.time()), encoding='utf-8')
        # T-0550: owner markers; the session pid or the running marker keeps a folder live for the sweep
        for d in (tmp_prefix, scratch):
            wtroot.mark(d, pid or 0, role='%s-%s' % (role, level), ticket=ticket and Path(ticket).name, running=running)
        return dispatch
    finally:
        if lock is not None:
            lock.close()


LIMIT_RE = re.compile(r'429|session limit|usage limit|hit your (session |usage )?limit|rate.?limit', re.I)
COST_REASON = 'subagent usage not priced'
RECORD_KEYS = ('role', 'level', 'model', 'effort', 'result', 'tmp_prefix', 'tree', 'handoff', 'artifacts_dir', 'handoff_sha256',
               'attempt_id', 'attempt_file', 'routing_reason')


def validate_result(role, path):
    """None when the result passes results.py validate --role, else the one reason string run.sh prints."""
    p = script('results.py', 'validate', path, '--role', role)
    if p.returncode == 0:
        return None
    msg = (p.stdout + p.stderr).strip()
    prefix = 'results.py: %s: ' % path
    return (msg[len(prefix):] if msg.startswith(prefix) else msg) or 'failed the result check'


def tmp_roots(tree):
    """The roots a dispatch tmp prefix may sit under: <worktree root>/tmp (T-0563), and for one release
    the legacy <main checkout>/.claude/worktrees/tmp (T-0550) and .worktrees/tmp, and <tree>/.worktrees/tmp of an attempt prepared
    before 0.23.0."""
    roots = [str(r) for r in wtroot.tmp_roots(tree)] + [os.path.join(tree, wtroot.LEGACY, 'tmp')]
    return list(dict.fromkeys(os.path.realpath(r) for r in roots))


UNMARKED_LISTED = 3  # the unmarked folders, and the kept ones (T-1283), record names one by one before it only counts them (T-0966)


def remove_scratch(tree, scratch):
    """Remove one dispatch's scratch dir: only a folder strictly under the scratch root of tree's repository, never a symlink."""
    root = str(wtroot.scratch_root(tree))
    if scratch and not os.path.islink(scratch) and under(scratch, root) and os.path.realpath(scratch) != os.path.realpath(root):
        shutil.rmtree(scratch, ignore_errors=True)


def sweep_tmp(tree, scratch):
    """Remove this dispatch's scratch dir (only one under the repo's scratch root), then run the crash sweep (wtroot.sweep:
    a dead owner past the limit goes, a folder with no owner marker is reported, never deleted, and one kept for what it
    holds is named with the reason, T-1283; a live or recent one is not mentioned). Never raises."""
    try:
        remove_scratch(tree, scratch)
        unmarked = kept = 0
        for v, p in wtroot.sweep(tree, apply=True):
            if v.startswith('kept: '):
                kept += 1
                if kept <= UNMARKED_LISTED:
                    say(wtroot.lines([(v, p)])[0])
            if v in ('removed', 'failed') or (v == 'unmarked' and wtroot.mine(p, tree)):  # T-0764: not another repo's
                if v == 'unmarked':
                    unmarked += 1
                if v != 'unmarked' or unmarked <= UNMARKED_LISTED:  # T-0966: a long unmarked list is counted, not printed
                    say(wtroot.lines([(v, p)])[0])
        if kept > UNMARKED_LISTED:
            say('kept: %d folders left in place, %d not listed (wtroot.py sweep lists them)' % (kept, kept - UNMARKED_LISTED))
        if unmarked:
            say('unmarked: %d folder%s left in place, none deleted (wtroot.py sweep lists them)' % (unmarked, '' if unmarked == 1 else 's'))
    except OSError as e:
        say('could not sweep: %s' % e)


def remove_tmp(tree, prefix):
    """Remove the worktrees and directory under the dispatch's tmp prefix, then the empty parents, and say how many worktrees
    went (T-0426). The prefix must sit strictly under a tmp root (tmp_roots), hold no . or .. component, and not be a symlink, else nothing is removed. The role was told
    its trees there are thrown away, so edited and detached ones go; a prefix holding a locked tree, one in use or a checkout this
    repository does not register stays and is named with the reason (wtroot.scratch_block, T-1283). Never raises."""
    bare = prefix.rstrip('/')
    if not bare or any(part in ('.', '..') for part in bare.split(os.sep)):
        say('refusing to remove %s: it has a . or .. component' % prefix)
        return
    if os.path.islink(bare):
        say('refusing to remove %s: it is a symlink' % prefix)
        return
    real = os.path.join(os.path.realpath(os.path.dirname(bare)), os.path.basename(bare))
    roots = tmp_roots(tree)
    root = next((r for r in roots if real.startswith(r + os.sep)), None)
    if root is None:
        say('refusing to remove %s: not under %s' % (prefix, ' or '.join(roots)))
        return
    removed = 0
    blocked = lambda: wtroot.scratch_block(real, tree, throwaway=True)[0]  # noqa: E731
    try:
        why = blocked()
        for last in (False, True):  # the second pass drops the entry of a tree whose folder went without git; never a global prune (T-1262)
            if why:
                break
            for path, _ in worktrees(tree):
                if under(path, real) and git('worktree', 'remove', '--force', path, cwd=tree).returncode == 0:
                    removed += 1
            if not last:
                why = blocked()  # again: git refuses a tree locked since, and the folder must not go under it
                if not why:
                    shutil.rmtree(real, ignore_errors=True)
        if why:
            say('kept %s: %s' % (prefix, why))
        for parent in (root, os.path.dirname(root)):
            try:
                os.rmdir(parent)
            except OSError:
                pass
    except OSError as e:
        say('could not clean %s: %s' % (prefix, e))
    say('cleaned: %d tmp worktrees' % removed)


def strays(tree, prefix, attempt):
    """(worktree [path, branch] pairs, branch names) that appeared since prepare and belong to this role: a worktree under
    a tmp root (tmp_roots; its own prefix left out) or on a branch named with the role's agent name, a branch with that
    name as prefix. Peers' worktrees and branches elsewhere are not this role's (T-0371), nor is a host-owned tree
    (host-owned: ~/.codex/worktrees/*, .claude/worktrees/agent-*, wtroot.host_owned; T-0564)."""
    if 'worktrees_before' not in attempt:
        return [], []
    seen, known = set(attempt['worktrees_before']), set(attempt.get('branches_before', []))
    roots, mine = tmp_roots(tree), os.path.basename(prefix.rstrip('/'))
    own_br = lambda b: bool(b) and b.startswith(mine)
    wts = [(p, b) for p, b in worktrees(tree) if p not in seen and not under(p, prefix) and not wtroot.host_owned(p)
           and (any(under(p, r) for r in roots) or own_br(b))]
    return wts, [b for b in branches(tree) if b not in known and own_br(b)]


def limit_marker(d, error):
    """A 429 or session limit in the error text leaves <role>-<level>.limit and prints the resume command."""
    m = LIMIT_RE.search(error)
    if not m:
        return
    line = next((l for l in error.splitlines() if LIMIT_RE.search(l)), m.group(0))[:200]
    resume = 'python3 %s prepare %s %s %s' % (HERE / 'dispatch.py', d['role'], d['level'], d['handoff'])
    marker = Path(d['artifacts_dir']) / ('%s-%s.limit' % (d['role'], d['level']))
    marker.write_text(json.dumps(dict(ts=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), role=d['role'], level=d['level'],
                                      handoff=d['handoff'], resume=resume, evidence=line), separators=(',', ':')) + '\n', encoding='utf-8')
    say('session limit: resume with: ' + resume)


PRUNE_REL = Path('.sdlc') / 'runtime' / 'prune.json'
PRUNE_KEYS = ('name', 'agent_id', 'role', 'level', 'recorded_at', 'session')


def prune_session():
    """The current Claude session id (a sub-agent shares its parent's), or None outside a Claude session (T-0601)."""
    return os.environ.get('CLAUDE_CODE_SESSION_ID') or None


def prune_root(root='.'):
    """The main checkout when root is inside a linked worktree, since a lane's queue would die with its tree (T-0601);
    else root."""
    try:
        main_ = wtroot.main_top(root)
        top = git('rev-parse', '--show-toplevel', cwd=root).stdout.strip()
    except OSError:
        return root
    return main_ if main_ and top and os.path.realpath(main_) != os.path.realpath(top) else root


def prune_path(root='.'):
    return Path(prune_root(root)) / PRUNE_REL


def prune_read(root='.'):
    """The queued entries (a list of dicts); a missing or unreadable file is an empty queue."""
    try:
        data = json.loads(prune_path(root).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    return [e for e in data if isinstance(e, dict) and e.get('name')] if isinstance(data, list) else []


def prune_edit(root, change):
    """Read the queue under a file lock, let change(entries) return the new list, write it atomically; returns the list."""
    import fcntl
    path = prune_path(root)
    roots.make(path.parent)
    if not (path.parent / '.gitignore').exists():  # a consumer repo may not ignore .sdlc/runtime: the folder ignores itself
        (path.parent / '.gitignore').write_text('*\n', encoding='utf-8')
    with (path.parent / 'prune.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        before = prune_read(root)
        entries = change(before)
        if entries == before:
            return entries
        temp = path.with_name(path.name + '.tmp-' + uuid.uuid4().hex)
        temp.write_text(json.dumps(entries, indent=2) + '\n', encoding='utf-8')
        temp.replace(path)
    return entries


def prune_add(root, name, role='', level='', agent_id=None):
    """Queue an agent by name (one entry per name; a later add replaces the earlier one), tagged with the current session."""
    entry = dict(name=name, agent_id=agent_id, role=role, level=level, recorded_at=run_lifecycle.now(), session=prune_session())
    prune_edit(root, lambda es: [e for e in es if e.get('name') != name] + [entry])
    return entry


def prune_done(root, name):
    """Remove an entry; True when it was queued."""
    found = []
    prune_edit(root, lambda es: [e for e in es if e.get('name') != name or found.append(1)])
    return bool(found)


def prune_forget_stale(root):
    """Remove the entries another session queued (or that carry no session); returns their names. No current session
    forgets nothing: every entry is then listed."""
    session, gone = prune_session(), []
    if session:
        prune_edit(root, lambda es: [e for e in es if e.get('session') == session or gone.append(e['name'])])
    return gone


def newest_solo_dispatch(dirs):
    """The newest solo *.dispatch.json in a ticket folder or its records dir, searched in the order given (T-0601).
    Newest by order.py's rule, never file time (T-0965, as steps.solo_report, T-0786): a record whose attempt_id has a
    runs.jsonl row ranks by that row's line, after the unrecorded ones, which rank by file name."""
    for d in dirs:
        rows = {str(rec.get('attempt_id')): i for i, rec in order.records(d) if rec.get('attempt_id')}
        found = []
        for where in {Path(d), Path(order.records_dir(d))}:
            for f in where.glob('*.dispatch.json'):
                try:
                    j = json.loads(f.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    continue
                if isinstance(j, dict) and j.get('role') == 'solo' and (j.get('name') or j.get('unnamed_for_teams')):
                    a = str(j.get('attempt_id'))
                    found.append(((1, rows[a], '') if a in rows else (0, -1, f.name), j))
        if found:
            return max(found, key=lambda item: item[0])[1]
    return None


def prune_solo_name(dirs, default):
    """An unnamed solo has no fallback target until the host id is known."""
    d = newest_solo_dispatch(dirs)
    return (d.get('name') or d.get('agent_id')) if d else default


def host_lanes(root, names):
    """{name: lane dict} for each queued agent name that has a plugin host lane whose tree or branch still exists
    (lane lifecycle, T-0453). Advisory: a root outside a git work tree, or any lane error, finds none."""
    try:
        import lanes
        ctx = lanes.Ctx(root)
        found = {}
        for d in lanes.discover(ctx):
            if d['owner'] != 'host' or not (d['exists'] or (d['branch'] and lanes.has_ref(ctx.top, 'refs/heads/' + d['branch']))):
                continue
            for n in names:
                if n in (d['lane'], os.path.basename(d['path'])):
                    found[n] = d
                elif d['lane'] == 'agent-' + n and d['tickets'] and any(
                        solo_by_id(Path(tree) / '.sdlc', n, d['tickets']) for tree in (ctx.top, d['path'])):
                    # record rebinds a fanout host lane to agent-<id>. Never close by prefix alone.
                    found.setdefault(n, d)
        return found
    except Exception:  # noqa: BLE001 - lane reporting never blocks the prune queue
        return {}


def prune_lane(root, name):
    """After the agent is stopped: close its host lane through lanes.close_lane and return `closed lane <path> (<reason>)`
    or `lane still open: <path> (<reason>)`; None when the agent has no open host lane."""
    d = host_lanes(root, [name]).get(name)
    if d is None:
        return None
    import lanes
    try:
        r = lanes.close_lane(d['lane'], cwd=root)
    except lanes.LaneError as e:
        return 'lane still open: %s (%s)' % (d['path'], e)
    first = (r['message'].splitlines() or [''])[0]
    if r['rc'] == 0:
        m = re.match(r'closed .*\((.*)\)$', first)
        return 'closed lane %s (%s)' % (d['path'], m.group(1) if m else first)
    return 'lane still open: %s (%s)' % (d['path'], first)


# A queued solo may be a background agent that already finished; the host then drops it as a task and its TaskStop fails (T-0746).
BACKGROUND_NOTE = "; if this solo ran as a background agent that already finished, a 'No task found' failure from TaskStop is safe to ignore; still run --done"


PRUNE_LIMIT = 20
PRUNE_HELP = (
    'Listing forgets entries recorded before another session ended (sessions.jsonl). '
    'In any session, including a resumed one, it forgets a done or dropped ticket entry when a completed '
    'attempt matches the name and agent id and its Claude parent has exited. '
    'A running attempt or live parent, owner or child process in any registered worktree keeps the entry. '
    'If the current session has no matching attempt, confirm the agent has stopped before running '
    'dispatch.py prune --done NAME. This also tries to close its host lane. '
    'Above 20 entries it shows the newest 20 first. It never stops an agent.')


def prune_attempts(folders):
    """Scan the state folder (including nested and topics layouts) and any external work root."""
    def unreadable(error):
        raise error

    for folder in folders:
        try:
            folder.lstat()
        except FileNotFoundError:
            continue
        for here, dirs, files in os.walk(folder, onerror=unreadable):
            dirs[:] = [d for d in dirs if d not in SWEEP_SKIP]
            if any((Path(here) / d).is_symlink() for d in dirs):
                raise OSError('cannot exclude attempts behind a directory link')
            for filename in files:
                if filename.endswith('.attempt.json'):
                    data = read_attempt(Path(here) / filename)
                    if not data:
                        raise OSError('invalid attempt record')
                    yield here, data


def prune_sessions(runtime, ended):
    """Collect the latest known end per session across checkouts."""
    try:
        with (runtime / 'sessions.jsonl').open(encoding='utf-8') as rows:
            for line in rows:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict) and isinstance(row.get('session_id'), str):
                    sid = row['session_id']
                    end = iso_epoch(row.get('ended_at'))
                    if sid and end and end <= time.time():
                        ended[sid] = max(ended.get(sid, 0), end)
    except FileNotFoundError:
        pass


def prune_finished(root, entries, session):
    """Use positive evidence of shutdown. A different session, old age or a closed ticket alone proves nothing."""
    ended, folders = {}, []
    try:
        for tree, _ in worktrees(root):
            if not Path(tree).is_dir():
                return entries
            layout = roots.resolve(Path(tree) / '.sdlc')
            prune_sessions(layout.runtime, ended)
            folders.append(layout.state)
            if layout.work != layout.state and layout.state not in layout.work.parents:
                folders.append(layout.work)
    except (OSError, roots.Fail, ValueError):
        return entries
    if not folders:
        return entries  # no reliable worktree list

    # Scan attempts once for the whole queue. A running attempt wins even on a closed ticket.
    by_name = {e['name']: e for e in entries}
    if len(by_name) != len(entries):
        return entries  # ambiguous legacy names
    aliases = {}
    for e in entries:
        if isinstance(e.get('agent_id'), str) and e['agent_id']:
            aliases.setdefault(e['agent_id'], set()).add(e['name'])
    keep, gone = set(), set()
    for e in entries:
        sid, recorded = e.get('session'), iso_epoch(e.get('recorded_at'))
        # A resumed session reuses its id. Only the independent closed-ticket rule can retire its entries.
        if isinstance(sid, str) and sid != session and sid in ended and recorded and recorded < ended[sid]:
            gone.add(e['name'])
    try:
        for directory, data in prune_attempts(folders):
            agent_id = data.get('agent_id')
            name = data.get('agent_name')
            matches = {n for n in (name, data.get('name'), agent_id) if isinstance(n, str) and n in by_name}
            if isinstance(agent_id, str):
                matches.update(aliases.get(agent_id, ()))
            if not matches - keep:
                continue
            if data.get('status') == 'running' or any(wtroot.pid_alive(data.get(k)) for k in ('parent_pid', 'owner_pid', 'process_pid')):
                keep.update(matches)
                continue
            pid = data.get('parent_pid')
            if (data.get('status') == 'completed' and data.get('parent_pid_source') == 'claude'
                    and type(pid) is int and pid > 0 and isinstance(name, str) and name in by_name
                    and isinstance(agent_id, str) and agent_id and agent_id == by_name[name].get('agent_id')):
                task = order.task_dir(directory)
                if task and ticket_closed(task):
                    gone.add(name)
    except (OSError, Refuse, UnicodeError):
        return entries  # cannot rule out a running attempt in another checkout
    return [e for e in entries if e['name'] in keep or e['name'] not in gone]


def prune_lines(root='.', show_all=False):
    """List reachable stop calls, with a count of other sessions and a hint for a long queue."""
    session = prune_session()
    project = prune_root(root)
    entries = prune_read(project)
    if entries:
        try:
            entries = prune_edit(project, lambda es: prune_finished(project, es, session))
        except OSError:  # listing still works in a read-only checkout
            pass
    visible = [e for e in entries if not session or e.get('session') == session]
    stale = len(entries) - len(visible)
    entries = visible
    tail = (['prune: %d from other sessions not listed; drop them: dispatch.py prune --forget-stale' % stale]
            if stale else [])
    if len(entries) > PRUNE_LIMIT:
        # Later additions win ties, including old files without timestamps.
        entries = sorted(reversed(entries), key=lambda e: iso_epoch(e.get('recorded_at')) or 0, reverse=True)
        if not show_all:
            command = 'dispatch.py prune --all' + (' --root ' + shlex.quote(str(root)) if str(root) != '.' else '')
            summary = 'prune: %d more; show all: %s' % (len(entries) - PRUNE_LIMIT, command)
            tail = ['; '.join(tail + [summary])]
            entries = entries[:PRUNE_LIMIT]
    if not entries:
        return ['prune: nothing queued'] + tail
    open_ = host_lanes(root, [e['name'] for e in entries])
    return ['TaskStop task_id=%s    # %s %s, recorded %s; then: dispatch.py prune --done %s%s%s'
            % (e['name'], e.get('role') or 'agent', e.get('level') or '', e.get('recorded_at') or '?', e['name'],
               '; lane open %s' % open_[e['name']]['path'] if e['name'] in open_ else '',
               BACKGROUND_NOTE if e.get('role') == 'solo' else '') for e in entries] + tail


def follow_up_pending(text):
    """True when the result's ## Follow-ups section holds anything but None."""
    m = re.search(r'^## Follow-ups[ \t]*\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    return bool(m) and m.group(1).strip().rstrip('.').lower() not in ('', 'none')


def attempt_open(directory, name, own):
    """True when another attempt record in the directory for the agent name is still running."""
    for f in Path(directory).glob('*.attempt.json'):
        try:
            a = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if f != own and isinstance(a, dict) and a.get('agent_name') == name and a.get('status') == 'running':
            return True
    return False


def queue_prune(d, attempt, agent_id):
    """After a recorded success: queue a dispatch with prune true and print `prune: <name>`; skip an open attempt or a pending
    follow-up, except a filer's: its follow-ups are its output and tickets.py close consumes them (T-0531)."""
    name = attempt.get('agent_name') or d.get('name')
    if not d.get('prune') or not name:
        return False
    if attempt.get('status') != 'completed' or attempt_open(d['artifacts_dir'], name, Path(d['attempt_file'])):
        return False
    try:
        if d.get('role') != 'filer' and follow_up_pending(Path(d['result']).read_text(encoding='utf-8', errors='replace')):
            return False
    except OSError:
        return False
    prune_add(attempt.get('project') or d['tree'], name, d['role'], d['level'], agent_id or attempt.get('agent_id'))
    print('prune: ' + name)
    return True


def find_subagent_transcript(agent_id):
    """T-0446: the host keeps a sub-agent's transcript at <projects>/<project>/<session>/subagents/agent-<agent id>.jsonl
    (projects: SDLC_CLAUDE_PROJECTS, else ~/.claude/projects). Returns its path when exactly one such file exists, else None:
    several matches are never guessed between, and an id that is not a plain file-name part reads nothing."""
    if not agent_id or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', agent_id):
        return None
    base = Path(os.environ.get('SDLC_CLAUDE_PROJECTS') or Path.home() / '.claude' / 'projects')
    try:
        hits = [p for p in base.glob('*/*/subagents/agent-%s.jsonl' % agent_id) if p.is_file() and not p.is_symlink()]
    except OSError:
        return None
    return str(hits[0]) if len(hits) == 1 else None


def bind_solo_id(path, d, agent_id):
    """Keep the host id on the dispatch so the lane copy also knows it without runs.jsonl."""
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', agent_id or ''):
        raise Refuse(2, 'dispatch.py: pass a plain --agent-id for the unnamed solo')
    if d.get('agent_id') and d['agent_id'] != agent_id:
        raise Refuse(2, 'dispatch.py: this solo already has a different agent id')
    if not d.get('agent_id'):
        d['agent_id'] = agent_id
        run_lifecycle.write(Path(path), d)


def started(dispatch_file, agent_id):
    """T-0476: store the spawned sub-agent's id in its running attempt record (today the id lands only at record); returns the exit code."""
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', agent_id or ''):
        raise Refuse(2, 'dispatch.py: --agent-id must be a plain id (letters, digits, - and _), got %r' % agent_id)
    try:
        d = json.loads(Path(dispatch_file).read_text(encoding='utf-8'))
        if isinstance(d, dict) and d.get('unnamed_for_teams') and 'name' not in d and solo_dispatch(dispatch_file):
            if any(r.get('attempt_id') == d['attempt_id'] and r.get('recorded') for _, r in order.records(d['artifacts_dir'])):
                raise Refuse(2, 'dispatch.py: solo already recorded')
            bind_solo_id(dispatch_file, d, agent_id)
            Path(dispatch_file).with_name('solo-%s.running' % agent_id).write_text(str(int(time.time())))
            say('started: solo agent_id %s' % agent_id)
            return 0
        attempt_path = Path(d['attempt_file'])
        attempt = json.loads(attempt_path.read_text(encoding='utf-8'))
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Refuse(2, 'dispatch.py: cannot read the dispatch file or its attempt record %s: %s' % (dispatch_file, e))
    if not isinstance(attempt, dict) or attempt.get('attempt_id') != d.get('attempt_id'):
        raise Refuse(2, 'dispatch.py: %s belongs to another attempt than %s' % (attempt_path, dispatch_file))
    if attempt.get('status') != 'running':
        raise Refuse(2, 'dispatch.py: attempt %s is %s, not running; nothing to mark started' % (attempt_path.name, attempt.get('status')))
    attempt['agent_id'] = agent_id
    run_lifecycle.write(attempt_path, attempt)
    say('started: %s agent_id %s' % (attempt_path.name, agent_id))
    return 0


TURN_END_RE = re.compile(r'verifier (pass|fail) (\S+)')


def earlier_fails(transcript, result):
    """T-1176: the fails a resumed verifier replaced. Reads the sub-agent transcript's assistant lines: a Write to a file named
    like the result sets the pending result text, and a text block that is exactly `verifier <pass|fail> <path>` ends a turn.
    Returns [(text, timestamp)] for every turn that ended `fail` with a written result, oldest first; [] without a transcript,
    with one turn, or when none failed."""
    out, pending, stamp = [], None, None
    try:
        lines = Path(transcript).read_text(encoding='utf-8').splitlines()
    except (OSError, TypeError):
        return []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        msg = row.get('message') if isinstance(row, dict) else None
        if not isinstance(msg, dict) or msg.get('role') != 'assistant' or not isinstance(msg.get('content'), list):
            continue
        for b in msg['content']:
            if not isinstance(b, dict):
                continue
            if b.get('type') == 'tool_use' and b.get('name') == 'Write' and isinstance(b.get('input'), dict):
                inp = b['input']
                if Path(str(inp.get('file_path') or '')).name == result.name and isinstance(inp.get('content'), str):
                    pending, stamp = inp['content'], row.get('timestamp')
            elif b.get('type') == 'text':
                m = TURN_END_RE.fullmatch((b.get('text') or '').strip())
                if m and m.group(1) == 'fail' and pending is not None:
                    out.append((pending, stamp))
                if m:
                    pending = None
    return out


def keep_earlier_fails(d, result, transcript):
    """T-1176: when a verifier was resumed from a fail to a pass, save each earlier fail beside the result as
    <role>-<level>-fail-<k>.md and return the runs.jsonl field entries ({file, ts}); [] for any other record."""
    if d['role'] != 'verifier' or not transcript or results.key_value(str(result), 'verifier') != 'pass':
        return []
    kept = []
    for k, (text, stamp) in enumerate(earlier_fails(transcript, result), 1):
        path = result.parent / ('%s-%s-fail-%d.md' % (d['role'], d['level'], k))
        write_header(d, path, text)
        kept.append({'file': path.name, 'ts': stamp})
    return kept


def refused_verdict(body):
    """Record evidence only. Never use this permissive scan to validate a report."""
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    first = None
    failed = False
    for i, line in enumerate(lines):
        if not re.search(r'\bverdict\b', line, re.I):
            continue
        following = lines[i + 1] if i + 1 < len(lines) else ''
        if first is None:
            first = following if line == '## Verdict' and following else line
        if re.search(r'\bfail', line, re.I) or re.search(r'\bfail', following, re.I):
            failed = True
    return (first or (lines[0] if lines else ''))[:500], failed


def corrected(attempt, result):
    """True when a refused report (attempt failed, exit 3) was rewritten since: the result file no longer matches the refused sha (T-1252)."""
    if attempt.get('status') != 'failed' or attempt.get('exit_code') != 3 or not result.is_file():
        return False
    data = result.read_bytes()
    return bool(data.strip()) and hashlib.sha256(data).hexdigest() != attempt.get('result_sha256')


def report_changed(attempt, result):
    """True when the report file is no longer the bytes dispatch.py record stored for attempt (result_sha256, T-1314). An
    old record with no sha and a report file that is gone say nothing."""
    sha = attempt.get('result_sha256')
    return bool(sha) and result.is_file() and hashlib.sha256(result.read_bytes()).hexdigest() != sha


KEPT_COST = ('usage', 'cost_usd', 'cost_estimated', 'cost_basis', 'cost_reason', 'duration_ms', 'duration_source', 'resolved_model')


def replace_row(path, line):
    """Put line in place of the runs.jsonl row of the same attempt, so one attempt is one row and no cost counts twice (T-1252).
    The row keeps its cost when the correction has none or a lower one, or comes from another agent, and keeps a longer
    duration (T-1296). Appends when no row is there."""
    rows, done = [], False
    for raw in path.read_text(encoding='utf-8').splitlines() if path.is_file() else []:
        try:
            old = json.loads(raw)
        except ValueError:
            old = None
        if isinstance(old, dict) and old.get('attempt_id') == line['attempt_id']:
            if done:
                continue
            other = bool(line.get('agent_id') and old.get('agent_id') and line['agent_id'] != old['agent_id'])
            if old.get('cost_usd') is not None and (other or line.get('cost_usd') is None or line['cost_usd'] < old['cost_usd']):
                line = {**{k: v for k, v in line.items() if k not in KEPT_COST + ('unpriced',)}, **{k: old[k] for k in KEPT_COST if k in old}}
            elif (old.get('duration_ms') or 0) > (line.get('duration_ms') or 0):
                line.pop('duration_source', None)
                line.update({k: old[k] for k in ('duration_ms', 'duration_source') if k in old})
            line['agent_id'] = old.get('agent_id') if other else line.get('agent_id') or old.get('agent_id')
            raw, done = json.dumps(line, separators=(',', ':')), True
        rows.append(raw)
    if not done:
        rows.append(json.dumps(line, separators=(',', ':')))
    path.write_text('\n'.join(rows) + '\n', encoding='utf-8')


def reprice_row(d, attempt, agent_id, usage, duration_ms=None, transcript=None):
    """Record of an attempt already completed (T-1296): raise its runs.jsonl row to the resumed agent's later cost
    (solo_run.reprice); the result, its verdict and the attempt stay. Prints and returns True when the row changed."""
    import solo_run
    agent_id = solo_run.agent_of(agent_id, transcript)
    path = Path(d['artifacts_dir']) / 'runs.jsonl'
    lines = path.read_text(encoding='utf-8').splitlines() if path.is_file() else []
    for i, raw in enumerate(lines):
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(row, dict) or row.get('attempt_id') != d['attempt_id']:
            continue
        row['agent_id'] = row.get('agent_id') or attempt.get('agent_id')
        cost = solo_run.reprice(row, d['model'], agent_id, usage, duration_ms, transcript, attempt.get('started_at'))
        if cost is None:
            return False
        lines[i] = json.dumps(row, separators=(',', ':'))
        path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        print('repriced %s, cost_usd %s' % (d['name'], cost))
        return True
    return False


def record(dispatch_file, stdin=None, agent_id=None, usage=None, duration_ms=None, validate=validate_result, resolved_model=None, transcript=None, no_result=False):
    """Validate, record, and close one dispatched role; returns the exit code (0 ok, 1 failed, 2 refused or no result yet, 3 invalid result).

    The result is the file the role wrote at the dispatch's result path, else stdin() (a callable) when the file is
    missing or empty. stdin text with a ## heading line is a result unless it is a truncation of the transcript's final message (T-0349); any other text is the sub-agent's error text,
    except a one-line placeholder under 40 characters with no error word that is not a limit message, which yields to a complete transcript result with a ## heading (T-0685).
    validate(role, path) returns None or a reason; selftest passes an accept-all one as the negative control.
    With transcript (a jsonl path), a result missing from both the file and stdin is taken from the transcript's last
    assistant message; one that stopped on max_tokens is refused as truncated (T-0343).
    With no duration_ms, the row's duration_ms is derived (T-0991): the attempt's started_at to the transcript's last line (T-0995; now only without a transcript timestamp), else the
    transcript's first to last timestamp, marked duration_source derived; an explicit duration_ms wins.
    With no file, empty stdin, and no transcript result, the attempt stays running and the exit is 2 (T-0412); no_result=True closes it failed (exit 1) as before.
    A result that fails validate from an attempt prepared under another plugin version (plugin_version missing or different)
    with at least one ## heading is legacy (T-0678): closed completed (exit 0) with legacy_format, never failed.
    An attempt this refused (exit 3) is recorded again once its report file changed (corrected, T-1252): a valid one closes it
    completed, an invalid one leaves it failed; refused_sha256 lists the refused reports, and its runs.jsonl row is replaced.
    A completed attempt recorded again for the same agent with more tokens reprices its row and exits 0 (T-1296); with no
    higher cost it is refused (exit 2). A completed verifier whose report differs from result_sha256 is repriced the same way,
    then refused (exit 2): the new report is not recorded (report_changed, T-1314)."""
    import solo_run
    agent_id = solo_run.agent_of(agent_id, transcript)
    try:
        d = json.loads(Path(dispatch_file).read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise Refuse(2, 'dispatch.py: cannot read dispatch file %s: %s' % (dispatch_file, e))
    missing = [k for k in RECORD_KEYS if not isinstance(d, dict) or k not in d]
    if missing:
        raise Refuse(2, 'dispatch.py: %s is not a dispatch file (missing %s)' % (dispatch_file, ', '.join(missing)))
    role, level, tree, prefix = d['role'], d['level'], d['tree'], d['tmp_prefix']
    result, attempt_path = Path(d['result']), Path(d['attempt_file'])
    if result.parent != Path(d['artifacts_dir']) or attempt_path.parent != result.parent:
        raise Refuse(2, 'dispatch.py: result and attempt record must sit in the artifacts dir %s' % d['artifacts_dir'])
    try:
        attempt = json.loads(attempt_path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise Refuse(2, 'dispatch.py: cannot read attempt record %s: %s' % (attempt_path, e))
    if attempt.get('attempt_id') != d['attempt_id']:
        raise Refuse(2, 'dispatch.py: %s belongs to another attempt than %s' % (attempt_path, dispatch_file))
    correcting = corrected(attempt, result)
    if attempt.get('status') == 'completed':
        repriced = reprice_row(d, attempt, agent_id, usage, duration_ms, transcript)
        if repriced:
            tree_changed(d, attempt)
        if role == 'verifier' and report_changed(attempt, result):
            raise Refuse(2, 'dispatch.py: the report %s differs from the one recorded in %s, so the new report is not recorded; a new verdict '
                         'needs a new verifier run (dispatch.py prepare verifier)' % (result, attempt_path.name))
        if repriced:
            return 0
    if correcting:
        if attempt.get('refused_verdict') == 'fail' and results.key_value(result, role) != 'fail':
            raise Refuse(2, 'dispatch.py: a layout correction must keep the fail verdict; prepare a new attempt')
        attempt['refused_sha256'] = attempt.get('refused_sha256', []) + [attempt.get('result_sha256')]
    elif attempt.get('status') == 'failed' and attempt.get('exit_code') == 3:
        raise Refuse(2, 'dispatch.py: attempt %s was refused and its report %s is unchanged; have the %s correct it, then record it again'
                     % (attempt_path.name, result, role))
    elif attempt.get('status') not in ('running', 'limit-stopped'):  # T-0537: a limit-stopped agent resumed by SendMessage is recorded as usual
        raise Refuse(2, 'dispatch.py: attempt %s is %s, not running; nothing to record' % (attempt_path.name, attempt.get('status')))

    def close(status, rc, **extra):
        attempt.update(status=status, exit_code=rc, finished_at=run_lifecycle.now(), **extra)
        if agent_id:
            attempt['agent_id'] = agent_id
        run_lifecycle.write(attempt_path, attempt)
        result.parent.joinpath('%s-%s.running' % (role, level)).unlink(missing_ok=True)

    def report_strays(found):
        for path, branch in found[0]:
            say('stray worktree appeared during this run: %s%s' % (path, ' [%s]' % branch if branch else ''))
        for branch in found[1]:
            say('stray branch appeared during this run: ' + branch)

    text = result.read_text(encoding='utf-8', errors='replace') if result.is_file() else ''
    error = ''
    if not text.strip():
        said = (stdin() if stdin else '') or ''
        has_head = bool(re.search(r'^## ', said, re.M))
        # T-0349: stdin that is an error stays a failure; stdin that is empty or a truncation of the transcript's final message yields to it.
        # T-0352: stdin with no heading is error text unless it is a truncation of the transcript's final message.
        cut = said.strip().rstrip('.\u2026').rstrip()
        fin = cost_estimate.transcript_final(transcript) if transcript else None
        is_err = bool(said.strip()) and not has_head and not (fin and fin[0].strip().startswith(cut))
        # T-0685: a short one-line placeholder (such as `echo x |`) is not error text when the transcript holds a complete result.
        if (is_err and fin and fin[1] != 'max_tokens' and re.search(r'^## ', fin[0], re.M) and '\n' not in said.strip() and len(said.strip()) < 40
                and not LIMIT_RE.search(said) and not re.search(r'error|terminated|fail|abort|killed|exception|timeout', said, re.I)):
            print('dispatch.py: ignored stdin "%s" (no heading, under 40 chars); recorded the transcript\'s final message' % said.strip(), file=sys.stderr)
            is_err = False
        if is_err:
            fin = None
        if fin and has_head and not (len(fin[0].strip()) > len(cut) and fin[0].strip().startswith(cut)):
            fin = None  # complete stdin: it is the result
        if fin and fin[1] == 'max_tokens':
            text, error = '', 'the %s final message in the transcript is truncated (stop_reason max_tokens); rerun it or have it write %s' % (role, result)
        elif fin and re.search(r'^## ', fin[0], re.M):
            text = fin[0]
        elif has_head:
            text = said
        elif not said.strip() and not no_result:  # T-0412: nothing yet, not a failure; the role may still write its report
            print('dispatch.py: no result yet at %s; the attempt stays running: record again once the %s writes it, or pass --no-result to close it failed'
                  % (result, role), file=sys.stderr)
            return 2
        elif said.strip() and '\n' not in said.strip() and said.split()[0] == role:  # T-0646: a pointer line with no file behind it
            text, error = '', 'no result file at %s (the %s ended with the pointer "%s" but must write its report there before it ends)' % (
                result, role, said.strip())
        else:
            text, error = '', said.strip() or 'no result file at %s (the %s must write its report there before it ends)' % (result, role)
    if not text.strip():
        tree_changed(d, attempt)
        log = result.with_suffix('.log')
        log.write_text(error + '\n', encoding='utf-8')
        remove_tmp(tree, prefix)
        sweep_tmp(tree, d.get('scratch'))
        found = strays(tree, prefix, attempt)
        say('%s returned no result; see %s' % (role, log))
        limit_marker(d, error)
        report_strays(found)
        close('failed', 1, error=error[:500])
        deliver_quietly(dispatch_file)
        return 1

    tree_changed(d, attempt)  # before record itself writes or removes anything
    body = write_header(d, result, text)
    result_sha = hashlib.sha256(result.read_bytes()).hexdigest()  # T-0388: the accepted bytes, after the header write
    remove_tmp(tree, prefix)
    sweep_tmp(tree, d.get('scratch'))
    found = strays(tree, prefix, attempt)
    stray_wt, stray_br = [p for p, _ in found[0]], found[1]
    handoff = Path(d['handoff'])
    now_sha = hashlib.sha256(handoff.read_bytes()).hexdigest() if handoff.is_file() else ''
    stale = bool(now_sha) and now_sha != d['handoff_sha256']
    est, basis, _ = cost_estimate.estimate(d['model'], usage)
    derived = None
    if duration_ms is None:  # T-0991: no reported duration; derive wall time from the attempt's started_at, else the transcript
        derived = duration_ms = cost_estimate.derived_duration_ms(attempt.get('started_at'), transcript)
    line = dict(ts=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), role=role, level=level, model=d['model'], effort=d['effort'],
                file=result.name, shared_with_builder=bool(d.get('shared_with_builder')), attempt_id=d['attempt_id'],
                handoff_sha256=d['handoff_sha256'], result_sha256=result_sha, stale_input=stale, routing_reason=d['routing_reason'], backend='claude',
                transport='subagent', agent_id=agent_id, usage=usage, cost_usd=est, cost_reason=None if est is not None else COST_REASON,
                duration_ms=duration_ms, turns=None, stray_worktrees=stray_wt, stray_branches=stray_br,
                loaded_context={'status': 'log absent'})  # T-0252: a sub-agent leaves no stream-json log to read
    reason = validate(role, str(result))
    legacy = None
    prepared = attempt.get('plugin_version')
    if reason is not None and not correcting and prepared != plugin_min.running(PLUGIN, 'claude')[0] and re.search(r'^## ', body, re.M):
        legacy, reason = reason, None  # T-0678: the schema changed between prepare and record; not the role's failure
        line['legacy_format'] = legacy
    if est is not None:
        line.update(cost_estimated=True, cost_basis=basis)
    else:  # T-0402: no transcript and no tokens leaves no cost row; say so now and mark the row, never fail the record
        line['unpriced'] = True
        say('unpriced: %s has no cost row; pass --transcript <jsonl>' % d['name'])
    if derived is not None:
        line['duration_source'] = 'derived'
    if resolved_model:  # T-0338: the model the transcript says ran, beside the alias in model
        line['resolved_model'] = resolved_model
    if d.get('specgate'):
        line['specgate'] = d['specgate']
    if d.get('lane_override'):
        line['lane_override'] = d['lane_override']
    kept = keep_earlier_fails(d, result, transcript)
    if kept:  # T-1176: a verifier resumed from a fail to a pass names the fails it replaced
        line['earlier_fails'] = kept
    if correcting:
        replace_row(result.parent / 'runs.jsonl', line)
    else:
        with (result.parent / 'runs.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps(line, separators=(',', ':')) + '\n')
    if stale:
        say('stale input: %s changed while %s ran' % (handoff, role))
    if legacy:
        say('legacy-format: %s result %s; prepared under %s, recorded as completed' % (role, legacy, prepared or 'an older plugin'))
    if reason is not None:
        say('%s result %s; see %s' % (role, reason, result))
        report_strays(found)
        attempt.setdefault('first_refusal', reason)
        if role == 'verifier':
            text, failed = refused_verdict(body)
            attempt.setdefault('first_verdict_text', text)
            if failed:
                attempt['refused_verdict'] = 'fail'
        close('failed', 3, result_sha256=result_sha)
        deliver_quietly(dispatch_file)
        return 3
    (result.parent / ('%s-%s.limit' % (role, level))).unlink(missing_ok=True)
    if role == 'builder':  # T-0378: a completed build without its pre-edit (red) controls leaves a process deviation
        subprocess.run([sys.executable, str(HERE / 'redck.py'), 'audit', d['handoff'], '--attempt-id', d['attempt_id']],
                       stdout=subprocess.DEVNULL, check=False)
        end = build_end(tree)  # T-0661: where this step's build ended, the verifier's Diff range end
        if end:  # T-0750: where the verifier's prepare reads it, the end-sha owner tree
            (owned_records(handoff.parent, tree, 'end-sha', create=True) / 'end-sha').write_text(end + '\n', encoding='utf-8')
    report_strays(found)
    close('completed', 0, result_sha256=result_sha, **({'legacy_format': legacy} if legacy else {}))
    print(result)
    if role == 'builder':
        ask_maintainer(handoff, result, role, tree)
    if role == 'ui-designer' and handoff.is_file() and re.search(r'^mode:\s*review\b', handoff.read_text(encoding='utf-8', errors='replace'), re.M):
        print(review_record_line(result, tree))
    deliver_quietly(dispatch_file)
    queue_prune(d, attempt, agent_id)
    return 0


def ask_maintainer(handoff, result, role, tree):
    """The first output line stays the result path. A missing ticket cannot undo a recorded run."""
    import task_paths
    try:
        task = order.task_dir(Path(handoff).parent)
        if not task or not (task / 'handoff.md').is_file():
            return
        ticket = task / 'handoff.md'
        text = task_paths.read(ticket)
        if 'maintainer' not in text:
            return
        items = task_paths.bullets(text)
        reports = task_paths.build_reports([(role, result, results.key_value(result, role))])
        rows = task_paths.maintainer_rows(items, ticket, task_paths.tickets.parse(text) or {}, reports)
        for question in task_paths.unsettled(rows, task_paths.answers_of(items, str, []), tree):
            print(f'Ask now: {question["question"]} {question["evidence"]} ({question["version"]})')
    except (OSError, ValueError, task_paths.Fail) as e:
        say(f'cannot read maintainer questions: {e}')


def write_header(d, result, text):
    """Write the dispatch header over any header the role wrote, then the body, to result; returns the body."""
    lines = text.splitlines()
    skip = next((i for i, l in enumerate(lines) if l.strip()), 0)
    body = '\n'.join(lines[skip + 1:] if skip < len(lines) and results.HEADER.match(lines[skip].rstrip()) else lines)
    header = '<!-- role=%s level=%s model=%s effort=%s%s -->' % (
        d['role'], d['level'], d['model'], d['effort'], ' shared_with_builder=yes' if d.get('shared_with_builder') else '')
    result.write_text(header + '\n' + body + '\n', encoding='utf-8')
    return body


RERECORD_ROLES = ('builder', 'ui-designer', 'solo')  # the roles a factory resumes by SendMessage (T-0714, T-0972)


def rerecord(dispatch_file, validate=validate_result):
    """record --update (T-0714): after a recorded agent is resumed by SendMessage (a ui-designer changes-required review)
    and rewrites its report, re-add the header, validate, store the new result_sha256, and for a builder refresh end-sha
    so the verifier's Diff range ends at the fix. No new runs.jsonl line: it is the same run (main reprices its row,
    T-1296). 0 ok, 2 refused, 3 invalid."""
    try:
        d = json.loads(Path(dispatch_file).read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise Refuse(2, 'dispatch.py: cannot read dispatch file %s: %s' % (dispatch_file, e))
    missing = [k for k in RECORD_KEYS if not isinstance(d, dict) or k not in d]
    if missing:
        raise Refuse(2, 'dispatch.py: %s is not a dispatch file (missing %s)' % (dispatch_file, ', '.join(missing)))
    if d.get('role') not in RERECORD_ROLES:  # T-0972: a verifier or reviewer verdict rewritten by hand is not re-recorded as a fresh pass
        raise Refuse(2, 'dispatch.py: record --update re-records only a resumed %s, not a %s; record the result once, or prepare a new attempt'
                     % (', '.join(RERECORD_ROLES), d.get('role')))
    result, attempt_path = Path(d['result']), Path(d['attempt_file'])
    if result.parent != Path(d['artifacts_dir']) or attempt_path.parent != result.parent:
        raise Refuse(2, 'dispatch.py: result and attempt record must sit in the artifacts dir %s' % d['artifacts_dir'])
    try:
        attempt = json.loads(attempt_path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise Refuse(2, 'dispatch.py: cannot read attempt record %s: %s' % (attempt_path, e))
    if attempt.get('attempt_id') != d['attempt_id']:
        raise Refuse(2, 'dispatch.py: %s belongs to another attempt than %s' % (attempt_path, dispatch_file))
    if attempt.get('status') != 'completed':
        raise Refuse(2, 'dispatch.py: attempt %s is %s, not completed; record --update re-records a completed attempt, plain record closes a running one'
                     % (attempt_path.name, attempt.get('status')))
    text = result.read_text(encoding='utf-8', errors='replace') if result.is_file() else ''
    if not text.strip():
        raise Refuse(2, 'dispatch.py: no result file at %s to re-record' % result)
    write_header(d, result, text)
    reason = validate(d['role'], str(result))
    if reason is not None:
        say('%s result %s; see %s' % (d['role'], reason, result))
        return 3
    attempt.update(result_sha256=hashlib.sha256(result.read_bytes()).hexdigest(), rerecorded_at=run_lifecycle.now())
    run_lifecycle.write(attempt_path, attempt)
    if d['role'] == 'builder':
        end = build_end(d['tree'])
        if end:
            (owned_records(Path(d['handoff']).parent, d['tree'], 'end-sha', create=True) / 'end-sha').write_text(end + '\n', encoding='utf-8')
            print('end-sha %s' % end)
    print(result)
    return 0


def review_record_line(result, tree):
    """The repo-relative line a factory pastes into a ticket handoff after a ui-designer review (T-0686): an absolute
    path there trips a repo's personal-path gate."""
    top = git('rev-parse', '--show-toplevel', cwd=result.parent).stdout.strip()
    rel = os.path.relpath(os.path.realpath(result), os.path.realpath(top)) if top else str(result)
    verdict = results._key_body_value(results._lines(str(result)), 'Verdict')[1] or 'no verdict'
    sha = git('rev-parse', '--short', 'HEAD', cwd=tree).stdout.strip() or 'no HEAD'
    return '- Review record: %s (%s at %s)' % (rel, verdict, sha)


HELD_NOTE_RE = re.compile(r'^(unmet-dependency|deferred):\s*(.*)$')  # steps.HELD_NOTE_RE
REF_ARG_RE = re.compile(r'^#?(?:(step-\d+|ticket)#)?(\d+)$')


def settle_held(result, by, evidence, refs=()):
    """Append `## Settled by owner` to a held verifier result (T-0684): one `- <ref> <owner>: <evidence> at <sha7>` line
    per `deferred <by>` criterion (or the --ref subset), so steps.held_items and fanout.py land read them as pass with no
    second verifier. Refuses (Refuse rc 2, file unchanged) a result that is not a `fail` whose ## For the next attempt
    first line is `deferred:` naming --by, a missing or absolute evidence path, an evidence file with a ## Verdict
    (a review record) that is not pass or pass-with-notes, and evidence whose first line is a role header that
    results.validate refuses or, for a ui-designer record, that holds no ## Verdict (T-1187: a pass beside a blocking
    finding settles nothing). Headerless evidence keeps the Verdict rule alone. Returns the lines it added."""
    result = Path(result)
    if not result.is_file():
        raise Refuse(2, 'settle-held: no such verifier result: %s' % result)
    lines = results._lines(str(result))
    note = next((l.strip() for l in results._section_lines(lines, 'For the next attempt') if l.strip()), '')
    m = HELD_NOTE_RE.match(note)
    owners = [o.strip() for o in m.group(2).split(',')] if m else []
    if results.key_value(str(result), 'verifier') != 'fail' or not m or m.group(1) != 'deferred' or by not in owners:
        raise Refuse(2, 'settle-held: %s is not a held fail deferred to %s (its next-attempt line is %r); only a '
                        '`deferred: %s` hold is settled here, nothing written' % (result, by, note, by))
    default = result.parent.name if re.fullmatch(r'step-\d+', result.parent.name) else 'ticket'
    held = ['%s#%d' % (c['scope'] or default, c['k']) for c in results.criteria_states(str(result))
            if c['state'] == 'deferred' and c['who'] == by and c['k'] is not None]
    want = []
    for r in refs:
        rm = REF_ARG_RE.match(r.strip())
        ref = '%s#%s' % (rm.group(1) or default, rm.group(2)) if rm else r
        if ref not in held:
            raise Refuse(2, 'settle-held: %s is not a criterion deferred to %s in %s (held: %s); nothing written'
                         % (r, by, result, ', '.join(held) or 'none'))
        want.append(ref)
    want = want or held
    if not want:
        raise Refuse(2, 'settle-held: no criterion of %s is deferred to %s; nothing written' % (result, by))
    if os.path.isabs(evidence):
        raise Refuse(2, 'settle-held: --evidence must be repo-relative, got the absolute path %s; nothing written' % evidence)
    top = Path(git('rev-parse', '--show-toplevel', cwd=result.parent).stdout.strip() or '.')
    ev = top / evidence
    if not ev.is_file():
        raise Refuse(2, 'settle-held: no evidence file %s under %s; nothing written' % (evidence, top))
    ev_lines = results._lines(str(ev))
    head = results.HEADER.match(ev_lines[0].rstrip()) if ev_lines else None
    if head is not None:  # T-1187: role-identified evidence meets its role's contract, and a ui-designer review passes
        err = results.validate(str(ev))
        if err is not None:
            raise Refuse(2, 'settle-held: the %s record %s is not valid (%s); nothing written' % (head.group(1), evidence, err))
    has_verdict, verdict = results._key_body_value(ev_lines, 'Verdict')
    if head is not None and head.group(1) == 'ui-designer' and not has_verdict:
        raise Refuse(2, 'settle-held: the ui-designer record %s has no ## Verdict, so it is no passing review; nothing written'
                     % evidence)
    if has_verdict and verdict.lower() not in ('pass', 'pass-with-notes'):
        raise Refuse(2, 'settle-held: the review record %s has Verdict %r, not pass or pass-with-notes; nothing written'
                     % (evidence, verdict or 'none'))
    sha = git('rev-parse', '--short=7', 'HEAD', cwd=top).stdout.strip() or '0000000'
    done = {'%s#%d' % (sc, k) for sc, k, who in results.owner_settled(str(result)) if who == by}
    add = ['- %s %s: %s at %s' % (ref, by, evidence, sha) for ref in want if ref not in done]
    if not add:
        return []
    text = result.read_text(encoding='utf-8')
    body = text.splitlines()
    i = results._first_heading(body, 'Settled by owner')
    if i is None:
        text = text.rstrip('\n') + '\n\n## Settled by owner\n' + '\n'.join(add) + '\n'
    else:
        end = next((j for j in range(i + 1, len(body)) if body[j].startswith('## ')), len(body))
        while end > i + 1 and not body[end - 1].strip():
            end -= 1
        body[end:end] = add
        text = '\n'.join(body) + '\n'
    result.write_text(text, encoding='utf-8')
    return add


def delivery_path(d):
    return Path(d['artifacts_dir']) / (Path(d['result']).stem + '.delivery.json')


def unregistered_receiver(receiver, tree):
    """Warn at prepare when the notify receiver is not in the registry: the verdict would stay pending."""
    p = script('messages.py', 'list', '--receivers', cwd=tree)
    if p.returncode == 0 and not any(l.split('\t')[0] == receiver for l in p.stdout.splitlines()):
        say('verdict-delivery: receiver %s is not registered; register it (messages.py register --name %s --harness <h>) before the verdict is recorded' % (receiver, receiver))


def verdict_word(d, attempt):
    """pass or fail from a verifier or plan-reviewer report; completed for a role with no verdict; failed or invalid when no usable report
    or when a verifier pass is contradicted by its own Criteria."""
    code = attempt.get('exit_code')
    if code == 1:
        return 'failed'
    if code == 3:
        return 'invalid'
    if d['role'] == 'verifier':  # T-1228: record accepts a legacy-format result, so its pass is checked against its Criteria here
        return results.checked_verdict(d['result']) or 'completed'
    return results.key_value(d['result'], d['role']) or 'completed'


def deliver(dispatch_file, quiet=False):
    """Send the verdict message a dispatch asked for (--notify), once. Returns 0 sent or nothing asked, 4 pending, 5 attempt not yet recorded.

    State lives in <stem>.delivery.json: sending (intent written before the send), sent, or pending (a send failed). A retry
    finds an earlier send by the attempt id in the topic, so a crash between send and mark cannot send twice. The message
    carries the verdict word, the role, the attempt id and the result path only, never result text. Delivery is
    result-recorded then message-delivered; a parent handling it is not tracked here (T-0383)."""
    d = json.loads(Path(dispatch_file).read_text(encoding='utf-8'))
    receiver = d.get('notify')
    if not receiver:
        return 0
    path = delivery_path(d)
    attempt = read_attempt(d['attempt_file'])
    if attempt.get('status') == 'running':
        if Path(d['result']).is_file() and Path(d['result']).stat().st_size:
            say('verdict-delivery: UNRECORDED report %s exists but attempt %s is still running; run: python3 %s record %s'
                % (d['result'], attempt.get('name'), HERE / 'dispatch.py', dispatch_file))
        else:
            say('verdict-delivery: attempt %s is still running; nothing to deliver yet' % attempt.get('name'))
        return 5
    state = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    word = verdict_word(d, attempt)
    if state.get('state') == 'sent' and not (state.get('verdict') == 'invalid' and word != 'invalid'):  # T-1252: a corrected report is news
        if not quiet:
            say('verdict-delivery: already sent to %s (%s); nothing resent' % (receiver, state.get('message')))
        return 0
    aid = d['attempt_id']
    topic = 'verdict %s-%s %s attempt %s' % (d['role'], d['level'], word, aid)
    state = dict(attempt_id=aid, receiver=receiver, re=d.get('notify_re') or '', topic=topic, state='sending', verdict=word)
    run_lifecycle.write(path, state)
    tree = d['tree']
    found = script('messages.py', 'list', '--receiver', receiver, cwd=tree)
    prior = [l.split('\t')[2] for l in found.stdout.splitlines() if len(l.split('\t')) > 4 and ' %s attempt %s' % (word, aid) in l.split('\t')[4]] if found.returncode == 0 else []
    if prior:
        sent, how = prior[0], 'found'
    else:
        body = '\n'.join(['role: %s-%s' % (d['role'], d['level']), 'attempt: ' + aid, 'verdict: ' + word, 'result: ' + d['result'],
                          'handoff: ' + d['handoff'], 'This is a receipt: no reply is requested.'])
        args = ['send', '--receiver', receiver, '--topic', topic, '--follow-up', 'false']
        if d.get('notify_re'):
            args += ['--re', d['notify_re']]
        p = script('messages.py', *args, body, cwd=tree)
        if p.returncode != 0:
            state.update(state='pending', error=(p.stderr.strip() or p.stdout.strip())[:300])
            run_lifecycle.write(path, state)
            say('verdict-delivery: PENDING for %s (%s); once fixed run: python3 %s deliver %s' % (receiver, state['error'], HERE / 'dispatch.py', dispatch_file))
            return 4
        sent, how = os.path.basename(p.stdout.strip())[:-3], 'sent'
    st = script('messages.py', 'status', '--receiver', receiver, cwd=tree)
    poller = next((l.split(': ', 1)[1] for l in st.stdout.splitlines() if l.startswith('status: ')), 'unknown')
    state.update(state='sent', message=sent, poller=poller, sent_at=run_lifecycle.now())
    state.pop('error', None)
    run_lifecycle.write(path, state)
    say('verdict-delivery: %s %s to %s as %s' % (word, how, receiver, sent))
    if poller != 'listening':
        say('verdict-delivery: %s has no listening poller (status %s); the message waits in new/%s until something reads it. '
            'Watch new/%s from the factory with a Monitor, or run: python3 %s wait --receiver %s'
            % (receiver, poller, receiver, receiver, HERE / 'messages.py', receiver))
    return 0


def deliver_quietly(dispatch_file):
    """deliver() for record: a delivery fault never changes the record's own exit code."""
    try:
        deliver(dispatch_file)
    except Exception as e:  # the pending file or the stderr line is the signal
        say('verdict-delivery: FAILED (%s); once fixed run: python3 %s deliver %s' % (e, HERE / 'dispatch.py', dispatch_file))


def solo_dispatch(path):
    """The dict of a solo_run.py dispatch file (role solo, an attempt_id, no attempt_file), else None."""
    try:
        d = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    ok = isinstance(d, dict) and d.get('role') == 'solo' and d.get('attempt_id') and d.get('artifacts_dir') and 'attempt_file' not in d
    return d if ok else None


def host_report_copy(result, agent_id=None):
    """T-0740: the worktree copy of a solo's report, written at the same path under its host worktree because the host
    sandbox refuses the primary path: .claude/worktrees/agent-<agent_id> first, else the one other git worktree that
    holds a non-empty copy; None when there is none or more than one."""
    p = subprocess.run(['git', '-C', str(result.parent), 'worktree', 'list', '--porcelain'], capture_output=True, text=True)
    trees = [Path(ln[len('worktree '):]).resolve() for ln in p.stdout.splitlines() if ln.startswith('worktree ')] if p.returncode == 0 else []
    if not trees:
        return None
    try:
        rel = result.resolve().relative_to(trees[0])  # git lists the main checkout first
    except ValueError:
        return None
    def full(f):
        return f.is_file() and f.read_text(encoding='utf-8', errors='replace').strip()
    if agent_id and full(trees[0] / '.claude' / 'worktrees' / ('agent-%s' % agent_id) / rel):
        return trees[0] / '.claude' / 'worktrees' / ('agent-%s' % agent_id) / rel
    hits = [w / rel for w in trees[1:] if full(w / rel)]
    return hits[0] if len(hits) == 1 else None


def rebind_solo_host(sd, agent_id):
    """T-0763: once a prep solo's agent id is known, rebind its provisional host record <name>.lane.json to the tree the
    host made, .claude/worktrees/agent-<agent_id> on its branch (fanout.rebind_host_record, as fanout land does), so
    wtroot.owner_tree finds that tree by name; nothing when the tree is not a listed worktree or no such record exists."""
    name, leaf = sd.get('name') or Path(sd.get('result') or '').stem, 'agent-%s' % agent_id
    top = wtroot.main_top(sd['artifacts_dir']) if agent_id and name and name != leaf else None
    if not top:
        return
    import fanout
    wt = os.path.realpath(os.path.join(top, '.claude', 'worktrees', leaf))
    branch = next((br for p, br in worktrees(top) if os.path.realpath(p) == wt), None)
    if branch is None or not fanout.host_record_path(Path(top), name).is_file():
        return
    got = fanout.rebind_host_record(Path(top), name, leaf, branch or 'worktree-' + leaf, sd.get('ticket'))
    if got:
        print(got)


def remove_solo_scratch(sd):
    """T-1318: remove the scratch folder a solo_run.py dispatch record names, under the scratch root of the tree the solo
    built in (its tree, else the task folder, as solo_run.py picked it); a record without one removes nothing."""
    if sd.get('scratch'):
        remove_scratch(sd.get('tree') or os.path.dirname(sd['handoff']), sd['scratch'])


def solo_dispatch_to_owner(dispatch_file, sd):
    """T-0786: copy a solo's dispatch record (and its attempt file, when one exists) into the records dir of the tree that
    owns the ticket's records (owned_records, T-0750), the twin rebind_solo_host bound, so it sits beside the report and
    verifier results there; the original stays, as record and advance go on reading it. Nothing when main owns them."""
    src = Path(dispatch_file).resolve()
    task = Path(sd['handoff']).parent if sd.get('handoff') else order.task_dir(sd['artifacts_dir'])
    if task is None or not Path(task).is_dir():
        return
    dst = owned_records(task, create=True)
    if dst.resolve() == src.parent:
        return
    for f in (src, src.with_name(src.name[:-len('.dispatch.json')] + '.attempt.json')):
        if f.is_file():
            shutil.copyfile(str(f), str(dst / f.name))
            print('solo dispatch: %s' % (dst / f.name))


def solo_report_file(sd, transcript=None, no_result=False, agent_id=None):
    """The report of a recorded solo whose dispatch names a result (T-0682): the file when it holds text, else its host
    worktree copy (host_report_copy, T-0740) copied there, else the transcript's final message written there (a lone
    `solo ...` pointer line is no report). Prints the path and returns 0; with none, returns 2 and changes nothing, so
    the row stays unpriced and the live marker stays, or 1 with no_result (T-0719), which the caller closes failed and
    clears the marker."""
    result = Path(sd['result'])
    if result.is_file() and result.read_text(encoding='utf-8', errors='replace').strip():
        print('solo report: %s' % result)
        return 0
    copy = host_report_copy(result, agent_id)
    if copy is not None:
        result.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(str(copy), str(result))
        print('solo report: %s (from the host worktree copy %s)' % (result, copy))
        return 0
    fin = cost_estimate.transcript_final(transcript) if transcript else None
    text = fin[0].strip() if fin and fin[1] != 'max_tokens' else ''
    if text and not ('\n' not in text and text.split()[0] == 'solo'):
        result.write_text(text + '\n', encoding='utf-8')
        print('solo report: %s (from the transcript\'s final message)' % result)
        return 0
    if no_result:
        print('dispatch.py: no solo report at %s; closed failed (--no-result)' % result, file=sys.stderr)
        return 1
    print('dispatch.py: no solo report at %s and no transcript final message to take; the row and live marker are unchanged: '
          'record again once the solo writes it, or pass --transcript or --no-result' % result, file=sys.stderr)
    return 2


ADVANCE_ROLE = {'build': 'builder', 'rebuild': 'builder', 'verify': 'verifier', 'reverify': 'verifier'}


def previous_attempt(steps, step_dir, handoff):
    """Before advance prepares a rebuild after a verifier fail: append that verifier's ## For the next attempt to the step
    handoff under ## Previous attempt (/chain 4.4), made when missing, earlier lines kept. Any other rebuild (no Status,
    an applied amend) has no newer verifier and adds nothing. After a changes-required pre-verify review (T-0732) it appends
    that review's ## Findings instead."""
    rd = steps.records_of(step_dir)
    v, b = order.newest(rd, 'verifier'), order.newest(rd, 'builder')
    heading = 'For the next attempt'
    import roots
    state = roots.state_of(os.path.abspath(step_dir))  # None for a legacy step dir outside any .sdlc
    pre = tickets.pre_verify(state) if state is not None else None  # T-0732: a changes-required pre-verify review
    r = order.newest(rd, pre[0]) if pre and b is not None else None
    if (r is not None and order.counts_after(r, b) and (v is None or not order.counts_after(v, r))
            and results._key_body_value(results._lines(r), 'Verdict')[1].strip().lower() == 'changes-required'):
        v, heading = r, 'Findings'
    elif v is None or b is None or not order.counts_after(v, b) or steps.verdict_or_none(v) != 'fail':
        return
    notes = [l for l in (steps.section(v, heading) or []) if l.strip()]
    if not notes:
        return
    lines = handoff.read_text(encoding='utf-8').splitlines()
    at = next((i for i, l in enumerate(lines) if l.rstrip() == '## Previous attempt'), None)
    if at is None:
        lines += ([''] if lines and lines[-1].strip() else []) + ['## Previous attempt']
        end = len(lines)
    else:
        end = next((i for i in range(at + 1, len(lines)) if lines[i].startswith('## ')), len(lines))
        while end > at + 1 and not lines[end - 1].strip():
            end -= 1
    lines[end:end] = ['From %s:' % os.path.basename(v)] + notes
    handoff.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('previous attempt: %s' % handoff)


def hits_fingerprint(tree, hits):
    """T-0788: a sha256 over the content of the pre_verify_paths hits in tree (a deleted path counts as absent), so a later
    advance can tell whether the paths a passing review covered have changed since."""
    import hashlib
    top = git('rev-parse', '--show-toplevel', cwd=tree).stdout.strip() or tree
    h = hashlib.sha256()
    for x in sorted(hits):
        p = Path(top, x)
        h.update(x.encode() + b'\0' + (hashlib.sha256(p.read_bytes()).digest() if p.is_file() else b'-') + b'\0')
    return h.hexdigest()


def reviewed_fingerprint(records, fingerprint):
    """T-0788: True when a pre-verify review dispatch in the records dir passed (pass or pass-with-notes) over hits with
    this fingerprint, so a solo fix outside pre_verify_paths since that review needs no second one."""
    for f in Path(records).glob('*.dispatch.json'):
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
            if d.get('pre_verify_hash') == fingerprint and Path(d['result']).is_file() and \
                    results._key_body_value(results._lines(d['result']), 'Verdict')[1].strip().lower() in ('pass', 'pass-with-notes'):
                return True
        except (OSError, ValueError, KeyError):
            continue
    return False


def pre_verify_review(role, level, handoff, hits, base, tree='', of=None, agent_id=None, fingerprint=None):
    """T-0732 (#61): write the generated review handoff pre-verify.md beside handoff (so the review records with the build's)
    with `mode: review`, the touched paths and the diff, prepare the declared review role on it, and when of (a solo dispatch
    file) is given store it, and the solo's agent id, in the review's dispatch file as pre_verify_of and pre_verify_agent,
    so advance on the review routes back to that solo; a fingerprint (hits_fingerprint) is stored as pre_verify_hash
    (T-0788). Returns the dispatch dict."""
    review = Path(handoff).with_name('pre-verify.md')
    review.write_text('# Pre-verify review\n\nGenerated by dispatch.py advance from the pre_verify_role and pre_verify_paths '
                      'lines of %s (T-0732): this project requires a %s review before the verifier.\n\nmode: review\n\n'
                      '## Question\nReview the change for %s against the project\'s design system. Diff: git diff %s, plus '
                      'uncommitted and untracked files. Paths under pre_verify_paths it touches:\n%s\n'
                      % (roots.place(roots.state_of(os.path.abspath(handoff))), role, handoff, base or 'HEAD', '\n'.join('- ' + h for h in hits)),
                      encoding='utf-8')
    out = prepare(role, level, str(review), tree=tree)
    if of is not None:
        extra = dict(pre_verify_of=str(of), pre_verify_agent=agent_id, pre_verify_hash=fingerprint)
        out.update(extra)
        f = Path(out['dispatch_file'])
        f.write_text(json.dumps(dict(json.loads(f.read_text(encoding='utf-8')), **extra), indent=2) + '\n', encoding='utf-8')
    return out


def advance(dispatch_file, rec, agent_id=None):
    """One call per role completion (T-0645): rec() records the dispatch and returns its exit code; a non-zero record stops
    here with that code. Then a pruned role leaves the queue the way prune --done does and prints its TaskStop line, and
    steps.py next on the dispatch's step dir picks the next role: a builder or verifier action is prepared and its
    dispatch JSON printed, any other action prints `stop: <action> <reason>`. Outside a step dir a ticket-level completion
    moves the ticket on (T-0688): see advance_ticket. A completed attempt that rec() only repriced (T-1296) moves nothing on."""
    try:
        done = read_attempt(json.loads(Path(dispatch_file).read_text(encoding='utf-8'))['attempt_file']).get('status') == 'completed'
    except (OSError, ValueError, KeyError, TypeError, AttributeError, Refuse):
        done = False
    rc = rec()
    if rc != 0 or done:
        return rc
    d = json.loads(Path(dispatch_file).read_text(encoding='utf-8'))
    if solo_dispatch(dispatch_file):
        return advance_solo(d, agent_id or d.get('agent_id'), dispatch_file)
    attempt = read_attempt(d['attempt_file'])
    name, root = attempt.get('agent_name') or d.get('name'), attempt.get('project') or d['tree']
    if name and prune_done(root, name):
        print('TaskStop task_id=' + name)
        lane_line = prune_lane(root, name)
        if lane_line:
            print(lane_line)
    handoff = Path(d['handoff'])
    if not re.fullmatch(r'step-\d+', handoff.parent.name):
        return advance_ticket(d, attempt)
    handoff = handoff.with_name('handoff.md')  # T-0732: a pre-verify review dispatch routes on its step's handoff
    import steps
    try:
        action, level, reason, _ = steps.next_action(handoff.parent)
    except steps.Fail as e:
        print(e, file=sys.stderr)
        return 1
    role = ADVANCE_ROLE.get(action)
    if action == 'review' and level is not None:  # T-0732: the review role .sdlc/config declares
        import roots
        state = roots.state_of(os.path.abspath(handoff.parent))
        role = (tickets.pre_verify(state) or (None,))[0] if state is not None else None
    if role is None or level is None:
        print('stop: %s %s' % (action, reason))
        return 0
    if action == 'rebuild':
        previous_attempt(steps, handoff.parent, handoff)
    os.environ.setdefault('SDLC_ROUTING_REASON', 'dispatch.py advance: steps.py next %s L%d: %s' % (action, level, reason))
    top = git('rev-parse', '--show-toplevel', cwd=handoff.parent).stdout.strip()
    tree = d['tree'] if top and os.path.realpath(d['tree']) != os.path.realpath(top) else ''
    if action == 'review':
        base = steps.base_sha(tree or top, handoff.parent)
        hits = steps.pre_verify_hits(handoff.parent, tree or top, base)
        out = pre_verify_review(role, 'L%d' % level, handoff, hits[2] if hits else [], base, tree=tree)
    else:
        out = prepare(role, 'L%d' % level, str(handoff), tree=tree)
    print(json.dumps(out, indent=2))
    return 0


def close_line(task_dir):
    return 'next: close %s (python3 %s close %s)' % (task_dir, HERE / 'tickets.py', task_dir)


def failing_verifier_level(task):
    """T-0718: the level (L2, L3) of the ticket's newest verifier result when its verdict is fail, else ''. A reverify after
    a solo rebuild keeps that level, so work routed to L3 on purpose is not dropped to the ticket default."""
    newest = order.newest(task, 'verifier')
    m = order.RESULT.match(os.path.basename(newest)) if newest else None
    if m is None or results.key_value(newest, 'verifier') != 'fail':
        return ''
    return 'L' + m.group(2)


def solo_lane_tree(d, top, agent_id=None):
    """T-0747: the worktree a prep solo built in, settled when advance runs because the host names it: the listed
    .claude/worktrees/agent-<agent id> first, else the worktree on branch worktree-<name> or worktree-agent-<id>, else the
    dispatch file's recorded tree when it is a listed worktree; '' when none is (the verifier then prepares in main)."""
    listed = [(os.path.realpath(p), br) for p, br in worktrees(top)]
    paths = {p for p, _ in listed}
    first = os.path.realpath(os.path.join(top, '.claude', 'worktrees', 'agent-%s' % agent_id)) if agent_id else ''
    if first in paths:
        return first
    branches = {'worktree-%s' % d['name']} if d.get('name') else set()
    if agent_id:
        branches.add('worktree-agent-%s' % agent_id)
    for p, br in listed:
        if br in branches:
            return p
    recorded = os.path.realpath(d['tree']) if d.get('tree') else ''
    return recorded if recorded in paths else ''


def solo_blocked(d):
    """T-0760: the first line of a recorded solo's report when it reports `blocked` (`blocked: <question>`, optionally behind
    the `solo` of its pointer line), else ''. A blocked solo has no finished work to verify or close."""
    try:
        text = Path(d['result']).read_text(encoding='utf-8', errors='replace') if d.get('result') else ''
    except OSError:
        return ''
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), '')
    return first if re.match(r'(?:solo\s+)?blocked\b', first, re.I) else ''


def solo_already_fixed(d):
    """T-0810: the first line of a recorded solo's report when it reports `already fixed: <evidence>` (optionally behind the
    `solo` of its pointer line), else ''. The solo changed nothing, so there is nothing for a verifier to check."""
    try:
        text = Path(d['result']).read_text(encoding='utf-8', errors='replace') if d.get('result') else ''
    except OSError:
        return ''
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), '')
    return first if re.match(r'(?:solo\s+)?already[ -]fixed\b', first, re.I) else ''


def advance_solo(d, agent_id=None, dispatch_file=None, reviewed=False):
    """A recorded solo (T-0688): an L2 or L3 solo carries a `verifier` command, so prepare the ticket verifier at the
    steps.ticket_verifier level against the solo's tree and print its dispatch JSON; an L1 solo prints the close line, unless its report holds a `not run (host sandbox)` criterion: then it prepares an L1
    verifier to run it (T-0779). A prep solo's tree is its host worktree (solo_lane_tree): the brief's Tree and Handoff name it, while the level
    comes from the main checkout's handoff, which the solo under verification cannot edit (T-0747). A solo whose report
    says blocked prepares no verifier and prints `stop: blocked <report>` (T-0760); one whose report says `already fixed: <evidence>`
    prepares none and prints the close line with that evidence as the --reason (T-0810). With a pre_verify_role in .sdlc/config
    and a solo diff (from its base_sha) touching pre_verify_paths, it prepares that review first (pre_verify_review) and the
    verifier only once the review passes (advance_ticket calls back with reviewed=True; T-0732). After a verifier fail the
    review runs again only when the pre_verify_paths content differs from what the last passing review saw (T-0788)."""
    blocked = solo_blocked(d)
    if blocked:
        print('stop: blocked %s: %s; answer or fix what it names, then rerun the solo' % (d['result'], blocked))
        return 0
    handoff = Path(d['handoff'])
    fixed = solo_already_fixed(d)
    if fixed:  # T-0810: nothing was changed, so no verifier; the factory closes the ticket with the solo's evidence as the reason
        print('%s --reason %s)' % (close_line(handoff.parent)[:-1], json.dumps(re.sub(r'^(?:solo\s+)?', '', fixed, flags=re.I))))
        return 0
    unrun = not d.get('verifier') and results.host_unrun(d.get('result'))  # T-0779: a criterion the host sandbox blocked
    if not d.get('verifier') and not unrun:
        print(close_line(handoff.parent))
        return 0
    import steps
    top = git('rev-parse', '--show-toplevel', cwd=handoff.parent).stdout.strip()
    tree = solo_lane_tree(d, top, agent_id) if top else d.get('tree') or ''
    if tree and top and os.path.realpath(tree) == os.path.realpath(top):
        tree = ''
    level, reason = steps.ticket_verifier(handoff.read_text(encoding='utf-8'))
    if unrun:
        level, reason = 'L1', 'the solo report holds a criterion not run (host sandbox)'
    lane = Path(tree, os.path.relpath(os.path.realpath(handoff), os.path.realpath(top))) if tree and top else None
    failed = failing_verifier_level(handoff.parent) or (failing_verifier_level(lane.parent) if lane is not None and lane.parent.is_dir() else '')
    if failed:
        level, reason = failed, 'the newest ticket verifier failed at %s' % failed
    os.environ.setdefault('SDLC_ROUTING_REASON', 'dispatch.py advance: solo %s done; ticket verifier %s: %s' % (d.get('tier') or d.get('level'), level, reason))
    sender = handoff
    if lane is not None and lane.is_file():
        handoff = lane
    if not reviewed and not unrun and dispatch_file is not None:
        try:
            pre = steps.pre_verify_hits(handoff.parent, tree or top or str(handoff.parent), d.get('base_sha'))
        except (tickets.Fail, ValueError) as e:
            print('stop: pre_verify %s' % e)
            return 0
        if pre is not None:
            fp = hits_fingerprint(tree or top or str(handoff.parent), pre[2])
            if not reviewed_fingerprint(Path(dispatch_file).parent, fp):  # T-0788: a passing review still covers unchanged paths
                print(json.dumps(pre_verify_review(pre[0], pre[1], handoff, pre[2], d.get('base_sha'), tree=tree, of=dispatch_file,
                                                   agent_id=agent_id, fingerprint=fp), indent=2))
                return 0
    model = d.get('model') if d.get('model') in ('sonnet', 'opus', 'fable', 'haiku') else ''
    print(json.dumps(prepare('verifier', level, str(handoff), solo=model, tree=tree, sender=sender), indent=2))
    return 0


def advance_ticket(d, attempt):
    """A recorded role whose handoff is outside a step-<n>/ dir (T-0688): a ticket verifier pass prints the close line,
    a fail prints stop: fail; a ui-designer review prints its verdict; any other role keeps the next: <hint> line."""
    task, result = Path(d['handoff']).parent, d['result']
    word = verdict_word(d, attempt)

    def solo_address():
        solo = solo_dispatch(d['pre_verify_of']) if d.get('pre_verify_of') else newest_solo_dispatch([task])
        if not solo or solo.get('name'):
            return 'by name'
        return 'by id ' + solo['agent_id'] if solo.get('agent_id') else 'once its agent id is known'

    if d['role'] == 'verifier' and word == 'pass':
        print(close_line(task))
    elif d['role'] == 'verifier' and word == 'fail':
        print('stop: fail %s; send its ## For the next attempt to the solo %s, then advance the solo\'s dispatch again' % (result, solo_address()))
    elif d['role'] == 'ui-designer' and word == 'review' and d.get('pre_verify_of'):  # T-0732: a solo's pre-verify review
        verdict = results._key_body_value(results._lines(result), 'Verdict')[1].lower()
        if verdict in ('pass', 'pass-with-notes'):
            of = d['pre_verify_of']
            return advance_solo(json.loads(Path(of).read_text(encoding='utf-8')), d.get('pre_verify_agent'), of, reviewed=True)
        print('stop: changes-required %s; send its findings to the solo %s, then advance the solo\'s dispatch again '
              '(%s)' % (result, solo_address(), d['pre_verify_of']))
    elif d['role'] == 'ui-designer' and word == 'review':
        verdict = results._key_body_value(results._lines(result), 'Verdict')[1].lower()
        print('next: %s %s' % (verdict, result) if verdict in ('pass', 'pass-with-notes') else
              'stop: changes-required %s; send its findings to the builder by name, then run dispatch.py record --update '
              '<builder dispatch> once it reports the fix' % result)
    else:
        print('next: %s is not a step dir; read %s and pick the next role' % (task, result))
    return 0


STDIN_WAIT_S = 1.0  # T-0774: how long record waits for a piped stdin to show data or EOF before treating it as empty
STDIN_STREAM_S = 10.0  # once data flows, the longest pause between chunks before record stops reading and warns


def read_stdin(wait=STDIN_WAIT_S):
    """The text piped on stdin, never blocking: a tty, a closed stdin, or a pipe that shows neither data nor EOF within
    `wait` seconds (an open pipe a non-interactive tool call never closes, T-0774) reads as empty. After the first bytes
    each further chunk gets STDIN_STREAM_S, so a slow writer is read whole; a writer that stays open past that still
    ends the read, with a stderr warning that the text may be cut short."""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return ''
        fd = sys.stdin.fileno()
    except (OSError, ValueError):
        return ''
    import select
    chunks, timeout = [], wait
    while True:
        try:
            if not select.select([fd], [], [], timeout)[0]:
                if chunks:
                    print(f'dispatch.py: warning: stdin still open after {timeout:g}s with no more data; read '
                          f'{sum(map(len, chunks))} bytes, which may be cut short', file=sys.stderr)
                break
            data = os.read(fd, 65536)
        except (OSError, ValueError):  # no select on this stream (Windows pipes), or the descriptor went away
            try:
                return sys.stdin.read()
            except (OSError, ValueError):
                break
        if not data:
            break
        chunks.append(data)
        timeout = STDIN_STREAM_S
    return b''.join(chunks).decode('utf-8', errors='replace')


def lane_brief(target, goal, solo):
    """Print-ready Agent fields for a ticketless check. No attempt, handoff or result file."""
    import lane_closing
    import lane_shared as lanes
    import steps

    if not goal.strip():
        raise ValueError('describe the change with --goal')
    ctx = lanes.Ctx()
    lane, refusal = lanes.find(ctx, lanes.discover(ctx), target)
    if refusal or not lane['owner'] or not lane['exists']:
        raise ValueError(f'no open plugin lane {target}; choose a lane from lanes.py list')
    if any(lanes.LOCAL_ID.fullmatch(str(t)) for t in lane['tickets']):
        raise ValueError(f'{target} has a ticket; use dispatch.py prepare verifier with its handoff')
    tree, review = lane['path'], lane['head']
    status = lanes.git(tree, '--no-optional-locks', 'status', '--porcelain', '--untracked-files=all', '--ignore-submodules=none')
    if status.returncode:
        raise ValueError(f'cannot check {tree}; run git status there: {lanes.err(status)}')
    if status.stdout:
        raise ValueError(f'{target} has uncommitted work; commit it in {tree} and rerun lane-brief')
    moved = lane_closing.identity_block(ctx, lane, review)
    if moved:
        raise ValueError(f'{target}: {moved[1]}; check lanes.py list and retry')
    # Match finish --no-ticket, including an integration target and merges since open.
    base = lanes.out(ctx.top, 'merge-base', f"refs/heads/{lane['into']}", review)
    if not base:
        raise ValueError(f"cannot find a merge base; check the local target branch {lane['into']}")
    hits = steps.declared_hits(tree, tickets.hash_bound_globs(Path(ctx.top) / '.sdlc'), base, review)
    if not hits:
        raise ValueError(f'no hash_bound: path changed; run lanes.py finish {shlex.quote(target)} --no-ticket')

    # A pipeline verifier requires a dispatch record. Explore is a fresh read-only Agent.
    model, _ = claude_roles.table(PLUGIN)['verifier']['L2']
    prompt = (f'Independently check this lane against its goal. Read only. Never edit files or change git state.\n'
              f'Tree: {tree}\nGoal: {goal}\nChanged hash_bound: paths: {json.dumps(hits, ensure_ascii=False)}\n'
              f'Base sha: {base}\nReview sha: {review}\n'
              'In Tree, inspect the diff from Base sha to Review sha and run relevant read-only checks. '
              'Fail if you cannot verify the goal or Tree no longer matches Review sha. '
              'Return your verdict in the final message. Start with ## Verdict on its own line, '
              'then pass or fail on the next line, then ## Evidence and the checks and results.')
    return dict(subagent_type='Explore', name='lane-check-' + review[:12], description='Check lane ' + lane['lane'],
                model=verifier_family(agent_alias(model), solo), prompt=prompt,
                run_in_background=os.environ.get('SDLC_HEADLESS') != '1',
                tree=tree, base_sha=base, review_sha=review)


def main(argv):
    ap = argparse.ArgumentParser(prog='dispatch.py', description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd')
    sub.required = True
    ask = sub.add_parser('builder-questions', help='show the maintainer questions after run.sh records a build')
    for key in ('handoff', 'result', 'tree'):
        ask.add_argument(key)
    brief = sub.add_parser('lane-brief', help='print a read-only checker brief for a committed lane without a ticket')
    brief.add_argument('lane')
    brief.add_argument('--goal', required=True)
    brief.add_argument('--solo-model', default='', choices=AGENT_ALIASES, help='model that built the lane, to choose another family')
    p = sub.add_parser('prepare', help='run the pre-launch gates and print the dispatch JSON')
    p.add_argument('--dry-run', action='store_true', help='print the JSON; write no record, take no lock')
    p.add_argument('--solo-model', default='', choices=('', 'sonnet', 'opus', 'fable', 'haiku'),
                   help="the solo ticket's model when its runs.jsonl record is not in this tree (a sub-agent lane worktree): the verifier family rule reads it")
    p.add_argument('--approved', metavar='"WHO: WHY"',
                   help='the person\'s approval of a planner run past the replan cap (T-0553) or a role on a ticket past its time budget (T-0555); '
                        'wins over SDLC_REPLAN_APPROVED and SDLC_TIME_APPROVED, recorded in skips.md')
    p.add_argument('--routing-reason', help='why this role and level; wins over SDLC_ROUTING_REASON (a command that starts with VAR=... misses a Bash(python3:*) allowlist)')
    pg = p.add_mutually_exclusive_group()
    pg.add_argument('--prune', dest='prune', action='store_true', default=None, help='queue this agent for pruning after a recorded result (the default for a one-shot role)')
    pg.add_argument('--no-prune', dest='prune', action='store_false', help='never queue this agent for pruning')
    p.add_argument('--notify', default='', metavar='RECEIVER', help='mailbox receiver that gets the verdict message when record closes the attempt (T-0383)')
    p.add_argument('--notify-re', default='', metavar='ID', help='with --notify: the message id the verdict answers')
    p.add_argument('--tree', default='', metavar='PATH',
                   help='the lane worktree a build runs in when its handoff lives in the primary checkout: Tree, the tmp prefix, and the Base sha follow it; '
                        'it must be a worktree of this repository, else exit 2 (T-0413)')
    for key in ('role', 'level', 'handoff'):
        p.add_argument(key)
    for r in (sub.add_parser('record', help='validate and record a dispatched role, and close its attempt'),
              sub.add_parser('advance', help='record, drop the pruned role from the queue, run steps.py next, and prepare the next role (T-0645)')):
        r.add_argument('dispatch', help='the <stem>.dispatch.json prepare wrote')
        r.add_argument('--agent-id', help='the sub-agent id the Agent tool returned')
        r.add_argument('--tokens', type=int, help='subagent_tokens from the completion notice')
        r.add_argument('--tool-uses', type=int, help='tool_uses from the completion notice')
        r.add_argument('--transcript', help='the sub-agent transcript (jsonl); its usage (input, output, cache read and write) prices the run (default with --agent-id: found under ~/.claude/projects)')
        r.add_argument('--duration-ms', type=int, help='duration_ms from the completion notice')
        r.add_argument('--no-result', action='store_true', help='close the attempt failed when no result file, stdin, or transcript result exists (default: exit 2 and leave it running)')
        if r.prog.endswith('record'):
            r.add_argument('--update', action='store_true',
                           help='re-record a completed attempt whose agent was resumed and rewrote its report: re-add the header, refresh end-sha (T-0714)')
    dl = sub.add_parser('deliver', help='send (or confirm sent) the verdict message a dispatch asked for with --notify; idempotent')
    dl.add_argument('dispatch', help='the <stem>.dispatch.json prepare wrote')
    sub.add_parser('ui-mode', help='print the mode, report path and reason of the ui-designer run whose tool call is on stdin (T-1301)')
    sd = sub.add_parser('started', help='store the spawned sub-agent id in the running attempt, so status can show its last activity')
    sd.add_argument('--agent-id', required=True, help='the sub-agent id the Agent tool returned')
    sd.add_argument('dispatch', help='the <stem>.dispatch.json prepare wrote')
    st = sub.add_parser('status', help='print each attempt in a handoff dir: running, completed, failed, orphaned, or interrupted')
    st.add_argument('directory')
    st.add_argument('--orphans', action='store_true', help='print only orphaned attempts')
    wt = sub.add_parser('wait', help='block until the result file is non-empty or the attempt leaves running, then print its status line')
    wt.add_argument('dispatch', help='the <stem>.dispatch.json prepare wrote')
    wt.add_argument('--timeout', type=float, metavar='S', help='give up after S seconds with exit 1 (default: wait until it lands)')
    rc_ = sub.add_parser('recover', help='mark orphaned attempts interrupted')
    rc_.add_argument('directory', nargs='?', help='the handoff dir to recover')
    rc_.add_argument('--root', metavar='DIR', help='instead of a handoff dir: sweep every attempt under DIR/.sdlc (run once after a host or session restart)')
    rc_.add_argument('--open', action='store_true', help='with --root: leave ticket folders whose status is done or dropped untouched (the driver\'s form)')
    rs = sub.add_parser('resume', help='print the resume ladder for an orphaned attempt')
    rs.add_argument('name', help='the attempt stem, Agent name or unnamed solo id')
    rs.add_argument('--limit', action='store_true', help='mark a running attempt stopped by a spend or session limit limit-stopped and write its .limit marker (T-0537)')
    rs.add_argument('--root', default='.', help='where to search for attempt records')
    pr = sub.add_parser('prune', description=PRUNE_HELP, help='list the finished sub-agents to stop, with the stop call for each')
    pr.add_argument('--root', default='.', help='the project root holding .sdlc/runtime/prune.json')
    pg2 = pr.add_mutually_exclusive_group()
    pg2.add_argument('--done', metavar='NAME', help='remove NAME from the queue once it is stopped')
    pg2.add_argument('--add', metavar='NAME', help='queue NAME (a landed builder or solo)')
    pg2.add_argument('--all', action='store_true', help='list every eligible entry, including those beyond 20')
    pg2.add_argument('--forget-stale', action='store_true', help='drop the entries another session queued (T-0601)')
    pr.add_argument('--role', default='', help='with --add: the agent role')
    pr.add_argument('--level', default='', help='with --add: the agent level')
    sh_ = sub.add_parser('settle-held', help='record that the owner of a `deferred:` held criterion settled it with evidence (T-0684)')
    sh_.add_argument('result', help='the verifier result holding the criteria (Verdict fail, `deferred: <owner>` note)')
    sh_.add_argument('--by', required=True, metavar='OWNER', help='the owner the criteria are deferred to, e.g. factory')
    sh_.add_argument('--evidence', required=True, metavar='PATH', help='repo-relative evidence file; a review record needs Verdict pass or pass-with-notes')
    sh_.add_argument('--ref', action='append', default=[], metavar='REF', help='settle only this held ref (ticket#3, step-1#2, #3); repeatable; default every ref deferred to --by')
    st = sub.add_parser('selftest', help='run the regression cases in temp repos')
    st.add_argument('--shard', metavar='I/N', help='run shard I of N of the cases (check.sh pool jobs, T-0860)')
    st.add_argument('--list', action='store_true', help='print the case names (of the shard) and run nothing')
    args = ap.parse_args(argv)
    if args.cmd == 'selftest':
        try:
            shards.parse_spec(args.shard) if args.shard else None
        except ValueError as e:
            print('dispatch.py: %s' % e, file=sys.stderr)
            return 2
        return selftest(args.shard, args.list)
    if args.cmd == 'ui-mode':  # before the stale check: a session that outlives an update still runs the old hook
        print('\x1f'.join(ui_mode(json.load(sys.stdin), bool(os.environ.get('SDLC_ROLE')))))
        return 0
    if plugin_min.check_stale():  # T-0679 warning; T-0808: exit 2 from an older install folder beside a newer one
        return 2
    if args.cmd == 'lane-brief':
        import lane_shared
        try:
            print(json.dumps(lane_brief(args.lane, args.goal, args.solo_model), indent=2))
        except (OSError, ValueError, lane_shared.LaneError, claude_roles.TableError) as e:
            say(str(e))
            return 2
        return 0
    if args.cmd == 'builder-questions':
        ask_maintainer(args.handoff, args.result, 'builder', args.tree)
        return 0
    if args.cmd == 'settle-held':
        try:
            add = settle_held(args.result, args.by, args.evidence, args.ref)
        except Refuse as r:
            for line in r.lines:
                print(line, file=sys.stderr)
            return r.rc
        print('\n'.join(add) if add else 'settle-held: already settled, nothing written')
        return 0
    if args.cmd == 'prune':
        try:
            if args.done:
                print('pruned: ' + args.done if prune_done(args.root, args.done) else 'not queued: ' + args.done)
                lane_line = prune_lane(args.root, args.done)
                if lane_line:
                    print(lane_line)
            elif args.add:
                busy = running_attempt(args.root, args.add)
                if busy:
                    print('dispatch.py: %s has a running attempt %s; record it before queueing it for pruning' % (args.add, busy), file=sys.stderr)
                    return 2
                prune_add(args.root, args.add, args.role, args.level)
                print('queued: ' + args.add)
            elif args.forget_stale:
                gone = prune_forget_stale(args.root)
                print('\n'.join('forgot: ' + n for n in gone) if gone else 'forgot: nothing')
            else:
                print('\n'.join(prune_lines(args.root, args.all)))
        except Refuse as r:
            for line in r.lines:
                print(line, file=sys.stderr)
            return r.rc
        except OSError as e:
            print('dispatch.py: ' + str(e), file=sys.stderr)
            return 2
        return 0
    if args.cmd == 'started':
        try:
            return started(args.dispatch, args.agent_id)
        except Refuse as r:
            for line in r.lines:
                print(line, file=sys.stderr)
            return r.rc
    if args.cmd == 'wait':
        try:
            return wait(args.dispatch, args.timeout)
        except Refuse as r:
            for line in r.lines:
                print(line, file=sys.stderr)
            return r.rc
    if args.cmd == 'deliver':
        try:
            return deliver(args.dispatch)
        except (OSError, ValueError, KeyError) as e:
            print('dispatch.py: cannot deliver from %s: %s' % (args.dispatch, e), file=sys.stderr)
            return 2
    if args.cmd in ('status', 'recover', 'resume'):
        try:
            if args.cmd in ('status', 'recover') and getattr(args, 'directory', None):
                given, args.directory = args.directory, handoff_records(args.directory)
                if args.cmd == 'status' and args.directory != given:
                    # T-0755: the attempts are in the checkout that owns records for the ticket (the lane twin
                    # prepare --tree <lane> wrote), when that twin holds any
                    own = owned_records(given)
                    if any(own.glob('*.attempt.json')) or any(own.glob('step-*/*.attempt.json')):
                        args.directory = str(own)
            if args.cmd == 'status':
                out = status(args.directory, args.orphans)
                if not args.orphans:
                    ticket = order.task_dir(given)
                    charged = {}
                    try:
                        tt = ticket_time(ticket, charged=charged) if ticket else None
                        if tt and tt[0]:
                            out.append('time budget: used %dm of %dm, %s' % (tt[0], tt[1], queue_wait(ticket, charged)))
                    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
                        out.append('time budget: unreadable records, check queue wait unknown')
            elif args.cmd == 'resume':
                out = limit_stop(args.name, args.root) if args.limit else resume(args.name, args.root)
            elif args.cmd == 'recover' and args.root:
                if args.directory:
                    print('dispatch.py: recover takes a handoff dir or --root, not both', file=sys.stderr)
                    return 2
                out = recover_root(args.root, args.open)
            elif args.cmd == 'recover' and not args.directory:
                print('dispatch.py: recover needs a handoff dir or --root DIR', file=sys.stderr)
                return 2
            else:
                out = (['marked interrupted: ' + n for n in recover_orphans(args.directory)[0]] or ['no orphaned attempts']) + over_budget_lines(args.directory)
        except Refuse as r:
            for line in r.lines:
                print(line, file=sys.stderr)
            return r.rc
        except OSError as e:
            print('dispatch.py: ' + str(e), file=sys.stderr)
            return 2
        print('\n'.join(out))
        return 0
    if args.cmd in ('record', 'advance'):
        sd = solo_dispatch(args.dispatch)
        if sd and sd.get('unnamed_for_teams') and not args.agent_id and not args.transcript:
            args.agent_id = sd.get('agent_id')
        if args.agent_id and not args.transcript:  # T-0446: no flag, find the sub-agent's own transcript; none found keeps the unpriced line
            args.transcript = find_subagent_transcript(args.agent_id)
        used = {k: v for k, v in (('subagent_tokens', args.tokens), ('tool_uses', args.tool_uses)) if v is not None}
        if args.transcript:  # T-0328: the notice count excludes cache reads; the transcript usage does not
            used = {**(cost_estimate.transcript_usage(args.transcript) or {}), **{k: v for k, v in used.items() if k != 'subagent_tokens'}} \
                if cost_estimate.transcript_usage(args.transcript) else used
        def rec():
            if getattr(args, 'update', False):
                rc = rerecord(args.dispatch)
                if rc == 0:  # T-1296: the same resumed run; its row takes the later cost
                    d = json.loads(Path(args.dispatch).read_text(encoding='utf-8'))
                    reprice_row(d, read_attempt(d['attempt_file']), args.agent_id or None, used or None, args.duration_ms, args.transcript)
                return rc
            if sd:  # T-0350: a solo_run.py dispatch has no attempt file; recording it prices the row and clears the live marker
                import solo_run
                if sd.get('unnamed_for_teams'):
                    args.agent_id = solo_run.agent_of(args.agent_id, args.transcript) or sd.get('agent_id')
                    if args.agent_id:
                        bind_solo_id(args.dispatch, sd, args.agent_id)
                rebind_solo_host(sd, args.agent_id)  # T-0763: record and advance --agent-id bind the host record to its tree
                solo_dispatch_to_owner(args.dispatch, sd)  # T-0786: the dispatch record joins the report in the owner twin
                gone = solo_report_file(sd, args.transcript, args.no_result, args.agent_id) if sd.get('result') else 0
                if gone != 2 and sd.get('unnamed_for_teams') and args.agent_id:
                    Path(args.dispatch).with_name('solo-%s.running' % args.agent_id).unlink(missing_ok=True)
                if gone == 1:  # T-0719: --no-result closes a stalled solo failed and clears its live marker
                    solo_run.complete(sd['artifacts_dir'], sd['attempt_id'], sd.get('tier') or 'L1', args.transcript, args.tokens,
                                      agent_id=args.agent_id, tool_uses=args.tool_uses, duration_ms=args.duration_ms,
                                      failed='no solo report at %s (--no-result)' % sd['result'], first=lambda: remove_solo_scratch(sd))
                    print('solo failed; live marker cleared')
                    return 1
                if gone:
                    return 2
                cost = solo_run.complete(sd['artifacts_dir'], sd['attempt_id'], sd.get('tier') or 'L1', args.transcript, args.tokens,
                                         agent_id=args.agent_id, tool_uses=args.tool_uses, duration_ms=args.duration_ms,
                                         first=lambda: remove_solo_scratch(sd))
                print('solo recorded%s; live marker cleared' % ('' if cost is None else ', cost_usd %s' % cost))
                if sd.get('result') and sd.get('handoff'):
                    ask_maintainer(sd['handoff'], sd['result'], 'solo', sd.get('tree') or sd['artifacts_dir'])
                return 0
            return record(args.dispatch, stdin=read_stdin, agent_id=args.agent_id, usage=used or None, duration_ms=args.duration_ms,
                          resolved_model=cost_estimate.transcript_model(args.transcript) if args.transcript else None,
                          transcript=args.transcript, no_result=args.no_result)
        try:
            return advance(args.dispatch, rec, args.agent_id) if args.cmd == 'advance' else rec()
        except Refuse as r:
            for line in r.lines:
                print(line, file=sys.stderr)
            return r.rc
        except (OSError, ValueError) as e:
            print('dispatch.py: ' + str(e), file=sys.stderr)
            return 2
    if args.routing_reason is not None:
        os.environ['SDLC_ROUTING_REASON'] = args.routing_reason
    if args.approved is not None:
        os.environ['SDLC_REPLAN_APPROVED'] = os.environ['SDLC_TIME_APPROVED'] = args.approved
    try:
        out = prepare(args.role, args.level, args.handoff, dry_run=args.dry_run, solo=args.solo_model, prune=args.prune,
                      notify=args.notify, notify_re=args.notify_re, tree=args.tree)
    except Refuse as r:
        for line in r.lines:
            print(line, file=sys.stderr)
        return r.rc
    except (OSError, ValueError) as e:
        print('dispatch.py: ' + str(e), file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2))
    return 0


def selftest(spec=None, listing=False):
    import dispatch_tests
    return dispatch_tests.selftest(spec, listing)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
