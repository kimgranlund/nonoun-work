# Test a headline with three readers

Find out whether a title says what it is about. The casing and the banned phrases are a job for [check](check.md).

1. Before anyone reads it, write down the subject and the point the title must carry.
2. Give the title alone to three people, one at a time, without the image, the lead or your reasons.
3. Ask: "What do you expect this to be about?" and "What would you expect to get from it?" Write down their words.
4. Judge the words. Did they give the subject? Did they give the point? A faithful paraphrase counts.
5. **The title passes when at least two of the three describe both the subject and the point correctly.**

Judge what they say it is about, not how clear they say it is. People can call a title "partly clear" and describe it
well, or call it clear and describe another piece. When the third reader names a different product, audience or result,
write that down: it shows where the title can be misread.

A model's reading is an editorial check. It can find an unclear title early. It never counts as a reader.

```json
{
  "title": "Why bed three stayed dry",
  "subject": "a flower bed that got no water",
  "point": "the watering plan was out of date",
  "readings": [
    { "reader": "A", "kind": "person", "said": "A bed that was never watered, and why", "subject": true, "point": false },
    { "reader": "draft check", "kind": "model", "said": "A watering fault", "subject": true, "point": false }
  ]
}
```

`node scripts/author.mjs headline readings.json` counts it and exits 0 only for a pass. Fewer than three people is
`pending`, whatever a model said. Rewrite a title that fails, and test the new one with three other people. Do not add a
fourth reader to the old one.
