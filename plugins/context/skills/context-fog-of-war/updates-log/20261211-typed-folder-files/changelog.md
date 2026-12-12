---
date: 2026-12-11
slug: typed-folder-files
requested_by: T-0996 (typed folder files)
harness: Claude Code
model: claude-opus-5-5
authors:
  - role: builder
    agent: T-0996 builder L3
    model: claude-opus-5-5
    did: Added INDEX.md, INSTRUCTIONS.md and CONTRIBUTING.md to guide discovery in audit.py and to the guidance names in diagnostics.py, with a test each.
verification: 76 unittest methods pass.
---

## Added

- `tests/test_audit.py` `test_discovery_guide_typed_files`; a typed-file case in `tests/test_diagnostics.py` `test_context_md_is_guidance_read`.

## Changed

- `scripts/audit.py`: the `guide` discovery class matches `**/INDEX.md`, `**/INSTRUCTIONS.md` and `**/CONTRIBUTING.md`.
- `scripts/diagnostics.py`: a read of one of those files counts as a guidance read; the detector rule text names them.

## Open

- None.
