# Figma plugin review sheet

Record actual evidence or mark a check unverified. Keep identifiers, receipts and file links private.

## Target

- User action and promised edit or read-only result →
- Editor, app build, account scope and environment →
- Registered manifest, assigned ID, API version and Community release →
- Source revision, build command, entry SHA-256 values and archive SHA-256 →
- Intentional differences between QA, registered and proposed files →
- Permissions, allowed domains, data recipients, retention and privacy explanation →

## Proof

| Check | Expected outcome | Observation and evidence |
| --- | --- | --- |
| Sample or no-login path | Complete the core task independently | … |
| UI and messages | One matching reply, failures recover, resize retains draft | … |
| Validation and cancellation | Invalid input and stale selection produce no edits | … |
| Failure after partial construction | Existing work intact, no orphan nodes | … |
| Native content | Hierarchy, editable text, fonts, images and effects | … |
| Layout | Expected bounds before and after editing and resizing | … |
| Undo and reopen | Only the intended operation is reverted | … |
| Accessibility | Smallest window, both themes, keyboard and focus | … |
| Previous release | Old inputs and documents remain usable | … |

## Reviewer steps

1. Open [editor and disposable document]. Launch [registered command].
2. Use [sample or public fixture]. Expect [observable result before writing].
3. Choose [specific action]. Confirm [actual native change or read-only output].
4. Exercise [edit, resize or rejection]. Confirm [specific expected result].
5. On a fresh run, verify [Undo or unchanged document].

## Handoff

- Static checks, simulated host, real editor and public installation, each recorded separately →
- Publisher, authorization, support contact, policy, media and reviewer playback →
- Previous submission, current badge, receipt and timestamp →
- Public listing and install confirmation →
- Pending work and exact next check →
