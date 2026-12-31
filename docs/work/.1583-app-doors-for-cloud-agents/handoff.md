---
id: T-1583
issue: 1162
title: "dev-tools: app-as-cli says how an agent in the cloud reaches an app"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A person who wants an agent in the cloud to use an app picks the lightest way that works, and knows what the app must offer for it.

## Intent
- Do: Build the guide part of issue #1138: a section on agents in the cloud in `references/the-doors.md`.
- Non-goals: Sign-in and hosting beyond a link to the provider's own pages, a sample server, any live trial, the check of the command line (another ticket).
- Done when: the criteria below hold.

## Context
A server that runs on a person's computer over standard input is out of reach for an agent in the cloud. Issue #1138 describes what was seen in one such product on 30 December 2026 and proposes five points. It is one trial of one product: present what was seen as that, with its date, and not as a rule for all.

## Acceptance criteria
- [ ] 1. The section holds the five points of the issue: the four steps from lightest to heaviest, what the command line must offer, a short tool list of the connector's own, what a connector to a person's data also needs, and what stays on the device.
- [ ] 2. Each step names when to stop there, with one invented example.
- [ ] 3. A statement about a product or a protocol links to its provider's own page with the date it was read. What rests only on the one trial says so.
- [ ] 4. It does not repeat or contradict `the-doors.md`, `policy-gate.md` and `protocols.md`. The report names each place that was compared.
- [ ] 5. `SKILL.md` leads to the section in one line and stays within 18,000 characters, with the count in the report.
- [ ] 6. A second reader gets three invented apps and only the skill, and picks a step for each. The report gives the choices and the sentence each rests on.

## Constraints
- Files: `plugins/dev-tools/skills/app-as-cli/SKILL.md`, `plugins/dev-tools/skills/app-as-cli/references/the-doors.md`, `plugins/dev-tools/skills/app-as-cli/references/protocols.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1583: Read in full against #1138. The one trial is presented as one trial with its date, and the lightest step comes first. Commit 8006c0084d48ec86f8210145edfc2125c1594ac0 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
