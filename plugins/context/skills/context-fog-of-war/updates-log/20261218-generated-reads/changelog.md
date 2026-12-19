---
date: 2026-12-18
slug: generated-reads
requested_by: T-1103 (issue 268)
harness: Claude Code
authors:
  - role: solo
    agent: T-1103 solo L2
    model: claude-opus-5-5
    did: Added scripts/generated_reads.py, its tests and fixtures, references/generated-reads.md and routes from SKILL.md, references/diagnostics.md and CONTEXT.md.
project: nonoun-work
verification: 84 unittest methods pass; the two-trace test fails when task intent is ignored.
backup: none
---

## Added

- `scripts/generated_reads.py`: classifies each read path from a generator map, release manifest or metadata (unknown on no or conflicting evidence), flags a `generated-read-detour` for review only for a cited `source-edit` intent with derived reads before the first relevant source, keeps reads for `artifact-inspection`, reports returned content, file size, submitted context and token estimate apart with null for missing telemetry, and compares a recorded run with a replay on the same task, revision and check.
- `tests/test_generated_reads.py` and `tests/fixtures/generated-reads/`: the two-trace example, a size-only control, ambiguous intent, truncation, missing telemetry with a payload marker, and the direct-route replay.
- `references/generated-reads.md`.

## Changed

- `SKILL.md` route table, `references/diagnostics.md` and `CONTEXT.md` link the new reference.

## Open

- The check reads a supplied ledger; hydration does not build one yet.
