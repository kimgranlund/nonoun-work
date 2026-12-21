# Plans, scripts and pipes in practice

This extends A2, B4, group C and E1 in [the skill](../SKILL.md). Each section is a bug that is easy to ship, and the fix.

## The runner reads `--plan`, not the command (B4)

If each command reads `--plan` itself, a command whose other flags are its own parameters (applying a treatment, tuning a value) takes `--plan` as a parameter, and the edit runs. Have the runner read `--plan` and `--json` from the command table before the command sees the line. Refuse either flag written after the `--` reason, where it would become part of the reason and the edit would run.

- *Negative control:* `apply x -- why --plan` is refused, and the digest is unchanged.

## Bump the script format only when it protects a file that can exist (C1, C2)

Bump the saved script's format when an older reader would act wrongly on a file the new version can write. For example, an older reader would take a new `# by mcp` mark for a comment and apply a held act directly, so that change needs a bump. Don't bump for a mark no saved file can hold: if a CI run can't save, its `# by ci` lines never reach a file, and a bump would only make every saved script unreadable to the previous version.

## Commit scripts, without the request text (C1)

Commit session scripts to git so blame and bisect work from the repository. Strip the `# request:` text first, so the person's own words stay local, and apply the recording policy below to everything else.

## Set a recording policy before anything is written (A2, C1)

Stripping the request text is not enough. An argument, a reason, an error message, a path, a URL, a clipboard payload or an embedded image can carry the same private data. Declare a recording policy for each command beside its schema (A2), and apply it in the recorder, before a step reaches any durable sink: the saved script, persisted history and undo labels, logs, diagnostics, crash reports and exports. Nothing downstream sees the raw value.

| Policy | What is recorded | Example line |
|---|---|---|
| `full` | The value as given, for inputs known to be safe | `resize width=800 height=600` |
| `meta` | Only allowlisted fields; every other field is dropped | `export format=png width=1200 height=800 count=3`, with no path and no image |
| `redact` | The field's place and type, with the value replaced | `rename name=<redacted:string>` |
| `fixture` | A named synthetic stand-in the replay can load | `paste --fixture clip-text-short` |
| `omit` | The command name only, marked as not replayable | `# paste: input omitted (not replayable; needs fixture clipboard-text)` |

- **Unknown means omitted.** A field with no declared policy is `omit`, so a new field stays private until someone declares it safe.
- **Policies key by leaf path** (`target.url`, `items[].note`). An undeclared leaf under a declared parent is still omitted, so a nested value never rides out whole on its parent's policy.
- **The reason is a field.** The `-- why` has its own policy, like any argument.
- **Failures and diagnostics pass through the same policy.** A failed act is recorded as a comment (C1), and its error text quotes the field by name, not by value, in anything durable. An error that echoes its input (`cannot open <path>`) is the easiest leak to miss. Write fixed text per operation and error category (`cannot open {path}: no such file`) with a safe fallback; never search the raw message for the value, because a short value is either skipped or replaced inside ordinary words.
- **Binary never goes inline.** A screenshot or document is recorded as `meta` (type, size, dimensions) or by fixture name.

A step whose input was omitted or redacted is not replayable. Mark it with the fixture it needs, and have replay stop there and name the fixture. Replay never reads the live clipboard, a file at the recorded path, or the current selection to fill the gap. A `fixture` step is replayable: the fixture is a synthetic file kept with the tests.

- *Check:* seed a run with a unique synthetic sentinel in each path: a nested argument, a reason, a failed command, a URL and a binary payload. Run it, save, export and collect diagnostics. Then scan every persisted byte (script, history, logs, export, diagnostics) for each sentinel and for its URL-encoded and base64 forms. Any hit fails, naming the sentinel and the sink. Replay the saved script with its fixtures on a fresh session and assert the expected outcome (a count or a digest).
- *Negative control:* a recorder that strips the request but copies a failed command's raw input into a diagnostic line fails the scan, which finds that one sentinel in the diagnostic and nowhere else.
- *Runnable example:* [`scripts/recording_proof.py`](../scripts/recording_proof.py) records a synthetic session under all five policies into seven sinks in a temporary directory, scans them for raw, URL-escaped, hex and base64 forms, compares every saved file whole for one- to three-character inputs, runs the diagnostic-leak control and replays on a fresh session with live-input tripwires. Run `python3 -B scripts/recording_proof.py` from the skill folder: it exits 0 when every check passes. `--leak-only` runs the faulty recorder alone and exits 1, naming the marker and the sink but not the value. It does not cover a real app's recorder, compressed or other encodings, or target identity on replay.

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

The `describe` index grows by about one line (about 110 characters) per op. At that rate, a budget kept at 75% of a 16,000-character result cap is spent at about 110 ops, and the cap itself at about 145. Plan the next step before you lower the margin: past the margin, the index pages by namespace (`describe` with no argument lists namespaces, and `describe <namespace>` lists its ops).

## One digest in every runtime (C2)

A kernel that ships to more than one runtime (Node and a browser page, for example) can replay differently in each, because a built-in differs: sort order, Unicode handling (normalisation, case, locale collation), number formatting. Replay breaks silently. Ship the kernel with a world for each runtime, replay the same script in each, and compare state digests.

- Pin each built-in the kernel depends on (an explicit comparator, a fixed normalisation form, a locale-free number format) so the runtimes agree by construction, not by luck.
- *Check:* the replay of the shared script in each runtime ends at the reference runtime's digest.
- *Negative control:* a page fixture with a changed world makes the digest check fail.
