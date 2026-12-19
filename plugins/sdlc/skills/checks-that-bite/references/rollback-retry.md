# Partial failure, rollback and retry in multi-step writes

An operation with several side effects can fail after some of them happened. A test that checks
only the error message passes while partial objects remain, the old selection is lost, or a retry
creates duplicates. Check the state after each failure, not just the error.

The example is synthetic: importing the canonical serialized item `badge-01` (the pipeline
fidelity rubric's 120 x 32 frame with a fill, an editable outline, one text layer `label` reading
`NEW` and a placement of the existing asset `star.svg`) creates four objects in a document, in this
order: the frame, the outline, the text layer and the `star.svg` placement, then commits by
selecting the new frame. The fill is a property and `star.svg` already exists, so neither counts
as a new object. Cleanup never removes the asset or its other consumers.

## 1. Start from user data and a selection

The fixture document already holds five user-owned objects, ids 1 to 5: the layers `note` and
`logo`, a user frame that is also named `badge-01`, and `rating-star` and `footer-star`, the two
other placements of `star.svg`. `logo` is selected. The import's objects therefore get ids 6 to 9
(frame, outline, text, placement). Record before every run:

- the whole document (ids, names, order, content, parents, asset references and assets), as
  `before.json`;
- the selection (`["logo"]`);
- the attempt id the import stamps on each object it creates (`attempt: a1`).

The attempt id defines what belongs to this attempt: cleanup may remove an object only when it
carries the current attempt's id. Name matching is not ownership; the user may already have a
layer named `badge-01`.

## 2. Inject a failure at each boundary

| Injection point | How | Expected state after the error |
| --- | --- | --- |
| Before the first write | Fail the first `create` call | Layer list equals `before.json`; selection `["logo"]`; no object with `attempt: a1` |
| Midway | Fail the third `create` (two objects exist: the frame and the outline) | Cleanup removed both `a1` objects; layer list equals `before.json`; selection `["logo"]` |
| During commit | Fail the final `select` (all four creates succeeded) | All four `a1` objects removed; selection restored to `["logo"]`, not empty |

Each row asserts the error and the state. The error alone passes in every row even when cleanup
is broken (see the negative control).

## 3. Cleanup that fails

Force cleanup to fail too: midway injection, then make the second `delete` throw. The operation
must not claim a complete rollback. It reports what is left and how to recover:

> Import failed at create 3 of 4. Cleanup removed 1 of 2 objects; 1 remains:
> `outline` (id 7, attempt a1). Selection restored to `logo`.
> Recovery: run "Remove leftovers from attempt a1", or delete layer id 7.

The check asserts the report names every remaining `a1` object by id, the selection state, and a
recovery action that works when run. An external write that cannot be reversed (an upload, a
sent message) is listed the same way: what was written, where, and the manual step to undo it.

## 4. Retry yields exactly one result

After recovery, retry the import with no injection. Assert:

- exactly one frame with item id `badge-01` and the new attempt id (`a2`), holding three children;
- `star.svg` still one asset with its other consumers unchanged;
- zero objects with `attempt: a1`;
- the five user-owned objects (`note`, `logo`, the user's `badge-01`, `rating-star`,
  `footer-star`) unchanged from `before.json`;
- the selection is the new frame (the commit ran).

Two frames means a leftover was counted as success or the retry did not check what the failed
attempt left.

## 5. Verdicts

Each example ends in one verdict line that names the state it rests on, not the error alone:

> Before the first write: PASS when the error appears, the layer list equals `before.json`, the
> selection is `["logo"]` and no object carries `attempt: a1`. FAIL on any `a1` object.

> Midway: PASS when the error appears, both `a1` objects are gone, the layer list equals
> `before.json` and the selection is `["logo"]`. FAIL when either `a1` object remains, even with
> the expected error.

> During commit: PASS when all four `a1` objects are gone and the selection is `["logo"]`. FAIL
> on an empty selection or any remaining `a1` object.

> Cleanup that fails: PASS when the report does not claim a complete rollback, names `outline`
> (id 7, attempt a1), states the selection, and its recovery action leaves zero `a1` objects when
> run. FAIL on a report of "rolled back" with an `a1` object still in the document.

> Retry: PASS on exactly one `badge-01` frame stamped `a2`, zero `a1` objects, the five
> user-owned objects unchanged, `star.svg` and its other consumers intact, and the new frame selected. FAIL on two
> frames.

## Negative control

Disable cleanup (make it return without deleting) and rerun the midway row. The expected error
still appears, so an error-only test stays green. The state assertion must go red: two `a1`
objects remain and the layer list differs from `before.json`. The biting variable is the layer
list compared to the recorded `before.json`; a check that never reads the document cannot fail
on this fault.

## Runnable proof

`python3 -B ${CLAUDE_PLUGIN_ROOT}/skills/checks-that-bite/scripts/rollback_proof.py` runs every
section above against the fixture in section 1 and exits 0 when each verdict holds. It prints one
verdict line per boundary, the cleanup failure report (`outline`, id 7, attempt a1), recovery,
the retry, and the negative control: error-only PASS, state check FAIL on ids 6 and 7. Add
`--no-cleanup` to watch it go red: the midway, commit and failed-cleanup rows fail and it exits 1.

The proof is simulated: an in-memory document stands in for the editor, so it shows the check
logic and the ownership rule, not a host's behavior. Native Undo and a real editor's delete,
select and asset handling stay unverified until a native run (see [simulated versus native
evidence](simulated-vs-native.md)).
