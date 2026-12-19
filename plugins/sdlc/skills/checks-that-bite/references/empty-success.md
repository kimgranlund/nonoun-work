# A successful operation that produced nothing usable

An import can return status `ok`, raise nothing and leave an empty frame. A check that reads the
status, the error or the result's shape passes it. Each control below breaks one part of the
outcome check and names the fixture that must go red.

The example is synthetic and matches the plan-verification skill's minimum outcome rubric:
`badge-01` (a 120 x 32 frame with a fill, an outline path, a text layer `label` reading `NEW`, and
a linked `star.svg`) imported for an editable badge, and `spacer-01`, a frame with the same
geometry whose source is empty and marked transparent. Fixture names follow that rubric: F2 useful
partial (only `label` survives), F3 background only, F3s the same result for a swatch request, F4
total loss (empty frame from a 3-child source), F5 intentional transparency (empty frame from an
empty source).

## 1. Controls

| Control (break this) | Fixture that must go red | Fixture that must stay green | Biting variable |
|---|---|---|---|
| Classify on the API status alone | F4 and F3 commit; expected no commit | F5, F2 | surviving useful features versus the source's visible child count |
| Classify on "the result has a child" | F5 and F3s are rejected; expected commit | F4 rejected | the source and the declared purpose, not the result's shape |
| Drop the source visible-count comparison (treat every empty frame as intentional) | F4 commits | F5 | the source's visible child count (3 versus 0) |
| Reuse the class computed before review | F2 with `label` deselected commits; expected no commit | F2 with `label` kept | the final selected subset |
| Classify on message text | F2 with the `OMIT_STROKE_STYLE` message reworded changes class | F2 with the original message | the stable code |
| Drop codes the checker does not know | the report for a run with `W_BLEND_PLUS_DARKER` loses the warning | known codes reported | the diagnostics list, compared with the converter's raw output |
| Write before classifying | F4: the host's layer list differs from the record after the run | F1 commits | the host's layer list compared with the record taken before the run |

The paired controls matter. A check fixed only against F4 ("reject empty results") goes red on F5,
and a check fixed only against F5 goes red on F4; only a check that reads the source and the purpose
holds both.

## 2. Verdicts

> F4 (total loss): FAIL for an API-status check, which commits an empty frame from a 3-child
> source with status `ok`. PASS for the outcome check: class unintentionally empty, no write, the
> host's layer list equals the record taken before the run, image fallback offered.

> F5 (intentional transparency): PASS for both checks. The source had 0 visible children and is
> marked transparent, so the empty frame commits as complete.

> F2 after deselecting `label`: FAIL for a verdict cached before review (useful partial, commits a
> frame). PASS for the outcome check recomputed on the selection: unintentionally empty, no write.

> Reworded `OMIT_STROKE_STYLE` message: PASS when F2 stays useful partial with the same code.

> Unknown `W_BLEND_PLUS_DARKER`: PASS when the report keeps the code and message verbatim and the
> class is the one the rubric gives without it.

## Negative control

The variable that bites is the comparison of surviving useful features with the source's visible
child count, made before any write. Swap the outcome check for the API-status check and rerun F4:
the status stays `ok`, so an error-only or status-only test stays green, and the state assertion
(no write, layer list unchanged) must go red. Then rerun F5 under the same swap: it stays green,
which shows F5 cannot detect this fault and F4 is the fixture that does. If F4 stays green under
the swap, the check never reads the result.
