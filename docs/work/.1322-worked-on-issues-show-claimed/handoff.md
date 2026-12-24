---
id: T-1322
issue: 695
title: "sdlc: a GitHub issue that is being worked on carries the label status:claimed"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1322-t1322
worktree: ../nonoun-work.wt/T-1322-t1322
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Whoever looks at a repository's issues sees which ones somebody is working on now, also when the issue is not a ticket itself.

## Context
The maintainer asked for this on 2026-12-24. With `ticket_store: github` a ticket's own issue already gets `status:claimed` on `claim` and `status:ready` on release (`ticket_issues.labels_for`). Two kinds of issue stay unmarked:

- A plain issue that a person or another agent filed and a ticket solves. Several issues may go into one ticket; they are named only in the ticket's text.
- An issue that a `live` or `hybrid` session works on without a ticket.

The label is also made without a colour, so it looks like every other label. In a repository that keeps its tickets in files, SDLC writes nothing to GitHub today, and that stays so unless the repository asks for it.

## Acceptance criteria
- [ ] 1. A handoff may have `source_issues: [612, 613]` in its front matter: the plain issues it solves. `tickets.py check` reports an entry that is not a number. A ticket without the line behaves as before.
- [ ] 2. With `ticket_store: github`, `tickets.py claim` and `lanes.py open --claim` also put `status:claimed` on each source issue. A release takes it off again. Closing the ticket takes it off too and does not close the source issue: the output names the issues that are still open. Other labels, the title and the body are never changed.
- [ ] 3. `tickets.py mark <issue> claimed` and `tickets.py mark <issue> free` do the same for one issue without a ticket, and refuse a closed issue, a pull request and an issue that is itself a ticket, for which `claim` is the way. Marking one that is marked already says so and exits 0.
- [ ] 4. In a repository without `ticket_store: github` a new config line `issue_labels: on` allows criteria 2 and 3. Without it `mark` refuses and names the line, and claiming a ticket calls `gh` never.
- [ ] 5. A label that GitHub refuses or a missing network never stops a claim, a release or a close of the ticket: one warning line names the issue and the `mark` command to run later. A cloud thread that may not write gets the same line.
- [ ] 6. When SDLC first makes `status:claimed` in a repository, it gets the colour `fbca04` and the description "Being worked on now". An existing label keeps its own.
- [ ] 7. `agents/live.md` and `agents/hybrid.md` say in one line each: mark an issue before working on it without a ticket, and free it when done or dropped. `agents/factory.md` says that a ticket made from plain issues names them in `source_issues:`. The ticket skill and its template name the key.
- [ ] 8. `tickets.py issues --claimed` lists the open issues with the label whose ticket is not claimed or that have no ticket, with the time the label was set, so that a forgotten mark is found. It changes nothing.
- [ ] 9. Selftest cases on the fake `gh` cover each rule, and each fails without it.

## Constraints
- Out of scope: assignees, projects and boards, labels for other states, closing source issues, and running `mark` from a hook.
- Selftests use the fake `gh` only. No real GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/scripts/ticket_issues.py`, `plugins/sdlc/agents/factory.md`, `plugins/sdlc/agents/hybrid.md`, `plugins/sdlc/agents/live.md`, `plugins/sdlc/adapters/codex/agents/sdlc-factory-l1.toml`, `plugins/sdlc/adapters/codex/agents/sdlc-hybrid-l1.toml`, `plugins/sdlc/adapters/codex/agents/sdlc-live-l1.toml`, `plugins/sdlc/skills/ticket/**`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`, `plugins/sdlc/AGENTS.md`

## Outcome

2026-12-24 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 1f39902a3554
- Changed: see commits
- Commits: 726afca T-1322: a GitHub issue that is being worked on carries status:claimed; 22ce804 T-1322: record lane T-1322-t1322
- Check: 1 `source_issues:` in front matter, `check` reports a non-number, a ticket without the line behaves...: pass
- Check: 2 claim and `lanes.py open --claim` mark, release and close free, close leaves the issue open and n...: pass
- Check: 3 `mark <issue> claimed` and `free`, refusals, already marked exits 0: pass
- Check: 4 `issue_labels: on` in the file store; without it `mark` refuses and names the line and a claim ne...: pass
- Check: 5 a refused label or no network never stops claim, release or close; one warning line names issue a...: pass
- Check: 6 first creation of the label gets `fbca04` and "Being worked on now"; an existing label keeps its own: pass
- Check: 7 agent files, ticket skill and template: pass
- Check: 8 `tickets.py issues --claimed`: pass
- Check: 9 selftest cases on the fake `gh` cover each rule and each fails without it: pass
- Follow-up: decide: plugins/sdlc/scripts/lanes.py:2897 also :2917 and :2371, and... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/tickets.py:2891 two tickets naming one source... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/tickets.py:2891 a failed free of an already... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/tickets.py:2937 issues --claimed has no... -> notes.md
- Follow-up: note: docs/assets/schemas/ticket.json does not name source_issues, while... -> notes.md
- Follow-up: note: /tmp/null is a stray output file from one of my gate reruns; the... -> notes.md
