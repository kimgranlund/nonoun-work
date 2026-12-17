# Language details

This extends group A (and C2) in [the skill](../SKILL.md): choices that sound apps settle differently, and holes that are easy to fall into whichever way they settle.

## Naming is a choice; the length cap is not (A5)

Two patterns both work, as long as one is used everywhere:

- **verbNoun from one verb list:** `moveItems`, `renameItems`.
- **Dotted, noun first, verb last:** `doc.item.add`. The tool name is the dotted name with each dot replaced by an underscore (`doc_item_add`). The registry refuses a second name that maps to the same tool name.

Either way, cap a name's length so a host's prefix still fits the model's tool-name limit (see [protocols](protocols.md)). The mapping rule, the collision and example checks, and the trade-offs between the two orders: [names on the wire](registry.md#names-on-the-wire-a2-a5).

## A third effect kind for host actions (A2, A3, B1, D1)

Some acts change the host, not the document: start playback, open a window, switch the theme, connect a device, print, send. Make them commands of their own kind, `action`, beside `read` and `edit`, in the same registry. Left out of the registry, they break "every action is a command", and no agent or script can do them.

- An action has input and output schemas, like a read. It returns no inverse, so it's never an undo step.
- The declaration carries no function. Each host passes in its own effects, a map from action name to function, when it builds a session. The kernel stays pure, and the declaration is the same on every host.
- An action that needs a document change (loading a template, importing a file) makes it by running edit commands through the bus, the path the GUI uses. It runs them as one batch, after its last check that can fail. That change is then one undo step with its inverse, and an action that fails changes nothing.
- A host with no effect for an action (start playback from a headless CLI) checks the input first, then fails with one shared code, `unavailable`, and a hint. Every door then fails the same way, and a bad input still gets its own error.

A3's effect classes map onto this: a view act is an action, and so is an external act the host performs by itself. A schema with branches per effect gains an `action` branch, with an output schema and no inverse.

Effects passed in per host are a lighter form of the surface manifest (D1). Use them when the only difference between hosts is whether a handful of actions can run. Use a manifest when hosts differ in what many commands need (files, a screen, workers), so a door can hide or refuse commands before any call. Both answer `unavailable` the same way.

- *Check:* every action fails `unavailable` the same way in a host built with no effects, and an action that fails, at any check, leaves the document digest unchanged.
- *Negative control:* an action whose effect changes the document directly, not through edits, is caught because the change shows no undo step: after it, undo does not restore the starting digest.

## Two input spellings, one input (A3)

Let the CLI take `key=value` pairs or one JSON object, and make both give the same input. Coerce a value by its schema: a value stays text when the field is a string, so `name=007` isn't read as a number.

- *Negative control:* a string field given digits stays a string, and the two spellings of every example give equal inputs.

## Look up ids as own properties (A4)

An id or name such as `constructor` or `toString` is found on `Object.prototype` by a plain lookup, and `__proto__` as a key sets the prototype and loses the entry. It is an easy bug to ship, because ordinary names never trigger it. Look ids up with `Object.hasOwn` (or use a `Map`), and refuse `__proto__` as a name.

- *Negative control:* add, rename, look up and delete a thing named `constructor`, and refuse one named `__proto__`.

## Caller-supplied ids are an option (C2)

C2 mints ids in the session and records them in the script. The alternative is that the caller supplies the id of every thing it adds, and a command never generates one. Both keep commands pure and replay exact. Caller-supplied ids suit a stateless host, where no session holds a mint.

## The kernel validates what comes out, too (A1, A2)

Check the input, the state, the output and the new state against their schemas. When an output or a new state is invalid, return an `internal` error and the state you were given: a bug in a command never reaches the document.

Two spellings of one kernel suit two kinds of caller. `dispatch(name, state, input)` never throws and returns `{ ok, state, output, events }`, for doors and models. A JS facade `api.fn.<name>(state, input)` returns `{ state, inverse, events }` and throws a typed error, for code.

## Lock the contract in the repo (A2, C2)

Keep a lock file with a hash of each command's effect and schemas, and one version for the whole command set. CI fails when the registry and the lock disagree, and a breaking change must raise the version. The lock, its CI check and the additive versus breaking rules: [lock the contract](registry.md#lock-the-contract-a2-c2).

## Addresses for controls, and readouts (A4, D3)

Give each UI control an address (`/mixer/gain`) and use the same address in query output, undo labels and the chat log, so the person and the agent name the same thing. A read of a value returns both the raw value and the readout text (`320` and `320 Hz`).

- *Check:* for every control, its address resolves through a read to the value the control shows, and the read's readout text equals the control's text.
- *Negative control:* change a unit's format in the GUI only (`320 Hz` to `0.32 kHz`), and the check fails.

## Mine recorded runs for words that matched nothing (A3, A5)

Recorded agent runs show the words people and models actually type, and a filter value the schema doesn't know (`[side=outer]` where the schema says `outside`) silently returns an empty set, run after run. Make a selector value that would match nothing a teaching error, then add the words that keep coming up as aliases.

- *Check:* run every recorded selector again, and none returns empty without an error.

## Some acts stay outside the language (B1)

Real-time events don't belong in tool calls: a model's calls are too slow and jittery to play notes, scrub a timeline, draw a stroke or steer a live drag. Say which acts stay out on purpose. A stream may enter only as recorded data (a clip, a path, a song) that one command places or plays. Let the agent drive what sets the stream up (the document, the settings, choose, place, start and stop), never the stream itself.

- *Check:* in the review checklist, no command in the tool list depends on the timing between calls to mean what it says.
- *Negative control:* a proposed `noteOn` or `movePointerBy` tool fails the review.
