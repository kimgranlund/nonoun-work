# Propose a voice

Turn an interview and approved writing into a first manifest. The person decides; you write down and mark.

## Before the interview

Ask for writing the person has approved, with where each piece came from: five to ten texts, over the surfaces they use.
Approved means that they would publish it again. Drafts, competitors' texts and texts you wrote do not count. With none,
interview anyway, and record that the voice has no approved examples yet.

## The interview

Ask one question at a time. Number the answers. Skip what the writing shows, but mark those choices as inferred.
Ask for a sentence they would publish and one they would reject, and why.

1. Who writes, and who reads? A person or a product?
2. Which surfaces do you write: article, title, bio, interface, instructions, others? How should each one sound?
3. Show me a sentence you are proud of. What would spoil it?
4. Which words do you never want to see, and what do you write instead?
5. What do you do in a story that others do not?
6. Which things have one fixed name? Which other names do people use for them by mistake?
7. Do you use contractions? Title Case or Sentence case? Is it the same on every surface?
8. How far may a headline go: plain, descriptive, vivid or evocative? Show me one that goes too far.

## Write the answers down

Outside the JSON, note each [manifest](manifest.md) choice and its answer number or sample. In `answers.json`, give `name`, `who`,
`surfaces` with a tone for each, and `headline` if you have a `title` surface. Ask for missing details. Omit unknown
choices. Add a rule card only when you have both examples, the reasons and a `source`. Never invent examples, sources or approvals.

List only stated choices under `heard`. Use `surfaces.article` for its tone, `casing.title`, `contractions.article`,
`headline`, `rules.<id>`, `terms.<write>` or `banned.<phrase>`. Each needs its own entry, even when a card names a ban.

For example, Pip writes articles (answers 1 and 2), likes "Rye comes out at noon." (4) and bans "premium rye" (5).
Leading with the baking time is a guess. Save this as `answers.json` to try it. See `examples/pellwick/answers.json` for cards.

```json
{
  "name": "Pip", "who": "person",
  "surfaces": {"article": {"tone": "Give the baking time in the first sentence."}},
  "banned": [{"phrase": "premium rye", "surfaces": ["article"]}],
  "heard": ["banned.premium rye"],
  "inferred": [{"field": "surfaces.article", "because": "Answer 4 gives the time in one sentence."}]
}
```

```sh
node scripts/author.mjs propose answers.json --out voice.manifest.json
```

A proposal never overwrites a file. For a second proposal, change the output name and compare before editing the manifest.
The script marks every choice outside `heard` as `inferred`. Supply the evidence in `because` as above or it gives a generic
reason. It can also infer casing from short lines or contractions from English usage with at least three agreeing
approved texts on one surface. Review these choices too.

## Confirm

1. Show the person the lines under `inferred`, one at a time, each with its reason and the texts behind it.
2. Delete a line when they agree. If they disagree, get a correction or remove the choice, then delete its line.
3. Run `node scripts/author.mjs test`, then [generate the guide](maintain.md#generate-the-style-guide).

A manifest with lines left under `inferred` can be used. Check the guide for all open choices before [checking a draft](check.md).
