---
id: T-1201
issue: 536
title: "design: G6 Validate Figma connector prerequisites, tunnel ownership and live status"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1201-t1201
worktree: ../nonoun-work.worktrees/T-1201-t1201
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Start the connector only in a capable session. Report the requested endpoint, actionable setup failures and verified subscription status.

## Context
Sources: #442, #443, #444, #445

The workflow in `plugins/design/skills/make-figma-agent-connector/SKILL.md` relies on its `scripts/start-bridge.sh` helper. Its caller assumes a small exit-code contract and a valid tunnel, and only checks the session after setup.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #442 Follow #442 Steps to reproduce with a stubbed 401 response. Also switch the list from preferred.invalid to other.invalid after the first read.
- #443 Repeat #443 Steps to reproduce using separate syntax, permission, missing-token and unknown diagnostics from the ngrok stub.
- #444 Run #444 Steps to reproduce with npm ci exiting 17, setup-tls exiting 18 and npm absent. Repeat with both prerequisites present.
- #445 Walk #445 Steps to reproduce with shell access and no session Monitor. Compare plugins/design/AGENTS.md with the skill entry point and numbered workflow.

## Expected
- #442 Select one HTTPS URL matching both upstream and requested hostname. Reject mismatches before printing connector values.
- #443 Only confirmed missing credentials warrant signup. Report other failed checks safely.
- #444 Check tools on demand and report failed preparation before any launch.
- #445 Stop unsupported sessions before launch and count only an open subscription in this session as connected.

## Actual
- #442 Reuse read the list twice and exited 0 with the first host in both orders. The mismatch-only and changing lists returned other.invalid without a warning.
- #443 All four errors exited 2 and claimed no authtoken. Successful configuration reached exit 0.
- #444 The failures propagated 17, 18 and 127 without recovery instructions. Complete reuse without npm exited 0.
- #445 The inventory says Claude Code only. The Codex note leads into setup at line 29 before Monitor is invoked at line 40. Completion requires an open feed.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #442 `node --test plugins/design/skills/make-figma-agent-connector/scripts/bridge.test.mjs` must select preferred.invalid in both orders and on the changing response with one reuse read. A wrong host or upstream alone must yield exit 4 and no connector block. Unset the domain to verify successful reuse with the warning.
- [ ] #443 `node --test plugins/design/skills/make-figma-agent-connector/scripts/bridge.test.mjs` must reserve exit 2 and signup for explicit missing-token evidence. Syntax, permission and unknown failures must exit 3 with a safe config-check hint and no injected secret or signup link. A valid check proceeds.
- [ ] #444 `node --test plugins/design/skills/make-figma-agent-connector/scripts/bridge.test.mjs` must return 3 for missing required npm and 5 for either silent setup failure, name the stage and recovery, and record zero launches on failure. Successful setup and fully prepared reuse without npm must exit 0.
- [ ] #445 `node --test plugins/design/skills/make-figma-agent-connector/scripts/bridge.test.mjs` must check the workflow against shell-only, attempted, forked and current-session open fixtures. Only the last qualifies as connected. Removing the preflight or moving it after launch in a scratch copy must fail the check.

## Implementation plan

### Step 1: Normalize bridge setup failures
level: L2

#### Do
For #443 and #444, guard config check and both npm setup calls in scripts/start-bridge.sh. Match only explicit missing-token evidence privately. Use sanitized recovery text for everything else. Check npm before install, TLS generation or a fresh server launch as needed. Document statuses 2 through 5 in the header and SKILL.md. Add scripts/bridge.test.mjs using node:test, temporary HOME, dummy package and certs, isolated PATH stubs for ngrok, npm, mkcert, lsof, curl, sleep and process detachment. Register the test in scripts/check-design.sh CHECKS.

#### Verification
`node --test plugins/design/skills/make-figma-agent-connector/scripts/bridge.test.mjs` must pass the config and setup matrix, including no detached calls on errors and no npm dependency on prepared reuse.

### Step 2: Bind tunnel selection to one validated response
level: L2

#### Do
For #442, parse public_url in find_url, require HTTPS and the exact local address, and compare the parsed hostname with the optional domain. Replace addr_ok and the second lookup with one captured result per reuse or polling attempt. Explain a persistent mismatch on exit 4. Add ordered and changing JSON fixtures to the same test.

#### Verification
`node --test plugins/design/skills/make-figma-agent-connector/scripts/bridge.test.mjs` must pass the domain matrix, retain the unset-domain warning and withhold connector output for a non-401 endpoint.

### Step 3: Gate live setup on the current session
level: L1

#### Do
For #445, align SKILL.md with the Claude Code scope in plugins/design/AGENTS.md. Require current-session WebSocket Monitor support before any setup. Keep any explicit setup-only result distinct from connection. Add the four session scenarios to evals/evals.json and check their outcomes and guard ordering against the skill text in bridge.test.mjs.

#### Verification
`node --test plugins/design/skills/make-figma-agent-connector/scripts/bridge.test.mjs` must reject a late guard and a connection claim based on an attempt. A confirmed open current-session feed must pass.

## Constraints
Preserve explicit invocation, plugin-relative paths, the Codex placeholder explanation, successful reuse and the 401 probe. Use dummy tokens and local fixtures only. Never start real services, configure accounts or copy credentials into tests or logs. G4, G6 and G15 each touch `scripts/check-design.sh`. Limit the change to this skill’s entries and keep the other registrations when integrating.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 46e0d3cbc912
- Changed: see commits
- Commits: a132351 T-1201: Validate Figma connector prerequisites, tunnel ownership and live status; c878254 T-1201: record lane T-1201-t1201
- Check: 1 (#442) bridge.test.mjs selects preferred.invalid in both orders and on the changing list with one...: pass
- Check: 2 (#443) exit 2 and signup only for explicit missing-token evidence; syntax, permission, unknown fa...: pass
- Check: 3 (#444) exit 3 for missing npm, exit 5 for either silent setup failure, stage and recovery named, ...: pass
- Check: 4 (#445) the workflow check uses shell-only, attempted, forked and current-session-open fixtures, o...: pass
- Follow-up: note: python3 scripts/check-packaging.py passes on the built tree skill... -> notes.md
- Follow-up: note: the missing-token wording is matched against the stub's text only -> notes.md
- Follow-up: note: no red-checkpoint deviation was printed by redck.py deviations, and... -> notes.md
