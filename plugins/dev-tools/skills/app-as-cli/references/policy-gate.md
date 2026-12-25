# The policy gate in practice

This extends B3 in [the skill](../SKILL.md). The caller table is the easy part. The holes are in the acts around it: an act that lands a change without being called an edit, a door that speaks as the person, a replayed script that claims a looser caller. Each section below names a hole that is easy to leave open, how to close it, and the check that keeps it closed.

## Close the side doors

A caller that may only propose (an MCP client, a web page, a background agent) must not be able to land a change by another route. List every act that lands, undoes or discards work, and check each one against the caller's row, not just `edit`:

- **Accept**, through any spelling (`commit`, `accept`, a picked variant of a question). Accepting your own proposal is landing it.
- **Undo and redo.** These rewrite the person's work.
- **Reject** a proposal the caller didn't make. A proposal records its caller (`by`), and a reject must name one of the caller's own.
- **Restore** a checkpoint.
- **Open, new or copy a project.** Each of these drops the session's undo and every open proposal.
- **Offer someone else's proposal as a choice**, or relabel one. Variants keep their proposal's reason.

Derive each predicate from the table, never from a list of caller names. "May land changes" is true for a caller whose row applies a small edit directly. "Changes nothing" is true for a caller whose row refuses a small edit. A new caller kind then gets the right answer without a code change.

- *Check:* one test per side door for each caller that only proposes. The state digest and the open proposals are unchanged after each attempt.

## Decide by effect, not by name (B3)

The same command can add or replace, so its name is too coarse for the table. Before it decides, the gate works out what the call would remove or replace in the state as it is now, in the document and [beside it](lasting-acts.md#state-beside-the-document). `notes.set` on an empty list is an add. On a list that has notes it is a replace, and it gets the answer that the caller's row gives for a replace.

- **Clearing first.** One editor refused an agent that wanted to replace notes. The agent could still call `notes.clear`, which no rule named, and then `notes.set`, which found nothing left to replace. By effect, `notes.clear` removes the same notes, so it gets the same answer as the replace.
- **In a batch**, compare each step with the state before the batch. Whatever was there then and is removed or changed by any step counts, also when a later step puts something in its place. One refused step refuses the batch.
- **In a call that runs later** (queued, on a timer, a held proposal), decide again when it runs, on the state at that time and as the caller that asked. A person's yes covers the diff they saw: when the call would now remove or replace more, ask again.

- *Check:* with notes in the document, an agent's `notes.set`, its `notes.clear` and a batch of both get the same answer, and the notes are unchanged. A `notes.set` that was queued on an empty list and runs on a full one gets that answer too.
- *Negative control:* a gate that looks only at the command's name lets `notes.clear` and then `notes.set` through, and the test fails.

## Never give a door a "run a command line" tool

A typed line is the person's spelling, so it runs as the person. A tool that runs a line would let any door skip every person-only step. A door's tool call reaches the kernel as a tool call from that door's caller, never as a typed line. An MCP server offers the generated tools and nothing that takes a raw line, with one exception.

The one safe form is a tool whose line runs under the caller of that way in, never as the person. The door sets that caller, each command in the line (`;` and `|` included) gets the answer that the same tool call would get, and nothing in the line can name another caller.

- *Check:* for each act that the agent's row holds or refuses, the line through this tool gets the same answer as the tool call.
- *Negative control:* a tool that hands its line to the prompt where the person types applies the act directly, and the test fails.

## Caller and surface are separate

A surface manifest (D1) says what a host has: files, a screen, workers, a PNG encoder. A caller row (B3) says who acts and what they may do. Keep the two apart:

- A CI runner has what a shell has, so it keeps the shell's surface and gets its own caller (`--ci`), not a new surface.
- A browser tab is one surface, but the person and a browser agent acting in it are two callers.

If a new door seems to need both a new surface and a new caller, check which of the two actually differs.

## Refuse when nobody can accept

A caller with nobody behind it to accept a proposal (CI, a scheduled job) is refused edits, not held as proposals: a proposal nobody reviews is a leak. Its reads, checks and exports run, and an export it makes writes no build receipt, so the project stays byte for byte as it was.

## Replay marks can only tighten

When the script records a held act under its caller (`# by mcp`, `# by ci`), a replay can put that act under the marked caller's row again. Built naively, this lets a script escalate: a line `# by shell` before an edit let an MCP client or a CI run apply it directly. The fix is that a mark counts only when the marked row is at least as strict, in every column, as the row of the caller running the replay. Otherwise the mark is dropped and the act stays the running caller's. Two rows that are each stricter somewhere are not merged.

- *Negative control:* a CI run of `# by shell`, an edit, then `save` changes nothing.

## Proposals outlive the process

A proposal held only in memory is lost when a server stops, and the person can't accept it from another door. Persist every kind of proposal (edits, exports, generated files) with the caller that asked. For an export, store the request (format, options), not the built files, and rebuild it on open. Decide whether a stale request is rebuilt when it is accepted or refused as stale.

## The actor on every step and event (B2)

The caller kind matters after a call as well as at the gate. Store the actor (person, agent, ci) beside the label on every history step and on every event the kernel emits. Undo, the chat log and the GUI then read who did what from the same data, and "undo the agent's last turn" can find the agent's step.

Every edit in one agent turn forms one undo step, labelled with the agent's words and carrying the agent as actor. A cheap way to build it: most GUIs already merge the edits of one gesture into one undo step (a drag is one step). Treat an agent turn as one gesture, opened when the turn starts and closed when it ends, and the existing merge gives one undo per turn with no new kernel code. Merge only the steps whose actor is the agent: the person's edits during the turn stay steps of their own.

- *Check:* an agent turn of five edits leaves one undo entry with the agent's label and actor, and one undo restores the digest from before the turn.
- *Negative control:* a person's edit made during the agent's turn is not folded into the agent's step; it is its own entry, with the person as actor.

## A person and an agent at once (B2, B3)

Each command is atomic, but an agent that read the document and then writes can overwrite a change it never saw. There are three levels of answer, from cheapest to heaviest:

1. **Last write wins, and the agent hears about it** (the default). `apply` returns `{ state, inverse, events }`, not only an inverse, and `dispatch` returns the events too. The door sends the person's events since the agent's last turn to the agent on its next turn.
2. **Ask only on overwrite.** When an agent's write targets an address the person changed after the agent last read it, ask the person whether to allow the write or keep their change. The app can see this in its own history (an edit by the person to the same address since the agent's last read), so the command contract doesn't change. Cost: the app keeps each agent's last-read point, and the person sees a prompt now and then.
3. **A revision check on every write or batch.** Each write carries the revision it was based on, and the kernel refuses it when the addressed things changed since. It is the most rigorous, and it catches writes from callers that have no history to compare. Cost: a field enters every write's contract, every caller (door, script, model) handles the refusal and re-reads, and replayed scripts must record the revisions. Upgrade to it only when level 2 can't see the conflicts, for example when several agents or remote hosts write.

- *Check:* a person's edit during an agent's turn reaches the agent as an event, with the person as actor, on its next turn.
- *Negative control:* at level 2, an agent write to an address the person changed since the agent's read raises the prompt, and a write to a different address does not. At level 3, a write based on an old revision is refused and the digest is unchanged.

## Acts that need a person's gesture (B3, D1)

Some acts can't be done by an agent whatever the policy says, because the platform needs a real user gesture first. Policy refusals and platform refusals need different answers: a policy refusal may become a proposal, and a platform refusal never can, because no setting or caller row makes the platform accept a call without a gesture.

Common cases, by platform:

- **Browser:** starting audio, clipboard writes, the file picker, fullscreen, permission prompts (camera, microphone, location, notifications), payment sheets, pop-ups and new windows.
- **Desktop and mobile:** OS permission dialogs (files, camera, microphone, contacts, accessibility), and system share and save sheets.

Give these acts their own error code, `needs_person`, apart from the policy refusal. Its hint tells the agent to ask the person to do one thing ("press Play to start audio"). The agent asks the person, and doesn't retry, escalate or turn it into a proposal. Where it helps, the agent offers a button that the person clicks, and the click runs the same command. In the surface manifest (D1) a person's gesture is a capability of the vocabulary: an act that needs one lists it in `needs` (A2) and each host's manifest gives it a value, so every door refuses such acts the same way. The script keeps such acts as comments (`# … (not replayed)`).

- *Check:* for each act gated by a gesture, an agent call returns `needs_person` with a hint, not the policy refusal code, and the same act from the GUI after a gesture succeeds.
- *Negative control:* an agent call that claims a gesture (a flag in the input, a caller field saying `person`) is still refused with `needs_person`.
