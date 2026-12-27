---
id: T-1348
issue: 727
title: "dev-tools: model-gateway, three example adapters and a test kit with planted faults"
type: feature        # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1347]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-26
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1348-t1348
worktree: ../nonoun-work.wt/T-1348-t1348
---

## Goal
A project has a worked adapter for each of three provider formats and a test kit that finds the faults real projects had, in its own gateway or a bought one.

## Intent
- Do: example adapters for OpenAI Responses, Anthropic Messages and Google Interactions, a fake server, recorded answers, tests for every pair, planted faults and a `doctor` command.
- Non-goals: every feature of a provider; Bedrock and Vertex AI; live calls in this build; a proxy server.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/dev-tools/model-gateway.md`, accepted on 2026-12-26 from research and four answers on #715 (T-1342). Read "Where the providers differ", "Streaming", "Tests" and the table in "What the answers changed" first. Read each provider's official page again before writing its adapter, and note the address and the date in the file. Where a page and the plan disagree, the page wins and the plan is corrected.

## Acceptance criteria
- [ ] 1. Each adapter only turns a neutral request into a wire request and wire events into neutral events. It makes no call, retries nothing and reads no settings. A file header names the official pages and the day they were read.
- [ ] 2. Recorded answers for each format, written for this skill with made-up content: text, one call, two calls at once, reasoning with a call, refusal, cut off, an error before and inside the stream, an unknown event. The files say that they were written from the documentation and not recorded live.
- [ ] 3. The fake server runs on the local machine, waits, goes silent, breaks off, answers 429 and 529 with a wait time, sends an error status with a JSON body to a streaming call, and sends rubbish.
- [ ] 4. Every pair of adapters, both ways: a talk with a tool loop from one goes on at the other. The test checks pairs, ids, order, and that no signature arrives at the wrong provider.
- [ ] 5. The planted faults of the plan and of the answers each turn the kit red: dropped signature, swapped results, cache counted twice, a stream without its end taken as success, an unchecked status, cut arguments that become an empty object, a setting dropped without a word, a key sent to another provider, a tool that runs twice after a retry, a redirect that is followed, a lost path behind a proxy, an error inside the stream after which the gateway still reports "complete", a token limit inside a tool call after which the turn ends as if it were fine.
- [ ] 6. The kit runs against another gateway through one small file that the project writes. An example shows it with a gateway that is not ours, and that one fails at least one planted fault on purpose.
- [ ] 7. `doctor` checks each role: key set, address allowed, model known at the provider, one tiny call, one tool call, one schema. A missing key and a service that cannot be reached are two different messages. It says what a run costs before it calls, calls only with `--live`, and lists what it did not check. Tested against the fake server.
- [ ] 8. Usage has five numbers (input without cache, cache read, cache write, output, reasoning inside output) and keeps the provider's own object. A test compares the three ways of counting.

## Constraints
- No real call to a provider, no key in a file, a test or a log.
- The tests run in the job that the core ticket added; `check.sh` stays as it is.
- No package. Test files hold no private or real talk.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/model-gateway/**`, `docs/planning/dev-tools/model-gateway.md`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`
