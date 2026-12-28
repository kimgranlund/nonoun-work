# Transcript

What one provider hands you, no other provider can read: hidden reasoning, signatures, ids of calls. This is where gateways lose things. Code: [`core/transcript.ts`](../core/transcript.ts), tests: [`tests/transcript.test.ts`](../tests/transcript.test.ts).

What the providers demand stands on their pages: [OpenAI](openai-responses.md), [Anthropic](anthropic-messages.md), [Google](google-interactions.md). The rest here is advice, with the project behind it where there was one.

## Two forms of every answer

| Form | Goes to | Holds |
|---|---|---|
| exact, `raw` | the same adapter, model and account that wrote it | everything, byte for byte |
| neutral, `parts` | everybody else | text, tool calls and results. No reasoning |

The core never writes a reasoning summary into the neutral form. As plain text it would look like something the assistant said.

**With one provider** you can leave the neutral form out. Keep the messages in the provider's own format and never edit one after it was sent. All other rules on this page still hold.

## A changed prompt or tool list has the effect of a changed model

Signed reasoning belongs to everything that stood before it. So it also breaks, with the same model, when you

- deploy a new prompt while a talk is open, or put the date or a mode into the prompt
- add, remove, reword or reorder a tool, also when a tool server connects late
- shorten the history, write a summary over it, or take an old picture out

Then drop the reasoning of **all** kept answers ahead of the change, not single blocks. One project dropped the oldest messages of long chats and kept the reasoning of the rest: 72 of 132 calls were refused once and sent again. Nobody saw an error, the chats were only slower.

`prepare` does this. Each answer keeps `before`, a short sum of what stood ahead of it, and `reasoningLeftOut` says how many answers lost their reasoning. If the provider still refuses the history, the error kind is `history_changed`, and the second try goes out with `withoutReasoning: true`.

Better is not to change anything:

- A talk keeps the prompt and the tools it began with. A new prompt is for new talks.
- What changes, such as the date, goes into the newest user message.
- Build the tool list in the same order every time.
- Shorten a tool result or a picture before you send it for the first time, not later.
- To shorten a talk, make a new one: `new Transcript(transcript.turns.slice(4))`, cut at a user turn.

## When to change the model

**Between two user turns.** The catalog can list several models for a role, but give the whole list to `withRetry` only for the first request of a user turn. For the later requests of the same tool loop, give it the one model that answered first. [`kit/ours.ts`](../kit/ours.ts) always passes one.

When a provider fails in the middle of a loop:

1. Try again there. The tools do not run again, because their results are in the transcript.
2. If it stays down, make a new transcript that ends before this user turn. Put the person's words and the results so far, as text, into one user message, and let the other model start with that.
3. Never run a tool a second time to rebuild its result. See [what a failed turn already changed](errors.md#what-a-failed-turn-already-changed).

**The cheapest way to mix models is a sub-agent with its own transcript.** It gets a task as text and gives a result as text. Nothing has to be converted.

## How long to keep the exact answer

Inside a tool loop it must go back. Across user turns it is your choice:

| Choice | Price |
|---|---|
| send it back for the whole talk | more input, and the rules above on changes |
| keep only the text of finished turns | the next turn knows neither the earlier tool calls nor their results, and the provider's cache of that part is lost |

Two of the first four projects we asked do the first, two the second. Neither side has measured what the model loses.

## State stays with you

The adapters send `store: false` where the provider has it. Otherwise the talk cannot move to another provider, and a copy stays there. Save `raw` as the text it is: reading and writing it as JSON can change its bytes. Protect it like the talk itself, because it can hold private text.

## Where the core does less than a provider allows

[Anthropic](anthropic-messages.md#when-reasoning-is-lost) and [Google](google-interactions.md#when-reasoning-is-lost) both ask you to keep sending old reasoning after a change between **their own** models, and handle themselves what the new model cannot use. [OpenAI](openai-responses.md#when-reasoning-is-lost) keeps some within a model family. The core compares the exact model name, so it leaves this reasoning out. The new model then works without it. What that costs in quality, and whether a provider objects, nobody has tried: [the list](not-tried.md).
