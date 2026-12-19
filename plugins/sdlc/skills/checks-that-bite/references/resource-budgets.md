# A budget check that counts the wrong thing

A document can fit its byte limit and still expand to more decoded pixels than the reader allows,
and a document that repeats one asset can be refused by a check that charges every reference as a
fresh decode. Each control below breaks one part of the budget check and names the fixture that
must go red.

The example is synthetic and matches the `architect` skill's contract compatibility reference,
section Resource budgets: bounds R1 to R8 (UTF-8 bytes 65,536 before parsing; nodes 64 with the
root counted; depth 8 with the root at depth 0; 256 points per vector and 1,024 in total; 100
decoded pixels per unique asset and 150 in total; 32 placements per layer) and fixtures B1 to A5
built on `badge-01` and its `star.svg`. Each over-limit fixture trips one bound only.

A budget rejection is not an empty result. The `empty-success` controls read the surviving
features after conversion; these read counted cost before parsing, decoding or any host write, and
report a `LIMIT_*` code. A fixture rejected for budget never reaches the outcome check.

## 1. Controls

| Control (break this) | Fixture that must go red | Fixture that must stay green | Biting variable |
|---|---|---|---|
| Count characters (or UTF-16 units) instead of UTF-8 bytes | B2 (22,537 characters, 65,537 bytes) is accepted | B1 | the encoded byte length of multibyte text |
| Check R1 after parsing | B2: parse count 1, expected 0 | B1 parses once | the stage of the byte check |
| Leave the root out of the node count | N2 (65 nodes) is accepted | N1 | whether the root counts |
| Put the root at depth 1 | D1 (deepest node at depth 8) is rejected | D2 still rejected | the depth the root occupies |
| Check each vector only, no total | G2 (5 x 256 points) is accepted | G1, G3 still rejected | the cumulative geometry sum |
| Bytes only, no decoded size | A4 (about 1 KB, 200 decoded pixels) is accepted | A1 | decoded pixels from the asset headers |
| Charge each placement as a decode | A1 (one shared 10 x 10 asset placed twice) is rejected at 200 pixels | A4 still rejected | unique asset versus each use |
| Count unique assets only, no placements | A3 (33 placements of one asset) is accepted | A2 | placements per layer |
| Charge the whole document, not the selection | A4s (`ring.png` deselected) is rejected | A4 still rejected | the final selected subset |
| Decode, then check the size | A4: decode count 2, expected 0 | A1 decodes once | dimensions read before allocating |
| Write, then validate | any rejected fixture: host write count above 0 | B1, A1 write once | host state compared with the record taken before the run |
| Check at the consumer only | G2 is written to a file by the producer | G1 written | the producer's check before serializing |
| Report a message with no code or numbers | A4's diagnostic lacks code, observed use, limit or remediation | A4's full diagnostic | the diagnostic fields, compared by field |

The pairs matter in both directions. A check fixed only against A4 by charging every reference
rejects A1, and a check fixed only against A1 by counting unique assets accepts A3; only separate
pixel and placement counters hold all three. The same holds for depth: D1 at the limit and D2 one
over must both be run, or an off-by-one at the root goes unseen.

## 2. Verdicts

> B2: FAIL for a character-count check, which accepts 22,537 characters as under 65,536. PASS for
> the byte check: `LIMIT_INPUT_BYTES` before parsing, parse count 0, host write count 0.

> A1: FAIL for per-reference charging, which reports 200 pixels for one 10 x 10 decode. PASS for
> the budget: 100 pixels, 1 decode, 2 placements, committed.

> A4: FAIL for byte-only accounting, which accepts a 1 KB document. PASS for the budget:
> `LIMIT_DECODED_PIXELS` at 200 of 150 after reading headers, decode count 0, host write count 0.

> A3: PASS when the only diagnostic is `LIMIT_PLACEMENTS` (33 of 32); a pixel diagnostic here means
> the placements were charged as decodes.

> Producer and consumer: PASS when both reject the same fixtures with the same code and limit.
> The stage differs and is reported: before serializing on the producer, before parsing or
> materializing on the consumer.

These verdicts are a worked trace. A verdict becomes evidence only as `ran: <test name> <observed>`
with the parse, decode and host write counts read from the run.

## Negative control

The variable that bites is the counter each bound reads: UTF-8 bytes for R1, decoded pixels per
unique asset for R6 and R7, uses per layer for R8. Swap the pixel counter for one that charges each
placement and rerun A1: it must go red, a valid shared document refused. Swap it instead for
byte-only accounting and rerun A4: it must go red the other way, accepted with 200 decoded pixels.
If A1 and A4 both stay green under both swaps, the check is not reading decoded size at all.
