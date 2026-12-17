# Plans, scripts and pipes in practice

This extends B4, group C and E1 in [the skill](../SKILL.md). Each section is a bug that one app shipped and then fixed. The evidence is in the [field-notes log](https://github.com/kimgranlund/nonoun-work/issues/194).

## The runner reads `--plan`, not the command (B4)

If each command reads `--plan` itself, a command whose other flags are its own parameters (applying a treatment, tuning a value) takes `--plan` as a parameter, and the edit runs. Have the runner read `--plan` and `--json` from the command table before the command sees the line. Refuse either flag written after the `--` reason, where it would become part of the reason and the edit would run.

- *Negative control:* `apply x -- why --plan` is refused, and the digest is unchanged.

## Bump the script format only when it protects a file that can exist (C1, C2)

Bump the saved script's format when an older reader would act wrongly on a file the new version can write. For example, an older reader would take a new `# by mcp` mark for a comment and apply a held act directly, so that change needs a bump. Don't bump for a mark no saved file can hold: if a CI run can't save, its `# by ci` lines never reach a file, and a bump would only make every saved script unreadable to the previous version.

## Commit scripts, without the request text (C1)

Commit session scripts to git so blame and bisect work from the repository. Strip the `# request:` text first, so the person's own words stay local.

## Keep a drift list (C3)

Replay every recorded run on each change, checking that it leaves the same undo steps and state, and that each line that failed live fails again. Don't make the check depend on the eval case, which can change after the run was recorded. When a run breaks on purpose with a later change, list it with its reason in a drift file rather than deleting it.

- *Check:* every recorded run replays, or appears in the drift list with a reason.

## Tokenise pipes precisely (E1)

Treat `|` and `;` as separators only when all of these hold:

- They have a space on each side.
- They're outside quotes and brackets.
- They come before the first lone `--`.
- Every part starts with a command word.

Otherwise `find|check`, or `check it later; ok` inside an answer, splits wrongly. `$_` lives for one line, and a named result handle may not start with `$_`.

A pipeline whose write stage is followed by `check` is planned, built as a proposal and checked. It commits as one undo step only when the check is clean *and* the plan says the edit would apply directly. Otherwise the proposal stays open. That keeps the review threshold for the whole line.

## No stub tools (A2)

A tool that only throws "not implemented" makes the tool list, the CLI parity test and the docs look complete. Remove it until it's built, and say in the catalog that it's planned.

## Page the index before you shrink the margin (D3)

The `describe` index grows by about one line (about 110 characters) per op. In one app it reached 15,732 characters of a 16,000-character result cap before it became a compact index. It then failed a 75% budget at about 12,000 characters, and the margin was lowered to 85%. Plan the next step now: past the margin, the index pages by namespace (`describe` with no argument lists namespaces, and `describe <namespace>` lists its ops).
