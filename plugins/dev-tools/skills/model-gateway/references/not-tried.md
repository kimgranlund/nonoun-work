# What was never tried live

As of 2026-12-30. No provider was called and no key was used while this skill was made. The tests prove that the code does what its author read. They do not prove that a provider accepts it. Strike a line out in your copy when you have tried it, with the day and the model.

**Requests and answers**

- Every adapter, with every model. The recorded answers in `kit/recorded/` are written from the documentation.
- The smaller schemas: whether all three providers accept them in strict mode, also large ones.
- Schemas expanded from local `$defs`, especially when many tools reuse a large definition.
- Tool search and its effect on caching at Anthropic and OpenAI. The adapters send plain lists only.
- Images. The adapters build them, and only tests have seen them.
- Limits under load: 429, 529 and the waits come from a fake server.
- The words by which the Anthropic adapter knows that old reasoning was refused.

**A change of provider**

- Whether a provider really accepts a transcript that another one began. The kit checks its form only.
- What Google does with a history that another provider wrote. Its pages do not say.
- What it costs in quality that the core leaves out reasoning after a change between two models of the same provider. Anthropic and Google ask to keep sending it.
- How well a prompt survives the change. Only your own tasks show that: [a new default model](setup.md#a-new-default-model).

**Cost**

- Reservations against a shared spending counter under real load or during an outage. The tests use one process and simulated calls.
- Whether the five numbers match a bill, and whether the cache is hit as planned.
- The second cache mark at Anthropic, for short talks with one long prompt. The adapter does not set it.
- Cache writes at Google after 2027-01-12.

**Around it**

- `kit/doctor.ts --live`. Its tests use fake servers.
- The types of `adapters/`, `call.ts` and `kit/` with the TypeScript compiler. Node only strips them. The core was compiled once, with 5.9.
- The core in a browser or an edge function.
- The advice for a service that disappears. No code here covers it.
- The kit with one of the [alternatives](alternatives.md). It ran against our own code and the example gateway only.
- Amazon Bedrock, Google's Vertex AI, `generateContent`, servers with OpenAI's chat format and local models. There is no adapter for them.

No project that runs two providers live has told us how it went. `node kit/doctor.ts setup.json --live` is the first step to shorten this list. Ask the user first, because it costs money.
