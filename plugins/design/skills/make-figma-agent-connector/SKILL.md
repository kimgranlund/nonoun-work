---
name: make-figma-agent-connector
description: >-
  Brings up the local figma-bridge (tools/figma-bridge) end to end and hands back the exact
  values for Figma's custom MCP connector form: starts the mkcert-TLS server and an ngrok
  tunnel (reusing either if already live), prints the MCP server URL with its /mcp suffix
  and the Authorization value with its Bearer prefix, then subscribes the current session to
  the bridge's /events feed. Asks for nothing unless ngrok has no account configured.
disable-model-invocation: true
user-invocable: true
argument-hint: "[--domain reserved.ngrok-free.app]"
allowed-tools: Bash(bash *), Bash(curl *), Bash(lsof *), Monitor
---

# /make-figma-agent-connector

**Claude Code only.** The last step is a live WebSocket subscription held by this session through
the `Monitor` tool. A host without it (Codex included) stops at the session preflight below.

**Codex host:** `${CLAUDE_PLUGIN_ROOT}` below is this plugin's root (two folders above this file) and the `$`-prefixed `ARGUMENTS` placeholder is the user's request text. Claude Code expands both itself.

Runs the bridge setup script, prints the connector values, and arms this session's own live
subscription. The human chose the timing; proceed without re-asking why. Seed: `$ARGUMENTS`

For building, testing or publishing a Figma plugin, use `dev-tools:figma-plugin` if available. Those tasks alone need no connector setup.

## Session preflight
Do this before any command, setup-only requests included.
1. Check that this session itself has the `Monitor` tool and that it takes a `ws` source. A
   deferred `Monitor` counts once its schema is loaded; loading it starts nothing.
2. This session must be the one the user talks to. A sub-agent or fork does not qualify.
3. Either check fails → run nothing and stop. Say: "Nothing was started. This command needs a
   Claude Code session whose Monitor tool can open a WebSocket; run it there."

## Preconditions
- Run from inside a repo that carries `tools/figma-bridge/` (or export `FIGMA_BRIDGE_DIR`).
  Missing → say where the bridge was looked for; stop.
- `$ARGUMENTS` carrying `--domain <name>` → export `FIGMA_BRIDGE_TUNNEL_DOMAIN=<name>` for
  the script call below.

## Workflow
1. Run `bash ${CLAUDE_PLUGIN_ROOT}/skills/make-figma-agent-connector/scripts/start-bridge.sh` inline (a
   Bash call from this session, never delegated to a sub-agent or fork). The script is
   idempotent: a server already bound to the port and a tunnel already forwarding to it are
   reused, never duplicated. Exit codes:
   - `2`: ngrok says it has no authtoken. Relay the script's sign-up steps verbatim; stop.
     Account creation is the human's own step.
   - `3`: a prerequisite is missing or unusable (bridge folder, a tool, or an ngrok
     configuration that fails its check). Relay the reason verbatim; stop. Never suggest signup,
     and do not run `ngrok config check` yourself: its output can hold credentials.
   - `4`: the server or tunnel did not come up, or this port is tunnelled under another host
     than the requested one. Relay the reason and any log path verbatim; stop. Never offer the
     other host as the requested endpoint.
   - `5`: preparation failed (TLS certificates or dependencies). Relay the named stage and its
     recovery command verbatim; stop.
   `2`, `3` and `5` happen before anything is launched.
2. Copy the `=== Figma custom connector ===` block into the reply byte for byte. The two
   values that were entered wrong before this skill existed are the URL's trailing `/mcp`
   and the header value's leading `Bearer `; both come straight from the script, so never
   retype them from memory.
3. If the user explicitly asked for setup only, skip to the report with status
   `setup only, not connected`. Otherwise execute the `Monitor({ ws: ... })` line the script printed, in THIS session. A fork's
   subscription ends with the fork, which is the whole reason this step is inline.
4. Confirm the subscription connected (the tool result reports an open connection, not an
   attempt). A TLS or handshake failure → the certs were issued after the server started or
   the token changed; re-run step 1 and retry once. Still not open → report it as attempted.

## Session status
Report the status of the row that matches the evidence. Only the last row is a connection.

| Case | Evidence | Launch | Status |
|---|---|---|---|
| `shell-only` | shell access, no `Monitor` with `ws` in this session | no | `unsupported session` |
| `attempted` | the Monitor call was made, no open connection reported | yes | `not connected (attempted)` |
| `forked` | a feed is open in a fork or sub-agent, not in this session | no | `not connected (forked)` |
| `setup-only` | the user asked for setup only; no Monitor call | yes | `setup only, not connected` |
| `current-session-open` | the tool result in this session reports an open connection | yes | `connected` |

## Report
Three lines: the connector block (URL, header name, header value), the Monitor status
from the table above (plus the port), and the two log paths; a fourth relaying the script's unreserved-
hostname note whenever it printed one (a tunnel restart then means recreating the connector). Token and URL are live secrets: they appear
in this reply only, never in a commit, ticket, or shared doc.

Done when Figma's form has been given `<tunnel>/mcp` and `Bearer <token>`, and this session
holds an open `/events` subscription. A setup-only request is done when the values are handed
over and the report says it is not connected.
