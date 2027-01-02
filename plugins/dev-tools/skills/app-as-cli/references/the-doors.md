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
- *Check:* the main check is [one case file through every door](#one-case-file-through-every-door): run the same calls through every door. With matching capabilities and permissions, require identical results and state, including failures. As a second check, a grep for model writes or policy checks inside adapter folders finds none, and a new door's line count stays small.
- *Where it bends:* a door that needs its own rule is a sign the rule belongs in the kernel.

**D3. Self-description**
- *Intent:* a person and a model learn the app from the app, and the model's context stays small.
- *Steps:* Make `help`, `describe` and `man` one function over the declarations. With no argument it returns a compact index (names and one-line summaries); with a name it returns the arguments with their schema ranges, effects, inverse (where one is declared), aliases and an example. Give every argument whose valid values come from data a [catalog](#the-domain-catalog) of list and get reads. Keep the model's prompt to names and one-liners; arguments, examples and recipes load on demand. Put a budget on the prompt, each tool description and the whole tool list, and test it.
- *Check:* the index stays under a set fraction of the result cap. A test fails when a tool description holds an example or passes its budget. The budget test names the largest tools and reports their schema and description sizes separately so repeated definitions stand out. Every data-backed argument has a list read ([the domain catalog](#the-domain-catalog)).
- *Where it bends:* the index grows with every op. Measure it, or it gets cut mid-JSON one day; past its margin, page it by namespace ([replay](replay.md)). One name means one thing in every door: a door-only tool (a PNG picture for a host with no screen) gets its own name rather than reusing a command's, is read-only, and can't shadow a generated tool. Where people outside the codebase build on the app, generate the command list into a published kit in CI, so they never read source: a [registry file and a typed API](registry.md#a-generated-registry-file-a2).

**D4. Interactive budget**
- *Intent:* commands as data must not make direct manipulation slow.
- *Steps:* Set a frame budget for the interactive path (for example 4 ms of main-thread work). Preview during a gesture without logging or diffing every frame; commit one step on release. Send heavy, document-wide work to workers with snapshots and take back steps keyed by id.
- *Check:* a real-pointer browser test drags a heavy case and asserts the frame time.
- *Where it bends:* data is cheap; allocating, logging and diffing it at 60 Hz is not unless planned for.

## The domain catalog

An agent can know every command and still not know what it can create. When an argument takes values that come from data (types, templates, presets, styles, fonts, layouts), D3 covers that data too.

- **A list read and a get read per catalog.** `doc.type.list` returns every valid value with a one-line summary; `doc.type.get name=…` returns one entry in full (its fields, defaults and an example of the command that uses it). Both are reads, marked read-only.
- **Generated from the source the kernel validates against.** The reads and the argument's validation take the same data, so a value the list shows is a value the command accepts, and the reverse.
- **An error hint is not a catalog.** A hint that lists valid values after a mistake is still worth having, but the agent should learn what exists before it makes one. Link each data-backed argument in `describe` to its list read.
- *Check:* for every argument whose valid values come from data, a read lists them, and every listed value passes the argument's validation.
- *Negative control:* add a new type to the data, and the list read shows it, and the command accepts it, with no code change.

## Hosts that hold files or live long

The translation in D2 is the easy part of a door. A shell binary, a stdio MCP server or a CI run that holds a project on disk is a host, and the hard part is there. Each point below is a hole a door review is likely to find.

- **Session per process, or state per call.** Decide this early. A session per process keeps handles (`$p1`) and undo alive as long as the process runs. A stateless host names its state on every call (a file path), holds a lock on the file for the whole call so that parallel calls lose no edits, and reads a missing file as the empty document. The full pattern: [state for a stateless door](#state-for-a-stateless-door).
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
  - Name the proposal: `accept $p1` in the app prompt. In a POSIX shell quote the argument (`'$p1'`) to keep the dollar sign.
- **A host's own code stays out of the shared core.** Code that needs Node (the folder adapter, the stdio loop) lives beside the binary, because the core also runs in the page and is type-checked without Node types. Only a transport-free protocol handler sits with the core.
- **A host with no effect for an action** (start playback from a headless CLI) fails with the same code and hint in every door ([language](language.md)).
- **CI** is a caller that reads, checks and exports, and it changes nothing ([the policy gate](policy-gate.md)). Make it a flag on the binary that is a usage error beside anything that writes (`--save`, `--new`, for example), plus a generated workflow for the project's repository.
- **The chat door** runs the app's own model through the same tool path as every other agent door. A page never holds a model key: the key lives in an app-run proxy that caps use per visitor, in the user's own key, or in a browser or OS agent through WebMCP ([protocols](protocols.md#in-app-chat) has the trade-offs and checks).
- **The GUI door** shows what an agent touched: a control the agent changed carries a mark that fades after the turn, in its own colour, not the accent.
- **MCP and WebMCP** have protocol rules of their own: [protocols](protocols.md).

## Agents in the cloud

First ask where the data may go. If the app promises that files stay on the device, keep the files and the commands that read them there. A cloud agent can still work on a public example. A laptop's stdio server alone gives it no access: with [MCP over stdio](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports) the client starts the server as a child process (read 31 December 2026).

Stop at the first step that does the job. The examples are invented.

1. **The project itself.** Stop if the agent can finish from issues and project sessions alone. A maintainer of Kite Log wants duplicate bug reports grouped by symptom.
2. **A skill and a command line.** Stop if the agent can install and run the app in its own workspace with the inputs it has. Seed Grid turns a planting list into a printable garden plan.
3. **An open connector.** Stop if the agent needs a remote tool that anyone can call without signing in and that stores nothing from the call. Tide Table looks up the next high tide from a live public feed.
4. **A connector to a person's data.** Choose this only if the job needs the person's own records and they already live on a server. Shift Book lets a baker propose a swap on their hosted rota.

**For step 2**, start in an empty workspace. The CLI must print complete `--help` and exit 0, create its first file on request, and check it without changing anything. Compare the workspace before and after the check. Keep the [agent's caller](policy-gate.md#never-give-a-door-a-run-a-command-line-tool) even at the shell.

**For both connectors**, select a short list of generated tools for the jobs the connector serves. Leave the rest of the registry out. Separate reads from writes and give each tool a title and an explicit indication of whether it only reads (see [MCP annotations](protocols.md#mcp)). Keep decisions in the [policy gate](policy-gate.md#decide-by-effect-not-by-name-b3).

**Step 4 also needs** a change feed and a preview before each risky write. Use the [level 3 revision check](policy-gate.md#a-person-and-an-agent-at-once-b2-b3) against the preview. If someone changes the rota after the preview, refuse the swap without writing and get a fresh preview. The open lookup in step 3 needs none of these.

For Claude, see Anthropic's [hosting guidance](https://claude.com/docs/connectors/building) and [sign-in guidance](https://claude.com/docs/connectors/building/authentication) (both read 31 December 2026).

### Two trials and four audit questions

In [two trials on 30 and 31 December 2026](https://github.com/kimgranlund/nonoun-work/issues/1237), one cloud agent used a skill and a CLI with two public apps, one or two runs each. It made ten valid screens with one app and checked three fonts with the other. Files went out and came back in chat. Points 7, 8 and 9 were each seen once. Check these lessons on your own host.

**Ways in**

1. Give the agent both a door that runs commands and a skill that explains how to use it.
2. To share one project, try a file first, then a connector. Require an account only if needed. A typical user should need no repository, terminal or token.
3. Try the download from the agent's workspace. A fetch from the app's own site was refused, but package sites and a public clone worked.
4. Call a connector tool in the actual chat. Adding it to the account does not guarantee the chat can use it.

**One front page**

5. **Audit: Can an agent start at the app's `/llms.txt`?** Pass if the published file or its source describes the app, matches agents to doors, points to the skill, gives the rules and names gaps. It must point to the live registry (`help --json`, `man`) without copying the command list. Find a test that checks its links and commands.

**The skill for outside agents**

6. Show how to install from the exact public package or repository. Warn if someone else owns a package of the same name.
7. Keep setup lines short or put setup in the CLI. The agent skipped a long line.
8. Show how to find the ids for an edit, group steps in one proposal and return the project with the proposal open.
9. **Audit: What can a clean check miss?** Compare the check's implementation with its success report. Pass if the report names what it leaves unchecked.
10. Ask before changing anything unless the person supplied the exact words. Show what changed afterwards.

**What the app must do**

11. **Audit: Is generated output safe to use before a developer finishes it?** Inspect the untouched output and its tests. Pass if the defaults protect sensitive data without a later fix. A generated form could put a password in the web address.
12. Name a proposal by its reason and target. A handle can change between runs.
13. Show conflicts in status before acceptance. Refuse to accept if the same part has changed since the proposal. Keep unrelated changes.
14. **Audit: Can a returned file silently replace newer work?** Read the import code and its test for a return after a local edit. Pass if the newer work stays intact unless the person confirms replacement.
15. Idea: let the app draw each alternative from its own data so any agent can show a real choice. Only the choice card itself was tried, once.

## One case file through every door

A grep proves only that an adapter holds no model writes. It misses a door that formats an error differently, coerces an argument differently, or fails differently when the host lacks something. The main D2 check is a data file instead.

- Check in one case file (for example `tests/doors.cases.json`). Each case is a sequence of calls with the output expected from each call and the final document expected after the last one.
- Run every case through every door with the same starting document, caller and permissions. Keep one session for the sequence. Click the real buttons and invoke the CLI. Compare each reply and resulting document, not just the last state. For example, try this sequence on an empty shopping list using the [sample runner](../examples/sound/todo.py) command names. Here `count` is the expected list length, not a field in the runner reply. The final refusal must leave undo untouched.

  ```json
  [
    {"line":"item.add id=a text=Tea", "ok":true, "count":1},
    {"line":"item.remove id=a", "ok":true, "count":0},
    {"line":"item.remove id=a", "ok":false, "error":"no item a", "count":0}
  ]
  ```

- The cases include failures, each with its expected code and message:
  - bad input (a value outside its schema);
  - an unknown id;
  - a missing file;
  - a path outside the root;
  - an action the host can't perform (D1).
- Require identical results for equal capabilities. When a host lacks a capability (D1), check its expected refusal and unchanged state separately. Add a case that pins the right behaviour to the shared file; never special-case one door in the test.
- A new door joins the same test before it ships. It gets no case file of its own.
- *Check:* the test fails when one door changes an error message.
- *Negative control:* patch one adapter to coerce the string `"007"` to the number `7`, and the test fails.

## State for a stateless door

A CLI, an MCP server over stdio, a CI job and a serverless function keep no state between calls, and a model may make several tool calls in parallel. This is the pattern for every stateless door.

- **A handle on every call.** The door's input is `{ handle, input }`, where `input` is exactly the command's input. A door that already holds state (a GUI, an in-process session) adds no handle.
- **Contain the handle.** If the handle is a path, it must resolve inside the door's root after symlinks, and it must carry the document's file extension. Refuse anything else before the read.
- **A missing document reads as the empty document**, so the first call needs no setup.
- **Lock the whole call.** Each call locks the document for the read, the dispatch and the write. If the lock is held, the call waits a short while, then fails with `conflict` and a hint (retry, or call one at a time). A lock older than a set age is stale and expires, so a crashed call never blocks the document for good.
- **Write a temp file, then rename it** over the document, so a crash never leaves half a document. A save of several files needs an order as well: [acts that last](lasting-acts.md#a-save-of-several-files).
- *Check:* two parallel calls on one document both land.
- *Negative controls:* a handle of `../x` is refused, and so is a symlink inside the root that points outside it. With the lock removed, the parallel test loses an edit.

## A door is a function

A door whose effects are passed in can be tested in-process, every path of it.

- **The entry point takes its effects.** The CLI is `cli(argv, { world, out, err, stdin, random })` and returns an exit code. The world holds what the host supplies (the catalog, file paths); `out`, `err` and `stdin` are the streams; `random` is the random source. The bin is a three-line wrapper that passes in the real process's streams and exits with the returned code.
- **Tests spawn no process.** Each test calls the function with fake streams and a fixed world, and asserts on the exit code and the captured output. That covers every path, the MCP-over-stdio mode included (feed requests on `stdin`, read replies from `out`).
- **Exit codes are a contract** in every door that has one:
  - 0: every line ran.
  - 1: a line was refused. Its message and a line that works go to stderr.
  - 2: the run could not start or could not go on (an unknown flag, a missing script file, a host failure).
- *Check:* the CLI's test suite spawns no process; a refused line exits 1 and a missing file exits 2.
- *Negative control:* make the CLI throw instead of returning on a refused line, and the exit-code test fails.

When the kernel runs in more than one runtime (a server and a browser page), replay it at one digest in each: [replay](replay.md#one-digest-in-every-runtime-c2).
