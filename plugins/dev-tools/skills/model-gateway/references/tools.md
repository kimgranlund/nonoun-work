# Tools and their schemas

Code: [`core/schema.ts`](../core/schema.ts), tests: [`tests/schema.test.ts`](../tests/schema.test.ts). Write each tool once, with the full schema. `prepareSchema` makes the smaller one for the provider and keeps the full one for `check`. The rules here are advice from projects that answered us. What a provider does stands on its page: [OpenAI](openai-responses.md), [Anthropic](anthropic-messages.md), [Google](google-interactions.md).

- **Check every argument yourself**, also in strict mode. Three projects saw a model send an object as a JSON text. `check` says so in words the model can use.
- **A problem goes back to the model** as a result with `isError`, and the tool does not run. Limit the number of rounds.
- When a model fails at the same input again and again, change the tool. One project had asked for strings of a fixed length, and better messages did not help. A form that needs no counting worked at once.
- Keep tool names to letters, digits and `_`. This fits every limit we found on the provider pages.
- Send the tools in the same order each time: [why](transcript.md#a-changed-prompt-or-tool-list-has-the-effect-of-a-changed-model).
- A provider's own tools, such as its web search, do not move to another provider. Offer a tool of your own instead, or treat them as an ability of one model. The adapters here do not know them.
- Schemas from a tool server (MCP) need the same step. `prepareSchema` refuses what it cannot carry over, with the path.

## What the schemas may contain

The types `string`, `number`, `integer`, `boolean`, `array`, `object` and `null`, a type together with `null`, `enum` for texts and numbers, `anyOf` below the root, `description`, and these limits: `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `minLength`, `maxLength`, `pattern`, `minItems`, `maxItems`. `title` and `$schema` are taken out. Everything else is an error with its path, for example `$ref`, `oneOf` or `format`: write references out, and use `anyOf` or a `pattern`. An object takes no keys beyond its `properties`.

`removed` lists what the sent schema lacks. The limits stand in its descriptions, so the model still reads them.

Whether all three providers accept the result was never tried: [the list](not-tried.md).
