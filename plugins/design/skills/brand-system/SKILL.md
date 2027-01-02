---
name: brand-system
description: >-
  Create or extend a brand system for a project or companion app, including
  mixed requests to find existing assets and draft a system or UI guide.
  Start with the working foundation. For lookup, inventory, audit or verification
  alone, trace approved marks, wordmarks, icons, optical masters, rights, adoption
  and evidence by touchpoint, logical size, density and source revision. Read only.
  For standalone positioning or identity use brand-design:make-brand, for scoring
  brand-design:check-brand-rubric, for UI icon drawing and optical adjustments
  ui-iconographer, and for components and semantic tokens ui-design-system.
---

# Brand system

Write new authority summaries in American English. Keep approved brand copy, source quotations, official names and field names intact. Follow the user’s requested language or locale.

## Route by the requested outcome

Respect explicit limits. Ask what the audience needs to do only when it changes
the work. For lookup, inventory, audit or verification alone, use the read-only
jobs below and end with findings. For a settled craft brief, apply the supplied
decisions without reopening strategy.

Track ownership, permission, adoption, verification, approval and publication
separately. Presence in a header proves usage alone.

| Request | Route if available | Without that peer |
| --- | --- | --- |
| Which approved logo goes on the ticket? | Stay here | Resolve the source, size and usage scope below. |
| Make or extend a brand system, alone or with other work | Follow the foundation steps below. Use `creative-team` for mixed work. | Draft here and show how the decisions shape the requested work. |
| Develop just the position | `make-brand` | State the audience, alternative, promise, evidence and open decisions. |
| Show the brand in print and on screen | `brand-expression` | Draft a rule, two applications and a counterexample. |
| Make a guide for brand owners | `make-brand-guidelines` | Separate adopted rules, proposals, examples and owners. |
| Document a themed button for builders | `ui-design-system` | Trace inputs, states and a rendered change. |
| Draw an icon to a settled spec | `ui-iconographer` | Follow the supplied grid and check the target size. |

For a mixed request like “find our logo and draft a system”, resolve the asset
first. Report the result and carry restrictions into a separate draft. Missing
or conflicting authority blocks reuse. Use a labeled placeholder and continue
with the independent decisions.

## Create or extend a brand system

1. **Recover decisions first.** Keep the survey read-only. Use
   `brand-design:check-brand-orientation` if available. Otherwise follow
   the [authority map](references/authority-map.md)
   from the brief and project entry through one relevant decision, its application
   and any recorded result. Cite owner, source, revision and scope where known.
   Separate decisions from observed use. For a companion, distinguish requested
   family cues from what the new product can claim. Never inherit audience,
   history or rights by association. Name conflicts and gaps in what you could
   inspect. If both audience and purpose are unknown, ask who needs to do what.
2. **Return the working foundation before choosing a mark or styling a guide.**
   Use the draft method in `brand-design:make-brand` when available. Cite
   applicable decisions and draft only the gaps in the same response. With either
   peer missing, use the steps here and say which deeper survey or strategy work
   you skipped. A brief alone can support a provisional draft. No manifest or
   corpus is required. Label each proposal and assumption. Where evidence runs
   out or conflicts, name the question that would settle the choice.
   - Who needs what, and what would they do instead? State the position, promise,
     evidence and its limits. Separate an ambition from what works today.
   - Name one concise brand idea. Give it at least two pillars, each with a
     decision it changes, a tempting option it rules out and the cost.
   - Compare two creative territories for that idea on the same application and
     hard case. Show how each looks and reads, what it costs and why one holds
     up better. If the direction is settled, test that one in both situations.
   - Show the voice in an ordinary moment and in bad news. Pair words to use
     with words to avoid. Explain what stays constant as the tone changes.
3. **Apply it.** Deliver the requested work and show which foundation decision
   drives each proposed rule or example. Use `brand-expression` if available
   for deeper development.
   While the strategy is open, use samples to test it and flag what still needs
   confirmation before finishing the identity. Keep proposals out of the asset
   index. Drafting grants no approval, write-back or publication rights.

## Read-only asset jobs

- **Discover or extract:** inventory corpus, voice, identity, UI and application
  sources. Follow owners and evidence; stop when authority is absent or conflicting.
- **Resolve:** select the approved mark, optical master or variant for the actual surface,
  logical size and density. A bitmap size alone is not a logical size.
- **Reconcile:** compare the intended identity with its current consumer and proof.
  Distinguish decision, adoption, verification and publication.

### Work one traceable slice

1. See [authority boundaries](references/authority-map.md). Find the
   existing project-owned record before making a manifest. Do not reauthor strategy,
   duplicate token values, copy artwork or treat historical product behavior as approval.
2. Record the source owner, locator, exact revision, rights, and decision scope.
   Record observed and inferred evidence as such. Keep restricted evidence in a
   project-owned location outside public deliverables.
3. For an index, give each authority, variant, consumer, export and proof a stable ID.
   Link them using the [portable contract](references/contract.md) and its
   [JSON Schema](references/brand-system.schema.json). Do not invent values to fill gaps.
4. Without the CLI or index, report owner evidence and gaps. Leave lookup unverified.
   With the folder and project index, run the CLI below. Report what
   would settle any failure. Never infer approval from use, identity from pixels or permission from a listing.
5. Show one exact-revision slice, scope, consumer and proof. Report unverified
   recognition, physical print, real devices and host behavior separately.

## Local entry point

Use Node 22+ and a POSIX shell in this skill folder. No install, network or peer needed.
For real data, replace `examples/fixture` with the manifest path and adjust the query.
The read-only CLI never follows locators or grants rights. Tests create and remove temporary files.

```sh
node scripts/brand-system.mjs discover examples/fixture
node scripts/brand-system.mjs validate examples/fixture
node scripts/brand-system.mjs lookup examples/fixture '{"kind":"export","role":"identity.icon","scope":{"surface":"toolbar","logicalPx":16,"density":2,"bitmapPx":32}}'
node scripts/brand-system.mjs lookup examples/fixture '{"kind":"export","role":"identity.icon","scope":{"bitmapPx":32}}' || test "$?" -eq 4
node --test scripts/brand-system.test.mjs
```

The second lookup is ambiguous (exit 4). For a 32 px listing use
surface listing, logicalPx 32 and density 1. See the contract for discovery,
queries, return values, visibility and versions.

The reader works without peers. It creates no brand corpus, Brand Atlas,
delivery pipeline or plugin integration.

## Handoff

Name each decision owner, revision, route, scoped identity, consumer and evidence.
Distinguish proposed and observed from approved; record missing permissions,
unverified claims, and the next safe action. Do not modify the brand or its consumers
during discovery.
