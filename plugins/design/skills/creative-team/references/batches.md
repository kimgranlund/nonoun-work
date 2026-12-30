# Review a collection

If the entries were not supplied, ask once for all of them with their IDs, revisions, current and proposed text, owner notes and where each appears. In the same reply, say that you will calibrate the hardest group first and sample the rendered result of every group.

Keep a source row per field with a stable ID and revision. Group by reader, task and surface. Choose the group with the hardest distinction first. Calibrate on a working action, an illustrative control and an original worth keeping. A live form can say “Send an invitation”. A static demo can say “See how the invitation form is laid out”. Preserve “Video” when that is what people look for. Record why each exception breaks the pattern. Apply the pattern only to comparable rows.

Use one disposition per row. A draft is unchanged proposed copy, an edit is a revision, retained keeps the original, unresolved needs a decision and corrected reflects explicit owner wording. A conflicting note on an approval stays unresolved until reconciled. Preserve the note verbatim. A recommendation is separate from authority to apply it.

Optional local check with Node, from this skill folder

```sh
node scripts/reconcile.mjs source.json decisions.json
```

Both files contain arrays. Source rows have string `id`, `revision` and `group`, and the owner's `note` where there is one. A decision on such a row repeats that note word for word, and the report lists the row under `cleared` unless it stays unresolved. Show the owner that list. Decisions carry the same ID and revision with `status` (draft, edit, retained, unresolved or corrected), optional `note` and a `reason` for edits, exceptions and any resolved note. A corrected row quotes the owner in `note`. Compare totals with the inventory, report every unresolved row, and sample the actual rendered or packaged result for each group including corrections and exceptions. Matching counts alone prove coverage only.
