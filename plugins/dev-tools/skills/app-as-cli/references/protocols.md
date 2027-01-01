# Protocol notes for MCP, WebMCP and chat doors

These are the rules a hand-written MCP server, a WebMCP registration or an in-app chat has to handle, as recorded in December 2026. Both specifications move quickly. **Each line gives the date it was checked and its source. Read the live specification again before you rely on any line, and update the line and its date when you do.**

Before you start, decide whether to hand-write the server or use the official SDK. A hand-written server has no dependency and can be checked against the SDK's client, but the SDK may be cheaper to track if the protocol keeps changing.

## MCP

From the [2026-07-28 revision](https://modelcontextprotocol.io/specification/2026-07-28) and the legacy revisions ([2025-06-18](https://modelcontextprotocol.io/specification/2025-06-18), [2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25)), checked 15 and 16 December 2026. A line with no link of its own comes from the 2026-07-28 revision.

- **Two eras.** The legacy revisions (2025-06-18, 2025-11-25) open with an `initialize` handshake. The modern revision (2026-07-28) is stateless: each request carries its version in `_meta`, and `server/discover` says what the server is. Serving both lets any host connect. [The versioning page](https://modelcontextprotocol.io/docs/2026-07-28/learn/versioning) lets `initialize` select legacy semantics for the life of a stdio process.
- **Telling them apart.** A request is modern when its `_meta` carries any of the per-request fields `protocolVersion`, `clientCapabilities`, `clientInfo` or `logLevel`. A modern request missing a string `protocolVersion` or an object `io.modelcontextprotocol/clientCapabilities` is malformed and gets -32602. An unsupported version gets -32022, listing the versions served.
- **Server identity.** With no handshake to learn it from, a modern result SHOULD carry `io.modelcontextprotocol/serverInfo` in its `_meta`. `server/discover` always answers in the modern shape.
- **Removed.** `ping` was removed in 2026-07-28, so answer it only in the legacy era.
- **Caching.** A modern [`tools/list`](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) has caching fields (`ttlMs`, `cacheScope`). Check them against the caching page before you ship.
- **Errors.** A JSON-RPC id is never `null`, so a message with `id: null` isn't a request. Invalid tool input is a tool result with `isError` that carries the teaching error, so the model can read the hint and retry. Only an unknown tool is protocol error -32602; getting this backwards hides the hint from the model ([tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)).
  - Check: a bad argument returns `isError` with a hint, and an unknown tool returns -32602.
  - Negative control: a server that answers a bad argument with a protocol error fails that test.
- **Output schema.** Declare an `outputSchema` per tool as `anyOf` of the command's result and the error shape. Inline the shared definitions, because a host may not follow an external `$ref` ([tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools), checked 16 December 2026).
- **Structured result.** Return the result as `structuredContent` and a text copy of it in `content`, so a client that reads only text still sees it.
- **Annotations.** Map each command's effect to a hint ([tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools), checked 16 December 2026):
  - read-only to `readOnlyHint`;
  - destructive to `destructiveHint`;
  - safe to repeat with the same input to `idempotentHint`;
  - `openWorldHint: false` for a tool that touches only the local document, not the outside world.

  A host treats these as hints, never as a guarantee.
- **Ordering.** If the session compares state before and after each call (to find what a call held as a proposal, say), run calls one at a time, in arrival order.
- **State.** One stdio process is one session, so handles such as `$p1` last as long as the process does, or else the host takes an explicit state handle on every call (D2, [the doors](the-doors.md)).
- **Pictures.** A door with no screen can return an MCP `image` block (base64 PNG). Cap the longer edge. A 2,048-pixel cap sits inside the Claude API's 8,000-pixel edge limit and the 2,576 pixels the models read without shrinking again ([vision guide](https://docs.claude.com/en/docs/build-with-claude/vision), checked 12 December 2026).

## WebMCP

- **Status.** It's a [Draft Community Group Report](https://webmachinelearning.github.io/webmcp/), not a W3C Standard. The draft read was dated 14 December 2026.
- **Two shapes in Chrome**, both off by default in Chrome Canary 161 (checked 15 December 2026 in Canary itself; read the [imperative API docs](https://developer.chrome.com/docs/ai/webmcp/imperative-api) for the current names):
  - `document.modelContext.registerTool({ name, description, inputSchema, execute, annotations })`, with the fields flat. This is the `WebMCP` feature, behind `chrome://flags/#enable-webmcp-testing`.
  - `window.toolManager.registerTool({ name, naturalLanguageProperties, execute })`, with the fields nested. This is the `WebMCPv2` feature, which follows the newer draft.
  - One registration object that carries both the flat fields and `naturalLanguageProperties` fits both shapes.
- **Origin trial.** `document.modelContext.registerTool` has been in a Chrome origin trial since Chrome 149, and its docs say the API may still change ([imperative API docs](https://developer.chrome.com/docs/ai/webmcp/imperative-api), [Intent to Experiment](https://groups.google.com/a/chromium.org/g/Blink-dev/c/gmYffo5WOE8), checked 17 December 2026).
- **Feature-check, never version-check.** The object moved from `navigator.modelContext` to `document.modelContext`, and fields arrive in different Chrome versions (`outputSchema` came later than the rest). Test for the object and for each optional field, never for a browser version (same sources, checked 17 December 2026).
- **Detect and degrade.** Register only where the API exists, on a secure origin. Where it's missing, the page runs with no adapter and shows no error.
- **One tool per command** (advice, [not measured](registry.md#how-many-tools-b1)). Use the command's tool name and input schema, plus an output schema and the effect hints, and run each call through the same bus as the UI. The tab keeps one surface, and the browser agent is a caller of its own ([the policy gate](policy-gate.md)). An agent's edit then gets the same undo step, events and presence mark as a click.
- **No handle.** The page already holds its state, so a tool's input is the command's input, with no session or state handle in it.
- **Annotations.** Map reads to `readOnlyHint`, and destructive acts to `destructiveHint`, the hint that lets the browser ask the user to confirm before it runs the tool.
- **Unregister.** Pass an `AbortSignal` when you register, and abort it to remove the tools when the page tears the door down (a route change, a closed document).
- **Plan a fallback.** Which agents call WebMCP is still unclear, so no task may depend on it: every tool is also reachable through another door (the CLI, MCP or the in-app chat).
- **Check.** A recorded agent session run through the WebMCP tools leaves the same document as the same session run through the CLI (compare the digests). Negative control: with `document.modelContext` removed, the page loads with no console error and registers no tools.

## In-app chat

An in-app chat is a door whose model the app runs. Its first decision is where the model key lives. A page never holds a model key.

| Option | The app holds | Trade-off |
|---|---|---|
| App-run proxy | A small proxy with the key as a secret and a per-visitor cap | The app pays for use and runs a server; the cap keeps a shared link from spending without limit. |
| The user's own key | Nothing; the user pastes a key | No server and no cost to the app, but every user needs a key, and the key sits in their browser. |
| A browser or OS agent through WebMCP | No key and no model | No cost and no server, but it works only where such an agent exists, so it can't be the only chat. |

- **Keep a static site static.** For the proxy, a serverless or edge function holds the key and the cap, so the rest of the site stays static files.
- **One tool path.** Whatever the key option, the chat calls the same generated tools through the same bus as every other agent door, so all agents see the same commands, undo steps and presence marks.
- **Expert mode.** The chat can accept a line in the CLI spelling (`accept $p1`) from the person and run it directly, with no model call, which gives it a cheap expert mode.
- **Two callers in one chat.** With expert mode, one chat holds two callers: a line that the person types runs as the person, and the calls of the model run as the agent. The chat sets which one, by where the call came from (the input box or the model's reply), never the model. No tool input has a caller field, and a line in the model's reply stays the model's, even when the reply says that the person typed it.
  - Check: where the agent's row holds a removal as a proposal, the model's request for `item.remove id=a` comes back as a proposal and the item is still there. The same line typed by the person applies directly.
  - Negative control: a chat that marks the model's calls as the person's removes the item at once, and the test fails.
- **Check.** No model key can be reached from the client bundle: build it and search the output for the key and its prefix. Negative control: a visitor over the cap gets a readable refusal from the proxy (a message saying the cap and when it resets), not a bare error or a silent failure.

## Tool names

Claude API tool names are limited to 64 characters (check the [tool-use docs](https://docs.claude.com/en/docs/agents-and-tools/tool-use/overview) for the current pattern). A host may add a prefix such as `mcp__<server>__`, so cap your own names lower. A cap of 48 characters leaves room for most prefixes. Have the registry refuse two command names that map to the same tool name.
