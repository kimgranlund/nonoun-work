# The enforcement ladder

The spine of the inside-out pass. Every rule the system states gets one rung, one named enforcer,
and for a judged check two extra answers: is it independent, and can its control fail.

| Rung | Name | What it means | Typical enforcer |
|---|---|---|---|
| 1 | Knowledge base | The right way could be read somewhere | a doc, an ADR, a ledger |
| 2 | Rule | Prose says must or never | CLAUDE.md, AGENTS.md, a `*-rules` skill, a permission entry |
| 3 | Procedure | A procedure does it right by construction | a skill, an agent, a command, a template |
| 4a | Mechanical check | The wrong way is refused, deterministically, at action time | hook, linter, type check, CI gate, test |
| 4b | Judged check | The wrong way is refused by judgment against a stated bar | evaluator (scored against a rubric, dataset or baseline) or verifier (pass or fail against acceptance criteria, on its own evidence) |

Rung 4 is reported as two halves, never merged into one cell. A system with only 4b has no
deterministic floor; a system with only 4a cannot catch anything a rubric would.

## The two extra questions for a judged check

Independence. A verifier that shares context, model family, or seat with the maker is grading its
own work with extra steps. Record all three: context (fresh or inherited), model family, seat.
Any shared axis is a finding.

Can the control fail. A check no one has seen go red is not a check. Ask for the observed red:
the command, the tree it was run against, the output. An evaluator needs a rubric, a threshold,
and a baseline it was compared against; missing any of the three is a finding.

## Reconcile before a rule drops to rung 2

A rung is assigned from two independent passes, never from one. The rules pass reads what the
system says; the checks pass reads what the system runs. "None found" from the rules pass is a
claim with one evidence path.

Before a rule is placed on rung 2 or lower, search the checks inventory (hooks, git hooks,
checkers, evaluators, verifiers) twice: once for the rule's key terms, once for the path of the
file the rule governs (for an action, search its event and entry point). Record both results,
including misses. Follow registrations and delegates even if they use other names. Check the
condition and failure behavior: a warning or comment does not block anything. Check procedures
too. A required field supplied by construction is rung 3 even without a hook.

For a gap, pair the stated requirement with the independent check inventory and search
record. Name the scope. If wiring is unavailable, report the uncertainty. For example, if
one hook checks the title but ignores the reviewer, cite the registration and the condition
for both rows. Only the reviewer requirement is loose if nothing else ensures it.

## The enforcement matrix

Output 4. Give `matrix` one five-cell row per rule. Put independence and the observed
control together in State for judged checks. Keep the command and output in the handoff.

| Rule | Stated in | Rung | Enforcer | State |
|---|---|---|---|---|
| Seats are never subagents | CLAUDE.md | 4a | `hooks/no-seat-subagents.py` | 🟢 blocked call observed |
| Review before any PR | pre-land-review | 4b | reviewer-l4 plus verifier-l3 | 🔴 fresh context, same model family, separate seat, no failing control seen |
| Peer messages stay short | status-style | 2 | none | 🟡 prose only |

Use 🟢 🟡 🔴 as state only. An empty cell is a finding, not a blank.

## Findings list

Each `findings` row has three cells: State, Finding (claim), Detail (both evidence paths
and what would close the gap). Include only supported findings. The builder requires nonempty
tables. For an empty result, give one explicit scope summary such as
`["n/a", "No findings in scope", "Checked both registered hooks against the two rules."]`.

- A skill nothing references.
- An agent nobody dispatches.
- A rule with no enforcement: rung 1 or 2 with no rung 3 or 4 behind it.
- A hook with no stated rule: something is refused that no document explains.
- A verifier that shares context, model family, or seat with the maker.
- An evaluator with no rubric, no threshold, or no baseline.
- A check whose control cannot fail, or whose red no one has seen.
- A term used but undefined, or defined twice.
- A knowledge base with no writer, or no staleness rule.
- A command no document mentions.
- A rule stated twice at different rungs with different wording.
