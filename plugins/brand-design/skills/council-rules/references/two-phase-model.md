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
procedure that convened the council. Its Chair gets the ownership lists only to route each critic's
own claims. A critic is told which ids are its own and nothing about the owner of any other.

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

Phase 2 is run by a **Chair** — a strict router seat, patterned on
`teamwork:fleet-marshal`'s own contract (a named mention in prose, never a cross-plugin preload or
`${CLAUDE_PLUGIN_ROOT}` path across plugins; the pattern is borrowed, the implementation is local
to whatever plugin hosts the council). The Chair:

- Routes the anonymized phase-1 finding set to each participating critic.
- Collects each critic's deliberation-round response.
- Rolls up the collected responses (revisions with stated cause, joint findings, unresolved
  cross-examinations) for the orchestrating procedure's own final synthesis.
- **Never** judges an artifact itself, never revises a critic's severity on its own authority, and
  never casts a vote in the 2-of-3 sense (`severity-and-voting.md`) — those stay the critics' own.

## Collection depends on the host

The Chair must receive each final reply itself. Choose the collection protocol before
dispatch. In Claude Code a named teammate's completion goes to the root. Use unnamed,
synchronous `Agent` calls there. This restriction concerns the return channel. A neutral
Codex task name alone says nothing about where the result arrives.

An explicit collection protocol may instead let the Chair request a batch and inspect
a local record of replies. The [brand Codex procedure](../../check-brand-council/references/codex.md)
uses this route. The host transports complete prompts and responses. The Chair owns
the round, and only the orchestrating procedure owns synthesis. For any other transport,
verify isolation, complete delivery, capacity and actual returns to the Chair before use.
A short round-trip test alone cannot establish fidelity for large prompts.

## The Project single-context degraded mode

At the corpus-resolution ladder's Project rung — no `Agent` tool, no filesystem, a single
continuous context (the same run-mode convention every brand-design procedure declares per S2's
portability work) — neither phase can dispatch anything. Both phases run as **sequential persona
simulation**: the model embodies each persona in turn, in-context, producing that persona's blind
read before moving to the next (never letting an earlier persona's simulated read leak into a
later one's — the same independence requirement, honored by discipline instead of dispatch
isolation). The Chair, in this mode, is **an in-context role** rather than a dispatched agent: the
model narrates the routing/collection/roll-up steps itself, disclosed as the degraded substitute
for a real Chair dispatch, never presented as equivalent. A council instance's own procedure states
which rung it is running at explicitly (never inferred from a transient tool-call failure, which is
a failure branch, not a mode switch) — the same discipline `make-brand-guidelines`' own Run modes
section already established for this plugin's Project-mode declarations.
