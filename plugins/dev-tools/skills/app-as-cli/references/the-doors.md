# D. The doors

Group D of the seventeen parts in [the skill](../SKILL.md): each part has an intent, steps, a check with a negative control, and where it bends.

**D1. Surface manifest**
- *Intent:* each deployment (browser tab, headless CLI, MCP server, CI) says what it can do, and the kernel refuses cleanly instead of failing halfway.
- *Steps:* Keep a capability vocabulary (storage, render, network, workers, export, model gateway, …). Give each surface a manifest with a value for each capability. Ops and tools declare `needs: [...]` (A2). Before a call starts, the kernel checks the active surface and refuses with the capability missing and the surfaces that have it. Hide tools a surface can't run from that surface's tool list.
- *Check:* every manifest gives every capability a value. A call needing a missing capability is refused before any state changes, naming a surface that has it.
- *Where it bends:* ports and adapters assumes interchangeable adapters. Here doors differ on purpose (some acts need a person's click); the manifest and the policy gate make the differences explicit.

**D2. Thin adapters**
- *Intent:* each door is an afternoon's work because the kernel already does everything.
- *Steps:* Build each door as a translation into commands and nothing else. GUI: gestures become steps; a continuous drag previews many steps and commits one. Chat: a model calls the generated tools. Shell binary: argv becomes a line. MCP or WebMCP: wire calls become tool calls. CI: a caller kind with a fixed allow-list (reads, checks, evals, builds). One facade (`session.tools`, `dispatch(name, input)`) serves them all, and every door's acts land in the one script.
- *Check:* no door holds business logic: a grep for model writes or policy checks inside adapter folders finds none. A new door's line count stays small.
- *Where it bends:* a door that needs its own rule is a sign the rule belongs in the kernel.

**D3. Self-description**
- *Intent:* a person and a model learn the app from the app, and the model's context stays small.
- *Steps:* Make `help`, `describe` and `man` one function over the declarations. With no argument it returns a compact index (names and one-line summaries); with a name it returns the arguments with their schema ranges, effects, inverse, aliases and an example. Keep the model's prompt to names and one-liners; arguments, examples and recipes load on demand. Put a budget on the prompt, each tool description and the whole tool list, and test it.
- *Check:* the index stays under a set fraction of the result cap. A test fails when a tool description holds an example or passes its budget.
- *Where it bends:* the index grows with every op. Measure it, or it gets cut mid-JSON one day.

**D4. Interactive budget**
- *Intent:* commands as data must not make direct manipulation slow.
- *Steps:* Set a frame budget for the interactive path (for example 4 ms of main-thread work). Preview during a gesture without logging or diffing every frame; commit one step on release. Send heavy, document-wide work to workers with snapshots and take back steps keyed by id.
- *Check:* a real-pointer browser test drags a heavy case and asserts the frame time.
- *Where it bends:* data is cheap; allocating, logging and diffing it at 60 Hz is not unless planned for.
