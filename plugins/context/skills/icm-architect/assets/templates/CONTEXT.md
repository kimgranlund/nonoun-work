# {Workspace name} — the pipeline

The flow in one line: {plan it, make it, check it, ship it — in your workspace's words}.

| When ready for | Read | Job | Input | Output within stage | Human check |
|---|---|---|---|---|---|
| `01_{name}` | `stages/01_{name}/CONTEXT.md` | {five words} | {what it reads} | `output/{id}.md` | {what a person verifies} |
| `02_{name}` | `stages/02_{name}/CONTEXT.md` | {five words} | 01's output | `output/{id}.md` | {what a person verifies} |
| `03_{name}` | `stages/03_{name}/CONTEXT.md` | {five words} | 02's output | `output/{id}.md` | {what a person verifies} |

Factory (stable, every run): `_shared/{voice.md, rules.md, …}`
Product (new each run): each stage's `output/`

Use the same unique `{id}` throughout one run. Check for that run’s output at each stage. Ignore placeholders and other runs. Confirm approval with the reviewer before advancing.
