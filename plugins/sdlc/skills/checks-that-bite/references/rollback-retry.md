# Partial failure, rollback and retry in multi-step writes

An operation with several side effects can fail after some of them happened. A test that checks
only the error message passes while partial objects remain, the old selection is lost, or a retry
creates duplicates. Check the state after each failure, not just the error.

The example is synthetic: importing the serialized item `badge-01` (a badge with an editable
outline and four editable text layers) creates six objects in a document: a group, the outline
path and the four text layers, then commits by selecting the new group.

## 1. Start from user data and a selection

The fixture document already holds two user layers, `note` and `logo`, with `logo` selected.
Record before every run:

- the layer list (ids, names, order), as `before.json`;
- the selection (`["logo"]`);
- the attempt id the import stamps on each object it creates (`attempt: a1`).

The attempt id defines what belongs to this attempt: cleanup may remove an object only when it
carries the current attempt's id. Name matching is not ownership; the user may already have a
layer named `badge-01`.

## 2. Inject a failure at each boundary

| Injection point | How | Expected state after the error |
| --- | --- | --- |
| Before the first write | Fail the first `create` call | Layer list equals `before.json`; selection `["logo"]`; no object with `attempt: a1` |
| Midway | Fail the third `create` (two objects exist) | Cleanup removed both `a1` objects; layer list equals `before.json`; selection `["logo"]` |
| During commit | Fail the final `select` | All six `a1` objects removed; selection restored to `["logo"]`, not empty |

Each row asserts the error and the state. The error alone passes in every row even when cleanup
is broken (see the negative control).

## 3. Cleanup that fails

Force cleanup to fail too: midway injection, then make the second `delete` throw. The operation
must not claim a complete rollback. It reports what is left and how to recover:

> Import failed at create 3 of 6. Cleanup removed 1 of 2 objects; 1 remains:
> `outline` (id 7, attempt a1). Selection restored to `logo`.
> Recovery: run "Remove leftovers from attempt a1", or delete layer id 7.

The check asserts the report names every remaining `a1` object by id, the selection state, and a
recovery action that works when run. An external write that cannot be reversed (an upload, a
sent message) is listed the same way: what was written, where, and the manual step to undo it.

## 4. Retry yields exactly one result

After recovery, retry the import with no injection. Assert:

- exactly one object group with item id `badge-01` and the new attempt id (`a2`);
- zero objects with `attempt: a1`;
- the user layers `note` and `logo` unchanged from `before.json`;
- the selection is the new group (the commit ran).

Two groups means a leftover was counted as success or the retry did not check what the failed
attempt left.

## 5. Verdicts

Each example ends in one verdict line that names the state it rests on, not the error alone:

> Before the first write: PASS when the error appears, the layer list equals `before.json`, the
> selection is `["logo"]` and no object carries `attempt: a1`. FAIL on any `a1` object.

> Midway: PASS when the error appears, both `a1` objects are gone, the layer list equals
> `before.json` and the selection is `["logo"]`. FAIL when either `a1` object remains, even with
> the expected error.

> During commit: PASS when all six `a1` objects are gone and the selection is `["logo"]`. FAIL
> on an empty selection or any remaining `a1` object.

> Cleanup that fails: PASS when the report does not claim a complete rollback, names `outline`
> (id 7, attempt a1), states the selection, and its recovery action leaves zero `a1` objects when
> run. FAIL on a report of "rolled back" with an `a1` object still in the document.

> Retry: PASS on exactly one `badge-01` group stamped `a2`, zero `a1` objects, `note` and `logo`
> unchanged, and the new group selected. FAIL on two groups.

## Negative control

Disable cleanup (make it return without deleting) and rerun the midway row. The expected error
still appears, so an error-only test stays green. The state assertion must go red: two `a1`
objects remain and the layer list differs from `before.json`. The biting variable is the layer
list compared to the recorded `before.json`; a check that never reads the document cannot fail
on this fault.
