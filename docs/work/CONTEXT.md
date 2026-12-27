## Other records

- Evals: `../docs/work/evals/` holds the dated model and effort experiments and `table-lock.json`; read `../docs/work/evals/CONTEXT.md` before changing a model or effort row in `plugins/sdlc/scripts/run.sh` or `plugins/sdlc/adapters/codex/models.json`.
- Proposals: `../docs/work/proposals/` holds candidate changes that `proposals.py scan` mined from past runs; read `../docs/work/proposals/CONTEXT.md` before scanning, accepting, rejecting, or promoting one.
<!-- sdlc:managed:start v1 sha256:b53aab53b044 -->
# Work records

This folder is the SDLC work root: ticket and task folders, the generated `ROADMAP.md`, and `NOTES.md`. The `sdlc:ticket` skill holds how to create, claim, and close a ticket; without the plugin follow [`by-hand.md`](by-hand.md). `gate-ledger.jsonl`, when it is there, has one line per full check of a merged state. `drafts/` holds ticket drafts a cloud thread wrote; `tickets.py drafts --apply` files them from a local session. `tickets.py roadmap` generates this block: do not edit inside it.

Stage counts and the open tickets: `## Stages` in `ROADMAP.md`.
<!-- sdlc:managed:end -->

## Subfolders

- [evals/](evals/CONTEXT.md): dated model and effort experiments.
- [proposals/](proposals/CONTEXT.md): candidate changes mined from past runs.
