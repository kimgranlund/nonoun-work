## Other records

- Evals: `../docs/work/evals/` holds the dated model and effort experiments and `table-lock.json`; read `../docs/work/evals/CONTEXT.md` before changing a model or effort row in `plugins/sdlc/scripts/run.sh` or `plugins/sdlc/adapters/codex/models.json`.
- Proposals: `../docs/work/proposals/` holds candidate changes that `proposals.py scan` mined from past runs; read `../docs/work/proposals/CONTEXT.md` before scanning, accepting, rejecting, or promoting one.
<!-- sdlc:managed:start v1 sha256:54bad9c43717 -->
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
  - T-1036 ui-geometry emit checked in headless Chrome (docs/work/1036-emit-browser-check), claimed by nonoun-author 2026-12-14
  - T-1037 Release CI runs the design gate (docs/work/1037-ci-design-gate), claimed by nonoun-author 2026-12-14
  - T-1038 Bento fixture checks hold under load (docs/work/1038-bento-fixtures-under-load), claimed by nonoun-author 2026-12-14
  - T-1039 wireframe-review restores four component families (docs/work/1039-wireframe-four-families), claimed by nonoun-author 2026-12-14
- paused: 0
- blocked: 0
- done: 997
- dropped: 31

Create, claim and close a ticket: follow [`INSTRUCTIONS.md`](INSTRUCTIONS.md), which holds the procedures and the folder layout.
<!-- sdlc:managed:end -->
