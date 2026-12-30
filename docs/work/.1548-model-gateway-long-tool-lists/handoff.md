---
id: T-1548
issue: 1099
title: "dev-tools: model-gateway explains long tool lists and accepts a schema part that is stated once"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A project that runs one agent on two providers knows how each loads tools on demand, and a tool that states a repeated part once works with the core.

## Intent
- Do: Make points 1, 2, 4 and 5 of issue #1083: the section on long tool lists in `references/tools.md`, `tool_search` in `references/openai-responses.md`, references inside one schema in `core/schema.ts`, and the test for the limit on calls sent together.
- Non-goals: Point 3 of the issue, the first live run: it costs money, needs a key and its own yes. No call to a provider, no key in a file, test or log. No new provider.
- Done when: the criteria below hold.

## Context
Read issue #1083 first. The pages of the two providers are the source: read them again on the day you write, and leave out what they do not say. `prepareSchema` in `core/schema.ts` refuses `$ref` today. `references/cost.md` states the rule that nothing runs when the counter does not answer, and that several calls need one step that adds and checks.

## Acceptance criteria
- [ ] 1. The section says for each fact where and on which day it was read, and that loading on demand is an ability of one model in the catalog, never something the core assumes.
- [ ] 2. A model without that ability gets the plain list or an error that names the ability. A test shows that no tool is lost silently, and fails without the rule.
- [ ] 3. `prepareSchema` accepts a reference to `$defs` in the same schema, or writes it out: the guide says which and why. Tests hold a nested reference, one definition used twice, and a reference beside other keys.
- [ ] 4. A reference to another file or address, one to a missing definition and one that contains itself each end in an error that names the place. One test for each.
- [ ] 5. A test sends several calls at once against one counter near its limit: together they never pass the limit. Another shows that nothing runs when the counter does not answer. Both fail without the rule they test.
- [ ] 6. `references/not-tried.md` stays true: no line is struck out without a live run, and what is new and never tried live is added.
- [ ] 7. No test opens an address outside the machine. The size of `SKILL.md` stays under its limit and its description does not change.

## Constraints
- Files: `plugins/dev-tools/skills/model-gateway/references/tools.md`, `plugins/dev-tools/skills/model-gateway/references/openai-responses.md`, `plugins/dev-tools/skills/model-gateway/references/anthropic-messages.md`, `plugins/dev-tools/skills/model-gateway/references/cost.md`, `plugins/dev-tools/skills/model-gateway/references/not-tried.md`, `plugins/dev-tools/skills/model-gateway/core/schema.ts`, `plugins/dev-tools/skills/model-gateway/core/catalog.ts`, `plugins/dev-tools/skills/model-gateway/tests/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1548: Read in full and tested in batch 5. The guide explains long tool lists, and the adapter accepts the schema part. Commit 7c1838be30c7076b5560b0e27b1e4871962243d0 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
