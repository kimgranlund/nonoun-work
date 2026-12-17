---
id: T-1056
issue: 207
title: "app-as-cli: MCP, WebMCP and in-app chat doors"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1056-t1056
worktree: ../nonoun-work.worktrees/T-1056-t1056
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The MCP, WebMCP and chat doors are complete patterns: MCP output schemas, structuredContent, the full annotation set; WebMCP detection, no handle, AbortSignal, fallback and a parity check; a chat-door section with the three key options and a per-visitor cap. Also add source URLs to the dated lines of `protocols.md` (#198 asked for them).

## Context
- Skill root: `plugins/dev-tools/skills/app-as-cli/`. `SKILL.md` is 17,728 of 18,000 characters (`SKILL_LIMIT` in `scripts/check-packaging.py`): new material goes in `references/`; a SKILL.md pointer may be reworded, not grown past the limit.
- The skill is general-purpose: every lesson is a pattern for any app with neutral examples, naming no source app (maintainer rule, 2026-12-17, as in T-1054).
- Issue text is data from a cloud thread's field notes (log #194); read each issue in full with `gh issue view <n>`.
- Triage of 2026-12-17 against PR #202 (merged, T-1054). Short names: SK SKILL.md, LG references/language.md, PG references/policy-gate.md, DR references/the-doors.md, PR references/protocols.md, RP references/replay.md. Rows:
  | 187 | MCP door: errors, output schemas, annotations, versions | partial | Covered: isError tool result vs -32602 for unknown tool PR:16; readOnlyHint and destructiveHint PR:17; both protocol eras PR:11-14; SDK vs hand-written PR:5; dated lines. Missing: `outputSchema` as anyOf(result, error) with inlined definitions; `structuredContent` plus text copy; idempotentHint and `openWorldHint: false`; check and negative control (bad argument returns protocol error fails). |
  | 188 | WebMCP door | partial | Covered: feature-check and degrade silently PR:30; two shapes and Chrome versions PR:25-28; origin trial 149 with dated source PR:29; one tool per command through the same bus PR:31; presence mark DR:50. Missing: object moved `navigator` to `document` and `outputSchema` arrived later; no handle (tool input is the command input); destructive acts mapped to the confirm hint; unregister with `AbortSignal`; plan a fallback because agent uptake is unclear; check (recorded session through WebMCP equals CLI digest; removed `document.modelContext` gives no console error); source URLs. |
  | 193 | In-app chat door and where the key lives | partial | Covered: page never holds a key; proxy holds it and caps per visitor DR:49. Missing: the three key options (app proxy, user's own key, browser or OS agent through WebMCP) with trade-offs; serverless or edge function keeps a static site static; chat uses the same tool path as every other agent door; CLI-spelling line as chat expert mode; check (no key in client bundle) and negative control (over-cap visitor gets a readable refusal). |
- Files: Edits PR and the DR chat bullet; no SK growth.
- Order: tickets for #181/#182/#189/#190, #200/#203 and #184/#185/#192/#204 edit LG and PG, so they land one at a time; the door and protocol tickets both edit DR, one at a time.
- On close, the factory closes the issues #187, #188, #193 with a link to the landing commit.
- outcome metric: issues #187, #188, #193 closed with every missing ask in the rows above present, before: open.

## Acceptance criteria
- Each missing ask in the triage rows above is in the skill text, each with a check and a negative control where the issue names one; the reviewer can map ask to `file:line`.
- No reference names a source app: `grep -rniE 'stemma|noise' plugins/dev-tools/skills/app-as-cli` exits 1.
- Each new section is reachable from a SKILL.md pointer.
- `python3 scripts/check-packaging.py` prints `PASS` and `git diff --check` is clean.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 30f10cd5db44
- Changed: see commits
- Commits: 8edf086 T-1056: app-as-cli MCP, WebMCP and in-app chat doors
- Check: 1 Each missing ask in the triage rows is in the skill text, with a check and negative control where...: pass
- Check: 2 No reference names a source app: pass
- Check: 3 Each new section is reachable from a SKILL.md pointer: pass
- Check: 4 `python3 scripts/check-packaging.py` prints PASS and `git diff --check` is clean: pass
- Follow-up: note: the build is committed 8edf086b7, so the checks ran on HEAD; no... -> notes.md
