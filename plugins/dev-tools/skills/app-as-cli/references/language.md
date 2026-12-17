# Language details

This extends group A (and C2) in [the skill](../SKILL.md) with choices that two apps built from it settled differently, and holes both of them hit. The evidence is in the [field-notes log](https://github.com/kimgranlund/nonoun-work/issues/194).

## Naming is a choice; the length cap is not (A5)

Two patterns both work, as long as one is used everywhere:

- **verbNoun from one verb list:** `nudgeNodes`, `renameGlyphs`.
- **Dotted, noun first, verb last:** `patch.module.add`. The tool name is the dotted name with each dot replaced by an underscore (`patch_module_add`). The registry refuses a second name that maps to the same tool name.

Either way, cap a name's length so a host's prefix still fits the model's tool-name limit (see [protocols](protocols.md)).

## A third effect kind for host actions (A2, A3, B1)

Some acts change the host, not the document: start audio, play, load a file, change the view. Make them commands of their own kind, `action`, beside `read` and `edit`. Left out of the registry, they break "every action is a command", and no agent or script can do them.

- An action runs its effect at the edge and returns no inverse, so it's never an undo step.
- An action that needs a document change (loading a preset) makes it by running edit commands through the bus, so that part stays undoable.
- A host with no effect for an action (start audio from a CLI) fails with a code and a hint, and every adapter returns the same failure.

A3's effect classes map onto this: view and external acts are actions. A schema with branches per effect gains an `action` branch, with an output schema and no inverse.

## Two input spellings, one input (A3)

Let the CLI take `key=value` pairs or one JSON object, and make both give the same input. Coerce a value by its schema: a value stays text when the field is a string, so `name=007` isn't read as a number.

- *Negative control:* a string field given digits stays a string, and the two spellings of every example give equal inputs.

## Look up ids as own properties (A4)

An id or name such as `constructor` or `toString` is found on `Object.prototype` by a plain lookup, and `__proto__` as a key sets the prototype and loses the entry. Both apps hit this. Look ids up with `Object.hasOwn` (or use a `Map`), and refuse `__proto__` as a name.

- *Negative control:* add, rename, look up and delete a thing named `constructor`, and refuse one named `__proto__`.

## Caller-supplied ids are an option (C2)

C2 mints ids in the session and records them in the script. The alternative is that the caller supplies the id of every thing it adds, and a command never generates one. Both keep commands pure and replay exact. Caller-supplied ids suit a stateless host where nobody else holds a mint. Session-minted ids keep ids out of the model's way.

## The kernel validates what comes out, too (A1, A2)

Check the input, the state, the output and the new state against their schemas. When an output or a new state is invalid, return an `internal` error and the state you were given: a bug in a command never reaches the document.

Two spellings of one kernel suit two kinds of caller. `dispatch(name, state, input)` never throws and returns `{ ok, state, output }`, for doors and models. A JS facade `api.fn.<name>(state, input)` returns `{ state, inverse, events }` and throws a typed error, for code.

## Lock the contract in the repo (A2, C2)

Keep a lock file with a hash of each command's effect and schemas. A contract change rewrites the lock in the same PR, and a change that can break a caller (a rename, a removed field, tighter input) raises a `commandsVersion`. Give the lock's path to the strongest reviewer. This is the repo-side twin of the registry hash in the script header.

## Addresses for controls, and readouts (A4, D3)

Give each UI control an address (`/vcf/cutoff`) and use the same address in query output, undo labels and the chat log, so the person and the agent name the same thing. A read of a value returns both the raw value and the readout text (`320` and `320 Hz`).

## Mine recorded runs for words that matched nothing (A3, A5)

Recorded agent runs show the words people and models actually type. In one app, seven runs typed `[faces=outer]` and got an empty set back. Make a selector value that would match nothing a teaching error, then add the common words as aliases.

- *Check:* run every recorded selector again, and none returns empty without an error.

## Some acts stay outside the language (B1)

Real-time events don't belong in tool calls: a model's calls are too slow and jittery to play notes or scrub audio. Say which acts stay out on purpose, and let the agent drive what sets them up (the patch, the preset, play and stop).
