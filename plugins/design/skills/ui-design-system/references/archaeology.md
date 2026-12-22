# Document a product older than its guide

Use this when the product carries years of visual choices and nobody wrote them down. The result is a guide that says what is in use, how sure you are and what is still undecided.

## Workflow

1. Pick one frequent workflow, such as renaming an item and undoing it. Run it in the shipped product and note the revision, host and mode.
2. List the choices that recur along the way: colours, row heights, type sizes, icons, words, focus and feedback. A choice seen on one surface only is a candidate, not a rule.
3. Trace each recurring choice through the sources below. Ask each source only the question it can answer.
4. Write one record per claim, with the columns of the example. Where two sources disagree, keep both records and name the one in use.
5. Give each record one status. Move a claim to a stronger status only with new evidence.
6. Write the guide from the records. State what is in use as fact, label the rest with its status, and list unresolved decisions as open.

| Source | Question it can answer | What it cannot show |
|---|---|---|
| Running product | What do people see and use at this revision? | Why it is so, or who agreed |
| Source | Where is the value set, and what else reads it? | That the code path ever renders |
| Earlier revisions | When did it change, and what did it replace? | That the change was meant as a rule |
| Assets | Which files exist, in which formats and versions? | That a file is used, or approved for use |
| Dated decisions | Who chose what, when, and for which scope? | That the product adopted it |

An approval establishes intent. A rendered control establishes adoption. Record them separately when you have both.

## Statuses

- **Observed**: seen directly, at a named revision or date. Say where: only the running product shows that a choice is in use.
- **Inferred**: a reading of the evidence that nobody has confirmed, such as a reason or a rule behind a pattern.
- **Adapted**: worked out from an observed value for another context. Name the starting value and the method.
- **Proposed**: suggested, in a study or by you, and not agreed.
- **Approved**: a named role agreed to it, on a date, for a stated scope.

Confidence is separate from status. High means seen directly or stated in a dated record, medium means indirect evidence that agrees, low means one weak or ambiguous trace.

## When to stop

Stop when every recurring choice in the workflow has a record and a status, and one more source would not change what the guide says. An unresolved decision is a finished record, so write it down and move on. Start another workflow only when a reader needs it. A missing logo, name style or palette does not block the guide.

## What stays private

Keep these in private working notes: file paths, names of people, raw screenshots with real content, unreleased work, opinions about past choices, and artwork whose rights are unclear. The guide gets the claim, its status, the revision and surface, and a role such as "design lead" in place of a name. Keep superseded evidence in the notes, and mention it in the guide only where readers may still meet the old value.

If the `brand-design` plugin is installed, use its `brand-corpus` skill to archive many sources with their provenance. This page is enough without it.

## Worked example

Fernhill is a made-up notes editor, with invented values and dates. It ships in dark mode only. Its guide starts from the workflow "rename a note, then undo".

| Id | Status | Source | Date or revision | Surface | Observation | Interpretation | Confidence | Unresolved decision |
|---|---|---|---|---|---|---|---|---|
| A1 | Observed | Running product, sampled | r412, 2026-03-02 | Editor canvas, dark | `#17191D` | The dark canvas in use | High | None |
| A2 | Adapted | Calculated from A1: same HSL hue and saturation, lightness mirrored from 10% to 90% | Guide draft, 2026-03-04 | None yet, light mode does not ship | `#E2E4E8` | A starting point for a light canvas | Low | Whether to ship light mode, and with which canvas |
| A3 | Proposed | Colour study in the asset archive | 2021-11-08 | Mock-up of the editor canvas, dark | `#1F2430`, which conflicts with A1 | An earlier idea, superseded by A1. No revision checked used it | Medium | None |
| A4 | Observed | Running product, measured | r412, 2026-03-02 | Note list, menu, inspector | Rows are 28 px high on all three | One shared row height is in use | High | None |
| A5 | Inferred | Earlier revisions | r287 to r291, 2023-06 | Note list | Rows went to 32 px and back to 28 px, with no reason given | Density was probably preferred on purpose | Low | Whether 28 px is a rule for new surfaces |
| A6 | Approved | Decision record by the design lead, for all focusable controls | 2024-05-14 | None, a written rule | Focus ring is 2 px, outside the control | The intended rule. It does not show adoption | High | None |
| A7 | Observed | Running product, keyboard | r412, 2026-03-02 | Rename field, menu | The ring matches A6 in the field and is clipped in the menu | A6 is adopted in part | High | Whether to fix the menu or allow an exception |
| A8 | Observed | Running product | r412, 2026-03-02 | Application menu | The label reads "Fernhill" in the system font | A product name in a menu, not a wordmark | High | Identity: see A9 |
| A9 | Observed | Icon specimen in the asset archive, compared with the running product | Specimen 2022-02-17, product r412 | Specimen sheet only | A leaf glyph among sample icons, absent from the surfaces checked. No approved mark was found | A sample, not a logo | High that it exists, low on its purpose | Identity: no mark, wordmark or logo is established |

**Reading the three canvas values.** `#17191D` (A1) is the only one observed in use. `#E2E4E8` (A2) was calculated from it and has never shipped. `#1F2430` (A3) is older, conflicts with A1 and stays on file as superseded.

What the guide then says:

> **Canvas.** Dark, `#17191D`, in use at r412. A light canvas of `#E2E4E8` is an untested adaptation.
> **Rows.** 28 px in the note list, menu and inspector at r412. Not confirmed as a rule for new surfaces.
> **Focus.** 2 px ring outside the control, approved 2024-05-14. Known gap at r412: clipped in the menu.
> **Identity.** Open. The product name appears as menu text. No mark, wordmark or logo is approved.

The work ends here. The existing interface is documented and identity stays listed as open. Nobody was asked to choose a logo, and rolling out one that is approved later is separate work.
