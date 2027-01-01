---
name: make-council
description: >
  Stand up a NEW council on this plugin's machinery; not a council system from scratch
  (`context:council-system`). For a domain with none yet: domain intake, roster home + its role→agent mapping,
  sub-council groupings, chair wiring (reuse `council-chair-agent`; a critic shell off `brand-judge`; one role
  agent per sub-council off `strategy-convener`), a calibration seed, both run modes. Cites `council-rules`;
  never restates it. Use for "stand up a new council for X", "make a council that reviews Y", "I need a council
  like check-brand-council but for a different domain". NOT convening an existing council; NOT minting one
  critic inside one (`make-critic`); NOT the mechanism (`council-rules`); NOT a generic team or subagent
  (`teamwork:fleet-rules`, `harness:make-agent`).
disable-model-invocation: true
user-invocable: true
argument-hint: "[domain name] [what's being judged]"
---

# make-council

**Codex host:** the `$`-prefixed `ARGUMENTS` placeholder below is the user's request text. Claude Code expands it itself.

Use `check-brand-council` as the model for a new council. Run the new skill for its own
roster. The installed plugin root contains `skills/`, `agents/` and `scripts/`. Read
`skills/council-rules/SKILL.md` there for shared mechanics. For each new seat follow
`skills/make-critic/SKILL.md` with the new skill directory, handle, lens and agreed family.
For a disposable rehearsal see `references/calibration-worked-example.md`.

Parse `$ARGUMENTS` as `[domain name] [what's being judged]` — e.g. `code-review "pull request
diffs"`, `product-copy "marketing landing pages"`.

## Procedure

1. **Domain intake.** Resolve, explicitly, before drafting anything (`references/domain-intake.md`
   has the full worked checklist):
   - **What artifact type is under review** — a brief, a diff, a spec, a design file. This decides
     what "the artifact" means throughout the new convening skill.
   - **Which role families the roster needs** — the distinct lenses a real practitioner panel for
     this domain would bring. For one family use one ordinary token without splitting it.
   - **Where it lives and for which hosts**: in a user's own project, ask for the hosts (Claude
     Code, Codex or both) and follow "Project-local instance" below.
   - **Minimum viable roster size** — no fixed number; as a floor, a sub-council needs two active
     critics to run, and three for a 2-of-3 contested-finding vote. With two, a contested finding is
     logged **hung** in every scope, `full` included (`council-rules`'
     `references/severity-and-voting.md`, Eligibility).
2. **Mint the new convening skill — the domain's own action-twin of `council-rules`, mirroring
   `check-brand-council`'s dual role (roster home + orchestrator + convening surface, all one
   file).** Choose a unique name like `check-product-copy-council`. Apply the project's
   naming validator if it has one. Its SKILL.md:
   - Carries a "Roster" section that **cites `references/roster.md`** (seeded in step 3) — never a
     prose sub-council table — plus its own trust-boundary restatement of `council-rules`'
     principle applied to the new artifact type, and its own Phase 1/Phase 2 procedure copied in
     SHAPE from `check-brand-council`'s body, never its brand-specific content.
   - Cites `council-rules` for fan-out mechanics, severity/voting, synthesis shapes, calibration
     discipline, and the two-phase model — never restated locally.
   - Uses its own roster and persona paths. Keep the brand skill's reply format and check
     (see [blind reply example](../check-brand-council/references/council-check.md#blind-reply-example)).
3. **Prepare the roster before seating anyone.** Use `council-rules`' `references/roster-file-contract.md`.
   Create `references/roster.md` with the table header and separator, `## Groups` with one
   `leads:` line (each ordinary family starts at `VACANT`), and `## Role agents` mapping
   `chair` and those families to their agent names. Even a single family needs its own
   token and convener. Default to `full` for that case. Never map `full` or `advisory`.
   **Finish steps 4 to 6 before calling make-critic.** Its check needs the role files.
4. **Reuse `council-chair-agent`.** Follow [deliberation dispatch](../check-brand-council/references/deliberation-dispatch.md)
   with the new shell. Route critics privately. Only anonymous claims and replies by slot
   go to the Chair. See `references/roster-and-chair-wiring.md` for contract changes.
5. **Mint the domain's own critic-shell agent, patterned off `brand-judge`.** Every council needs
   ONE critic-shell agent — the embodiment shell every persona in ITS roster runs inside. Pattern
   the new agent file off `brand-judge`'s body structurally verbatim (input contract, severity
   table, method, both output contracts) — only the `name:`, the domain-specific description line,
   and any domain-appropriate severity-table wording substitute. This copying is NOT the
   restatement `council-rules` warns against: that pack's citation duty covers the shared COUNCIL
   machinery, while a critic-shell agent's own body is per-instance configuration, exactly like the
   roster it embodies (`references/roster-and-chair-wiring.md`).
6. **Mint ONE role agent per ordinary sub-council, patterned off `strategy-convener`.** Every
   sub-council needs its own addressable external seat (`council-rules`' `references/role-agents.md`)
   that a fleet or session can dispatch directly, bypassing the convening skill, to convene ONLY
   that one sub-council and return a phase 1 read. Keep its input, method and output
   structure. Adapt the name, description, family, roster and persona paths, shell and
   host route to this instance. Even an empty ordinary family gets a convener.
   Now seat each critic via `make-critic`, one row and matching file at a time. Check the final
   roster again with `python3 -I "$BRAND_DESIGN/scripts/roster_check.py" "$COUNCIL"` (variables below).
7. **Seed one calibration case.** See `references/calibration-worked-example.md`.
   Disclose the fixture as unpromoted markdown unless it has actually run enough live rounds to earn
   `calibration-discipline.md`'s promoted-script contract.
8. **Declare both modes.** Full uses isolated critic calls and an isolated Chair for phase 2.
   Project single-context simulates phase 1 sequentially. Disclose that reads are dependent
   and mark requested deliberation UNMEASURED. Never simulate the Chair.
   For a brand instance using the bundled `brand-judge`, route Codex to the
   [shared CLI protocol](../check-brand-council/references/codex.md). Supply the project roster,
   eligibility rules and required corpus. Keep the runner in the plugin. A different critic
   shell needs its own compatible transport before it can claim isolated Codex support.
9. **Fresh-context checker pass — mandatory** on the new convening skill's SKILL.md and every new
   agent file (critic-shell agent AND every role agent minted in step 6) before any is reported
   done. Dispatch `harness:skill-checker` for the skill and `harness:agent-checker` once per new
   agent file, unnamed, fresh context, never self-graded. `harness` not installed (Full mode,
   `Agent` tool available) → dispatch one unnamed, fresh-context general sub-agent per file
   instead, sealed with the file's full text and this brief: "Check this new skill (or agent)
   file for contradictions, unreachable or missing steps, undefined names and unclear contracts
   (input, method, output). Return PASS or FAIL, each finding tied to a line." Self-review
   replaces the dispatch only in Project single-context mode (Run modes).
10. **Report.** The new skill's path, its `roster.md` (handles + sub-councils + any `VACANT` leads
    + `## Role agents`) plus `roster_check.py`'s exit status, the critic-shell agent minted, every
    role agent minted, confirmation `council-chair-agent` was reused unchanged, the calibration
    fixture's location/promotion state, and every checker's verdict.

## Project-local instance

To mint an instance for a user's own project, everything goes into that project and nothing into
this plugin. Run the steps above with these changes. Paths, thin files, the write order and a
complete example are in `references/project-council.md`; read it before you write a file.

**Ask which hosts the project needs: Claude Code, Codex or both.** Never assume one. Each host needs:

| Files in the project | Claude Code | Codex |
|---|---|---|
| The council, once: `SKILL.md`, `references/roster.md`, critics | `council/skills/<name>/` | the same folder |
| The role texts, once: one per ordinary sub-council | `council/agents/<handle>.md` | the same files |
| A thin skill entry that points to the council | `.claude/skills/<name>/SKILL.md` | `.agents/skills/<name>/SKILL.md` |
| A thin binding per ordinary sub-council that points to its role text | `.claude/agents/<handle>.md` | `.codex/agents/<handle>.toml` |

A council that already lives elsewhere, such as in `.claude/skills/<name>/`, stays there. Point the
other host's entry at it.

**Role mapping.** `## Role agents` in the project's `roster.md` holds the Chair and the ordinary
conveners, and no other key. The complete section for a council with one sub-council, `label`:

```
## Role agents

- chair: brand-design:council-chair-agent
- label: bakery-label-convener
```

The Chair is this plugin's own, by its qualified name. Each convener is a project agent, because
this plugin's conveners read the brand council's roster.

**Critic shell.** The dispatch instructions in the convening skill choose it, never the roster: a
key such as `judge` or `critic-shell` fails the check. Reuse `brand-design:brand-judge` when its
severity table fits, instead of step 5's new shell, and name it there: Claude Code dispatches it by
that name, Codex uses the runner of step 8. The conveners name the same shell.

**Nothing local is overwritten.** List files first. If one exists, stop before writing,
report the path and difference, and ask. Follow the ignore check in `references/project-council.md`.

**Checks for all instances.** Set `BRAND_DESIGN` to the installed plugin root and `COUNCIL` to
the absolute new skill directory. Use Python 3. For projects, once the thin files exist run
`python3 -I "$BRAND_DESIGN/scripts/roster_check.py" "$COUNCIL" --hosts claude,codex`
with only the chosen hosts. Fix every failure before step 9.

## What this procedure does NOT do

It does not run the new council (the new convening skill's own job, once minted). It does not
hand-author critic personas — it dispatches `make-critic` once per critic. It does not seat a live,
permanent demo product — the full walkthrough proof (mint → seat → run blind + deliberation) is a
later campaign step; this procedure's calibration seed is a disclosed worked example only.

## Run modes

**Full** (Claude Code/Cowork) — the whole procedure above, writing every file to disk and running
real checker dispatches (the `harness` checkers, or step 9's fresh-context fallback without
`harness`). **Project single-context** uses disclosed non-independent self-review. With file
access, write and check the project files. Without it, draft them in chat and report the file
writes and checks still pending.

## Failure branches (not already covered in the steps above)

- Domain intake surfaces only one role family → state explicitly that this instance runs with no
  sub-council split, never invent a second family to force one nobody asked for.
- If a project validator rejects the skill name, revise it before writing.
- `council-chair-agent`'s existing contract genuinely cannot serve the new domain (a structural gap,
  not a convenience) → name the gap, escalate to `planner`, never fork the Chair in place.

## Done / NOT done

Done when all ten steps pass, including the checker reviews and roster check. Verify the skill
cites `council-rules` and no role agent was minted for `full` or `advisory`.

## References

| File | Use when |
|---|---|
| `references/domain-intake.md` | Step 1's full worked domain-intake checklist |
| `[[council-rules]]`'s `references/roster-file-contract.md` | Step 3's `roster.md` schema — table + `## Groups` + `## Role agents` shape, bijection, `VACANT`-lead convention |
| `[[council-rules]]`'s `references/role-agents.md` | Step 6's role-agent concept, scoped convene semantics, and the `full`/`advisory` reserved-name rule |
| `references/roster-and-chair-wiring.md` | Steps 4–6's chair-reuse default and the critic-shell-agent-/role-agent-is-configuration exception |
| `references/project-council.md` | Project-local instance: the files per host, the write order, a complete example, and what the host check covers |
| `references/calibration-worked-example.md` | Step 7's worked two-critic demo council example |
