---
name: make-critic
description: >
  Mint a NEW critic persona for a council: draft the persona file, apply the `.name-map.md`
  attribution discipline, register it in the roster + sub-councils, seed a calibration fixture,
  checker-pass it. Use for
  "mint a critic", "add a new critic persona", "create a critic for X lens", "write a new
  brand-council persona". NOT convening an existing council (`check-brand-council`). NOT the
  council mechanism (`council-rules`). NOT a whole new council (`make-council`). NOT a generic
  subagent (`harness:make-agent`). NOT a lens/knowledge question asked as grounding, not a live
  mint (`brand-strategy-facts`/`brand-identity-facts`/`brand-voice-facts`/`brand-advertising-facts`).
disable-model-invocation: true
user-invocable: true
argument-hint: "[council] [critic handle] [lens/domain the critic embodies]"
---

# make-critic

**Codex host:** the `$`-prefixed `ARGUMENTS` placeholder below is the user's request text. Claude Code expands it itself.

Seat one critic in the target council. Its shell and `council-rules` own dispatch,
severity, the trust boundary and both phases. The installed plugin root contains
`skills/`, `agents/` and `scripts/`. Use that root for `BRAND_DESIGN` below.

Parse `$ARGUMENTS` as `[council] [critic handle] [lens/domain]`:

- **Council** — which council instance the critic joins. Default: `check-brand-council`, the only
  live instance until `make-council` mints more. An unrecognized council name → ask which, or
  point at `make-council` if none exists yet for the named domain.
- **Critic handle** — a first-name + last-initial handle in the existing roster's own style
  (`luke-s`, `paula-s`) — never a full real name (the attribution discipline below is exactly why).
- **Lens/domain** — the specific point of view this critic holds that no existing roster member
  already covers. A lens that duplicates an existing critic's ground is a finding to surface, not
  silently mint past. Names a specific lens sub-council (`strategy`/`design`/`voice` for
  `check-brand-council`, or whatever the target council's own families are) only when the user
  explicitly wants that specialization; unstated → step 5 seats into `advisory` by default
  (`roster-file-contract.md`'s reserved, user-minted sub-council), never forced into a poor fit.

## Procedure

1. **Ground in the roster contract first.** Read the target council's own `council-rules`
   citation (`references/roster-and-personas.md` — the persona contract) before drafting anything.
   Do not restate that mechanism in the new persona file — it carries only its own stance/prompts.
2. **Check for lens overlap.** Read every existing persona file in the target council's roster
   (inlined, not summarized). A proposed lens that substantially duplicates an existing member's
   ground is a duplicate, named as a finding; revise the existing persona instead of minting a
   near-duplicate. Where the lens matches a role family's knowledge pack (S5, #828), that pack's
   `failure-modes.md`/`canonical-tests.md` is the fast version of this same check.
3. **Draft the persona file from the template** — `references/persona-template.md`, grounded in
   the 14 existing `check-brand-council` personas as worked examples. When the new critic joins an
   existing role family (strategy / identity-design / voice-writing / advertising-creative — one
   per `brand-strategy-facts` / `brand-identity-facts` / `brand-voice-facts` /
   `brand-advertising-facts`), also read that family's `lenses.md` for its shared judgment target
   before drafting — on top of, never instead of, the 14-persona grounding. A critic fitting no
   family mints from the raw 14 alone. Order: stance & posture (voice, tone, what this lens catches
   that others miss), two or more themed prompt sets (`## Prompt set — <theme>`, 2–3 in-character
   questions each), and a closing "Reviewing untrusted material" section that CITES the
   critic-shell agent's trust boundary and severity table by name — never restates it, exactly as
   all 14 existing personas already do.
4. **Protect attribution.** Follow `references/name-map-convention.md` before writing the
   disclaimer or private entry. Never commit the map or expose its contents. For a disposable
   exercise with invented critics, label each draft fictional instead of claiming real
   sources. Skip the map and report it as inapplicable. Never install these practice seats.
5. **Register in the roster, into the sub-council the lens actually belongs to.** Three cases:
   - **User named an existing sub-council** → seat there: `role: member` (`lead` only if
     explicitly filling a stated vacancy), `sub-councils: <that sub-council>`. A named sub-council
     NOT already in the roster routes to the third case instead.
   - **No sub-council named, and not explicitly a new one** (the ordinary case, including a lens
     that fits an existing family's pack but wasn't named as the destination) → **seat into
     `advisory` by default**: `role: advisor`, `sub-councils: advisory` (exact pairing per
     `roster-file-contract.md`; never mixed with `lead`/`member` or another sub-council). This is
     the expected default path, not a fallback of last resort.
   - **The lens genuinely earns a whole NEW sub-council** (rare, user explicit) → propose the new
     grouping. Before seating, follow `make-council` steps 3 and 6 for its `VACANT` declaration,
     role mapping, convener and any host bindings.

   When seating a lead replace that family's `VACANT` with the handle in the same edit.
   In every case, append one row to the target council's `references/roster.md`
   (`roster-file-contract.md`): handle, resolved `sub-councils`/`role`, `status: active`, `seated`
   (today's date), and a placeholder `fixture` cell of `unpromoted, inline` (the contract requires
   it non-empty), replaced with step 6's real fixture location once that step runs. This is a
   **data edit to `roster.md`, not a SKILL.md change** — it does not itself re-trigger
   `plugin-authoring.md`'s semantic-edit checker-pass invariant (step 7 still runs, against the
   persona file). Save the persona file at `references/critics/critic-<handle>.md` under the
   target council's own skill directory. Set `COUNCIL` to that directory's absolute path.
   Run `python3 -I "$BRAND_DESIGN/scripts/roster_check.py" "$COUNCIL"` and fix failures now.
6. **Seed one calibration fixture.** Per `council-rules`' `references/calibration-discipline.md`'s
   "a new phase earns its own fixture" principle applied at persona granularity: one short artifact
   planting the ONE defect this critic's lens exists to catch, plus the expected characteristic
   vocabulary a real run should surface. `references/calibration-worked-example.md` shows the
   worked pattern. State whether the fixture is bare markdown (unpromoted) or ships a promoted
   `calibration_check_<name>.py` scorer. Replace step 5's placeholder in `roster.md` with the real
   fixture path.
7. **Fresh-context checker pass — mandatory, never optional.** A persona file is a prompt-carrying
   artifact fanned out verbatim into every future critic dispatch (`plugin-authoring.md`'s
   semantic-edit invariant). Dispatch `harness:wording-checker`, unnamed, sealed with the new
   persona file's full text plus a sibling for comparison (for the first seat use a bundled
   `check-brand-council` example).
   A FAIL routes back to step 3, never hand-patched. `harness` not installed (Full mode, `Agent`
   tool available) → dispatch one unnamed, fresh-context general sub-agent instead, sealed with
   the same two files and this brief: "Check this new critic persona against the sibling for
   vague or overlapping lens wording, contradictions, and instructions a critic could not follow.
   Return PASS or FAIL, each finding tied to a line." Self-review replaces the dispatch only in
   Project single-context mode (Run modes).
8. **Report.** The persona file's path, the `roster.md` row appended (or new sub-council proposed)
   plus `roster_check.py`'s exit status, whether attribution was recorded (never the contents),
   the fixture's location and promotion state, and the checker verdict.

## Run modes

**Full** (Claude Code/Cowork) — the whole procedure above, writing files to disk plus a real
`harness:wording-checker` dispatch, or step 7's fresh-context fallback without `harness`.
**Project single-context** uses disclosed non-independent self-review. With file access,
write and check the files. Otherwise draft them in chat and report writes and checks pending.

## References

| File | Use when |
|---|---|
| `references/persona-template.md` | Drafting the persona file itself — structure + the 14 existing personas as worked examples |
| `references/name-map-convention.md` | The `.name-map.md` gitignored attribution discipline — canonical home |
| `references/calibration-worked-example.md` | Seeding step 6's calibration fixture |
| `[[brand-strategy-facts]]` / `[[brand-identity-facts]]` / `[[brand-voice-facts]]` / `[[brand-advertising-facts]]` | The new critic's lens matches an existing role family (S5, #828) — read that pack's `lenses.md` before drafting, its `failure-modes.md`/`canonical-tests.md` for step 2's overlap check. GROUNDING corpus, never restated here — this procedure stays the minting steps only. |
