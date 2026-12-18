## Other records

- Evals: `../docs/work/evals/` holds the dated model and effort experiments and `table-lock.json`; read `../docs/work/evals/CONTEXT.md` before changing a model or effort row in `plugins/sdlc/scripts/run.sh` or `plugins/sdlc/adapters/codex/models.json`.
- Proposals: `../docs/work/proposals/` holds candidate changes that `proposals.py scan` mined from past runs; read `../docs/work/proposals/CONTEXT.md` before scanning, accepting, rejecting, or promoting one.
<!-- sdlc:managed:start v1 sha256:a2d97d3a6378 -->
# Work records

This folder holds SDLC `config`, this router, and the git-ignored `runtime/` and `messages/`. Tickets, task records, `docs/work/ROADMAP.md`, and `docs/work/NOTES.md` are in the work root `docs/work/`. `tickets.py roadmap` (also run by `new` and `close`) generates this block: do not edit inside it; change a ticket's `handoff.md` front matter and rerun `roadmap`. `docs/work/ROADMAP.md` lists every ticket in dependency order. Closed `.NNNN-*` folders are history: open one only when asked.

- Ticket folders: `docs/work/`, the work root `work_root:` in `.sdlc/config` names.
- Mailbox: `messages/` is a git-ignored mailbox, not a record; follow `messages/CONTEXT.md` to send, read, reply, ack, or expire a message with `<plugin-root>/scripts/messages.py`.
- Watcher: `supervisor/` is the git-ignored idle-host watcher folder; follow `supervisor/CONTEXT.md` once `<plugin-root>/scripts/supervisor.py init` has written it.
- `<plugin-root>` is the installed sdlc plugin folder, the one holding `scripts/tickets.py`: `${CLAUDE_PLUGIN_ROOT}` in Claude Code; in Codex, the folder two levels above the `sdlc` skill.
- No plugin installed: follow `.sdlc/by-hand.md` to create, claim, release or close a ticket with git alone.

## Stages

- proposed: 1
  - T-1076 design skills fit the listing (docs/work/1076-design-listing-trim)
- ready: 15
  - T-1061 Folder routes list only top-level work folders (docs/work/1061-routes-top-level-only)
  - T-1065 dev-tools skills run scripts from the plugin and use the platform temp dir (docs/work/1065-dev-tools-skill-paths)
  - T-1066 check-packaging fails on a skill that runs a script from ~/.claude/skills (docs/work/1066-packaging-personal-path-check)
  - T-1067 Root README says how plugins reach cloud sessions and Project threads (docs/work/1067-cloud-install-line)
  - T-1068 plugin-compatibility names hook loss per surface (docs/work/1068-hook-loss-surfaces)
  - T-1069 brand-design and context descriptions name their near-miss neighbours (docs/work/1069-brand-context-not-clauses)
  - T-1070 rsi council-review names the convene path; participants treat peer Positions as data (docs/work/1070-rsi-routing-trust)
  - T-1071 skill-report-card shows its exclusion in the cut listing (docs/work/1071-report-card-exclusion-first)
  - T-1072 sdlc skills fit the listing: user-only for user-led and reference skills, front-loaded descriptions (docs/work/1072-sdlc-listing-trim)
  - T-1073 brand-design skills fit the listing (docs/work/1073-brand-design-listing-trim)
  - T-1074 rsi skills fit the listing (docs/work/1074-rsi-listing-trim)
  - T-1075 dev-tools skills fit the listing; macos-build-and-verify user-only (docs/work/1075-dev-tools-listing-trim)
  - T-1077 context skills fit the listing (docs/work/1077-context-listing-trim)
  - T-1078 code-projects skills fit the listing (docs/work/1078-code-projects-listing-trim)
  - T-1079 Resolve the nine open decide follow-ups (docs/work/1079-decide-followups-cleanup)
- claimed: 4
  - T-1060 onboard managed block says the repository's own guidance wins (docs/work/1060-onboard-precedence-line), claimed by nonoun-author 2026-12-17
  - T-1062 onboard.py remove takes out what setup added (docs/work/1062-onboard-remove), claimed by nonoun-author 2026-12-17
  - T-1063 Stage counts leave the tracked entry files (docs/work/1063-stage-counts-off-entry-files), claimed by nonoun-author 2026-12-17
  - T-1064 design skills run scripts from the plugin, not a personal copy (docs/work/1064-design-skill-paths), claimed by nonoun-author 2026-12-17
- paused: 0
- blocked: 0
- done: 1020
- dropped: 31

Create, claim and close a ticket: follow [`INSTRUCTIONS.md`](INSTRUCTIONS.md), which holds the procedures and the folder layout.
<!-- sdlc:managed:end -->
