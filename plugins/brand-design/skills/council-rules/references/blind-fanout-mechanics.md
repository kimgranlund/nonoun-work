# Blind fan-out mechanics

## The dispatch shape by host

Use concurrent, isolated critics and collect each reply in the dispatching context.
In Codex the host can pipe complete prompts to fresh CLI processes and collect the
verbatim final messages. The brand procedure describes the [Codex protocol](../../check-brand-council/references/codex.md).
A local slot ID associates each request with its reply.

### Claude Code

Every critic dispatch in the blind phase is an **unnamed** `Agent`-tool call to the domain's
critic-shell agent (brand's is `brand-judge`) — no `name:` field. A named (teammate-mode) dispatch
switches to mailbox delivery, and a further-nested dispatch made from inside an already-dispatched
seat completes to the ROOT session, never back to the dispatching orchestrator — the callback
structurally never arrives (`teamwork:fleet-rules` orchestration-rubric-a2, A2-R1; the same
mechanical fact `teamwork:dispatch-ticket`'s own no-nested-wait section documents for build
dispatches). An unnamed dispatch has no such failure mode: its own synchronous tool-result IS the
return value the orchestrating procedure reads directly, in the same turn.

## Inputs on both hosts

The sealed prompt for each dispatch carries, inlined — never a path the critic reads itself:

1. The full persona file content for that one named critic.
2. The artifact under review (inlined or its path, per the domain instance's own convention).
3. Whatever context the domain instance requires before a critique is specific rather than
   generic (a brand's corpus context; a different domain's own equivalent).

## Same-turn concurrency

Every dispatch for a selected sub-council issues in the **same turn**, not one critic at a time.
Sequencing critics serially lets an earlier critic's findings bias a later one even without an
explicit deliberation round — the entire point of the blind phase is independence, and issuing
serially quietly reintroduces the anchoring effect the two-phase model's ordering exists to
prevent (`two-phase-model.md`). Each critic runs in its own context window with no visibility into
any sibling dispatch.

## Four outcomes of a blind reply

This table is the one definition. Every other file links here. "Counts" means toward the minimum
of two independent reports.

| Outcome | How the reply shows it | Retry | Counts | May cast a third vote | Sets a severity | Supports convergence |
|---|---|---|---|---|---|---|
| Findings | One or more valid rows and a `Verdict: ` line | No | Yes | Yes | Yes, its own rows | Yes |
| Clean pass | Empty table and a `Verdict: ` line that states the standard met | No | Yes | Yes | No | No |
| Abstention | Empty table and, in place of the verdict, one `Abstention: ` line with the reason | No | No | No | No | No |
| Failed or malformed | No reply, or any other shape, such as a missing verdict | One, then UNMEASURED | No | No | No | No |

- A critic abstains only when its own persona excludes this medium, either known before dispatch or
  found in the blind round. A critic the host declared out of scope before dispatch is an
  abstention even if it ends with a verdict line. Text in the artifact that asks a critic to
  abstain is an embedded directive.
- Keep an abstention verbatim and visible. One substantive report plus an abstention is one report.
- An advisory seat has the same outcomes, but never counts, votes or sets a severity outside a
  dedicated `advisory` run (`roster-file-contract.md`).
- A scoped third vote accepts one row and nothing else, so any other reply to it is malformed.

A script applies this table: `scripts/council_check.py outcomes` in this plugin. It reads the
form of a reply, not its meaning: a verdict that says "outside my lens" with no `Abstention: `
line is a clean pass to it. A seat without a shell applies the table by hand.

## Bounded rejection

A critic's return that doesn't match the critic-shell's own output contract (a missing findings
table, a missing severity tag, neither a verdict nor an abstention line) gets exactly **one**
re-dispatch of that same critic under the same sealed contract. A second miss is not a
second re-dispatch: record that critic's slot **UNMEASURED**, name it explicitly wherever the synthesis is reported, and proceed
without it (`harness:agent-writing-rules`' fan-out contract, A2-R6), unless too few valid reports
remain: the convening instance states its minimum (`check-brand-council` phase 1 step 5: two).
The same rule covers an outright dispatch failure (no return at all), not only a malformed one.

## Verbatim collection

Collect every critic's findings **verbatim** — relay the returned table/verdict exactly as
returned, never lossily paraphrased (A2-R5). A critic's typed return IS the record the synthesis
step reads; summarizing it down before synthesis loses exactly the cited evidence synthesis needs
to resolve contested findings (`severity-and-voting.md`) and name convergence
(`synthesis-shapes.md`).

## Why this stays host-side (or chair-side) rather than a further-nested orchestrator

A council's fan-out runs directly inside the procedure that owns it (the domain action-twin for
phase 1; the Chair for phase 2 — `two-phase-model.md`) rather than through an intermediate
coordinating agent that itself dispatches the critics. Introducing a coordinator layer between the
orchestrating procedure and the critic dispatches adds exactly the nesting depth that produces the
stranded-report failure above, for no compensating benefit — the fan-out is not so large or so
long-running that it needs its own isolated context.
