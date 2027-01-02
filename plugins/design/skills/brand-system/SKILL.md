---
name: brand-system
description: >-
  Find or trace an already approved brand mark, wordmark, icon, optical master,
  or scoped asset for a real touchpoint, logical size, density and source revision.
  Inventory brand authorities, rights, adoption and evidence; reconcile actual
  applications without authoring a new identity. NOT new positioning or identity
  (brand-design:make-brand), rubric scoring (brand-design:check-brand-rubric),
  drawing or optically adjusting UI icons (ui-iconographer), or product component
  and semantic token design (ui-design-system).
---

# Brand system

Write new authority summaries in American English. Keep approved brand copy, source quotations, official names and field names intact. Follow the user’s requested language or locale.

A brand system is a read-only map of what is authoritative, how it may be expressed,
where it is used, and what evidence supports its use. A shared method does not impose
a shared aesthetic. Start from the brand and the actual consumer, not a template.

## Route by the requested outcome

Ask what the audience needs to do with the result only when it changes the work. Keep lookup read-only. Track ownership, permission, adoption, verification, approval and publication separately. Presence in a header proves usage alone.

| Request | Route if available | Without that peer |
| --- | --- | --- |
| Which approved logo goes on the ticket? | Stay here | Resolve the source, size and usage scope below. |
| Develop a position or a mixed brief | `make-brand` for strategy or `creative-team` for mixed work | State the reader, promise, open decisions and evidence. |
| Show the brand in print and on screen | `brand-expression` | Draft a rule, two applications and a counterexample. |
| Make a guide for brand owners | `make-brand-guidelines` | Separate adopted rules, proposals, examples and owners. |
| Document a themed button for builders | `ui-design-system` | Trace inputs, states and a rendered change. |
| Draw an icon to a settled spec | `ui-iconographer` | Follow the supplied grid and check the target size. |

For “find our logo and design a new guide”, resolve the asset first. Carry its restrictions into the draft. If rights are missing, use a labeled placeholder. Creative work never writes back to the authority map by implication.

## Choose a job

- **Discover or extract:** inventory corpus, voice, identity, UI and application
  sources. Follow owners and evidence; stop when authority is absent or conflicting.
- **Resolve:** select the approved mark, optical master or variant for the actual surface,
  logical size and density. A bitmap size alone is not a logical size.
- **Reconcile:** compare the intended identity with its current consumer and proof.
  Distinguish decision, adoption, verification and publication.

## Work one traceable slice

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

Optional peers include brand-design for strategy, orientation, corpus or
rubric work, ui-design-system for component semantics, specialist design skills for
implementation, and context:agent-contracts for general runtime contracts. Their
absence leaves results unchanged. This reader creates no
brand corpus, Brand Atlas, delivery pipeline, or integration with those plugins.

## Handoff

Name each decision owner, revision, route, scoped identity, consumer and evidence.
Distinguish proposed and observed from approved; record missing permissions,
unverified claims, and the next safe action. Do not modify the brand or its consumers
during discovery.
