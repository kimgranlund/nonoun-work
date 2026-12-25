# Hardening the kernel

This extends A1, A3 and B2 in [the skill](../SKILL.md). A kernel fed by a model and a shell meets the same few holes in every app. The checklist below names them; the domain gate after it checks what a transaction makes, not only what it was given. Run both in an audit, then answer the ten questions at the end.

## The checklist (A1, A3, A4, C2)

Each item ships one test, and each test has a negative control that must fail when the item is broken.

| Item | Rule | Test and negative control |
|---|---|---|
| Own-property ids | Look ids up as own properties (`Object.hasOwn` or a `Map`); refuse `__proto__` as a name. Detail: [language](language.md#look-up-ids-as-own-properties-a4). | A lookup of an id `constructor` the state lacks is refused as unknown, not found on the prototype. |
| Outputs checked too | Validate the input, the state, the output and the new state; an invalid output or new state answers `internal` with the old state. Detail: [language](language.md#the-kernel-validates-what-comes-out-too-a1-a2). | A fixture command that returns a bad state gets `internal`, and the state digest is unchanged. |
| Dispatch never throws | `dispatch` returns `{ ok, state, output }`; only a convenience wrapper for one language throws a typed error. | A command that throws inside is answered `{ ok: false }` with an error code, and the caller sees no exception. |
| Frozen session state | Freeze the state a session hands out (deeply, or as immutable values), so no caller changes it except through a command. | A caller that writes to a field of the state it was given fails (a throw in strict mode, or no change), and the digest is unchanged. |
| Pure commands | A command reads no files, clocks or random numbers. It gets the time, a seed or a new id as input, from the caller or from the session's recorded mint ([C2](../SKILL.md); [caller-supplied ids](language.md#caller-supplied-ids-are-an-option-c2)). Pick one id source. | Run every command's example twice with the clock and the random source stubbed to different values; the outputs are equal. A fixture command that calls the clock gives two different outputs and fails. |
| Typed `key=value` | Coerce each value by its schema; `key=value` pairs and one JSON object give the same input. Detail: [language](language.md#two-input-spellings-one-input-a3). | `name=007` arrives as the string `"007"`. |
| A save that stops halfway | A stop at any write leaves the old or the new state readable, whole, and the next save works. Detail: [acts that last](lasting-acts.md#a-save-of-several-files). | Stop the save at each write and load everything again. Negative control: a save that writes its list of files first fails. |
| Strict CSP | A validator that compiles schemas with `new Function` or `eval` breaks under a strict Content Security Policy (no `unsafe-eval`). Ship validators precompiled to plain code for browsers, and generate them from the same schemas. | Load the browser build under `script-src 'self'` and validate one example per command. Negative control: the runtime-compiling validator fails the same page with a CSP error. |

## The domain gate on the rendered result (B2)

A step's argument schema says the call is well formed. It doesn't say the result is a sound document: valid data can still make a broken one (a field with no label, an attribute a part doesn't take, a reference to nothing). Check the result against the domain's own rules before a transaction is kept.

1. After the transaction's last stage, before it is kept, render every view it touched, in every state the document declares (empty, filled, error, each mode or size it names).
2. Run the app's domain validator over each render, before and after, and keep only the errors that are new: `added(before, after, touchedViews)`.
3. Refuse the transaction when that set is not empty. Take back every write, so the refused transaction changes nothing and is recorded as failed (B2).
4. Answer with the validator's code, the thing at fault by id (A4), and the validator's corrections as command lines that pass.
5. Let errors the document already had stand: they don't block an edit elsewhere, so a document with old faults stays editable.

Run the gate in the kernel, so every door goes through it, and add a refused case to [the one case file every door runs](the-doors.md#one-case-file-through-every-door).

- *Check:* a step that writes an attribute the validator rejects is refused with the validator's code and the id at fault, and the state digest is unchanged. An edit elsewhere in a document that already has an error is kept.
- *Negative control:* build one door with the gate turned off. It applies what the other doors refuse, and the cross-door parity test turns red.

## The ten questions

Each "no" marks a place where one interface knows something the others don't.

1. Can every action a user takes in the GUI be written as one line of text?
2. Is every change a plain data value, applied through one registry, whichever interface sent it?
3. Does one declaration per action generate the tool list, the CLI parser and the help?
4. Does the log of a session replay to the same state on a fresh one?
5. Does each undo step say why, in the user's words?
6. Are things addressed by stable id, never by index, position or display name?
7. Are reads and writes separate tools, with reads marked safe?
8. Do approval rules live in the kernel rather than in each interface?
9. Do higher-level actions compile down to a small set of primitives that alone change state?
10. Do agent evals check the state afterwards, not the calls made?
