---
id: T-1319
issue: 692
title: "sdlc: the session agents use waiting time, hold readers and writers apart, and clean up worktrees"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1319-t1319
worktree: ../nonoun-work.wt/T-1319-t1319
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A session run by `factory`, `hybrid` or `live` moves the next work forward while roles run, without disturbing them, and leaves no finished worktree behind.

## Context
The maintainer asked for this on 2026-12-24. This repository's own session agent has worked this way since the same day: `.claude/agents/nonoun-author.md`, section "While work runs". The three shipped session agents have parts of it. `agents/factory.md` has write areas, prune, sweep and "stay thin"; it says nothing about using the wait, about the line `dispatch.py record` prints when files changed while a read-only role ran (T-1300), or about `gate_files:` (T-1298). `hybrid.md` refers to the factory for lanes. `live.md` closes its own lane after a merge and has no regular clean-up.

Every line of a session agent is paid for on every turn, and `factory.md` already has 34,000 characters. So the rules get one home that is read when needed, and each agent gets a few lines and the path.

## Acceptance criteria
- [ ] 1. `plugins/sdlc/references/while-work-runs.md` holds the rules in plain words, in three parts: use the wait, readers and writers, clean up. Each rule says which of the three modes it is for.
- [ ] 2. Use the wait: reread the next ticket against the present code and correct what has become wrong or cannot be proved; build the proof a later approval needs, tried on a copy with planted mistakes; draft the release report outside the checkout; give a long read to one read-only agent on a cheaper model and bring back a short ranked list; ask for an approval as soon as its evidence exists. Landing finished work comes first.
- [ ] 3. Its limits: during a landing nothing in the main checkout changes; a lane is not touched while its verifier works, nor a script that a running role uses; drafts stay in scratch and are applied between two landings; no heavy test runs when the load average is near the core count; at most one preparing agent at a time; no paid call, push, tag, new ticket or widened ticket without the approval it needs today. With no ticket waiting, the session prepares nothing and says so in no more than one line.
- [ ] 4. Readers and writers: one writer per lane and at most `max_writers:` at once; no new writer while finished lanes wait for a check or a landing; readers are not limited in number, and a role that only reads is started as one. When `dispatch.py record` says that files changed while a reader ran, the session finds out who changed them before it lands anything. A stop of `lanes.py finish` for a loosened check or a changed gate file goes to the person, and `--approved` takes only the person's words.
- [ ] 5. Clean up: at session start, and after the last landing of a group, the session runs the preview of `lanes.py sweep` and then `--apply`, and does the same with the temporary trees of `wtroot.py sweep`. It removes nothing that has uncommitted or unmerged work, that another session or the host owns, or that a script refuses: it names the path to the person. `live` does this for its own lanes only.
- [ ] 6. `factory.md`, `hybrid.md` and `live.md` each get at most 700 characters more than on the base: the rules that must hold without opening the reference, and its path. What the reference now says is removed from `factory.md` where it was said twice.
- [ ] 7. A `check.py` item requires the path and the key phrases in the three agents and the reference, with negative controls: each phrase removed is flagged. The Codex agents are generated again and `codex_roles.py generate --check` passes.
- [ ] 8. Every command the reference names was run once as written in a scratch repository, and the report shows its output.

## Constraints
- Out of scope: hooks and scripts that enforce these rules, `.claude/agents/nonoun-author.md`, the talk block, and models or effort.
- A live run of the changed agents is paid and needs the maintainer's word. Without it the report lists the behavior as unverified.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/agents/factory.md`, `plugins/sdlc/agents/hybrid.md`, `plugins/sdlc/agents/live.md`, `plugins/sdlc/references/while-work-runs.md`, `plugins/sdlc/scripts/check.py`, `plugins/sdlc/adapters/codex/agents/sdlc-factory-l1.toml`, `plugins/sdlc/adapters/codex/agents/sdlc-hybrid-l1.toml`, `plugins/sdlc/adapters/codex/agents/sdlc-live-l1.toml`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`, `plugins/sdlc/AGENTS.md`

## Outcome

2026-12-24 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 8a9fa4e8993e
- Changed: see commits
- Commits: 6402d28 T-1319: session agents use the wait, hold readers and writers apart, clean up; cb8ad9b T-1319: record lane T-1319-t1319
- Check: 1 `references/while-work-runs.md` holds the rules in three parts, each rule with its modes: pass
- Check: 2 Use the wait: pass
- Check: 3 Limits: pass
- Check: 4 Readers and writers: pass
- Check: 5 Clean up: pass
- Check: 6 Agents at most 700 characters over base, rules plus path, duplicates removed from `factory.md`: pass
- Check: 7 `check.py` item with negative controls, Codex agents generated again: pass
- Check: 8 Every command the reference names run once as written in a scratch repo, output shown: pass
- Follow-up: decide: plugins/sdlc/agents/factory.md:59 narrowed "keep writers out of it... -> notes.md
- Follow-up: decide: plugins/sdlc/agents/factory.md:61 runs lanes.py sweep --apply after... -> notes.md
- Follow-up: decide: plugins/sdlc/references/while-work-runs.md:47 says to read each... -> notes.md
- Follow-up: note: the builder report left out the sweep detail lines, which are the... -> notes.md
- Follow-up: note: the builder reports that check.sh --changed was never green in one... -> notes.md
- Follow-up: note: plugins/sdlc/skills/fanout/SKILL.md:81 still runs lanes.py sweep... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/check.py:1948 the the shipped files row only... -> notes.md
