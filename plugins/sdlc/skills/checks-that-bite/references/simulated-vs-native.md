# Simulated versus native evidence

A check that runs against a simulated host proves what the simulation models. It cannot prove
what the real host does with font substitution, layout, Undo history or permissions. When a
criterion depends on the host, the verdict keeps the two kinds of evidence apart and says which
one each claim rests on.

The example is synthetic: a plugin imports the serialized item `badge-04` (a badge with an
editable outline and four editable text layers; a variant of the `badge-01` in the pipeline fidelity
rubric, which has one text layer) into a desktop editor, as one Undo step.

## 1. Record four fields for every host-dependent claim

| Field | What it holds |
| --- | --- |
| Environment | The host the check ran in: unit runner, simulated host (a fake editor API), integration harness, or the native editor with its version |
| Behavior observed | What the check actually saw, in the host's own terms (document layer list, text wrap, Undo result) |
| Substituted | What the environment replaced: a stub API, a fake font metrics table, a recorded Undo stack |
| Remaining uncertainty | Which part of the claim this environment cannot reach |

Keep the environment separate from the build under test. The build is the packaged plugin
(archive name and SHA-256); the environment is where it ran. A packaged plugin can still run
against a simulated host, so "tested the release archive" does not mean "tested in the native
editor".

## 2. The example verdict

| Leg | Artifact | Environment | Observed | Proves |
| --- | --- | --- | --- | --- |
| Unit | `test/import.test.js`, 9 assertions on the layer plan | Unit runner, no host | The plan for `badge-04` lists one outline path and four text layers | The plan is built correctly |
| Simulated host | `test/fake-editor.test.js` against `fake-editor.js` | Simulated host, stub `undo.begin()` and `undo.end()`, fixed-width font table | Four `createText` calls, one `undo.begin`/`undo.end` pair | The plugin calls the API it should, in the right order |
| Integration | `plugin-1.4.0.zip` (SHA-256 recorded) loaded in the simulated host | Simulated host, packaged build | Same calls from the packaged entry point | The archive wires the same code path |
| Native | none: native editor not available on the verification machine | none | none | nothing |

## 3. A stubbed Undo proves invocation only

The simulated leg asserts that `undo.begin()` and `undo.end()` were each called once around the
creates. That shows the plugin asked for one Undo step. It cannot show that the native editor
groups the creates into that step, or that Undo removes all of them.

The native check observes the document, not the calls:

1. Before import: record the layer list (ids and names) and the selection.
2. Import `badge-04`; record the layer list again (six new objects expected: the group, the outline and four text layers).
3. Press Undo once.
4. After Undo: the layer list and selection equal step 1 exactly. A leftover layer, or a second
   Undo needed to clear them, fails the claim.

The same applies to text: a fake font table never wraps a label, so "labels fit" needs the
native editor's text bounds, read after import with its real fonts.

## 4. Native unavailable: keep the criterion unverified

With no native run, the verdict reads:

> Criterion 2 (one Undo removes the import): UNVERIFIED. Simulated host shows one
> `undo.begin`/`undo.end` pair around four `createText` calls (`test/fake-editor.test.js`).
> Outstanding check: in the native editor at the supported version, record the layer list,
> import `badge-04`, press Undo once, and compare the layer list and selection to the record.

The outstanding check is named in full so the next person with native access can run it as
written. The criterion does not pass on the simulated evidence.

## 5. Reject the broad claim, keep the valid evidence

A builder summary says "import verified, native fidelity confirmed". The verifier splits it:

- Rejected: "native fidelity confirmed". No leg ran in the native editor (table row 4), so
  nothing observed wrapping, fonts or Undo history there.
- Kept: "the plugin issues one Undo group around four text creates", backed by the simulated and
  integration legs, stated with their environment.

The verdict fails the native criterion and passes the API-call criterion. It does not throw out
the simulated evidence because the broad claim was wrong.

## Negative control

The variable that bites is the stubbed Undo. Make the stub's `undo.end()` a no-op that records
the call but groups nothing (the realistic failure: the host ignores the grouping). The simulated
leg must stay green, because it only counts calls. The native check in section 3 is the one that
goes red, with six objects left after one Undo. If a proposed native check stays green against
that fault, it is reading calls, not the document.
