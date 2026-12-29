# The short way: in the chat

For up to about 15 values a page costs the reader more than it saves. Ask in the chat, and keep the same record. Above
that, or when a value has to be seen in its place, build the page.

1. Write the same spec as for a page (`worksheet.json`): the project exports it, or you write it for these few values.
   Take the values and sources from the project's own list or check where it has one.
   Check it: `node <skill>/scripts/build.mjs <worksheet.json> <page.html>` lists what is wrong. The page it writes is
   there if the reader wants it.
2. Ask in rounds of at most four values. For each one give the label, the value, and its source ("Contract, page 2"); for an
   assumption the sentence, how sure you are, where the product shows it, and the alternatives. Use the host's question
   tool where it has one. No answer is chosen in advance or called recommended, and "don't know yet" is an answer.
   For assumptions the hard ones to undo come first ([assumptions](assumptions.md)).
3. After each round say in one line how many are left.
4. Write all the answers into one `answers.json`, in the form the page copies, also when they took four rounds of
   questions: the worksheet's `round` stays the same. Use the reader's own words. A value they did not answer has no
   entry. `next` is what they asked for, else `null`; `capturedAt` is the time of the last answer.
5. Add the marks a page would have added, and save the result as the record:

   ```
   node <skill>/scripts/reconcile.mjs --record <worksheet.json> <answers.json> > <feedback.round-1.json>
   ```

   It adds each field's revision and the fingerprint. It refuses a record that has them already, so never use it on a
   paste from a page.
6. From here it is the same as a paste: show the table, ask for a yes, then write
   ([Reading the feedback](../SKILL.md#reading-the-feedback)).

The answers to one fact with a source and three assumptions, before step 5:

```json
{ "skill": "fill-worksheet", "schema": 1, "worksheet": "shop-short", "round": 1,
  "entries": [
    { "record": "shop", "field": "opened", "decision": "approve", "value": "2021", "from": "register", "refs": [], "breaks": [], "note": "" },
    { "record": "shop", "field": "guest-orders", "decision": "confirmed from a guess", "value": "A guest can order without an account.", "from": "says", "refs": [], "breaks": [], "note": "" },
    { "record": "shop", "field": "returns", "decision": "changed", "value": "Returns are free for 30 days.", "from": null, "refs": [], "breaks": [], "note": "" },
    { "record": "shop", "field": "newsletter", "decision": "wrong question", "value": null, "from": null, "refs": [], "breaks": [], "note": "", "reason": "We send no newsletter." }
  ],
  "overall": { "next": "apply", "note": "" },
  "capturedAt": "2026-12-28T10:00:00.000Z" }
```

| `decision` | `value` | `from` |
|---|---|---|
| `approve` | the candidate's exact value | its id |
| `edit` | their text, started from a candidate | its id |
| `own` | their text | `null` |
| `unknown`, `drop` | `null` | `null` |
| `confirmed from a guess` | the exact sentence in `says` | `says` |
| `changed` | the alternative, or their text | its id, or `null` |
| `wrong question`, with a `reason` | `null` | `null` |

The rules of a field are not checked in the chat as they are on a page: read each answer against them yourself and list
the ids it breaks in `breaks`. Say in the reply that no page checked them.
