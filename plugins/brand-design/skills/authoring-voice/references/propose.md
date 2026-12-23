# Propose a voice

Turn an interview and approved writing into a first manifest. The person decides; you write down and mark.

## Before the interview

Ask for writing the person has approved, with where each piece came from: five to ten texts, over the surfaces they use.
Approved means that they would publish it again. Drafts, competitors' texts and texts you wrote do not count. With none,
interview anyway, and record that the voice has no approved examples yet.

## The interview

Ask one question at a time, and leave out any that the approved writing answers. Ask for a sentence, not an adjective:
"friendly" fits every voice, and a sentence they would never publish fits one.

1. Who writes, and who reads? A person or a product?
2. Which surfaces do you write: article, title, bio, interface, instructions, others? How should each one sound?
3. Show me a sentence you are proud of. What would spoil it?
4. Which words do you never want to see, and what do you write instead?
5. What do you do in a story that others do not?
6. Which things have one fixed name? Which other names do people use for them by mistake?
7. Do you use contractions? Title Case or Sentence case? Is it the same on every surface?
8. How far may a headline go: plain, descriptive, vivid or evocative? Show me one that goes too far.

## Write the answers down

Make an `answers.json`. It has the fields of the [manifest](manifest.md), and one more, `heard`: the names of the choices
the person stated, such as `"rules.no-hype"` or `"casing.title"`. `examples/pellwick/answers.json` is a whole one.

- Turn each answer into a rule card with a Do and a Don't in the words of the person's own field.
- Give each card a `source`: the question it answers, or the text it was drawn from.
- Leave out what you do not know. Never invent an example, a source or an approval.
- A rule you worked out from the writing is allowed. Do not list it under `heard`.

```sh
node scripts/author.mjs propose answers.json --out voice.manifest.json
```

The command refuses missing fields by name: ask for them. It works out casing and contractions from three or more
approved texts that agree, and lists what they do not settle. Every choice that is not under `heard` gets a line under
`inferred`, with the reason.

## Confirm

1. Show the person the lines under `inferred`, one at a time, each with its reason and the texts behind it.
2. Delete a line when they agree. Change or remove the choice when they do not.
3. Run `node scripts/author.mjs test`, then [generate the guide](maintain.md#generate-the-style-guide).

A manifest with lines left under `inferred` can be used. The guide and the checker say which choices are not confirmed.
