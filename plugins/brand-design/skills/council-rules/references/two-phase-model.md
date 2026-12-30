# The two-phase model — blind first, deliberation second

## The order is load-bearing, not a style choice

**Phase 1 — blind.** Every critic reads the artifact and context cold, independently, with no
visibility into any peer's take (`blind-fanout-mechanics.md`). **Phase 2 — deliberation.** Critics
receive the ANONYMIZED phase-1 finding set and cross-examine, defend, or ideate against it,
moderated by a Chair. The order never reverses, and phase 1's independence is never partially
compromised (a critic getting an early peek "just this once") because the entire value of phase 2
depends on phase 1 having actually been blind:

- **Anchoring resistance.** A critic who sees another's read before forming their own tends to
  drift toward it, consciously or not — the second critic's finding stops being an independent
  signal and starts being a weighted echo. Convergence (`synthesis-shapes.md`'s highest-confidence
  signal) is only meaningful if the critics who converged did so without having compared notes.
- **Groupthink resistance.** A panel that deliberates from the start tends to settle on the most
  socially confident voice's framing rather than surfacing the full spread of independent lenses.
  Blind-first guarantees the full spread exists BEFORE any social dynamic can narrow it — phase 2
  then interrogates that spread rather than starting from a pre-narrowed one.

A council that runs deliberation-shaped critique from the start (critics conferring as they go) is
not a two-phase council with the phases collapsed — it has given up the anchoring/groupthink
resistance the two-phase model exists to buy, and its convergence findings can no longer be read
as independent.

## Phase 2's own contract

Deliberation is not a second blind pass — the anonymized phase-1 finding set is shared context
every participating critic now sees, and a critic's phase-2 job (see the domain critic-shell's own
deliberation-round extension) is to respond to it: cross-examine a peer's finding, defend its own
against a peer's challenge, or propose a joint finding (below) once they can compare
notes. **Anonymized** means the finding set names the CLAIM, not the critic — deliberation is about
the substance of a finding, not a critic defending their reputation against a named peer.

## Joint findings: three states

This section is the one definition. Every other file links here.

**Ids.** Each anonymous claim gets an opaque id (`F001`, `F002`, in shuffled order) that stays the
same for the whole round. Only the moderator holds the map from ids to names. The moderator is the
procedure that convened the council. It gives each critic the common claims
and separately only that critic's own IDs, findings and original severities. No other critic
or Chair gets the assignments.

**Proposal.** Each critic ends with exactly one line, with one own id, one peer id and the
conclusion both claims share, or `none`:

```
Joint finding proposed: F003 + F007: <shared conclusion>
Joint finding proposed: none
```

**States.** `scripts/council_check.py joints` in this plugin compares ids and owners. It never
compares wording.

| State | When | In synthesis |
|---|---|---|
| Corroborated | Two in-scope critics name the same pair, each owning one of its claims | Under both names, once the moderator has read both conclusions side by side and confirmed that they agree. If they do not, report two proposals |
| Unilateral | Only one of the two owners names the pair, or one of the two seats does not count (an advisor in a full run, anyone else in an advisory run) | Under its author's name only, marked unconfirmed |
| Unresolved | The ids do not settle it: only own claims, only peer claims, an unknown id, free text, more than one proposal from a critic, or a match with such a proposal | Under its author's name only, marked unresolved |

- Several critics may name one claim. Only the pair that both of its owners name is corroborated.
  The others stay unilateral.
- `none`, with or without a reason, is a decline and never a match.
- The Chair relays proposals and approves nothing. A similar theme is not a match.

## The Chair: orchestrates, never judges

The convening procedure collects and validates the original replies privately. It checks that
only the critic responsible for a finding revises its severity and that every revision states
a cause. It keeps the originals for synthesis. A separate Chair sees only anonymous claims
and responses by neutral slot. It orders findings by severity and evidence, relays revisions,
joint proposals and unresolved challenges, and never rates, votes or approves a proposal.

## Collection depends on the host

In Claude Code the procedure dispatches the critics concurrently with unnamed synchronous
calls, retries a failed slot once and then dispatches the isolated Chair. In the
[Codex protocol](../../check-brand-council/references/codex.md) the Chair requests batches
by slot and the host privately handles dispatch, validation and the same bounded retry.

On both hosts strip signatures, handles and display names even inside prose. Check the
finished Chair input including role text and any mailbox replies for critic names and
assignment lists before delivery. Never send the roster, personas, private maps or raw
logs. If the check fails or is unavailable, disclose that anonymity could not be ensured
and leave phase 2 UNMEASURED. After the Chair exits, restore names from private records
for the final report. A replacement Chair sees the same anonymous inputs.

## The Project single-context degraded mode

At the corpus-resolution ladder's Project rung — no `Agent` tool, no filesystem, a single
continuous context (the same run-mode convention every brand-design procedure declares per S2's
portability work) — neither phase can dispatch anything. Phase 1 runs as **sequential persona
simulation**: the model embodies each persona in turn, in-context, producing that persona's blind
read before moving to the next (never letting an earlier persona's simulated read leak into a
later one's — the same independence requirement, honored by discipline instead of dispatch
isolation). A shared context cannot hide attribution. Run phase 1 alone, declaring phase 2
UNMEASURED when requested. A council instance's own procedure states
which rung it is running at explicitly (never inferred from a transient tool-call failure, which is
a failure branch, not a mode switch) — the same discipline `make-brand-guidelines`' own Run modes
section already established for this plugin's Project-mode declarations.
