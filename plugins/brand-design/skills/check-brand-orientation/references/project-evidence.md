# What can a repair tool promise?

A fictional team asks, "What have we decided? Then draft the missing idea for the repair screen."
They have no brand documents. These are the entire inputs for one repair of a broken link.

| Source | Evidence |
|---|---|
| README, Quick start, r1 | "For site editors. We fix broken links automatically." |
| Launch poster, r1 | "Walk away. It's fixed." |
| Product owner's decision 7, r2 | "Replace the automatic repair in Quick start. Editors must review each link change before it is saved." |
| Repair screen, r2 | "Review replacement" and "Apply" |
| Recorded passing test, single link, r2 | A proposed replacement leaves the original link intact until the editor selects Apply. Then the replacement is saved. |

## Survey

- **Research, working.** Quick start identifies site editors as the intended audience.
  No interviews establish how editors feel about review.
- **Strategy, drifting.** Decision 7 explicitly replaces the r1 promise for link repairs.
  The poster repeats the old promise. Keep both as history. The owner decided the workflow.
  The team has yet to choose a brand pillar.
- **Expression, working.** The r2 screen offers review. The single-link test demonstrates
  that saving waits for Apply in that case. Batch repairs remain unverified.
- **Stewardship, missing.** The team confirms it has no brand guide. First reconcile Quick
  start with decision 7. Then use `make-brand` to propose the missing pillar for owner review.

An inventory ends here. Leave the README and poster untouched.

## Continue for the creation request

Proposed pillar **The editor controls the change** [assumed]. Decision 7 gives editors the
last word and the r2 test shows where that happens. Spend a line on the choice even if a
speed claim would be shorter. Reject "Fixes everything automatically" because it contradicts
decision 7 and extends one test to every repair. Try this sentence on the repair screen:

> Review the suggested link and select Apply to save it.

## Change only decision 7

At r3 the owner replaces decision 7 with "Save a single link repair immediately and offer Undo."
Reopen the review requirement, control pillar and Apply sentence. The r2 screen and test still
show the old behavior. Check a current run before promising immediate saves or Undo. Quick
start now agrees with the new intent for single links, but the blanket slogan still overclaims.
Keep the site editor audience and the broken link task from Quick start. Batch scope is still
unknown. If the decision came from a private discussion, keep its wording there. A public guide
can simply leave the save behavior pending verification.

## Change the available evidence

| Input instead | What changes |
|---|---|
| Full current corpus with an approved pillar and matching screen guidance | Cite the relevant sections and reuse both. No gap to draft. |
| Only Quick start and the r2 screen | Flag the tension. Ask whether review is required. The button alone cannot settle it. |
| Only the brief "Help editors catch broken links before launch" | Take audience and goal from the brief. Propose "Spot broken links before publishing" [assumed] as an ambition. Verify detection before claiming it works. |
| Same brief, repository access denied | Continue from the brief. Report "could not inspect the repository" and request the relevant decision. The existence of a guide is unknown. |
| Owner says "Our new companion checks captions. Match the repair tool's short verbs." | The brief supplies a task and a writing cue. Try "Check captions" [assumed]. It supplies no audience, positioning, shared history or license to reuse the repair tool's mark. |
