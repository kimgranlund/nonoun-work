# Alternatives

Looked at on **2026-12-27**, on the linked pages. None was run, and this is no ranking. Read the page again before you choose. "Choose it when" is advice.

| | What its page says it is | Choose it when |
|---|---|---|
| The official SDK of one provider | a typed client of the provider. Anthropic's tries a failed request [twice more by itself](https://platform.claude.com/docs/en/api/errors) | you have one provider, or want new features on the first day |
| [AI SDK](https://ai-sdk.dev/providers/community-providers/custom-providers) | a TypeScript library with a published format for adapters, `LanguageModelV4`. It reports settings that are not supported as warnings | a TypeScript web app may have packages and also wants help with its interface |
| [LiteLLM](https://docs.litellm.ai/) | a Python library and a server, for more than 100 providers, with keys, budgets and costs. An unsupported setting [raises an error](https://docs.litellm.ai/docs/completion/drop_params) by default | many teams or many providers share one gateway |
| [Portkey gateway](https://github.com/Portkey-AI/gateway) | an open source server (MIT) with retries, fallbacks and routing rules. A version 2.0 was announced as a pre-release | you want to run a server with rules and write little code |
| [OpenRouter](https://openrouter.ai/docs/guides/routing/provider-selection) | a hosted service in front of many providers. A setting that a provider does not know is ignored unless you set `require_parameters` | you want to try many models quickly, and your data may go through one more company |
| [pi-ai](https://github.com/earendil-works/pi/tree/main/packages/ai) | a TypeScript library for agents (MIT) that can change the model inside one talk. It drops the thinking of another model, as the core here does | closest to this design, and a package is allowed. Worth reading before you write your own |
| [Open Responses](https://www.openresponses.org) | an open specification, based on OpenAI's Responses API | your own server needs an interface that others know |
| [Pydantic AI](https://pydantic.dev/docs/ai/models/overview/), [LangChain](https://docs.langchain.com/oss/python/langchain/models), [Google ADK](https://adk.dev/agents/models/), [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/models/) | frameworks for agents that bring their own layer for models | you want the framework anyway |

**Questions to any of them**, before you decide:

- What happens to reasoning and signatures inside a tool loop, and when the model changes?
- Is a setting that a model does not know an error, a warning or nothing?
- Who tries again, how often, and can it be switched off? Pydantic AI, for example, advises to switch off the retries of the SDK below its own fallback.
- Does the answer name the model that really wrote it?
- Which texts does it log or keep, and where?

[The kit](audit.md) is made to run against another gateway through one small file. Nobody has [tried it](not-tried.md) with one of these yet.

**Your own core stops paying off** at about ten providers, or when nobody has the time to read the pages again every few weeks.
