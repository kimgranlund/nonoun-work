# Example synth

Synthetic fixture for the full layout: every top-level folder has an `INDEX.md`, and the root [CONTEXT.md](CONTEXT.md) holds the project summary and the Facts list. [CLAUDE.md](CLAUDE.md) imports this file.

| Task | Read first | Load when |
|---|---|---|
| Find any file | [root index](INDEX.md) | You do not know which layer holds it |
| Add or change a module | [modules index](modules/INDEX.md), then [modules contract](modules/CONTEXT.md) | Any edit under modules |
| Record or read a decision | [docs index](docs/INDEX.md) | A choice and its reason |
| Run something the way CI does, or hit a tooling quirk | [project context](CONTEXT.md) | Before asking the person; see its Facts list |
