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

**Claude Code only.** Live setup needs this session's WebSocket Monitor and an ngrok account.
Figma access is needed to fill the connector form and send messages from Figma. Without it, hand over the values for later.

**Codex host:** `${CLAUDE_PLUGIN_ROOT}` below is this plugin's root (two folders above this file) and the `$`-prefixed `ARGUMENTS` placeholder is the user's request text. Claude Code expands both itself.

Seed: `$ARGUMENTS`. Proceed without asking again. For an offline test only, from this skill folder run
`node --test scripts/bridge.test.mjs` (Unix, Bash, Node and Perl, simulated services). Stop there.

For building, testing or publishing a Figma plugin, use `dev-tools:figma-plugin` if available. Those tasks alone need no connector setup.

## Session preflight
Before any setup command, even for setup only:
1. Check that this session itself has the `Monitor` tool and that it takes a `ws` source. A
   deferred `Monitor` counts once its schema is loaded; loading it starts nothing.
2. This session must be the one the user talks to. A sub-agent or fork does not qualify.
3. Either check fails → run nothing and stop. Say: "Nothing was started. This command needs a
   Claude Code session whose Monitor tool can open a WebSocket; run it there."

## Preconditions
- Use a Git repo containing the separate `tools/figma-bridge` package (`package.json`, lockfile,
  `setup-tls` and `start` scripts), or export `FIGMA_BRIDGE_DIR` pointing to that package.
- Need Bash, Node, lsof, curl, Perl and configured ngrok. Fresh setup also needs npm and mkcert.
- For `--domain`, export `FIGMA_BRIDGE_TUNNEL_DOMAIN` with the reserved hostname alone in the same call.

## Workflow
1. Run `bash "${CLAUDE_PLUGIN_ROOT}/skills/make-figma-agent-connector/scripts/start-bridge.sh"`
   inline in this session. It reuses a listening server and matching tunnel. Success leaves them
   running. On failure it stops only processes it started. Exit codes:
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
2. Keep the `=== Figma custom connector: paste exactly these ===` heading and next three
   lines verbatim for the report. Use only the latest successful run.
3. If the user explicitly asked for setup only, skip to the report with status
   `setup only, not connected`. Otherwise execute the `Monitor({ ws: ... })` line the script printed, in THIS session. A fork's
   subscription ends with the fork, which is the whole reason this step is inline.
4. Look for an open connection in the tool result. On TLS or handshake failure, repeat step 1
   and retry once with the latest values. If still closed, report the attempt.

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
In the private reply, give the exact connector block, Monitor status and port, both log paths
and any unreserved-hostname warning. Keep the token and URL out of commits, tickets and shared docs.
Ask the user to paste the three fields into Figma's custom MCP connector form, keeping `/mcp`
and `Bearer `. Only the user can confirm that step. The Monitor status covers the local feed alone.

Full setup requires the form filled and this session's feed open. Setup only ends at handoff
with status `setup only, not connected`.
