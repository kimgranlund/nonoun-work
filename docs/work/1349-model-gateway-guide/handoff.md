---
id: T-1349
issue: 728
title: "dev-tools: model-gateway, the guide, provider pages and an audit for existing gateways"
type: feature        # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1348]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-26
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1349-t1349
worktree: ../nonoun-work.wt/T-1349-t1349
---

## Goal
An agent with the skill `model-gateway` can plan, build or review a project's own gateway from the skill alone.

## Intent
- Do: the guide around the core and the test kit: when a gateway is needed, the build order, one page per topic, one page per provider, an audit list and the alternatives.
- Non-goals: new code beyond repairs; choosing or ranking models; live calls.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/dev-tools/model-gateway.md`, accepted on 2026-12-26 from research and four answers on #715 (T-1342). The two tickets before this one built the core, the example adapters and the test kit in `plugins/dev-tools/skills/model-gateway/`. The maintainer's rule: the skill is for building your own without dependencies, and it may list others.

## Acceptance criteria
- [ ] 1. `SKILL.md` starts with whether a gateway is needed. A project with one provider is sent to the transcript, the catalog, the errors and the test kit, and told that it can leave the neutral form out.
- [ ] 2. The build order is: one adapter with a tool loop, transcript, second adapter, change between turns, errors, fallback, usage. Each step names the test that shows it is done.
- [ ] 3. The topic pages cover the transcript, streaming, errors, setup, cost and caching, and safety, and link the code instead of repeating it. They hold these points from the answers: a changed prompt or tool list has the effect of a changed model; what a failed turn already changed; limits on spending counted before the call; cache reads and writes shown for every call; no provider text in logs; one builder for client and proxy; what is live is compared with what is in the repository.
- [ ] 4. One page per provider: wire facts, limits, the official address and the day it was read. The skill tells the reader to read the official page again first.
- [ ] 5. The audit is a list of the rules for an existing gateway, each with what to look for, how to try it with the kit and how bad a miss is. It is tried once on the example gateway of the test kit and finds its planted faults.
- [ ] 6. A new default model is accepted on the project's own recorded tasks and not on the format alone.
- [ ] 7. The streaming page names every way a stream can end, and only one of them means finished. The guide covers a service that disappears after the page looked ready: the old "ready" label goes, the unsent text stays, nothing is sent again without the person, and no paid fallback starts by itself. (Two later answers on #715.)
- [ ] 8. The alternatives are listed with when to choose them and the day they were looked at.
- [ ] 9. One list says what was never tried live. The page that starts the skill matches the routing prompts that the core ticket added; they are not run, because a run costs money.

## Constraints
- Every claim about a provider has a source and a date, or is marked as advice.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/model-gateway/**`, `docs/planning/dev-tools/model-gateway.md`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`
