# Setup

Code: [`core/catalog.ts`](../core/catalog.ts) and [`kit/doctor.ts`](../kit/doctor.ts). All rules here are advice.

## The catalog

- **The code asks for a role** such as `main` or `fast`. Only the catalog names models.
- **It holds rules, not only yes and no.** Abilities depend on each other: thinking can be switched off only up to some effort, or a forced tool works only without thinking. `rules` says that, and `openCatalog` refuses a wrong pair at start.
- **It holds the name of the key variable, never the key.**
- **No entry without a user.** Rows that nobody uses go wrong unseen. In three projects the name of a retired model stayed on, as a default or in saved settings.
- **Do not fill it from the model list of a provider alone.** Use the list to notice that a model is gone. What it says about abilities differs by provider.
- **A saved choice can name a retired model.** Decide what happens then, for example the listed model of the same family, and say it to the person. A replay of an old talk shows the model that was recorded, not today's default.
- **Keep prompts per model family small**: one shared text and short additions.

## Module or server

Start as a module inside the app. A server of its own pays off when several apps share keys, limits or logs, or when a page must not hold a key. It adds one more place that can fail and that sees all prompts.

## One builder for client and proxy

When a page and its proxy each build requests, the two drift apart. One project found two names for the same limit, and a proxy that dropped settings without a word.

- **Only one side builds requests for a provider, with one set of adapters.** The page sends a role, the messages and the settings. The server builds the rest.
- If both must build, both import the same files.
- A plain proxy keeps the whole path. In one project the proxy replaced the path. Only the calls to Google broke, because its older API has the model in the path ([example](https://aistudio.google.com/docs/caching)), and the other providers hid the mistake. The kit checks it: "the path of a proxy stays".

## Compare what is live with what is in the repository

A page and its server are often deployed apart, so a new page can run with an old prompt. Tests do not see this.

1. The server answers a free request with a short hash of the prompt, the tool list and the catalog it really uses. No prompt text and no key.
2. The release computes the same hash from the repository and compares. It is red until both are the same.
3. The same answer says whether the service is reachable and whether a key is there. The page uses it for its label: [when the service disappears](streaming.md#when-the-service-disappears-after-the-page-looked-ready).

The core has no such request, because it has no server.

## A new default model

**A new default model is accepted on the project's own recorded tasks, not on the format alone.** A new model can pass every check of the kit and still behave differently. In one project the new version made small edits where the old one had always asked first, and no format test showed it.

1. Collect 20 or more real tasks, also vague ones and ones that went wrong. Replace private content.
2. Record for each what was right in the end: the finished document, the state after the tools, a question to the person. Not the exact words.
3. Run the old and the new model on the same tasks, with the tools on test data. This costs money, so ask first and name the sum.
4. Look at every task where the two differ. Fix the prompt or the tool if that is the cause, and run again.
5. Run more than once before you call one better. That project had 109 and 106 of 111 right, each in a single run, and that decides nothing.
6. A person accepts the model. Keep the runs, with the day and the name of the model.

The same holds for a second provider, a new effort level and a fallback model. A fallback that nobody tried on the tasks is a default model nobody accepted.

## Check the real setup with the doctor

A key that is set can still be wrong. In two projects the status page counted every key as good that was not empty. Put the catalog, the hosts that may get data and keys, and the prices you read yourself into a file:

```json
{
  "catalog": {
    "models": { "big-1": { "adapter": "anthropic-messages", "address": "https://red.example", "keyVar": "RED_KEY", "abilities": { "thinking": ["low"] } } },
    "roles": { "main": { "models": ["big-1"], "settings": { "thinking": "low" } } }
  },
  "allowedHosts": ["red.example"],
  "prices": { "readOn": "2026-12-27", "models": { "big-1": { "input": 4, "output": 20 } } }
}
```

`node kit/doctor.ts setup.json` checks keys and addresses, says what a live run costs at most, and calls nobody. With `--live` it asks the provider for each model and makes three small paid calls: a text, a tool call and a schema. Ask the user before you add `--live`. It lists what it did not check.
