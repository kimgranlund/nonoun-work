# The policy gate in practice

This extends B3 in [the skill](../SKILL.md). The caller table is the easy part. The holes are in the acts around it: an act that lands a change without being called an edit, a door that speaks as the person, a replayed script that claims a looser caller. Each section below names a hole that a real build found, how it was closed, and the check that keeps it closed. The evidence is in the [field-notes log](https://github.com/kimgranlund/nonoun-work/issues/194).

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

## Never give a door a "run a command line" tool

A typed line is the person's spelling, so it runs as the person. A tool that runs a line would let any door skip every person-only step. A door's tool call reaches the kernel as a tool call from that door's caller, never as a typed line. An MCP server offers the generated tools and nothing that takes a raw line.

## Caller and surface are separate

A surface manifest (D1) says what a host has: files, a screen, workers, a PNG encoder. A caller row (B3) says who acts and what they may do. Keep the two apart:

- A CI runner has what a shell has, so it keeps the shell's surface and gets its own caller (`--ci`), not a new surface.
- A browser tab is one surface, but the person and a browser agent acting in it are two callers.

If a new door seems to need both a new surface and a new caller, check which of the two actually differs.

## Refuse when nobody can accept

A caller with nobody behind it to accept a proposal (CI, a scheduled job) is refused edits, not held as proposals: a proposal nobody reviews is a leak. Its reads, checks and exports run, and an export it makes writes no receipt or other side file, so the project stays byte for byte as it was.

## Replay marks can only tighten

When the script records a held act under its caller (`# by mcp`, `# by ci`), a replay can put that act under the marked caller's row again. As first built, this let a script escalate: a line `# by shell` before an edit let an MCP client or a CI run apply it directly. The fix is that a mark counts only when the marked row is at least as strict, in every column, as the row of the caller running the replay. Otherwise the mark is dropped and the act stays the running caller's. Two rows that are each stricter somewhere are not merged.

- *Negative control:* a CI run of `# by shell`, an edit, then `save` changes nothing.

## Proposals outlive the process

A proposal held only in memory is lost when a server stops, and the person can't accept it from another door. Persist every kind of proposal (edits, exports, generated files) with the caller that asked. For an export, store the request (format, options), not the built files, and rebuild it on open. Decide whether a stale request is rebuilt when it is accepted or refused as stale.

## A person and an agent at once

When the person keeps working during an agent's turn:

- An agent's edits in one turn form one undo step, labelled with the agent's words and carrying the agent as actor.
- The last write wins.
- The agent sees the person's changes as events on its next turn.
- Ask the person only when the agent would overwrite something the person changed after the agent last read it. The UI can detect that from the bus's own history (an edit by the person to the same address since the agent's last read), so no revision field has to enter the command contract.

## Acts that need a person's gesture

Some acts are the person's alone because the platform requires a gesture: a file picker, starting audio, a permission prompt. Make them commands that fail, from a caller without a gesture, with a code and a hint telling the agent to ask the person. Where it helps, the agent offers a button that the person clicks, and the click runs the same command. The script keeps such acts as comments (`# … (not replayed)`).
