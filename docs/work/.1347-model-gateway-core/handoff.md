---
id: T-1347
issue: 726
title: "dev-tools: model-gateway, a core without packages to copy into a project"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1346]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-26
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1347-t1347
worktree: ../nonoun-work.wt/T-1347-t1347
---

## Goal
A project can copy a small core for talking to several model providers, without packages, and its tests show that it holds.

## Intent
- Do: the skill folder `model-gateway` with a short `SKILL.md`, the core in TypeScript and its tests: event parser, schema reducer and checker, transcript, error kinds, catalog.
- Non-goals: adapters and the fake server (next ticket); the full guide (the one after); a published package; live calls.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/dev-tools/model-gateway.md`, accepted on 2026-12-26 from research and four answers on #715 (T-1342). Read "Design", "Tools and schemas", "Transcript", "Streaming", "Errors, retry and fallback" and "What the answers changed" first. Provider facts there were read on 2026-12-26 and never tried live.

## Acceptance criteria
- [ ] 1. TypeScript modules with `fetch` and web streams only, no package. Only types that can be removed, no enums, namespaces or parameter properties, so that Node 22.18 and newer run the files without a build step. The core uses no Node module, so a browser or an edge function can use it once the types are stripped; the page says how. The tests use Node's own test runner and nothing that has to be installed, and pass on Node 22 (as in CI) and on the newer Node of the machine. The types are checked once by hand, in strict mode, with a TypeScript that is already on the machine; the command and result stand in the report. That check is no part of the repository's check, because it would need a package.
- [ ] 2. The event parser follows the standard (three line ends, several data lines, comments, an unfinished last event). A test cuts each of the skill's own sample streams, made for the parser and tied to no provider, at every byte and gets the same result, also inside a UTF-8 character.
- [ ] 3. The schema part reduces a full schema to what all providers accept in strict mode, reports each limit it took out, and checks arguments against the full schema, nested parts included. A keyword it does not know is an error with its path, never ignored. An object that arrives as a JSON string is a clear error for the model.
- [ ] 4. The transcript keeps each answer twice, neutral and exactly as it came, and only appends. Same origin gets the same bytes back. Another origin gets no reasoning, new call ids joined with their results, by id and order rules that the target adapter passes in (tested here with two made-up targets), and an error result for a call that never ran. When the history before a turn, the prompt or the tool list changes, the reasoning of all kept turns is left out, also for the same model.
- [ ] 5. The error kinds cover the table in the plan and also: ended without its final event, cut inside a tool call, tool input that is not JSON, history changed, stopped at an own limit, setting not supported. For each kind one function says: same model again, other model, or stop.
- [ ] 6. The catalog maps roles to models. Abilities can be rules that depend on each other, such as a forced tool only without thinking. An unknown model, a setting the model lacks and a role without a model fail at start with a message. It holds the name of a key variable, never a key, and the provider follows from the model, never from which key is set.
- [ ] 7. Retry lives in one place, with a limit of tries and a deadline, obeys the wait time of the provider, and starts nothing again after output was shown or a tool ran.
- [ ] 8. Each rule in 2 to 7 has a test that is red when the rule is taken out. One job in `plugins/sdlc/scripts/check.sh` runs all tests of the skill folder, so that the next tickets add tests without touching that file. `check.sh --changed` picks the job when any file of the skill's code or tests changes, also one added later, and a test shows it. The header of `check.sh` and the job list in `docs/references/sdlc-internals.md` name it, and the missing `input_request` job is added there too.

## Constraints
- Small beats complete: the plan guesses about 60 lines for the parser and 100 for the checker. Say in the result what grew and why.
- Written for a reader who will own the code: short functions, comments only for reasons.
- `SKILL.md` says at the start when no gateway is needed, and that nothing was tried live.
- The model may start this skill. Its description has at most 200 characters, and the total of the model-visible `dev-tools` descriptions stays at or below 2,450. Shorten the longest ones where needed and keep every trigger phrase and every "NOT for".
- `scripts/context_review_probes.json` gets exactly two prompts that should reach the skill ("add Gemini beside Claude", "our gateway loses tool calls") and one that should not (a single call to one provider): `scripts/check-packaging.py` accepts no other number. Do not run the probes: they cost money.
- In Bash calls use full literal paths, for your own files and in what you report.
- Build in two stages, because other tickets change the shared check files at the same time. Stage 1: everything inside the skill folder and its changelog entry. Packaging is red until stage 2, because the routing prompts are missing; name that in the report and end with status done for stage 1. Stage 2, when the parent sends it: take in main, then the shortened descriptions, the prompts, the one job (T-1350 adds one list for tests of all plugins; use it when it is there), and the documents. The files of stage 2 are `scripts/context_review_probes.json`, `plugins/dev-tools/skills/*/SKILL.md`, `README.md`, `plugins/dev-tools/AGENTS.md`, `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`, `scripts/skill-independence.json` and `docs/references/sdlc-internals.md`; the parent claims them.
- Files: `plugins/dev-tools/skills/model-gateway/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-27 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 2290654fef57
- Changed: see commits
- Commits: fbfbf2f T-1347: tests for two untested rules; 0692d6e T-1347: model-gateway core
- Check: 1 TypeScript modules, no package, erasable syntax, no Node module in the core, tests on Node's runn...: pass
- Check: 2 event parser follows the standard, sample streams cut at every byte: pass
- Check: 3 schema reducer and checker: pass
- Check: 4 transcript: pass
- Check: 5 error kinds and next step: pass
- Check: 6 catalog: pass
- Check: 7 retry: pass
- Check: 8 each rule of 2 to 7 has a test that is red without it, one job runs all tests, `--changed` picks ...: pass
- Deviation: loosened check approved: kim: "Advisor decides" (27 Dec, landing stops). advisor review: approved. Both failing jobs (context_review, packaging) have one cause: the gate puts back the routing prompts of main, which cannot list a skill that this lane adds. With the old check.sh, check_select.py and skill-independence.json and only the three new prompts added, both jobs pass. The prompts changed by addition only (303 to 306), and the other three files add one job, one wider selection and one entry and remove nothing.: gate files: plugins/sdlc/scripts/check.sh, plugins/sdlc/scripts/check_select.py, scripts/context_review_probes.json, scripts/skill-independence.json: main's own checks refused the change
- Follow-up: note: plugins/dev-tools/skills/model-gateway/core/schema.ts:100 replacing... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/model-gateway/core/events.ts:48 without if... -> notes.md
