## Other records

- Evals: `../docs/work/evals/` holds the dated model and effort experiments and `table-lock.json`; read `../docs/work/evals/CONTEXT.md` before changing a model or effort row in `plugins/sdlc/scripts/run.sh` or `plugins/sdlc/adapters/codex/models.json`.
- Proposals: `../docs/work/proposals/` holds candidate changes that `proposals.py scan` mined from past runs; read `../docs/work/proposals/CONTEXT.md` before scanning, accepting, rejecting, or promoting one.
<!-- sdlc:managed:start v1 sha256:729471fe0fc5 -->
# Work records

This folder holds SDLC `config`, this router, and the git-ignored `runtime/` and `messages/`. Tickets, task records, `docs/work/ROADMAP.md`, and `docs/work/NOTES.md` are in the work root `docs/work/`. `tickets.py roadmap` (also run by `new` and `close`) generates this block: do not edit inside it; change a ticket's `handoff.md` front matter and rerun `roadmap`. `docs/work/ROADMAP.md` lists every ticket in dependency order. Closed `.NNNN-*` folders are history: open one only when asked.

- Ticket folders: `docs/work/`, the work root `work_root:` in `.sdlc/config` names.
- Mailbox: `messages/` is a git-ignored mailbox, not a record; follow `messages/CONTEXT.md` to send, read, reply, ack, or expire a message with `<plugin-root>/scripts/messages.py`.
- Watcher: `supervisor/` is the git-ignored idle-host watcher folder; follow `supervisor/CONTEXT.md` once `<plugin-root>/scripts/supervisor.py init` has written it.
- `<plugin-root>` is the installed sdlc plugin folder, the one holding `scripts/tickets.py`: `${CLAUDE_PLUGIN_ROOT}` in Claude Code; in Codex, the folder two levels above the `sdlc` skill.
- No plugin installed: follow `.sdlc/by-hand.md` to create, claim, release or close a ticket with git alone.

## Stages

- proposed: 0
- ready: 0
- claimed: 4
  - T-1007 A (red) criterion that starts with ( gets its red checkpoint or a deviation (docs/work/1007-redck-subshell-criteria), claimed by nonoun-author 2026-12-13
  - T-1008 Typed repos: .sdlc INSTRUCTIONS and by-hand name the typed files (docs/work/1008-typed-sdlc-prose), claimed by nonoun-author 2026-12-13
  - T-1009 Onboard in typed repos: migrate v1 topics pairs, extend the refresh rule (docs/work/1009-onboard-typed-routers-refresh), claimed by nonoun-author 2026-12-13
  - T-1011 issue_sweep skips the issue store's own ticket issues (docs/work/1011-sweep-skips-ticket-issues), claimed by nonoun-author 2026-12-13
- paused: 0
- blocked: 0
- done: 969
- dropped: 31

Create, claim and close a ticket: follow [`INSTRUCTIONS.md`](INSTRUCTIONS.md), which holds the procedures and the folder layout.
<!-- sdlc:managed:end -->
