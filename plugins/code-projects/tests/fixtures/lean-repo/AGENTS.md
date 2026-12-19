# Example sketch app

Synthetic fixture for the lean repository profile: two apps, a demo and one operating-notes file. [CLAUDE.md](CLAUDE.md) imports this file and adds nothing. There is no root `INDEX.md` or `CONTEXT.md`, by choice.

| Task | Read next | Load when |
|---|---|---|
| Pick an app to change | [apps index](apps/INDEX.md) | The change is in the editor or the reader |
| Fix or run the demo | [demo source](demo/main.py) | The demo is one file with no local rules |
| Run something the way CI does, or hit a tooling quirk | [operating notes](docs/operating-notes.md) | Before asking the person about CI, tooling or review habits |

Checks: `python3 -m unittest` from the root.
