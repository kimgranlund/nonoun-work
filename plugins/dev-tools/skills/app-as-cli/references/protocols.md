# Protocol notes for MCP and WebMCP doors

These are the rules a hand-written MCP server or a WebMCP registration has to handle, as two apps built from this skill recorded them in December 2026. Both drafts move quickly. **Each line gives where it was recorded and when. Read the live specification again before you rely on any line, and update the line and its date when you do.** The evidence is in the [field-notes log](https://github.com/kimgranlund/nonoun-work/issues/194).

Before you start, decide whether to hand-write the server or use the official SDK. A hand-written server has no dependency and can be checked against the SDK's client, but the SDK may be cheaper to track if the protocol keeps changing.

## MCP

Recorded from the 2026-07-28 revision and the legacy revisions by Stemma (checked 15 December 2026) and NOISE (16 December 2026).

- **Two eras.** The legacy revisions (2025-06-18, 2025-11-25) open with an `initialize` handshake. The modern revision (2026-07-28) is stateless: each request carries its version in `_meta`, and `server/discover` says what the server is. Serving both lets any host connect. The versioning page lets `initialize` select legacy semantics for the life of a stdio process.
- **Telling them apart.** A request is modern when its `_meta` carries any of the per-request fields `protocolVersion`, `clientCapabilities`, `clientInfo` or `logLevel`. A modern request missing a string `protocolVersion` or an object `io.modelcontextprotocol/clientCapabilities` is malformed and gets -32602. An unsupported version gets -32022, listing the versions served.
- **Server identity.** With no handshake to learn it from, a modern result SHOULD carry `io.modelcontextprotocol/serverInfo` in its `_meta`. `server/discover` always answers in the modern shape.
- **Removed.** `ping` was removed in 2026-07-28, so answer it only in the legacy era.
- **Caching.** A modern `tools/list` has caching fields (`ttlMs`, `cacheScope`). Check them against the caching page before you ship.
- **Errors.** A JSON-RPC id is never `null`, so a message with `id: null` isn't a request. Invalid tool input is a tool result with `isError`, which the model can read. An unknown tool is protocol error -32602.
- **Annotations.** Map each command's effect to a hint: read-only to `readOnlyHint`, destructive to `destructiveHint`. A host treats these as hints, never as a guarantee.
- **Ordering.** If the session compares state before and after each call (to find what a call held as a proposal, say), run calls one at a time, in arrival order.
- **State.** One stdio process is one session, so handles such as `$p1` last as long as the process does, or else the host takes an explicit state handle on every call (D2, [the doors](the-doors.md)).
- **Pictures.** A door with no screen can return an MCP `image` block (base64 PNG). Cap the longer edge. Stemma uses 2,048 pixels, inside the Claude API's 8,000-pixel edge limit and the 2,576 pixels the models read without shrinking again (vision guide, checked 12 December 2026).

## WebMCP

- **Status.** It's a Draft Community Group Report, not a W3C Standard. Stemma read the 14 December 2026 draft.
- **Two shapes in Chrome**, both off by default in Chrome Canary 161 (Stemma, checked 15 December 2026):
  - `document.modelContext.registerTool({ name, description, inputSchema, execute, annotations })`, with the fields flat. This is the `WebMCP` feature, behind `chrome://flags/#enable-webmcp-testing`.
  - `window.toolManager.registerTool({ name, naturalLanguageProperties, execute })`, with the fields nested. This is the `WebMCPv2` feature, which follows the newer draft.
  - One registration object that carries both the flat fields and `naturalLanguageProperties` fits both shapes.
- **Origin trial.** NOISE records `document.modelContext.registerTool` in a Chrome origin trial since Chrome 149, and notes that its docs say the API may still change (17 December 2026).
- **Detect and degrade.** Register only where the API exists, on a secure origin. Where it's missing, the page runs with no adapter and shows no error.
- **One tool per command.** Use the command's tool name and input schema, plus an output schema and the effect hints, and run each call through the same bus as the UI. The tab keeps one surface, and the browser agent is a caller of its own ([the policy gate](policy-gate.md)).

## Tool names

Claude API tool names are limited to 64 characters (check the tool-use docs for the current pattern). A host may add a prefix such as `mcp__<server>__`, so cap your own names lower. NOISE uses 48 characters, and its registry refuses two command names that map to the same tool name.
