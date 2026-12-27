# Errors, retry and fallback

Code: [`core/errors.ts`](../core/errors.ts) has the list of kinds and what follows each one, [`core/retry.ts`](../core/retry.ts) carries it out. Every adapter turns the codes of its provider into these kinds. All rules here are advice.

## Rules

- **The rest of the app sees only the kinds.** When it needs to know a provider's code, the list lacks a kind.
- **One place tries again.** Switch off the retries of an SDK, a queue or a proxy. Two layers with three tries each make nine calls.
- **Wait as long as the provider says**, and give the whole call a deadline and a number of tries.
- **After `commit` nothing starts again.** Call it before the first output is shown and before a tool runs.
- **More room is your part.** `bad_output` and `cut_tool_call` get one more try, and it helps only when that request has a larger `maxOutput`. `last` tells you why the try before failed.
- **`network` and `timeout` may have cost money.** The provider may have done the work.
- **A batch needs a limit on failures.** In one project a dead key failed 151 of 154 calls, and the evaluation passed with a score of 0. Stop at the first `auth`, and when more than a few percent fail.
- **Tell the person what they can do**, by kind: wait, shorten, check the key, ask again. The provider's words are for the developer and stay out of the logs: [safety](safety.md#logs).

## Fallback

- Another model answers only for the kinds that say so. `quota` and `refusal` stop, unless the project writes them into `allowOther`.
- Every model of a role must fit the same settings (the catalog checks that), and also the same rule on where data may go and the same budget (nothing checks that). If no model fits, fail. That is better than sending private text to a place nobody chose.
- Show which model really answered: `model` in the reply. A fallback nobody sees looks like a drop in quality.
- Change only at the start of a user turn: [when to change the model](transcript.md#when-to-change-the-model).
- Some projects need no fallback at all. Then give each role one model.

## What a failed turn already changed

A turn with tools can fail after three of five calls. The files are written and the mail is sent, whatever the error says. Decide this before you decide which errors to retry:

1. **Append each result to the transcript as soon as its tool is done**, one `append` for each. Then a second try goes on from there, and no tool runs twice. A tool that throws becomes a result with `isError`, not a failed turn.
   `kit/ours.ts` is shorter than that: it waits for all tools and appends the results together, in the order of the calls. No tool can take the result of another one away: one that throws, or that still runs when the talk is stopped through `signal`, gets a result with `isError` that says "it may have changed something". It holds the results in memory until the last tool ends, so if the whole program can end in between, append and save each one at once.
2. **Keep the failed turn in the history**, with a short note of what was changed. Otherwise the next request does not know its own edits. A call that never ran gets the result "This call was not run." from `prepare`.
3. **Tell the person**: "Stopped after 3 changes", with the list and, where possible, one way to undo them.
4. **A repair round counts as a new request.** When your check rejects an answer and you ask again with the tools still there, a tool can run a second time. Take away the tools that write, or give each write a key so that the second one does nothing.
5. **Your own limit is a failure like any other.** When the turn stops at the most calls you allow, points 2 and 3 hold too.

The kit has one check near this: "a tool runs once, also after a retry". There the request after a finished tool fails. It has no check for a tool that throws or for a stopped talk: [rule R7 of the audit](audit.md#trying-again) says how to try the first, and `tests/kit.test.ts` tries both on `kit/ours.ts`. Points 2 to 5 need tests in your project, because only your tools know what they change.
