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

## Targets outside the model (A4)

Some ops act on things the app doesn't own: an embedded document, a browser tab, a node found by a selector, a window of another app. A URL or a selector names a place, not a thing. Resolve it again after an await and you can hold a different object: two embedded documents can share one URL, and a navigation can swap the document under a pending read.

- **Bind once, to a handle.** Resolving a target (the person selects it, or a `select` command finds it) mints a session-scoped handle that binds four things: the session; the host document, by the host's own identity (a frame or tab id plus a load counter, never the URL); the target inside it, by the host's identity (a node reference, never the selector); and the revision the resolution saw. Ops take the handle, never the URL or the selector.
- **Bump the revision** on every change to the target the host can see: a mutation, a navigation, a reload.
- **Check twice: at dispatch and at completion.** Starting a read and accepting its result are two checks. At dispatch, a read needs the session, document incarnation and target to match, and pins the target's current revision; a read may start after the revision moved. A write also needs the revision its handle expects. At completion, before the reply is accepted, the same identity checks run again, a read is dropped if its pinned revision has moved, and a write applies only if the revision is still the one it expected. A mismatch returns `stale_target`, naming the field that changed, and applies nothing: no state change, no undo step, no rebound handle. A late reply on a stale handle is dropped and recorded as a failed act, so it never overwrites newer work.
- **A write's own bump is not staleness.** When a write applies, its handle advances to the revision it produced, so the next write on that handle lands. A change made by anything else leaves the handle behind: the next write on it is `stale_target` (revision), while a new read on it still starts.
- **Select again only when asked.** After `stale_target` the caller selects again; the kernel never re-resolves the selector by itself. The person picks the target, or the agent runs `select`, which mints a new handle as an act of its own, so the change of target shows in the script.
- **Replay never reuses a live handle.** The script records the `select` step and what it was given (URL, selector, title), never the handle as an id to reuse. On a fresh session a recorded handle is not live: a step that names it is `stale_target` until the replay's own `select` mints a fresh one, and a `select` that finds no match or several stops with the count rather than picking one.
- **A valid handle grants nothing.** Whether the caller may touch the target (a grant, a permission prompt) is decided by the policy gate (B3), not by the binding.

Test each case with work still pending, seeding each document and node with its own synthetic marker:

| Case | Setup | Expected |
|---|---|---|
| Two documents, one URL | Two frames load the same URL; select the second and read | Only the second frame's marker comes back |
| Deletion | Remove the target node while a read is pending | `stale_target` (target); nothing applied |
| Navigation | Navigate the frame during an async read | `stale_target` (document); the late reply is dropped |
| Same selector, new node | Remove the node and insert a new one that matches the same selector | `stale_target` (target); the new node is untouched |
| Tab change | Switch the active tab while a write is pending | The write lands in its own tab or fails stale, never in the newly active tab |
| Out of order | Start a slow read, then a write that bumps the revision; the read replies last | The read's reply is dropped as `stale_target` (revision); the write stays; a new read on the same handle succeeds |
| Reverse write completion | Dispatch two writes on one handle; the newer one completes first | The older write is `stale_target` (revision), because it compares with the revision captured at its dispatch, not the handle the newer write advanced; a new write on the handle lands |
| Own or outside change | Write twice on one handle, then change the target from outside | Both writes land; the next write is `stale_target` (revision); a read still succeeds |
| Fresh-session replay | Replay a script that names a recorded handle | `stale_target` (session); a `select` with several matches stops with the count; an explicit `select` mints a new handle |

- *Check:* after each rejected case, the digest of everything outside the target, the undo stack and the handle table equal their values before the call.
- *Negative control:* a host that rebinds on a mismatch (it resolves the selector again and carries on) fails the same-selector case, because the op lands on the new node, and the replay case, because the recorded handle binds to whatever now matches. A host that skips the completion revision check fails the out-of-order case, because the old read overwrites the newer published result.
- *Runnable example:* [`scripts/stale_target_proof.py`](../scripts/stale_target_proof.py) runs every case above against a simulated host and both faulty hosts, with explicit completion barriers instead of sleeps. Run `python3 -B plugins/dev-tools/skills/app-as-cli/scripts/stale_target_proof.py` from the repository root; it exits 0 when the correct host passes every assertion and each faulty host fails exactly its expected ones. It is a simulated host run: an installed browser and frame message transport stay unverified here.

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
