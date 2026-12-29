# Assumptions: is this right?

Agents decide many things nobody asked for: a limit, a default, an order, a word on a button. The tests pass, because
the tests hold the same assumption. An `assumption` field shows the person one of them as a plain sentence and asks
whether the product should be so.

## Collect them

1. Start with the project's own list or check, if it has one: decision records, open questions, `TODO` and "for now"
   comments. Take over its ids and its words.
2. Then read what agents wrote: plans, reports, commit messages, and the code and texts they changed. Ask of each
   default, limit, order, name, empty state, permission and rule: who decided this? No name and no source: it is an
   assumption. No script finds these.
3. Leave out what a source settles (that is a `fact` field or no question) and what the person cannot see or feel.
4. Write each as one sentence about the product as it is, in the reader's words: "A guest can order without an account."
   Not "Should guests be able to order?", and no code names. One assumption per sentence.
5. Name where the product shows it (`source`), how `sure` you are that the person wants it so (`low`, `medium`,
   `high`), and one or more likely `alternatives`, each a sentence of the same kind.

## Put them in order

First what is hard to undo: stored data, prices, public addresses, what was sent or promised to people. Then what many
people see. Last what is cheap to change and seen by few. Within each of these, the least sure first. The page keeps the
order of the spec, so order `records` and their `fields` this way. When there are very many, ask the first part and say
how many are left out.

```json
{ "schema": 1, "worksheet": "shop-assumptions", "title": "Is this right?", "round": 1,
  "records": [ { "id": "orders", "label": "Orders", "flags": false, "fields": [
    { "id": "guest-orders", "label": "Ordering without an account", "kind": "assumption",
      "says": "A guest can order without an account.", "sure": "low", "source": "Checkout, first step",
      "alternatives": [ { "id": "account", "value": "Everyone makes an account before ordering." },
                        { "id": "after", "value": "A guest can order, and is asked for an account after." } ] } ] } ] }
```

Nothing is chosen in advance. Do not mark an answer as recommended, on the page or in the chat: people take the
recommended one, and then you learn nothing.

## Read the answers

Without a reason, “Wrong question” stays open. The notice beside Copy names each missing reason.
Choose a field there to fill it in. The JSON omits that decision and still carries other answers and notes.

| `decision` | It means | Do |
|---|---|---|
| `confirmed from a guess` | the product stays as it is; `value` is the sentence they kept | record it in the project with these words, never as "approved" or as a sourced fact |
| `changed` | they want something else: `value` is the alternative (`from` has its id) or their own text (`from` is `null`) | a piece of work, not a value to write back |
| `wrong question` | the question misses the point; `reason` says why | ask it another way next round, or drop it; the reason often names an assumption you did not list |

`unknown` and a note alone read as on every field. `scripts/reconcile.mjs` puts a `changed` answer under `authored` with
`why: "work"`, never under `apply`. For each one make a ticket or a plan step in the project's own way: say what the
product does now, what the person wants, and which code, texts and tests hold the old assumption. Those tests are green
now and must change too. Group changes that touch the same part. The field is decided when the work is done, not when
the answer arrives.

In the reply say how many were kept, changed and wrongly asked, and what you did not look at: the folders, the older
reports and the parts of the product you never opened.
