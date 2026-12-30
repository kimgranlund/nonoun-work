# Tools and their schemas

Code: [`core/schema.ts`](../core/schema.ts), tests: [`tests/schema.test.ts`](../tests/schema.test.ts). Write each tool once, with the full schema. `prepareSchema` makes the smaller one for the provider and keeps the full one for `check`. The rules here are advice from projects that answered us. What a provider does stands on its page: [OpenAI](openai-responses.md), [Anthropic](anthropic-messages.md), [Google](google-interactions.md).

- **Check every argument yourself**, also in strict mode. Three projects saw a model send an object as a JSON text. `check` says so in words the model can use.
- **A problem goes back to the model** as a result with `isError`, and the tool does not run. Limit the number of rounds.
- When a model fails at the same input again and again, change the tool. One project had asked for strings of a fixed length, and better messages did not help. A form that needs no counting worked at once.
- Keep tool names to letters, digits and `_`. This fits every limit we found on the provider pages.
- Send the tools in the same order each time: [why](transcript.md#a-changed-prompt-or-tool-list-has-the-effect-of-a-changed-model).
- A provider's own tools, such as its web search, do not move to another provider. Offer a tool of your own instead, or treat them as an ability of one model. The adapters here do not know them.
- Schemas from a tool server (MCP) need the same step. `prepareSchema` refuses what it cannot carry over, with the path.

## Long tool lists

Start with fewer tools. Choose a small set for the job before the conversation starts and keep its order. Loading tools on demand is an ability of one model in the catalog. The core never assumes it. The adapters here send plain lists only.

| Provider and source for the row | What to send | If you run the search | What happens to the cached prefix |
|---|---|---|---|
| [Anthropic Messages, tool search](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool), read 2026-12-30 | On Claude 4.5 and later, include a tool search tool (regex or BM25). Keep it visible. Send every tool definition every time, with `defer_loading: true` on tools to load later | Return `tool_reference` blocks inside your search tool's `tool_result`. Each name must be in the request | Deferred definitions stay out of the system prompt prefix. The API expands discovered references in the conversation, leaving the prefix intact |
| [OpenAI Responses, tool search](https://developers.openai.com/api/docs/guides/tools-tool-search), read 2026-12-30 | On `gpt-5.4` and later, add `{"type":"tool_search"}`. Put `defer_loading: true` on functions, including those inside a namespace. Leave it off the namespace itself | Set `execution: "client"`, give the search arguments a schema and answer each `tool_search_call` with a `tool_search_output` bearing the same `call_id` | Both hosted and client search load tools at the end of the context, so earlier content can stay cached |

If you implement search in your adapter, declare an ability such as `toolSearch: [true]` only on models that support it. Require `toolSearch: true` in the role settings so `openCatalog` checks every fallback too. For one call use `checkSettings` before building the request. If a model lacks the ability, stop with the named error or omit the setting and send the entire plain list. Never silently drop tools to make the request fit. See [the adapter test](../tests/adapters.test.ts).

## What the schemas may contain

The types `string`, `number`, `integer`, `boolean`, `array`, `object` and `null`, a type together with `null`, `enum` for texts and numbers, `anyOf` below the root, `description`, and these limits: `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `minLength`, `maxLength`, `pattern`, `minItems`, `maxItems`. `title` and `$schema` are taken out. Everything else is an error with its path, apart from the local references below. For example, use `anyOf` or a `pattern` where appropriate instead of `oneOf` or `format`. An object takes no keys beyond its `properties`.

`removed` lists what the sent schema lacks. The limits stand in its descriptions, so the model still reads them.

Whether all three providers accept the result was never tried: [the list](not-tried.md).

## Reuse part of a schema

Put a definition in the root `$defs`, then use `$ref` wherever you need it. For example, both names below must have at least two characters. Only the second has an upper limit.

```json
{
  "type": "object",
  "$defs": { "city": { "type": "string", "minLength": 2 } },
  "properties": {
    "from": { "$ref": "#/$defs/city" },
    "to": { "$ref": "#/$defs/city", "description": "Destination", "maxLength": 40 }
  },
  "required": ["from", "to"]
}
```

`prepareSchema` writes out each use before reducing the schema. This keeps the provider format independent of reference support and gives the local check the same expanded rules. Look for removed limits at each use. A local description or label takes precedence. Other keys can add constraints, but repeating a constraint key is an error because overwriting it could weaken the rule.

Only `#/$defs/name` works, with one or more ASCII letters, digits, underscores, dots or hyphens in the name. A definition may itself use another definition. External, missing and cyclic references fail with a path. To bound expansion the core allows up to 128 references in a chain and visits at most 10,000 schema nodes inside references. Check the resulting size against the provider's own limits.
