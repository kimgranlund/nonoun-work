# Evals

This folder holds dated records of model and effort experiments, one file `NNNN-<slug>.md` each, and `table-lock.json`, the lock that ties the model table to one of them. Model and effort defaults stay user decisions; an eval records evidence and never changes one.

## Rules

- A change to a model or effort row in `plugins/sdlc/adapters/claude/levels.json` or `plugins/sdlc/adapters/codex/models.json` lands only with a new eval and `evals.py lock`; otherwise `python3 plugins/sdlc/scripts/check.py` fails.
- Add a record only with `evals.py add`, which picks the next number and refuses an invalid record.
- Never edit `table-lock.json` by hand; only `evals.py lock` writes it.
- Any other `.md` file here fails `evals.py check` as a bad eval name, so notes and references go elsewhere.

## Commands

Run from the repository root:

- `python3 plugins/sdlc/scripts/evals.py list`: one line per eval.
- `python3 plugins/sdlc/scripts/evals.py check`: every eval and the lock.
- `python3 plugins/sdlc/scripts/evals.py hash`: the current table hash.

## Reference

Read [the eval and proposal records reference](../../references/eval-and-proposal-records.md#evals) before you add an eval or change the model table. It holds:

- the field table and an example record;
- the canonical table text behind `table_sha256`;
- the five-step table-change procedure and the checker's limits.
