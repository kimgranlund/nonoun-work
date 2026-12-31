---
id: T-1626
issue: 1255
title: "sdlc: a builder keeps its cache for one hour also when agent teams are on"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A builder that waits for a long check does not pay for its conversation again, in every Claude Code session.

## Intent
- Do: Let `dispatch.py prepare` and `solo_run.py` print no `name` for a solo when the session has agent teams turned on, and let every later step find that agent by its id.
- Non-goals: Other roles; another lifetime; a change to settings of the user; a change for sessions without agent teams or for Codex.
- Done when: the criteria below hold.

## Context
T-1542 put `experimental: cacheTtl: 1h` into the four solo agents. In a session with `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` it has no effect. An agent started with a `name` becomes a teammate there (https://code.claude.com/docs/en/sub-agents, "Subagent names"), and the list of fields that a teammate takes from its definition does not hold this one (https://code.claude.com/docs/en/agent-teams, "Use subagent definitions for teammates"). Tried on 31 December with Claude Code 2.1.354: the same agent without a name wrote 64,962 tokens as `ephemeral_1h_input_tokens` and 0 as five minutes, and with a name 0 and 70,192. A real builder wrote all of its 529,036 tokens for five minutes.

## Acceptance criteria
- [ ] 1. With `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` the printed JSON for a solo has no `name`. Without the variable, with another value than the host takes as on, and for every other role it is the same as today. One case for each.
- [ ] 2. `record`, `advance`, `prune`, `resume`, `status` and the board work for a solo without a name, by its agent id. The lines they print for `TaskStop` and `SendMessage` hold the id. One case for each command.
- [ ] 3. Before `record` knows the id, no command prints a line with a name that does not exist.
- [ ] 4. `fanout.py` prints its solos by the same rule.
- [ ] 5. The guides that say to copy `name` say what to do when none is printed, in one sentence each.
- [ ] 6. Left open for nonoun-author: a real builder in a session with agent teams, whose transcript shows one hour writes and a read after a pause of more than five minutes.

## Constraints
- Files: `plugins/sdlc/scripts/dispatch.py`, `plugins/sdlc/scripts/solo_run.py`, `plugins/sdlc/scripts/fanout.py`
- Shared: `changelog.d/**`, `plugins/sdlc/agents/factory.md`, `plugins/sdlc/agents/hybrid.md`, `plugins/sdlc/skills/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1626: Read in full and checked on a Mac together with #1262 and #1263. Every job of the long check passed. The live proof of the one hour cache goes to #1086, with the next real builder. Commit c36475ec7cef424482c5610841f7c702e8c97110 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
