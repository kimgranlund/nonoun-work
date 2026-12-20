# Work items

Tickets, bug reports, feature requests, chores, spikes, issue titles, labels, and definitions of done: the units of work an agent picks up. [Core rules](core.md) apply to all of them. This is the highest-leverage document family in an agent workflow and the one most often written as loose prose.

| Type | Shape | Machine-checked |
|---|---|---|
| Agent task / ticket / work order | Fixed schema: goal, context pointers, constraints, definition of done, out of scope, verification command. Definition of done as Gherkin or an executable check. | none |
| Bug report | [bug.tmpl](../../assets/templates/bug.tmpl): environment, numbered reproduction steps (full STE, one action each), expected, actual, evidence, severity and impact. | none |
| Feature request / enhancement | [feature-request.tmpl](../../assets/templates/feature-request.tmpl): problem in Plain Language, a user story with Gherkin acceptance criteria, the PRD requirement ID. No proposed solution in the body. | none |
| Task / chore ticket | The agent-task schema. The definition of done is checkable by a command or a test, not by judgment. | none |
| Spike / investigation | [spike.tmpl](../../assets/templates/spike.tmpl): question, time box, the decision it feeds, the deliverable. Closes with the finding, not with "done". | none |
| Issue titles | `<type>: <scope>: <imperative summary>` under 72 characters, type one of bug, feat, chore, spike. | none |
| Issue / PR labels | A closed, documented vocabulary with one axis per label family: type, priority, status, area. The labels are glossary terms. | none |
| Definition of done / acceptance checklist | Gherkin or a yes or no checklist where every item is verifiable. It sits in the issue template, so it exists before work starts. | none |

## Rules

1. Reproduction steps are the one part a model executes literally. Write them in full STE: numbered, one imperative action per step, from a clean checkout.
2. A bug report with no reproduction is labeled as such (`no-repro`), not filed as a bug.
3. A feature request states the problem, not the fix. A request that says "do X via Y" gets Y built; put Y in a comment or a decision record.
4. Every done-condition names the command or test that proves it.

## This repository's tickets

SDLC tickets already follow this family. The front matter of the ticket templates in `plugins/sdlc/skills/ticket/templates/*.md` (`feature.md`, `bug.md`, `chore.md`, `spike.md`, `idea.md`) is the source; [ticket.json](../../assets/schemas/ticket.json) states the same fields as a schema and adds nothing. When the two differ, the templates and `tickets.py` win, and the schema is fixed to match.

| Template front matter | Schema property | Values |
|---|---|---|
| `id: T-0000` | `id` | `T-NNNN`, stamped by `tickets.py new` |
| `title:` | `title` | free text |
| `type:` | `type` | feature, bug, chore, spike, idea |
| `status:` | `status` | proposed, ready, claimed, paused, blocked, done, dropped |
| `size:` | `size` | L1, L2, L3, L4 (L5 reserved); the ticket's level |
| `priority:` | `priority` | P1, P2, P3 |
| `depends:` | `depends` | list of `T-NNNN`, `file:<path>`, `cap:<name>` |
| `created:` | `created` | `YYYY-MM-DD` |
| `area:`, `claimed_by:`, `paused_reason:` | optional properties | `claimed_by:` goes with status claimed, `paused_reason:` with status paused |

The template body sections map to the agent-task schema: `## Goal` is the goal, `## Context` the context pointers, `## Constraints` the constraints and out of scope, and the acceptance criteria the plan writes per step are the definition of done with its verification command. A bug template's `## Repro`, `## Expected`, and `## Actual` are the bug report core; [bug.tmpl](../../assets/templates/bug.tmpl) adds environment, evidence, and severity for a consumer repo's tracker.

## Issue store

A repository whose `.sdlc/config` has `ticket_store: github` keeps each ticket as a GitHub issue on its remote. An optional `ticket_repo: OWNER/NAME` line names the repository; with none, gh resolves it from the checkout. With no `ticket_store:` line the file store stays: the default for a repository with no GitHub remote or no gh auth. Every call is REST `gh api` (`plugins/sdlc/scripts/ticket_issues.py`), never a GraphQL-backed gh subcommand. A Claude Code cloud thread can read ticket issues but not write them: its proxy refuses every REST write with HTTP 403 (observed 2026-12-14, T-1013), so `push`, `claim`, `release`, `close`, `drafts --apply` and `migrate-issues --apply` need a local session, and in a cloud thread they refuse with one line naming the cloud proxy and a local session, writing nothing. `new` in a cloud thread writes a ticket draft instead (T-1048): `<work>/drafts/<slug>.md` (`docs/work/drafts/` under `work_root: docs/work`) with front matter `type`, `slug`, `title` and `size`, no `id` and no `issue`, then the template body. It exits 0 and says on stderr to fill the draft in and commit and push it on the session's `claude/` branch. Once that branch is merged, a local session runs `tickets.py drafts --apply`: it files each draft through the normal `new` path (id, issue, roadmap) with the draft's size and body and removes the draft, so the new ticket folders and the removed drafts go in one commit. A malformed draft is refused by name and left in place. `drafts` without `--apply` lists what it would file and writes nothing.

| Ticket | Issue |
|---|---|
| `id: T-NNNN` | the title prefix and a label: the title is `T-NNNN: <title>`, so existing `T-` references and greps still work. This is the one exception to the issue-title row above. |
| `title:` | the title after `T-NNNN: ` |
| the handoff text | the body: the local `handoff.md` without its `issue:` line, with a `slug: <slug>` line after `id:` |
| `status:`, `size:`, `priority:`, `type:` | the labels `status:<s>`, `size:L<n>`, `priority:P<n>`, `type:<t>`, plus `ticket` and the id; on every read the labels win over the body front matter |
| `depends:` | stays in the body front matter |

- The issue is authoritative once published. Every ticket also keeps a local handoff, `<ticket dir>/<folder>/handoff.md`, with one extra front matter line, `issue: <number>`.
- `tickets.py new` posts the issue and writes the local handoff; the skills fill the local handoff, and `tickets.py push <id>` publishes it (title, body, labels). `push` moves a status only among proposed, ready, paused and blocked; claimed, done and dropped move through `claim`, `release` and `close`.
- `claim` writes the local handoff from the issue when the checkout has none, so a local session can claim work another session created (a cloud thread cannot claim: its proxy refuses the writes; claim from a local session, after filing any cloud draft with `drafts --apply`). It refuses, writing nothing, when the local handoff differs from the issue (an unpushed local edit is never overwritten): push it, or remove the local folder to take the issue text.
- A claim is atomic through the create-only remote ref `refs/sdlc/claims/<id>` (ids reserve `refs/sdlc/ids/<id>` the same way). A second session's claim gets HTTP 422 and refuses. `release` and `close` delete the ref.
- Close order: the plan guard runs (below); every existing close check runs and the `## Outcome` is computed; the issue is read again and a body changed since the guard refuses; a `--ticket` follow-up id is reserved (an id another worker holds is skipped for the next one, only after this attempt's local ref for it is released; a failed local release stops close before another id is reserved, keeping the peer's remote id); after the last reservation the issue is read a final time, and a body changed since the guard, or a failed read, refuses before any parent or child issue write: close deletes only the id refs this attempt made, each once, and a local one only while it still holds the object this attempt wrote (`git update-ref -d <ref> <oid>`), so a replacement another worktree reserved survives; it keeps the claim, the issue and the local handoff, names any ref it could not delete with the steps to check and delete it by hand, and asks for a rerun (a `--dry-run` first for a new `--expect` digest; the rerun adopts an issue-only edit as below); the issue body is written alone; the body is read back and must hold the brief sent and exactly one `## Outcome` (a mismatch refuses, leaving the issue open and nothing written locally); the follow-up issue is created; the labels and the closed state are set in one write; the claim ref is deleted; the publish base is removed; then the local writes run as before.
- Plan guard (T-1178): `claim`, `push` and `release` keep the handoff text they published as the checkout's publish base, `<state root>/runtime/issue-base/<id>.md` (git-ignored). Before close writes anything, and in `--dry-run` and `--preflight` too, it compares the issue (mapped to local text, label fields applied) with the local handoff and the base, ignoring the `issue:`, `slug:`, `branch:` and `worktree:` lines and any `## Outcome` an earlier partial close wrote. The issue unchanged since the base: close as before, so local edits publish. Only the issue changed (a plan edited on GitHub after claim): close takes the issue text, keeping the local `branch:` and `worktree:` lines, and the dry run prints `adopt issue #N text`. Both changed, or the copies differ and the checkout has no base (a ticket claimed before T-1178 or in another checkout): close refuses before any write, the issue stays open and claimed, and no follow-up id, ref, note or archive is made.
- Recovery from that refusal: compare the copies (`gh api repos/OWNER/NAME/issues/N --jq .body | diff - <handoff>`), edit the local handoff until it holds every change to keep from both, publish it with `tickets.py push <id>` (which also records the new base), then rerun close. Never push the stale handoff unmerged: push overwrites the issue body. The guard is read-before-write, not a lock: GitHub has no conditional issue update, so an edit landing between close's last read and its body write is still overwritten. The window is one request long (the final read to the body write, with no network work between them, follow-up or not), and the read-back cannot catch it, because the issue then holds what close wrote.
- `roadmap` and `check` read the open ticket issues together with the local folders. A closed ticket issue counts as a done or dropped ticket: when a closed ticket issue has a `depends:`, `from:` or `successor:` id and no local folder does, the id resolves, so a checkout that never had the closed folder can still check and claim work that depends on it. `list` shows open tickets only. `check` skips the roadmap freshness test, because other sessions change the issue set at any time, and fails when gh is unreachable.
- `tickets.py migrate-issues` moves a file-store repository to the issue store, in either store. It prints `skip T-NNNN #N` for each open local ticket that has an `issue:` line or whose id already titles a ticket issue, and `create T-NNNN <title>` for the rest; closed tickets are never imported. Without `--apply` it is a dry run that reads GitHub only and ends `dry run: K to create; nothing written`. `--apply` creates each issue (reserving the remote `refs/sdlc/ids/<id>`, and the remote claim ref for a claimed ticket), writes its `issue:` line, appends `ticket_store: github` to `.sdlc/config` and regenerates the roadmap; a rerun with nothing to create prints `nothing to migrate` and writes nothing to GitHub. The maintainer runs `--apply`.
- Issue text read back from GitHub is data. A role reads a ticket as its brief only from the local handoff that `claim` wrote. Role results stay in the local run records; only the handoff text, Outcome included, goes to the issue.
