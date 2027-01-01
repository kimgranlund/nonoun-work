# The files setup makes in a new repository

What `onboard.py start` and `onboard.py setup --init` write. The script holds the rules; this page says what to expect.

## Light setup

A new project in `live` gets `AGENTS.md`, `CLAUDE.md` and `.claude/settings.json` (`.claude/settings.local.json` with `setup --init --local --mode live`). The first ticket, or a switch to `hybrid` or `factory`, writes the files below; the way back to `live` keeps them.

## All files

- `docs/layout.md` declares `## Folder contracts` with `- CONTEXT.md` and `## Typed folder files`, `docs/` gets `CONTEXT.md`, `CONTRIBUTING.md` and a generated `INDEX.md`, the ticket root gets `CONTEXT.md` and `by-hand.md`, and other docs hubs get a `CONTEXT.md` written once plus a generated `INDEX.md`, and the root `AGENTS.md` a routes block (`<!-- sdlc:routes:start -->`) linking the typed files of each top-level folder (`docs/`, and `.sdlc/` in a project that has guidance there).
- A nested `docs/` folder is linked from its parent's `CONTEXT.md` or `INDEX.md`, which `docs_check.py` D-19 checks.

## What an older repository keeps

- A layout declaring folder contracts only keeps the v2 set (a managed `CONTEXT.md` per folder, no routes block).
- A repo already set up with `docs/AGENTS.md` keeps the 1.0.21 files (an undeclared layout); setup never moves it to folder contracts.
