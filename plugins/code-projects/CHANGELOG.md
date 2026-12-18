# Changelog

The code-projects plugin, newest first.

## [Unreleased]

## [0.2.1] - 2026-12-17

### Changed

- Trimmed the `context`, `instructions` and `memory` descriptions to 899 model-visible characters in total (was 1947), front-loading the trigger and keeping each NOT clause; no skill was made user-only (T-1078).

## [0.2.0] - 2026-12-17

### Added

- First release in this marketplace: `instructions`, `memory` and `context` for setting up and running a Claude Code project, with Claude Code and Codex manifests. Imported from code-projects 0.2.0; `instructions` sections 9, 13 and 14 moved whole to `references/` for the skill size limit, each description gained use-when and NOT clauses, and `instructions` gained one line saying a repository's own process (for example `sdlc`) wins (T-1053). Released in marketplace 1.0.53.
