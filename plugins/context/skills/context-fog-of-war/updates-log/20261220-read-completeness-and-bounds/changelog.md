---
date: 2026-12-20
slug: read-completeness-and-bounds
requested_by: T-1212 (issues 467, 468)
harness: Claude Code
authors:
  - role: solo
    agent: T-1212 solo L2
    model: claude-opus-5-5
    did: Changed scripts/generated_reads.py and scripts/delivery.py, their tests, references/generated-reads.md and references/diagnostics.md.
project: nonoun-work
verification: none
backup: none
---

## Added

- `tests/test_generated_reads.py`: false, missing, null, string and 1 flags across all four measures and both comparison positions, with the literal true controls.
- `tests/test_delivery_diagnostics.py` `test_source_bounds`: bounded, complete, unattributed and clipped commands for one required source.

## Changed

- `references/diagnostics.md` states how a command bound is attributed; `references/generated-reads.md` states that only literal true marks a ledger complete.

## Fixed

- `scripts/generated_reads.py`: one completeness condition (`readsComplete is True`) governs measures, findings and comparisons; an incomplete ledger reports a gap for every intent.
- `scripts/delivery.py`: a command bound limits only the source its reader names. Comments, quoted text and bounded reads of other files no longer limit the required source; `tail` by lines is a bound; an unattributable bound is a coverage gap with state `unknown`.

## Open

- Heredocs, variables and wrapper commands are not resolved; a bound inside them stays unattributed.
