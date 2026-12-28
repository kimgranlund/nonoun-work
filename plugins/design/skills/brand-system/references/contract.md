# Portable brand-system contract 1.0

## Decision and versioning

The manifest is an index, not a new source of truth. Each record points to the one
project-owned fact and its exact revision. Different plugins may produce or read it
with this same schema; no plugin must be installed alongside the design plugin.
Version 1.0 is closed and explicitly selected: a reader refuses other versions,
unknown fields or unsupported query fields. Within 1.0, extend data using stable
namespaced role and record IDs and scoped records. New field semantics require a
versioned schema and reader update. A later adapter must declare which versions it
reads, preserve IDs and source revisions, and pass the same positive and negative
fixtures. Migrations are explicit, never performed by these read-only commands.
Do not remove or reinterpret existing records while adding new fields. The JSON
Schema owns structural validation; the reader owns graph, freshness and lookup
constraints that JSON Schema cannot express.

## Record graph

- **authority**: one scoped fact, by role, and its existing owner and revision.
- **variant**: one `variant-of` authority; scope can narrow the authority.
- **consumer**: one `uses` variant or export, on the actual application surface.
- **export**: one `export-of` variant; a raster's logicalPx × density = bitmapPx.
  The variant's logical size and intended surface must match. A verified local PNG
  receipt names its path relative to the manifest and SHA-256; its square dimensions
  must match bitmapPx. The reader checks the files only inside the manifest folder.
- **proof**: one `verifies` subject, its exact source revision, method and verdict.
  A proof may be historical; a verified subject needs a passing proof of its current
  revision. For a local raster, the proof additionally binds the exact artifact SHA-256. No proof validates itself or confers approval.
- `supersedes`: allowed between records of the same kind/role, only pointing to
  a record marked superseded. Preserve history; never silently replace old IDs.

Scope supports the surface, logical display pixels, density, and physical bitmap
pixels. Absence is not a universal fallback for lookup. Authority overlap is
conservative: unspecified qualifiers can overlap a specified scope, so two active
authorities for the same overlapping role are a conflict. Explicit superseded
history does not conflict with its replacement.

The stable `id` and role use lowercase namespaced segments. An alias is a display
search term; normalize case and whitespace only. Two valid records may share an
alias. Exact `id` lookup never interprets it as an alias. All supplied query fields
must match; unspecified fields are not guessed. A role-only lookup can match more
than one kind, so use a kind when intended. Never pick a winner by array order.

Every record has a source owner, locator and exact Git or SHA-256 revision. A locator
is an opaque path/anchor/reference, never followed by this reader. The producer
must resolve and check it before authoring the record. Rights status and its basis
state the evidence for use, not permission to disclose or publish.

Decision (observed, inferred, proposed, approved, superseded), adoption, verification,
and publication are independent fields. An old actual application may be adopted
without approved intent. A proof can pass without approval or publication. A
recognized approved rule can be untested. State words are assertions with scope,
not implied transitions. A selected unapproved, stale/failed or rights-unconfirmed
record returns unresolved; an untested approved record can be found with its
unchecked state explicit. If its authority/master is not approved or is stale,
stop. Superseded records remain discoverable as history, never resolved as current.

## Discovery and queries

Point the reader at an exact manifest file, or a directory containing
`brand-system.manifest.json` or `brand-system/brand-system.manifest.json`.
It checks those two locations only; no recursive scan, new files or migration.
Zero candidates yields missing; two yields ambiguity. Missing path never means
"create a brand." The archaeology route explains how to find source authorities
even when the project has no index.

`validate` checks structure, graph, conflicting authorities, proof revisions,
and local PNG receipts. It reports error codes, not record contents or paths.
Two codes name rules that the schema cannot show: a proof has exactly the scope of
its subject (`proof-scope`), and linked records have the same role (`relation-role`).
`discover` returns the **public** records only (including historical states).
`lookup` accepts a JSON object containing any of id, kind, role, alias, scope.
At least one is mandatory, scope keys are the same as the schema, and aliases
are exact normalized strings. It returns:

| status | meaning |
| --- | --- |
| valid / found | structurally valid inventory / one applicable record, with public related authority/master and its evidence |
| missing | no readable candidate, no public record in it, or no matching permitted record |
| ambiguous | several independently applicable manifests or records; ask for a missing qualifier |
| unresolved | a single matching record but the decision/evidence/rights state prevents a safe recommendation |
| invalid | malformed schema, unsupported version, contradictory graph, stale verified claim or local artifact mismatch |

Exit 0 for valid/found; 2 invalid input/manifest; 3 missing; 4 ambiguous; 5 unresolved.
An index without a public record gives discovery and lookup the same missing answer
as no index: the existence of a restricted record is not disclosed.

## Visibility boundary

`visibility: public` applies to the entire record, including every field and its
source locator. Never put a private path, unpublished art, client material or
secret in a public record. A public record may not link to restricted records.
Public query and discovery deliberately have no flag for privileged output; they
filter the structurally valid index before graph traversal or local asset reads,
and do not return restricted IDs, aliases, source, rights notes, evidence or counts.
Private records can exist in a separate, authorized project-local input to
`validate`; its diagnostics are code-only. A caller of these filesystem commands
already requires host-authorized file access. They are not an authentication server,
and raw manifest access is not protected by the projection. An external adapter
must authorize the file/source before opening it and use only this public projection
for unauthenticated requests. The manifest is not credentials or approval.

## Limits

The checks prove the record and local PNG relationships, not visual taste,
recognition, license validity, production state, historical decisions, remote
source reachability or runtime host permissions. Source inspections and independent
fresh-agent trials need separate receipts. This first contract does not author
assets, alter projects, publish a catalogue or implement new integrations.
