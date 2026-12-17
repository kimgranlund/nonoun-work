# D. The doors

Group D of the seventeen parts in [the skill](../SKILL.md): each part has an intent, steps, a check with a negative control, and where it bends.

**D1. Surface manifest**
- *Intent:* each deployment (browser tab, headless CLI, MCP server, CI) says what it can do, and the kernel refuses cleanly instead of failing halfway.
- *Steps:* Keep a capability vocabulary (storage, render, network, workers, export, model gateway, …). Give each surface a manifest with a value for each capability. Ops and tools declare `needs: [...]` (A2). Before a call starts, the kernel checks the active surface and refuses with the capability missing and the surfaces that have it. Hide tools a surface can't run from that surface's tool list.
- *Check:* every manifest gives every capability a value. A call needing a missing capability is refused before any state changes, naming a surface that has it.
- *Where it bends:* ports and adapters assumes interchangeable adapters. Here doors differ on purpose (some acts need a person's click); the manifest and the policy gate make the differences explicit. A manifest says what a host has; who acts is the caller's (B3). A CI runner has what a shell has, so it gets a caller, not a surface ([the policy gate](policy-gate.md)). A capability no tool or op needs gates nothing: every capability in the vocabulary is needed by at least one.

**D2. Thin adapters**
- *Intent:* each door is an afternoon's work because the kernel already does everything.
- *Steps:* Build each door as a translation into commands and nothing else. GUI: gestures become steps; a continuous drag previews many steps and commits one. Chat: a model calls the generated tools. Shell binary: argv becomes a line. MCP or WebMCP: wire calls become tool calls. CI: a caller kind with a fixed allow-list (reads, checks, evals, builds). One facade (`session.tools`, `dispatch(name, input)`) serves them all, and every door's acts land in the one script.
- *Check:* one list of calls, run through every door (the JS session, the CLI, the MCP server), returns identical outputs and leaves identical state, host failures included. A grep for model writes or policy checks inside adapter folders finds none. A new door's line count stays small.
- *Where it bends:* a door that needs its own rule is a sign the rule belongs in the kernel.

**D3. Self-description**
- *Intent:* a person and a model learn the app from the app, and the model's context stays small.
- *Steps:* Make `help`, `describe` and `man` one function over the declarations. With no argument it returns a compact index (names and one-line summaries); with a name it returns the arguments with their schema ranges, effects, inverse, aliases and an example. Keep the model's prompt to names and one-liners; arguments, examples and recipes load on demand. Put a budget on the prompt, each tool description and the whole tool list, and test it.
- *Check:* the index stays under a set fraction of the result cap. A test fails when a tool description holds an example or passes its budget.
- *Where it bends:* the index grows with every op. Measure it, or it gets cut mid-JSON one day; past its margin, page it by namespace ([replay](replay.md)). One name means one thing in every door: a door-only tool (a PNG picture for a host with no screen) gets its own name rather than reusing a command's, is read-only, and can't shadow a generated tool. Where people outside the codebase build on the app, generate the command list into a published kit in CI, so they never read source.

**D4. Interactive budget**
- *Intent:* commands as data must not make direct manipulation slow.
- *Steps:* Set a frame budget for the interactive path (for example 4 ms of main-thread work). Preview during a gesture without logging or diffing every frame; commit one step on release. Send heavy, document-wide work to workers with snapshots and take back steps keyed by id.
- *Check:* a real-pointer browser test drags a heavy case and asserts the frame time.
- *Where it bends:* data is cheap; allocating, logging and diffing it at 60 Hz is not unless planned for.

## Hosts that hold files or live long

The translation in D2 is the easy part of a door. A shell binary, a stdio MCP server or a CI run that holds a project on disk is a host, and the hard part is there. Each point below came from a review of a real door ([field-notes log](https://github.com/kimgranlund/nonoun-work/issues/194)).

- **Session per process, or state per call.** Decide this early. A session per process keeps handles (`$p1`) and undo alive as long as the process runs. A stateless host names its state on every call (a file path), holds a lock on the file for the whole call so that parallel calls lose no edits, and reads a missing file as the empty document.
- **The baseline goes stale.** A long-lived host keeps the files as it first read them. Once the person saves from another door, every later save from the host is refused until a restart. Instead, on save, compare the folder with the baseline and sort each changed file:
  - changed on disk only, which is taken as it is;
  - changed the same way by both;
  - changed differently by both, which is a conflict.

  A conflict writes nothing and names the files. Then read the folder again and rebuild the open proposals from their saved records, each as its caller's. Never overwrite a file that changed on disk.
- **Never reuse a handle.** After a reload, handles go on counting rather than restarting at `$p1`, and the result maps each old handle to its new one, so a handle from before never names a different proposal.
- **Contain the root.** Refuse any path or link that leaves the project folder, after resolving symlinks. Make sure a remove of `.` or `./` can't name the folder itself, and that a listing doesn't walk out through a link.
- **Shell binary hygiene.**
  - An unknown flag or a missing script file prints the usage and exits 2, not a stack trace.
  - A save after a script is skipped once any line has failed, so a half-run script never writes half its work. An explicit `--save-anyway` is the opt-in.
  - Docs show `accept $p1`, naming the proposal, not a bare `accept`.
- **A host's own code stays out of the shared core.** Code that needs Node (the folder adapter, the stdio loop) lives beside the binary, because the core also runs in the page and is type-checked without Node types. Only a transport-free protocol handler sits with the core.
- **A host with no effect for an action** (start audio from a CLI) fails with the same code and hint in every door ([language](language.md)).
- **CI** is a caller that reads, checks and exports, and it changes nothing ([the policy gate](policy-gate.md)). Make it a flag on the binary that is a usage error beside anything that writes (`--save`, `--new`, for example), plus a generated workflow for the project's repository.
- **The chat door** reaches the model through a small proxy that holds the key and caps use per visitor. A page never holds a model key.
- **The GUI door** shows what an agent touched: a control the agent changed carries a mark that fades after the turn, in its own colour, not the accent.
- **MCP and WebMCP** have protocol rules of their own: [protocols](protocols.md).
