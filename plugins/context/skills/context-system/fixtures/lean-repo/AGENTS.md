# Example app repository

Synthetic fixture for the lean repository profile: two apps, one shared package, a design area, a demo and regression cases. [CLAUDE.md](CLAUDE.md) imports this file and adds nothing.

| Task | Read next | Load when |
|---|---|---|
| Pick an app to change | [apps index](apps/INDEX.md) | The change is in the editor or the reader |
| Change the frame schema, or anything the engine exports | [engine contract](packages/engine/CONTEXT.md) | Any edit under the engine package; it names every consumer contract |
| Change an icon, a token or the renderer | [design index](design/INDEX.md) | Any edit under the design area |
| Fix the demo | [demo source](demo/main.py) | The demo is one file with no local rules |

Checks: `python3 -m unittest` from the root; every regression case in [the regression index](regression/INDEX.md) must pass.
