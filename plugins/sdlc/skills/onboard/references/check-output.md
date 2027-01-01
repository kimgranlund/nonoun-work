# What `onboard.py check` prints

For a reader who has the output of the command and wants to know what a line means.

`onboard.py check` reports the state of each file as one `<label> <path>` line and writes nothing.

Labels: `missing`, `malformed`, `newer`, `edited`, `current`, `stale`, `unmanaged`, and `present` for `docs/layout.md`.

A light live setup checks just the root pair and the agent declaration. It needs no layout or routes. For a full setup the command exits 1 unless every entry file is `current` (a `CONTEXT.md` written once is `present`) and `docs/layout.md` is `present`; a typed repo adds `<label> AGENTS.md routes block`, which counts the same way.

One more line reports the session-agent declaration: `current <path>` when the effective settings file (`.claude/settings.local.json` before `.claude/settings.json`) names `sdlc:factory`, `sdlc:hybrid` or `sdlc:live` (stderr then names the mode as `agent: mode <mode> in <path>`), `other <path>` when it names another agent, `malformed <path>` for unreadable JSON, `missing .claude/settings.json` for an absent file and `missing "agent" in .claude/settings.json` for a missing key.

Under Codex a missing agent is informational in every mode. Elsewhere, hybrid and factory print the command to restore a missing or malformed declaration on stderr. Only hybrid fails for that reason.

In a typed repo stderr also names the root block's mode as `block: mode <mode> in AGENTS.md`, plus `block: mode <mode> in AGENTS.md differs from the declared agent's mode <mode>` when they differ; that block is then `stale` too.
