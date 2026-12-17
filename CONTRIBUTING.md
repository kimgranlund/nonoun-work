# Contributing

Thanks for helping. This repository holds seven plugins for Claude Code and Codex: sdlc, context, design, dev-tools, brand-design, rsi and code-projects.

## File an issue

Use one of the [issue forms](https://github.com/kimgranlund/nonoun-work/issues/new/choose):

- Bug report: something does not work as documented. Name the plugin, your host and the plugin version, and give steps, the expected result and the actual result.
- Feature request: a new skill, agent, check or change. Say what you are trying to do and what you would like to see.

Search open issues first. One problem per issue.

## Open a pull request

1. Fork the repository and branch from `main`.
2. Keep the change small and aimed at one plugin where you can.
3. Run the checks from the repository root:
   - `python3 scripts/check-packaging.py`
   - the tests named in the affected plugin's `AGENTS.md` (`plugins/<name>/AGENTS.md`)
   - `git diff --check`
4. Open the pull request and fill in the template: what and why, the linked issue, which plugin, and the checks you ran.

Maintainers write the changelog and bump plugin versions at release, so a pull request does neither.

For how the repository is organized, read [AGENTS.md](AGENTS.md).
