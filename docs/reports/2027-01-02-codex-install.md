---
doc-type: report
---
# Seven plugins in a fresh Codex, 2027-01-02 (T-1751)

[V] Codex installed and enabled all seven plugins. Each full command in the [README](../../README.md) loaded its guide. The old short names could silently leave the guide out. Codex also rejected a saved SDLC session mode.

## Installation

[V] I used Codex CLI `0.172.0-alpha.2` on Linux. Each trial started outside the checkout with an empty project, a fresh `HOME` and an empty `CODEX_HOME`. I passed no account credentials. Codex warned that it skipped helper aliases in temporary storage.

1. I ran `codex plugin marketplace add https://github.com/kimgranlund/nonoun-work.git --ref stable`. A trial without the network proxy could not connect. With the proxy in a fresh home, the marketplace registered at `3910634e1` (checkout verified with `git rev-parse HEAD`).
2. I ran `codex plugin add design@nonoun-work`, then repeated it for the other six names below. Each wrote an enabled entry in the temporary configuration. `codex plugin list -m nonoun-work` gave the versions below.
3. I started fresh Codex processes. I repeated installation and discovery in another home using `codex plugin marketplace add "$PWD"` from checkout `e70cee3d3`. The version labels matched. The app-server's `skills/list` returned 125 enabled marketplace skills on stable and 126 on the checkout, without errors.
4. `codex plugin marketplace upgrade nonoun-work` timed out cloning after 30 seconds. A retry succeeded at the same stable revision.
5. For the optional switch from a folder, I ran `codex plugin remove design@nonoun-work` for each installed name, then `codex plugin marketplace remove nonoun-work`. The checkout remained. Repeating steps 1 and 2 enabled all seven. [U] I did not simulate stale files under a released version.

## What each command opened

[V] For each name I ran `codex exec --ephemeral --json --skip-git-repo-check -s read-only` with a loopback Responses provider. The prompt was the literal command followed by "Give only the first step." The provider returned an empty completed response without inference. Success required exit zero and the full installed guide in the outgoing skill message. I compared the sampled guides to their respective sources and checked their local Markdown file targets, ignoring fragments. Where a guide had no file links, I checked named files instead.

| Listed and enabled on both | Command and guide loaded on both | In Available skills | Files found on both |
|---|---|---|---|
| context 0.19.1 | `$context:context-system` | Yes | All 22 linked files |
| sdlc 1.32.0 | `$sdlc:sdlc` | Explicit only | Adapter instructions, model map, pull request messages and onboard guide |
| design 0.33.2 | `$design:ui-geometry` | Yes | Tools reference and derive script |
| dev-tools 0.17.1 | `$dev-tools:closed-loop-run` | Yes | All 9 linked files |
| brand-design 0.26.2 | `$brand-design:make-brand` | Yes | Brand lint script at the plugin root under scripts |
| rsi 0.3.1 | `$rsi:council-convene` | Explicit only | Conductor script relative to the skill folder |
| code-projects 0.5.2 | `$code-projects:memory` | Yes | Milestone review and the agent work reference under the instructions skill |

[V] On the checkout, `$context-system`, `$sdlc` and `/sdlc:onboard` all exited zero without injecting a skill. All 19 explicit names in the revised README injected the corresponding guide in both trials, including `$sdlc:onboard`.

[U] The provider checked what Codex sent. It did not select a guide from a natural question, answer it or execute a workflow. I did not test the interactive picker, external services or paid roles.

## Where the hosts differ

[V] The README labels Design's directors, Brand Design's agents and RSI's agents and hooks as Claude Code features. The brand guide gives a fallback without its writer agent. On stable, RSI's `council-convene` and `council-frame` require `AskUserQuestion` without labeling it as a Claude Code tool or giving a Codex fallback. In the checkout both guides say to ask directly and wait for an answer when the tool is unavailable. Explicit approval is still required. Code Projects names Claude Code as its subject. Its memory guide mentions Claude rules alongside folder context. No Claude-only step surfaced in the sampled Context, Design or Dev Tools guides.

[V] The SDLC adapter identifies Claude-only slash commands, dispatch, output styles, status line and hook enforcement. Codex `hooks/list` returned no hooks in either project. The old README did not distinguish saved Claude Code modes. I used its find command to locate the installed onboarding script. In empty Git projects with `SDLC_BACKEND=codex`, these were the results on both installations.

- `python3 onboard.py ask` exited 3 with no mode choice. `python3 onboard.py start --mode live --preview` exited 1 without writing.
- `python3 onboard.py start --preview`, then `start --yes` and `check` succeeded without Claude settings. In separate projects, `sh onboard.sh` with the same backend and a yes also passed.
- The generated project instructions still say to use `/sdlc:onboard` to choose a mode. That line lacks a Claude Code label. The [generator](../../plugins/sdlc/scripts/onboard.py) is outside this review's edit scope.
- On stable, onboarding left project agents absent. The separate [agent installation](../references/codex-role-execution.md#use) installed 31 agents and `install --check` reported them current.

[V] I compared SHA-256 checksums of the original Codex configuration before and after the trials, including its presence state. They matched. The disposable installations held all test settings.
