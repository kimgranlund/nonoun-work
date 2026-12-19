# Minimum useful outcome for imports, conversions and batches

An import can raise no error, return a success status and still give the user nothing. The
outcome of an import, conversion or batch is the usable result it leaves, so the plan defines the
minimum useful result before conversion runs and checks it on the final result before anything is
committed.

The example is synthetic and reuses the item from the pipeline fidelity rubric: `badge-01`, a
120 x 32 frame with a fill, an editable outline path, one text layer `label` reading `NEW`, and a
linked asset `star.svg` (three visible children). Its contrast is `spacer-01`, a layout frame with the same 120 x 32
geometry whose source holds no visible child and no fill, marked transparent on purpose.

## 1. Define the minimum before converting

The minimum depends on the purpose of the request, not on the shape of the result. Write it down
with the plan, from the source, before any conversion:

| Purpose | Useful features (at least one must survive, in the stated form) | Not useful on its own |
|---|---|---|
| Editable badge | `label` as an editable text layer; the outline as an editable vector path | the frame, the fill, a bitmap of the whole badge, the asset alone |
| Swatch | the frame fill color | (the fill is the whole minimum) |
| Layout spacer | the frame geometry, when the source declares it transparent and holds no visible child | |

Complete means every useful feature of the purpose survived in its form. Also record the source's
visible child count (`badge-01`: 3, `spacer-01`: 0). An empty result is intentional only when the
source was empty too.

## 2. The five classes

| Class | Rule | Commit | User's next action |
|---|---|---|---|
| complete | every useful feature survived | yes | none |
| useful partial | at least one useful feature survived, some omitted | yes, with each omission listed | fix or accept the listed omissions |
| unintentionally empty | no useful feature survived and the source had visible content | no; the host stays unchanged | take the offered fallback or report the diagnostics |
| recoverable failure | conversion stopped on a condition a retry can clear | no | retry after the named condition clears |
| terminal failure | conversion cannot succeed for this input | no | change the input as the guidance says |

The fallback for an empty result is offered, never applied silently: for the editable badge,
import `badge-01` as one labelled, non-editable image, or open the diagnostics.

## 3. Fixtures

| Fixture | Intended purpose | Retained | Omitted | Class | Commit | User's next action |
|---|---|---|---|---|---|---|
| F1 full | editable badge | frame, fill, outline path, `label` text, `star.svg` link | nothing | complete | yes | none |
| F2 useful partial | editable badge | frame, fill, `label` text | outline (`OMIT_STROKE_STYLE`), `star.svg` (`OMIT_ASSET_UNAVAILABLE`) | useful partial | yes, two omissions listed | redraw the outline; relink the asset |
| F3 background only | editable badge | frame, fill | outline, `label`, `star.svg` | unintentionally empty | no | take the image fallback |
| F3s background only | swatch | frame, fill | outline, `label`, `star.svg` | complete | yes | none |
| F4 total loss | editable badge | empty 120 x 32 frame | all 3 visible children (`OMIT_UNSUPPORTED_NODE` x3) | unintentionally empty | no | take the image fallback |
| F5 intentional transparency | layout spacer | empty 120 x 32 frame | nothing (source had 0 visible children) | complete | yes | none |
| F6 input unavailable | editable badge | nothing | `badge-01.json` locked by another process (`INPUT_UNAVAILABLE`) | recoverable failure | no | retry when the file is free |
| F7 unsupported document | editable badge | nothing | format version 9 not supported (`FORMAT_UNSUPPORTED`) | terminal failure | no | export the source in format version 8 or earlier |

F4 and F5 are the pair: the same empty 120 x 32 frame, opposite verdicts. The result alone cannot
tell them apart; the source's visible child count and the declared purpose can. F3 and F3s are the
same result under two purposes: a background satisfies a swatch request and never a request for
editable text.

## 4. Recheck the final selection

A review step lets the user deselect parts before committing. The outcome is recomputed on the
final selected subset, never carried over from the assessment made before review.

F2 before review: `label` is the only surviving useful feature, so the class is useful partial.
The user deselects `label`. The selection is now frame and fill, no useful feature remains, and
the class becomes unintentionally empty: no commit, the host stays unchanged, and the fallback is
offered. A verdict cached from before review still says useful partial and commits a frame; that
verdict is invalid once the last useful part is gone.

## 5. Batches

Classify each item, then the batch. Commit the usable items only. The batch is complete when
every item is complete, useful partial when some items are usable, and unintentionally empty when
none is.

| Batch | Per item | Aggregate | Commit |
|---|---|---|---|
| mixed | `badge-01` complete, `badge-02` total loss, `badge-03` useful partial | useful partial, 2 of 3 usable | `badge-01` and `badge-03`; `badge-02` reported with its codes |
| none usable | `badge-01`, `badge-02`, `badge-03` each total loss | unintentionally empty, 0 of 3 usable | nothing; the host stays unchanged and the fallback is offered per item |

## 6. Diagnostics: stable codes, plain guidance

Each diagnostic carries a stable code, a message and plain guidance. Classification reads the
code and the surviving features, never the message text.

| Code | Message | Guidance |
|---|---|---|
| `OMIT_STROKE_STYLE` | Outline stroke style not supported | The outline was left out. Redraw it, or import as an image to keep its look. |
| `OMIT_ASSET_UNAVAILABLE` | `star.svg` could not be read | Relink the asset, then import again to restore it. |
| `OMIT_UNSUPPORTED_NODE` | Layer type not supported | This layer was left out. Import as an image to keep its look. |
| `INPUT_UNAVAILABLE` | Source file is in use | Close the file elsewhere and retry. |
| `FORMAT_UNSUPPORTED` | Format version 9 is not supported | Export the source in format version 8 or earlier. |

- Rewording: changing `OMIT_STROKE_STYLE`'s message to "This stroke can't be converted yet" leaves
  F2 a useful partial, because the code did not change.
- Unknown warnings: a code the checker does not know (`W_BLEND_PLUS_DARKER` from a newer
  converter) is kept verbatim in the report with its message. It neither drops out nor changes the
  class on its own.
- API success: the converter returns status `ok` for F3 and F4. A successful call is necessary,
  not sufficient; the class comes from the rubric above.

To expose the same outcome to people and to programs, give the GUI dialog, the command line and
the JSON result one outcome object (class, commit decision, per-item results, diagnostics with
code, message and guidance) and one exit code per class. The `app-as-cli` skill (dev-tools plugin)
covers designing that shared command surface.

## 7. Walk the table twice

Check A reads only the API status. Check B applies the rubric before any write.

| Fixture | Expected class | Expected commit | Check A | Check B |
|---|---|---|---|---|
| F1 | complete | yes | pass, commits | complete, commits |
| F2 | useful partial | yes | pass, commits | useful partial, commits |
| F2 after deselecting `label` | unintentionally empty | no | pass, commits an empty frame | unintentionally empty, no write |
| F3 | unintentionally empty | no | pass, commits a background | unintentionally empty, no write |
| F3s | complete | yes | pass, commits | complete, commits |
| F4 | unintentionally empty | no | pass, commits an empty frame | unintentionally empty, no write |
| F5 | complete | yes | pass, commits | complete, commits |
| F6 | recoverable failure | no | fail (error status) | recoverable failure, no write |
| F7 | terminal failure | no | fail (error status) | terminal failure, no write |

Check A accepts F3, F4 and the deselected F2: three empty results committed with no exception
raised. Check B rejects all three before mutation and still commits F5 and F2.

## Negative control

The variable that bites is the count of surviving useful features compared with the source's
visible child count. Replace Check B with a check that reads only the API status (Check A): the F4
and F3 rows must go red, committing where no commit is expected. Replace it instead with "the
result has at least one child": F4 is still rejected, but F5 and F3s go red the other way, an
intentional layout and a valid swatch refused. A rubric that stays green on both is not reading the purpose or the source.
The matching controls for the check itself are in the `checks-that-bite` skill's empty-success
reference.

Resource limits for large batches (memory, time, item count) are defined elsewhere. The bounds,
their units, inclusive limits and diagnostic codes are in "Resource budgets (synthetic)" in
`${CLAUDE_PLUGIN_ROOT}/skills/architect/references/contract-compatibility.md`, and the controls
that make a budget check bite are in
`${CLAUDE_PLUGIN_ROOT}/skills/checks-that-bite/references/resource-budgets.md`. A budget rejection
comes before the usefulness check in this reference: an input refused for a `LIMIT_*` code never
reaches the outcome check, so it is not a total loss or an empty result.
