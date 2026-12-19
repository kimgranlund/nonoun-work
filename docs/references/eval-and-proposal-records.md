# Eval and proposal records

The formats, rules and procedures behind two `docs/work/` folders: the dated model and effort experiments in `docs/work/evals/` (entry file: [docs/work/evals/CONTEXT.md](../work/evals/CONTEXT.md), enforced by `plugins/sdlc/scripts/evals.py`) and the candidate changes in `docs/work/proposals/` (entry file: [docs/work/proposals/CONTEXT.md](../work/proposals/CONTEXT.md), enforced by `plugins/sdlc/scripts/proposals.py`). Run every command from the repository root.

## Evals

### File format

An eval is a file named `NNNN-<slug>.md` directly in this folder, matching `\d{4}-[a-z0-9][a-z0-9-]*\.md`. `AGENTS.md`, `CLAUDE.md`, and non-`.md` files here are not evals. `evals.py add` picks the next free number.

The file starts with a `---` line, then one `key: value` line per field in the order below, then a `---` line, then the body. Values are bare: no quoting, no comments. Only `evidence` may hold a one-line `[a, b, c]` list.

| Field | Rule |
|---|---|
| `role` | `[a-z][a-z-]*` (syntactic, so a renamed role never invalidates an old record) |
| `level` | `L1` to `L5`, or `all` |
| `model` | `[A-Za-z0-9][A-Za-z0-9._-]*`, any model id, in the table or not, or `all` |
| `effort` | `[a-z]+`, no fixed list |
| `host` | `claude`, `codex`, or `all` |
| `task_set` | any non-empty one-line text, never checked for existence |
| `pass_rate` | `<passed>/<total>`, non-negative integers, passed not above total (`0/0` is allowed) |
| `cost_usd` | a non-negative number (`\d+(\.\d+)?`) or `unknown` |
| `date` | `YYYY-MM-DD` |
| `evidence` | one item or a `[a, b, ...]` list |

`all` in `role`, `level`, `model`, `effort`, or `host` marks a record that covers the whole table.

Each `evidence` item is either an `http(s)` URL (checked for form only, never fetched) or a path relative to the repository root, with no `..` segment, that exists.

The body holds a `## Method` line and a later `## Result` line. Each is followed by at least one non-blank line before the next `## ` line.

Example eval, `docs/work/evals/0001-scout-sonnet.md`:

```
---
role: scout
level: L1
model: claude-sonnet-5-5
effort: low
host: claude
task_set: bench scout set
pass_rate: 9/10
cost_usd: 1.25
date: 2026-10-05
evidence: [docs/reports/scout-sonnet-2026-10-05.md, https://example.com/run/42]
---
## Method

Ran the scout set twice per model on a throwaway worktree.

## Result

Sonnet matched Haiku on 9 of 10 tasks at a higher cost.
```

### Table lock

`table-lock.json` holds exactly three keys:

- `eval`: the cited eval, a repository-relative path such as `docs/work/evals/0000-baseline.md`.
- `previous_eval`: the eval it replaced, or `null`.
- `table_sha256`: the hash of the model table the cited eval covers.

The canonical text behind `table_sha256`: every `role:level model effort` row from `run.sh` that matches the regex `^\s*([\w-]+):(L\d)\)\s*model=([\w-]+);\s*effort=(\w+)`, formatted as `<role>:<level> <model> <effort>`, sorted, one per line; then `models.json` as `json.dumps(..., sort_keys=True, separators=(',', ':'))` and a newline. The sha256 hex of that UTF-8 text is the hash. Whitespace edits leave it alone; any value change moves it.

`evals.py check`, and `check.py` through it, enforce these rules:

- Every eval file has a valid name and passes the field and body rules above.
- No eval number is used twice.
- `table-lock.json` exists and holds exactly the three keys.
- The current table hash equals `table_sha256`; otherwise the model table changed without a new lock.
- `eval` names a valid eval in this folder.
- When `previous_eval` is set, it names a valid eval, and `eval` is dated later than it.

### Procedures

Add an eval (refuses an invalid record and writes nothing):

```
python3 plugins/sdlc/scripts/evals.py add <slug> --role R --level L --model M --effort E --host H --task-set S --pass-rate P/T --cost-usd C --date YYYY-MM-DD --evidence X [--evidence Y ...] --method TEXT --result TEXT
```

List the evals, one tab-separated line each: `python3 plugins/sdlc/scripts/evals.py list`.

Check every eval and the lock: `python3 plugins/sdlc/scripts/evals.py check`.

Print the current table hash: `python3 plugins/sdlc/scripts/evals.py hash`.

Change the model table:

1. Run the experiment.
2. Record it with `evals.py add`.
3. Change the row in `run.sh` or `models.json` (a user decision).
4. Run `python3 plugins/sdlc/scripts/evals.py lock --eval docs/work/evals/<file>`.
5. Run `python3 plugins/sdlc/scripts/check.py`.

Never edit `table-lock.json` by hand; only `evals.py lock` writes it.

### Limits

- URLs in `evidence` are checked for form only.
- A hand edit of `table_sha256` alone is not detected, so review the lock in the diff.
- The date rule allows one table change per day per lock chain.
- Eval numbers are not unique across parallel worktrees; `check` reports a duplicate after a merge.

## Proposals

### File format

Each proposal is one folder `<kind>-<8 hex>/proposal.md`, where the hex is the first 8 characters of the sha256 of its `pattern` value; a clash on an existing folder appends `-2`, `-3`. The front matter fields, in this order:

- `id`: `P-NNNN`, the next number above every proposal in the folder.
- `title`: one line.
- `status`: `candidate`, `accepted`, `rejected`, or `promoted`.
- `pattern`: `<kind> <subject>` (`plan-defect` has no subject). scan matches known proposals by this value.
- `occurrences`: the number of evidence lines.
- `created`: `YYYY-MM-DD`, the scan that filed it.
- `eval`: empty until `accept` stamps the repo-relative eval path.

The stamps, each written only by its move: `accepted: YYYY-MM-DD`; `rejected: YYYY-MM-DD` and `reason: <text>`; `promoted: YYYY-MM-DD` and `ticket: T-NNNN`.

The body has two sections. `## Evidence` holds one line per occurrence, `- <repo-relative path>:<line> (<where>) "<quote>"`, where `<where>` is the heading above the line or `run` for a `runs.jsonl` line. `## Proposed change` holds one line saying what to examine, never a patch. scan rewrites the evidence and `occurrences` of a known pattern and keeps everything else.

Example, `replan-1a2b3c4d/proposal.md`:

```
---
id: P-0001
title: Repeated planner runs in docs/work/.0183-supervisor-script
status: candidate
pattern: replan docs/work/.0183-supervisor-script
occurrences: 2
created: 2026-10-04
eval:
---

## Evidence

- docs/work/.0183-supervisor-script/runs.jsonl:1 (run) "role=planner level=L3 file=planner-L3.md"
- docs/work/.0183-supervisor-script/runs.jsonl:9 (run) "role=planner level=L3 file=planner-L3-2.md"

## Proposed change

Examine what the first plan missed and whether a planner rule or the level rubric would have caught it.
```

### Patterns

| Kind | Source | Subject | One occurrence | Quote |
|---|---|---|---|---|
| `verifier-fail` | `verifier-L<n>*.md` | its dir | a result whose `## Verdict` is `fail` | the verdict |
| `replan` | `runs.jsonl` | its dir | a line with role `planner` | `role=... level=... file=...` |
| `builder-bump` | `runs.jsonl` | its dir | each distinct builder level | `role=... level=... file=...` |
| `next-attempt` | verifier results | the lowercased `## For the next attempt` text | that text in a different dir (`None` skipped) | the text |
| `plan-defect` | failing verifiers and blocked builders | none | a line starting `plan defect:` | the line |
| `follow-up` | `docs/work/NOTES.md` | `<tag> <lowercased text>` | a `- fix-now:` or `- decide:` line | the line |

A pattern with two or more occurrences becomes a candidate; one occurrence files nothing. A subject dir is repo-relative, with the leading dot dropped from a closed ticket folder `.NNNN-<slug>`, so a ticket's pattern survives the close rename. scan skips the top-level `proposals/`, `messages/`, `runtime/`, and `dogfood/` folders and the `--proposals` dir, and follows no symlink.

### Statuses

`candidate`, `accepted`, `rejected`, `promoted`. The three allowed moves:

- `candidate` to `accepted` by `accept`: stamps `eval` and `accepted`.
- `candidate` to `rejected` by `reject`: stamps `rejected` and `reason`.
- `accepted` to `promoted` by `promote`: stamps `promoted` and `ticket`.

No move goes backward, and any other move is refused.

### Procedures

- Scan: `python3 plugins/sdlc/scripts/proposals.py scan`. Add `--proposals <dir>` before `scan` for a look that writes elsewhere. It prints one line per new or updated proposal and ends `proposals scan: <n> new, <n> updated, <n> unchanged`.
- List: `python3 plugins/sdlc/scripts/proposals.py list` prints id, status, occurrences, folder, and title per proposal.
- Show: `python3 plugins/sdlc/scripts/proposals.py show <id>`.
- Accept: add the eval first by following [Evals](#evals) above, then `python3 plugins/sdlc/scripts/proposals.py accept <id> --eval docs/work/evals/<file>`. It refuses with no eval, a missing file, a file outside `docs/work/evals/`, or an invalid eval.
- Reject: `python3 plugins/sdlc/scripts/proposals.py reject <id> --reason TEXT`.
- Promote: `python3 plugins/sdlc/scripts/proposals.py promote <id>` files an idea ticket through `tickets.py new idea` and records its id.
- Never edit a proposal's front matter by hand.

Exit codes: 0 ok, 1 refusal (`proposals.py: <reason>` on stderr), 2 usage error.

### Limits

- Quotes collapse whitespace, write an em dash as a hyphen, and are cut at 160 characters.
- `next-attempt` reads verifier results only. Follow-ups come from `notes.md` only, and `fix-now:` items rarely reach it, because they are finished before close.
- Ids are not unique across parallel worktrees: scan refuses a duplicate id until it is renumbered.
- A folder moved other than by the close rename starts a new pattern. scan never deletes a proposal.
- A proposal citing an open ticket folder makes `tickets.py close` refuse (its `git grep` reference check) until `--rewrite-refs` or `--force`.
