## Other records

- Evals: `../docs/work/evals/` holds the dated model and effort experiments and `table-lock.json`; read `../docs/work/evals/CONTEXT.md` before changing a model or effort row in `plugins/sdlc/scripts/run.sh` or `plugins/sdlc/adapters/codex/models.json`.
- Proposals: `../docs/work/proposals/` holds candidate changes that `proposals.py scan` mined from past runs; read `../docs/work/proposals/CONTEXT.md` before scanning, accepting, rejecting, or promoting one.
<!-- sdlc:managed:start v1 sha256:4c11bcbe914e -->
# Work records

This folder holds SDLC `config`, this router, and the git-ignored `runtime/` and `messages/`. Tickets, task records, `docs/work/ROADMAP.md`, and `docs/work/NOTES.md` are in the work root `docs/work/`. `tickets.py roadmap` (also run by `new` and `close`) generates this block: do not edit inside it; change a ticket's `handoff.md` front matter and rerun `roadmap`. `docs/work/ROADMAP.md` lists every ticket in dependency order. Closed `.NNNN-*` folders are history: open one only when asked.

- Ticket folders: `docs/work/`, the work root `work_root:` in `.sdlc/config` names.
- Mailbox: `messages/` is a git-ignored mailbox, not a record; follow `messages/CONTEXT.md` to send, read, reply, ack, or expire a message with `<plugin-root>/scripts/messages.py`.
- Watcher: `supervisor/` is the git-ignored idle-host watcher folder; follow `supervisor/CONTEXT.md` once `<plugin-root>/scripts/supervisor.py init` has written it.
- `<plugin-root>` is the installed sdlc plugin folder, the one holding `scripts/tickets.py`: `${CLAUDE_PLUGIN_ROOT}` in Claude Code; in Codex, the folder two levels above the `sdlc` skill.
- No plugin installed: follow `.sdlc/by-hand.md` to create, claim, release or close a ticket with git alone.

## Stages

- proposed: 0
- ready: 1
  - T-1047 Release CI runs the jig check and the wireframe-review Playwright checks (docs/work/1047-ci-more-design-browser-checks)
- claimed: 3
  - T-1046 wireframe review-pattern families render in Firefox and WebKit (docs/work/1046-review-patterns-all-engines), claimed by nonoun-author 2026-12-15
  - T-1048 Cloud threads file ticket drafts that a local session files (docs/work/1048-cloud-ticket-drafts), claimed by nonoun-author 2026-12-15
  - T-1049 ui-geometry emits affine-editorial exactly and the browser check covers it (docs/work/1049-editorial-emit-exact), claimed by nonoun-author 2026-12-15
- paused: 0
- blocked: 0
- done: 1006
- dropped: 31

Create, claim and close a ticket: follow [`INSTRUCTIONS.md`](INSTRUCTIONS.md), which holds the procedures and the folder layout.
<!-- sdlc:managed:end -->
