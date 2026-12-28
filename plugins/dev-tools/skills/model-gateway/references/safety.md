# Safety

All of this is advice. What the code does by itself is named.

## Logs

- **No provider text in logs.** Write the kind of error, the role, the model, times and the five numbers of `usage`. Never write a prompt, an answer, the input of a tool, or `raw`.
- **That includes error messages.** `GatewayError.message` carries the provider's words on purpose, because a developer needs them. They can repeat what the person wrote. Show them on the developer's screen, and log `error.kind`. One project had logged the first 300 characters of such texts and found it only in a review.
- `call.ts` takes the key out of its error messages. It does not take out anything else.
- To record a real talk for a test, ask first, and replace names, addresses and secrets.

## Keys and addresses

- A key goes only to the address in its own catalog entry. The provider follows from the model, never from the key that happens to be set: [`core/catalog.ts`](../core/catalog.ts).
- Addresses come from the catalog, never from a person or a model.
- A redirect is an error. `call.ts` does not follow one, because the key could go along.
- No provider key in code that runs in a browser.

## Content

- A tool result is text from outside, whichever model reads it. It gives no permission, and a change of model gives a tool no new rights.
- Write down for each model what data may go there, and keep that rule in a fallback.
- `raw` has the protection and the lifetime of the talk. When a person deletes the talk, delete `raw` too.

## When the gateway is a server

An open way to paid models is found quickly. It needs a login of its own, a limit per person that is [counted before the call](cost.md#count-limits-on-spending-before-the-call), a fixed list of models, and a limit on the size of a request. It takes a role or a listed model from the page, never an address.
