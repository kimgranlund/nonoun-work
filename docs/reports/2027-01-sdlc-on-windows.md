---
doc-type: report
date: 2027-01-01
---

# SDLC on Windows

[U] Choose WSL 2 for a new project. Run the agent, Git and Python inside Linux and keep the checkout on the Linux filesystem.
Native Windows Python should stop before the first setup question. Adding Git Bash alone leaves that problem in place.

This is a source review for T-1654 at `e11e3800442355618dc6ba7af1c24989d42c7b7e`.
[V] marks code read at that revision. [U] marks predictions and estimates.
No Windows or Windows Subsystem for Linux (WSL) machine was available. Nothing here was tried on either platform or establishes support.

## Where setup stops

- **Terminal without an agent.** [V] The [terminal instructions](../../README.md) at line 63 start with `sh`.
  [U] In English Windows PowerShell without `sh` on PATH, expect
  `The term 'sh' is not recognized as the name of a cmdlet, function, script file, or operable program.`
  The shell cannot open the script.
- **Agent or terminal with a shell.** [V] The [onboard skill](../../plugins/sdlc/skills/onboard/SKILL.md) at lines 38-40 calls Python directly.
  [U] Assuming `python3` resolves to current native Windows CPython and the script path resolves, expect
  `AttributeError: module 'signal' has no attribute 'SIGHUP'`.
  [V] The module builds `STOPS` before calling `main`. Even a preview loads it.
  [U] A missing interpreter or host launch error could surface earlier. Message wording can vary by version and language.

## Command estimates [U]

Native means Windows PowerShell with Git and native Python, without Unix shell tools.
WSL assumes Linux tools including `sh`, Bash, `python3`, Git and `ps`, plus normal command prerequisites.
“Works” and “works in WSL” predict that the named path has the OS facilities it needs.
“Does not work” identifies a blocker. “Not known” leaves host integration or filesystem behavior open.
Evidence paths are relative to the [scripts directory](../../plugins/sdlc/scripts/) unless indicated.

| Command or action | Native [U] | Linux in WSL 2 [U] | Source read [V] |
|---|---|---|---|
| `sh onboard.sh` | Does not work | Works in WSL | `onboard.sh:1-5,15-18,25-31` runs the question and setup through Python. |
| `onboard.py ask`, `start`, `setup`, `check` | Does not work | Works in WSL | `onboard.py:2335,8003,8100-8101` reads `signal.SIGHUP` at module scope. |
| `roots.py state-of .sdlc` | Works | Works in WSL | `roots.py:564-573,1064-1071` returns the matching path component via `pathlib`. This lookup needs no setup. |
| `tickets.py new`, `list`, `claim`, `close` | Does not work | Works in WSL | `tickets.py:440,6167-6170` imports Unix-only `fcntl` before parsing any command and uses `flock` for exclusion. |
| `board.py --summary` | Does not work | Works in WSL | `board.py:76` imports `tickets`. Even this read requires the module. |
| `steps.py lane` | Does not work | Works in WSL | `steps.py:4437-4443` loads `tickets` inside the lane decision. |
| `messages.py list`, `send` | Does not work | Works in WSL | `messages.py:325,783-799` imports `fcntl` and implements an exclusive mailbox lock. |
| `lanes.py open`, `sweep` | Does not work | Works in WSL | `lanes.py:7,12` loads `tickets` and lane modules. `lane_closing.py:284,298-302` uses `ps` and checks for Linux process information. |
| `fanout.py run` | Does not work | Not known | `fanout.py:543` imports `fcntl`. Parallel worktree and driver behavior needs a host trial. |
| `gate_lock.py run` | Does not work | Works in WSL | `gate_lock.py:126,929-947` needs `fcntl`, `pwd` and process group termination. |
| `solo_run.py` role launch | Does not work | Not known | `solo_run.py:685-689,715,508-515` installs a hangup handler, starts a session and signals groups. |
| Claude `dispatch.py prepare` and `record` | Does not work | Not known | `dispatch.py:278-279,383` loads `tickets` and `run_lifecycle` and includes a `ps` lookup. |
| Codex role via `bash run.sh` | Does not work | Not known | `run.sh:1,441` needs Bash and launches `run_lifecycle.py:8,127-140` with Unix locks, inherited descriptors and group signals. |
| Claude Bash hooks | Not known | Not known | [Claude hook configuration](../../plugins/sdlc/adapters/claude/hooks.json) lines 3-15 register shell scripts. The host determines how they launch. |
| `onboard.py selftest` | Does not work | Works in WSL | `onboard.py:2335,5946,7191` has the same startup blocker. Test fixtures also create symbolic links. |

[U] A direct ticket invocation should give `ModuleNotFoundError: No module named 'fcntl'` even with a working shell.
The link fixtures show a test requirement. They do not establish that every setup creates a link.
Checkouts on Windows-mounted drives and mixed Windows and Linux processes remain unknown, especially for links, shared locks and process visibility.

## Maintenance choices [U]

These are rough engineering days for one maintainer with access to a Windows test machine. Each estimate includes verification and stands alone.

| Scope | Estimate | Work behind the estimate |
|---|---|---|
| **Recommend WSL only** | 1-2 days | Document the environment and failure messages. Before declaring support, verify setup, ticket and board access, lane cleanup and a cancelled role under each host in WSL. |
| Native setup and daily use | 5-10 days | Adapt the launcher and signal handling. Share a Windows lock implementation across tickets and messages. Test competing claims, interrupted writes, board reads and paths with spaces. Keep automated roles and lanes in WSL. |
| Full native port | 20-40 days | Include daily use, replace Unix process discovery and group cleanup, adapt shell scripts and hooks, and test links and worktrees. Exercise both hosts, concurrent lanes and recovery in Windows CI. |

[U] The first option keeps the existing lock and cancellation semantics together at the lowest estimated cost.
The largest uncertainty in a native port is stopping every child of an interrupted role without touching an unrelated process.
