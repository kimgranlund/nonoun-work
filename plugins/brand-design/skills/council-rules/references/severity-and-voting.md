# Severity taxonomy & 2-of-3 contested voting

## The four-tier taxonomy

| Tier | Criteria |
|---|---|
| Critical | Fails the domain's own coherence/authority standard — unfit to ship as-is. |
| Major | A significant gap that will compound over time (drift, a shallow foundation). |
| Minor | Suboptimal but not load-bearing. |
| Noise | True but not actionable now. |

This exact four-tier shape is the machinery; the CRITERIA prose for what counts as "coherence" or
"a shallow foundation" is domain-specific and lives in that instance's own critic-shell agent
(brand's is `agents/brand-judge`), cited by every persona file rather than each persona restating
its own copy. A council instance never invents a fifth tier or renames one — the taxonomy is what
lets findings from different critics, and across blind and deliberation phases, compare at all.

**A panel returning only Minor/Noise findings across the board is a calibration signal, not a
clean bill of health by default** — it means either the work is genuinely excellent, or the
council isn't being adversarial enough. Push for real findings, or state explicitly why the work
meets the standard it's being held to. `calibration-discipline.md`'s planted-defect fixtures exist
specifically to catch a council that has drifted toward the second case while reading as the
first.

## 2-of-3 contested-finding voting

**Eligibility.** This section is the one rule for who may cast the third verdict, in every scope: a
single sub-council, a group, or `full`. The third critic is an active `lead` or `member` of the SAME
sub-council as the two who disagree, is neither of those two, and has a
blind reply whose outcome may vote
([four outcomes](blind-fanout-mechanics.md#four-outcomes-of-a-blind-reply)): an abstention never does. A
critic from another sub-council is never eligible, `full` included: `full` seats more critics, not
more critics of this discipline. A row seated with `role: advisor` (the reserved `advisory`
sub-council, `roster-file-contract.md`) is never eligible either, neither as the contested finding
being resolved nor as one of the three verdicts. Advisory informs a council's synthesis; it carries
no adversarial vote weight (cited from the roster contract, not restated).

Match the cited location **and the specific defect** before comparing tiers. Two defects can
share a quote. Keep a combined rating verbatim as evidence of detection, but never assign its
tier to an individual defect or count it as a vote for one. If no independent rating exists,
report that severity as unmeasured. Keep stance disagreements as productive tension.

When two critics in the SAME sub-council return genuinely conflicting severity for the SAME cited
defect, dispatch ONE more unnamed critic call: an eligible third persona with bearing on that
specific point, scoped to just the one contested finding, with the same
artifact/context. That's three independent severity verdicts on the one finding:

- **Majority (2-of-3)** becomes that finding's recorded severity for synthesis.
- **All three differ** (no majority) → log the finding as **hung**: report it exactly as such,
  never resolved by fiat. A hung vote is evidence the finding itself is genuinely ambiguous — the
  same shape `harness:check-routing`'s own contested-case voting round takes, cited here as the
  precedent this convention mirrors rather than a coincidence.
- **No eligible third critic exists**, or the third returns no valid verdict after its one
  re-dispatch → log the finding as **hung** with both severity readings preserved, each attributed to
  its critic. Never borrow the third verdict from a DIFFERENT sub-council: that would let a lens
  outside the discipline decide the severity. The rule is the same for a scoped convener
  (`role-agents.md`) and for a `full` fan-out, because a sub-council with two active critics still
  has only two in `full`.

This resolves the SEVERITY score only. It never erases or overrides a genuine stance-level
disagreement between critics — that disagreement is still reported, verbatim, as productive
tension; 2-of-3 voting and productive tension are answering two different questions (how severe
vs. what does the disagreement itself reveal) and neither substitutes for the other.

### Vacant lead

Try this fictional case on paper. The bakery promises accurate allergy information.
The Loaf label says "Nut free" and lists walnuts. The roster has two active members:

```
| handle | sub-councils | role | status | seated | fixture |
|---|---|---|---|---|---|
| crumb-c | label | member | active | rehearsal | unpromoted, inline |
| crust-k | label | member | active | rehearsal | unpromoted, inline |

## Groups

- leads: label=VACANT
```

The vacancy gets no row, persona, call or vote. Count these two simulated reports for
`label` or `full`. Keep both verbatim.

```text
Critic: crumb-c · Artifact: Loaf
| # | Finding | Evidence | Severity |
|---|---|---|---|
| 1 | The allergy claim contradicts the ingredients. | "Nut free" and "walnuts" | Critical |
Verdict: Withdraw the claim.
```

```text
Critic: crust-k · Artifact: Loaf
| # | Finding | Evidence | Severity |
|---|---|---|---|
| 1 | Front and back contradict each other about nuts. | "Nut free" and "walnuts" | Major |
Verdict: Correct the front panel.
```

[Five synthesis prompts](synthesis-shapes.md) in order: both flag the contradiction
(overlap only in simulation). It is the main defect, severity **hung** (Critical from
`crumb-c`, Major from `crust-k`, no third). No stance conflict. Type size is unmeasured,
so request a legibility review. The label fails the promise. Remove the false claim
as both critics require. The hung severity does not block this verdict.

### Worked cases

From the brand instance's roster: a poster's cited claim is rated Major by `george-l` and Minor by
`nick-l`, the only two active `creative` critics. The outcome is the same whether `creative` or
`full` was convened.

| Third verdict available | Recorded severity |
|---|---|
| None in `creative`; a `strategy` critic or an advisor is also seated | **Hung**: Major (`george-l`), Minor (`nick-l`). No third dispatch |
| A third active `creative` critic says Major | **Major** (2 of 3) |
| A third active `creative` critic says Critical | **Hung**: all three readings recorded |
| Both rate the claim Major but disagree on whether the poster should provoke at all | No vote. **Major** stands; the stance disagreement is reported verbatim as productive tension |

## Scope of the vote

The tie-break dispatch is scoped as narrowly as possible: one finding, not the whole artifact —
re-running a full critic pass to settle one contested severity wastes the third critic's read on
everything they'd agree with the first two about anyway, and risks introducing a fresh contested
finding the vote wasn't meant to adjudicate.
