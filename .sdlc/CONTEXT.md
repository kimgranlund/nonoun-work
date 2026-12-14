## Other records

- Evals: `../docs/work/evals/` holds the dated model and effort experiments and `table-lock.json`; read `../docs/work/evals/CONTEXT.md` before changing a model or effort row in `plugins/sdlc/scripts/run.sh` or `plugins/sdlc/adapters/codex/models.json`.
- Proposals: `../docs/work/proposals/` holds candidate changes that `proposals.py scan` mined from past runs; read `../docs/work/proposals/CONTEXT.md` before scanning, accepting, rejecting, or promoting one.
<!-- sdlc:managed:start v1 sha256:b24ccb0e71dd -->
# Work records

This folder holds SDLC `config`, this router, and the git-ignored `runtime/` and `messages/`. Tickets, task records, `docs/work/ROADMAP.md`, and `docs/work/NOTES.md` are in the work root `docs/work/`. `tickets.py roadmap` (also run by `new` and `close`) generates this block: do not edit inside it; change a ticket's `handoff.md` front matter and rerun `roadmap`. `docs/work/ROADMAP.md` lists every ticket in dependency order. Closed `.NNNN-*` folders are history: open one only when asked.

- Ticket folders: `docs/work/`, the work root `work_root:` in `.sdlc/config` names.
- Mailbox: `messages/` is a git-ignored mailbox, not a record; follow `messages/CONTEXT.md` to send, read, reply, ack, or expire a message with `<plugin-root>/scripts/messages.py`.
- Watcher: `supervisor/` is the git-ignored idle-host watcher folder; follow `supervisor/CONTEXT.md` once `<plugin-root>/scripts/supervisor.py init` has written it.
- `<plugin-root>` is the installed sdlc plugin folder, the one holding `scripts/tickets.py`: `${CLAUDE_PLUGIN_ROOT}` in Claude Code; in Codex, the folder two levels above the `sdlc` skill.
- No plugin installed: follow `.sdlc/by-hand.md` to create, claim, release or close a ticket with git alone.

## Stages

- proposed: 0
- ready: 9
  - T-1017 ui-geometry nested corners floor at half the container radius (docs/work/1017-geometry-nesting-floor)
  - T-1018 ui-geometry focus ring width has a 2px floor (docs/work/1018-geometry-ring-floor)
  - T-1019 ui-geometry --emit css --scope writes a registered scope length (docs/work/1019-geometry-emit-scope)
  - T-1020 ui-geometry elevation gains an inset series for recesses (docs/work/1020-geometry-inset-elevation)
  - T-1021 ui-geometry affine preset refit to Affine UI 0.43.0 (docs/work/1021-geometry-affine-refit)
  - T-1023 ui-materials a part with a border width paints its bevel on that border (docs/work/1023-materials-bevel-on-border)
  - T-1024 ui-materials nested presets use @scope before the toggle chain (docs/work/1024-materials-scope-nesting)
  - T-1025 ui-materials recess, pressed, display and etch shadows use the inset series (docs/work/1025-materials-recess-series)
  - T-1026 ui-materials request.mjs --css emits paint roles for any palette (docs/work/1026-materials-paint-css)
- claimed: 3
  - T-1016 ui-geometry section 13 names text-box trim and a rendered check for label centring (docs/work/1016-geometry-text-box-centring), claimed by nonoun-author 2026-12-14
  - T-1022 ui-materials forced colours keep marks drawn as background, gradient, mask or clip-path (docs/work/1022-materials-forced-colours-marks), claimed by nonoun-author 2026-12-14
  - T-1027 ui-colors family files carry the on-solid label colour (docs/work/1027-colors-family-on-solid), claimed by nonoun-author 2026-12-14
- paused: 0
- blocked: 0
- done: 977
- dropped: 31

Create, claim and close a ticket: follow [`INSTRUCTIONS.md`](INSTRUCTIONS.md), which holds the procedures and the folder layout.
<!-- sdlc:managed:end -->
