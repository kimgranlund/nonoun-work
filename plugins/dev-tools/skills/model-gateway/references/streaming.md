# Streaming

Code: [`core/events.ts`](../core/events.ts) reads the events, the adapters name the ending, [`call.ts`](../call.ts) watches the line. Provider facts stand on the provider pages. The rest is advice.

## Every way a stream can end

"The stream ended" and "the answer is finished" are two things. **Only the first row means finished.** Everything else is a failure with a name from [`core/errors.ts`](../core/errors.ts), also when text was already on the screen.

| The stream ends with | Kind | Finished |
|---|---|---|
| **the final event, with a good word for the end, no open call and something in the answer** | none, `callProvider` returns the answer | **yes** |
| nothing: it just stops | `interrupted` | no |
| nothing, and a tool call was open | `cut_tool_call` | no |
| the final event, stopped at the token limit or the size of the context | `bad_output`, or `cut_tool_call` when a call is in it | no |
| the final event, and the model declined or a filter stopped it | `refusal` | no |
| the final event with a word the adapter does not know | `bad_output`, or `cut_tool_call` when a call is in it | no |
| the final event with a good word, but a call was never closed, or the word does not fit a call | `cut_tool_call` | no |
| the final event, and the answer is empty or only reasoning | `bad_output` | no |
| a final event that says failed | by its code, `bad_output` without a known one | no |
| an error event, after a status of 200 | by its code, `bad_output` without a known one | no |
| the final event, and the input of a call is not JSON | `bad_tool_input` | no |
| an event that is not JSON or does not fit the format | `bad_output` | no |
| silence for longer than `silenceMs` | `timeout` | no |
| a lost connection | `network` | no |
| the deadline of `withRetry` | `own_limit` | no |
| your own stop, for example the person pressed it | the reason you gave to the signal | no |

A finished **answer** with tool calls is not a finished **turn**: run the calls, send the results, and go on. Say "done" to the person only after an answer without calls.

Each provider has its own final event and its own words for the end. They stand on the provider pages.

## Rules

- Text on the screen is provisional until the first row holds. When another row comes, keep the text and mark it as not complete.
- Never run a tool from an answer that is not finished, and do not store that answer. One project turned cut arguments into an empty object, and the call went out.
- Read the arguments of a call as JSON once, when the call is complete. A partial reading is for the display only.
- An unknown event is a warning, not an error. Providers add new ones.
- Do not collect the answer on the way. A proxy that waits for the end takes away the reason to stream.
- A stop by the person must reach the provider. One project learned that closing the page did not end the paid call until a setting of its host was changed. Test this where the code really runs.
- Your own reader of events needs the cases in [`tests/events.test.ts`](../tests/events.test.ts): a cut at every byte, three kinds of line ends, several `data:` lines, comments.

## When the service disappears after the page looked ready

A page asks its server once, shows "ready" with the name of a model, and then the server goes away. One project saw exactly this: the label stayed, and the person's question ended in a network error. Here "service" is your own server, or whatever the page talks to.

1. **The old "ready" goes.** A failed send or a failed check removes the label and the model name at once. Ask for the status again when the page gets the focus or the network back, also when a status is already there. That question only reads, so it may repeat by itself.
2. **The unsent text stays** in the input field, and everything that works without the service goes on working.
3. **Nothing is sent again without the person.** After a lost connection nobody knows whether the message arrived. Show that, and let the person press send.
4. **No paid fallback starts by itself.** Not another provider, and not the paid service in place of a recorded demo.
5. **"Not reachable" and "key missing" are two messages**, because a person has to do two different things.

`withRetry` does try again after `network`: twice with the same model, then with the next one of the role. That is meant for the way from your server to the provider. Where rules 3 and 4 have to hold, call it with `tries: 1`. One model in the role alone stops the fallback, but not the second try.

The core has no page, so no test here covers this. Write this one in your project. [`kit/fake-server.ts`](../kit/fake-server.ts) is a start for the service, but it takes a new free port each time: give it a fixed one, so that the page finds it again.

1. Start the fake service, load the page, and wait for "ready".
2. Close the service. Type a text and send it. The label is gone, the text is still there, and the rest of the page works.
3. Start the service again without a key and give the page the focus. The new status shows, and the service has seen no message.
4. Start it with a recorded answer and press send. The service has seen exactly one message.
5. Do it once more with a service that is already gone when the page loads.
