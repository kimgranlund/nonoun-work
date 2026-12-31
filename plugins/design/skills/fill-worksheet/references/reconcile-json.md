# Reconciliation JSON

Without `--table` [the same command](../SKILL.md#reading-the-feedback) prints the result as JSON, for the project's tooling. It checks both files against
their schemas, writes nothing and prints:

- `paste`: `state` is `whole`, `changed`, `shortened`, or `unmarked` for a paste from an older page, which has no
  fingerprint and no revisions and is read without those two checks. `changed` and `shortened` send nothing.
- `apply`: the approvals and kept assumptions the project may write after the yes, empty unless the reader chose Apply. `ready` is the same
  list for any next step. Worksheet, round, record, field, option id, exact value and revision all still match.
- `disputes`: approvals that no longer match, and any answer whose field has another revision now, with the `reason`,
  the `earlier` text, the `current` one (`null` when there is none) and a line to `say`. Write neither value. Show both
  and ask only about these.
- `confirm`: approvals that match but break a check, carry a note, or sit in a record with a flag or note. Read that
  first ([steps 2 to 4](../SKILL.md#reading-the-feedback)).
- `authored`: every other entry, as the reader left it. An edit keeps its text even when its `origin` says something
  else now. `held` names why an entry has no place in this worksheet (`round`, `field`, or `paste` when the paste
  is not whole); ask where it goes. `why` names what needs a look first (`breaks`, `note`, `record`, or `empty` when
  there is no value to write; `work` and `question` for an assumption that was changed or wrongly asked, which is never
  written back).

The rows that `will change` or `will be recorded` are `ready` and the `authored` field entries with neither `held` nor `why`, without those
the table lists as the same as today.
