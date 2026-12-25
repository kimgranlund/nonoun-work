---
id: T-1334
issue: 707
title: "dev-tools: app-as-cli covers saves that stop halfway and acts that cannot be undone"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1333]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-25
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1334-t1334
worktree: ../nonoun-work.wt/T-1334-t1334
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`app-as-cli` says how an app keeps its saves, its state beside the document and its final acts safe, for editors and for other apps.

## Intent
- Do: one page in `references/`, one test that a project can copy, and three corrections in the text there is.
- Non-goals: rules for databases and several users, since nobody who runs one has answered; a core as code; the checker (T-1333).
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/dev-tools/app-as-cli.md`, accepted on 2026-12-25 from two answers on #705. The two callers of a chat come from a comment on #193 that arrived after that issue was closed. Read "Proposal", parts 2 and 3, and "Where the answers differ" first. Today `plugins/dev-tools/skills/app-as-cli/references/the-doors.md` covers a save of one file only (write a temporary file, then rename it), and `policy-gate.md` decides by kind of act. T-1333 changes `SKILL.md` too, so build one after the other.

## Acceptance criteria
- [ ] 1. The page covers a write of several files and a list of them: the list is written last, a stop leaves the old state readable, and the next try finishes or starts again.
- [ ] 2. A small test with a small example runs from the skill: it stops the save at write 1, 2, 3 and so on and reads everything again after each stop. It is red for an example that writes the list first, and a project can copy it.
- [ ] 3. The page covers state beside the document (settings, saved items, device links, side files): a command and a row in the permission table, or a written reason why not.
- [ ] 4. The permission rules say that the decision looks at what a call would remove or replace now, also inside a batch and in a call that runs later, with the example of clearing first to get round a refused replace.
- [ ] 5. The page covers acts that cannot be undone or safely repeated: ask, refuse, keep a copy, or an id that makes the second run harmless.
- [ ] 6. A2 no longer asks for a declared inverse as the proof of undo: the proof is to run, undo and compare. The rule against a tool that runs a command line stays and names the one safe form, where the line runs under the caller of that way in. `protocols.md` ("In-app chat") says that one chat can hold two callers and that the chat sets which one, never the model: a line the person types runs as the person, and the calls of the model run as the agent. Its check: the model's request to remove something comes back as a proposal, the same line typed by the person applies directly, and a chat that marks the model's calls as the person's fails. The advice on the number of tools is marked as not measured.
- [ ] 7. The page says that its examples come from editors. `SKILL.md` links it and stays under its size limit.

## Constraints
- `SKILL.md` has 55 characters left since T-1333 landed (17,944 of under 18,000). Move text to `references/` instead of dropping a rule.
- Files: `plugins/dev-tools/skills/app-as-cli/references/lasting-acts.md`, `plugins/dev-tools/skills/app-as-cli/references/the-doors.md`, `plugins/dev-tools/skills/app-as-cli/references/policy-gate.md`, `plugins/dev-tools/skills/app-as-cli/references/protocols.md`, `plugins/dev-tools/skills/app-as-cli/references/registry.md`, `plugins/dev-tools/skills/app-as-cli/references/hardening.md`, `plugins/dev-tools/skills/app-as-cli/scripts/halfway_save_proof.py`, `plugins/dev-tools/skills/app-as-cli/SKILL.md`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`, `plugins/sdlc/scripts/check.sh`, `scripts/skill-independence.json`

## Outcome

2026-12-25 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: bae191ec7d7b
- Changed: see commits
- Commits: 727df85 T-1334: app-as-cli covers saves that stop halfway and acts that cannot be undone; ccab723 T-1334: record lane T-1334-t1334
- Check: 1 A write of several files and a list of them: pass
- Check: 2 A small test with a small example, red for list-first, copyable: pass
- Check: 3 State beside the document: pass
- Check: 4 Decide by what a call would remove or replace now, in a batch, later, with the clearing-first exa...: pass
- Check: 5 Acts that cannot be undone or safely repeated: pass
- Check: 6 A2 proof of undo, command line rule, two callers in one chat, tool count not measured: pass
- Check: 7 Examples come from editors; `SKILL.md` links the page and stays under the limit: pass
- Follow-up: fix-now: plugins/dev-tools/skills/app-as-cli/scripts/halfway_save_proof.py:1... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/check_select.py:364 PROOFS omits... -> notes.md
- Follow-up: note: docs/references/sdlc-internals.md:272 lists the proofs without... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/app-as-cli/references/policy-gate.md:35... -> notes.md
- Follow-up: note: the full check.sh --changed bae191ec7 was not rerun here no... -> notes.md
