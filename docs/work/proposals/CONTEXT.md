# Proposals

This folder holds candidate changes that `proposals.py scan` mines from past runs: `runs.jsonl` files, builder and verifier results, and `docs/work/NOTES.md`. Each proposal is one folder `<kind>-<8 hex>/proposal.md`. The folder is empty until a scan finds a pattern seen twice.

## Rules

- Nothing is applied automatically. The script never edits a plugin file, runs an experiment or changes a model default.
- `accept` needs a valid eval in `docs/work/evals/`; `promote` only files an idea ticket through `tickets.py new idea`.
- Statuses move forward only: `candidate` to `accepted` or `rejected`, `accepted` to `promoted`.
- Never edit a proposal's front matter by hand.

## Commands

Run from the repository root, with `P` as `python3 plugins/sdlc/scripts/proposals.py`:

- `P scan`: files or updates proposals. Add `--proposals <dir>` before `scan` to write elsewhere.
- `P list`, `P show <id>`: read them.
- `P accept <id> --eval docs/work/evals/<file>`, `P reject <id> --reason TEXT`, `P promote <id>`: the three moves.

## Reference

Read [the eval and proposal records reference](../../references/eval-and-proposal-records.md#proposals) before you scan, accept, reject or promote. It holds:

- the file format and an example;
- the six patterns and what counts as one occurrence;
- exit codes and limits.
