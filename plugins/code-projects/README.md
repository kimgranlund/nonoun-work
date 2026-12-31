# code-projects

Four skills for setting up and running a Claude Code project:

| skill | covers |
|---|---|
| `code-projects:instructions` | the standing rules for how the work runs: intent, goal threads and standing owner threads, their titles, artifacts, lanes, briefs and results for threads, self-review and an independent review tiered by risk, protected checks, lean CI, one writing thread by default, questions to the person, models and effort, and the Project status page made at setup |
| `code-projects:memory` | where each fact a thread learns should live, operating facts when project memory is off, when to start a fresh thread, an end-of-thread audit, and an optional milestone review of lessons worth sharing upstream |
| `code-projects:context` | what agents read in the repository: entry files and routing, the knowledge stack, controlled language and naming, and a route test |
| `code-projects:transfer` | moving a project to local Claude Code, Codex, another account or a fresh session: what travels with the repository, what to mirror into it, a pickup prompt, and a five-question proof on the target |

Worked example throughout: NOISE, a browser-native modular synth.

## Install

Run the two commands for your host in a terminal to install the released version.

**Claude Code**

```sh
claude plugin marketplace add 'https://github.com/kimgranlund/nonoun-work.git#stable' --scope user
claude plugin install --scope user code-projects@nonoun-work
```

**Codex**

```sh
codex plugin marketplace add https://github.com/kimgranlund/nonoun-work.git --ref stable
codex plugin add code-projects@nonoun-work
```

For updates, folder installs and cloud sessions, see [Install in the root README](../../README.md#install).
