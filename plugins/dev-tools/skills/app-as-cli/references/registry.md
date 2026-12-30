# Names on the wire and generated artifacts

This extends A2 and A5 in [the skill](../SKILL.md). The command table is the one source. Everything here is generated from it or checked against it: the tool name each host sees, the lock file that makes a contract change visible, the registry file other tools read, and the typed API that code calls. Each section has a check and a negative control.

## Names on the wire (A2, A5)

Each host limits tool names. Some refuse dots, some add a prefix (an MCP host may spell a tool `mcp__<server>__<tool>` within a 64-character limit), and the limits differ ([protocols](protocols.md#tool-names)). So a command name travels to each host through rules the registry enforces when it is built:

- **One reversible rule.** Map a command name to a tool name with one rule, for example each dot becomes an underscore (`doc.item.add` becomes `doc_item_add`). The registry keeps the map both ways, so a tool call names exactly one command.
- **Refuse a collision.** When two command names map to the same tool name (`a.b_c` and `a.b.c` both become `a_b_c`), the build fails and names both. This is what keeps the rule reversible.
- **A length budget.** Cap the tool name so it still fits after the longest host prefix you support, for example 48 characters.
- **Every example is valid.** Refuse, at build, a declaration whose example its own input schema rejects. Every example in `describe`, in help and in an error hint is then known to parse and validate.

Pick one naming order and use it everywhere ([language](language.md#naming-is-a-choice-the-length-cap-is-not-a5)):

| | Verb first (`addItem`) | Noun first, dotted (`doc.item.add`) |
|---|---|---|
| Reads | like a sentence | like a path |
| Groups | by verb: every `add` together | by what it acts on: every `doc.item` command together |
| Index | a flat list | a tree, one branch per noun, easy to page by namespace |
| Completion | the verb first, then a long list of nouns | segment by segment, a short list at each step |
| Unknown command | suggests by edit distance only | also suggests the names that share its first segments (`doc.item.ad` lists `doc.item.*`) |
| Tool name | no mapping needed | needs the reversible rule above |

Noun first scales better past a few dozen commands; verb first is simpler for a small, flat set.

- *Check:* every tool name fits the budget and maps back to exactly one command, and every declaration's example passes its own input schema.
- *Negative controls:* add `a.b_c` beside `a.b.c` and the build fails naming both. A declaration whose example has a value outside its schema fails the build. A name one character past the budget fails the build.

## How many tools (B1)

Nobody has measured how many tools suit a model best here. Treat B1's "a few dozen" and the [WebMCP](protocols.md#webmcp) recommendation as starting points.

| Shape | When it fits | What it costs |
|---|---|---|
| A few tools with help on demand | Many commands share a form. Let `edit` take an op name and offer `describe` for details. | The model may need another call to learn the arguments. |
| One tool per command | A small set of distinct commands benefits from explicit argument schemas. | Every schema takes space in the prompt, even for commands the task never uses. |
| One tool per command with rare tools deferred | Most tasks use the same small set and the host supports tool search. | A rare command needs a search first. If its description is vague, the model may miss it. |

**Provider advice for choosing a starting list**

- [Anthropic, Tool search tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool) (read 2026-12-30) suggests tool search from 10 tools and warns that Claude's accuracy in choosing a tool drops past 30 to 50 available tools. For server-side search, `defer_loading: true` shrinks only the model's initial context. Every request still sends every full tool definition, including deferred ones, so the request gets no smaller. A request size limit still applies.
- [OpenAI, Function calling](https://developers.openai.com/api/docs/guides/function-calling) (read 2026-12-30) suggests fewer than 20 functions available at the start of a turn.

**When the list is too long**

1. Measure descriptions and input schemas separately for each tool. Check the bytes you send as well as the tokens the model sees.
2. Write repeated parts once in `$defs` inside the same tool's input schema and use local `$ref` entries. Check the gateway first. It may require references to be written out. Try the change on recorded tasks before adopting it because the model may fill in arguments less reliably.
3. Move long help and examples into `describe`. Keep enough in the summary to tell similar commands apart.
4. If the list still exceeds its budget, change the shape and compare both lists on the same outcome evals (C3).

**Warning sign.** If a decision record says "no new command, the list is full", the budget is deciding which features ship. Raise it deliberately or change the shape.

- *Schema check:* [test_tool_list.py](../scripts/test_tool_list.py) expands both forms of a tool's input schema and compares them. Drop a field from the shared definition and the comparison fails.
- *Check:* both runs use the same cases, model and effort. Report these, the number of runs, the passes and the prompt sizes.
- *Negative control:* take a tool that a case needs out of the list, and that case fails. If it still passes, the cases do not measure the choice of tools.

## Lock the contract (A2, C2)

Generate a lock file from the registry and check it in (for example `api/commands.lock.json`). It holds a hash of each command's kind (read, edit, action) and its input and output schemas, plus one contract version for the whole command set (`commandsVersion`). The lock is the repo-side twin of the registry hash in the script header (C2).

- **CI fails when the registry and the lock disagree.** The check rebuilds the lock from the registry and compares it with the checked-in file. Every contract change therefore rewrites the lock in the same change, where a reviewer sees it.
- **Additive changes keep the version:** a new command, a new optional input field, a new output field, a looser input (a wider range, a new enum value accepted), a new alias.
- **Breaking changes raise it:** a rename (past its deprecation window, A5), a removed command, a removed or renamed field, a new required input field, a tighter input (a narrower range, a dropped enum value), a changed output type, a new command kind that callers must handle. When unsure, treat a change as breaking.
- **The check enforces the rule.** It compares the old and new schemas per command and classifies each change. A breaking change with the version unchanged fails, naming the command and the change.
- **Route the path to the strictest reviewer.** Because the lock lives at one well-known path, review rules or CODEOWNERS can send every contract change there.
- *Check:* change one command's input schema without rewriting the lock, and CI fails.
- *Negative controls:* add an optional field and rewrite the lock, with no version bump, and CI passes. Remove a field, rewrite the lock and leave the version, and CI fails.

## A generated registry file (A2)

Generate a registry data file from the command table (for example `registry.json`): every command and every primitive step (B1), field for field (name, kind, schemas, effect hints, inverse where one is declared, needs, aliases, example, summary). Put the table's hash and the op set's hash in its head. Other tools, packages and docs read this file without importing the kernel, and the head tells them which contract they read. It is also the published kit of D3 ([the doors](the-doors.md)).

- *Check (a second way):* a test rebuilds the registry from the table on its own path and compares it with the generated file field for field. A row added to the table and not built is a fault, and so is a hash in the head that does not match.
- *Negative controls:* add a row to the table without regenerating, and the test fails. Drop one field from one entry of the generated file, and the test fails.

## A typed API door (A2, D2)

Generate a typed in-process API from the registry: one function per command, each taking the command's input and returning exactly what its text line returns, refusals included. Types come from the registry (JSDoc that TypeScript reads, or a `.d.ts`), so a wrong call fails at edit time, not at run time. Code written against the app then calls the API instead of hand-rolling `{ op, args }` values that drift from the table. The API is a door like any other: it joins [the case file](the-doors.md#one-case-file-through-every-door), and it passes the why through.

- *Check:* for every command's example, `api.command(args)` deep-equals `run('line')`, refusals included. Running TypeScript over a fixture of calls finds exactly the calls marked as wrong.
- *Negative controls:* each of these turns a test red: an API function that drops the why, one that drops an option, and a type that drops a field (the fixture's wrong call on that field stops failing the type check).
