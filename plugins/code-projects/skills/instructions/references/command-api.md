# Command API (for systems agents should drive)

Section 13 of the project instructions template, moved here whole from [SKILL.md](../SKILL.md).

- Every action is a named command, dotted with the noun first (`thing.part.verb`), with JSON Schemas for its input and output.
- Edits are pure functions, (state, input) → { state, inverse, events }. Queries are pure reads, (state, input) → result. Undo means applying the inverse.
- One registry generates thin adapters: a JS import for apps and prototypes, a CLI for coding agents, and an MCP server where each command is a tool. One test runs the same cases through every adapter and requires identical results.
- Effects live only at the edges: real-time threads, I/O and rendering. Compilers and transforms are pure.
- Build and merge the contract before the UI or engine build on it.
