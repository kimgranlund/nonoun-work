# The manifest

`voice.manifest.json` holds one voice's choices and nothing else. Every field below is needed unless it says otherwise; an
empty list or object means "no choice". A field the format does not have is refused, and every refusal names its field.

| Field | Holds |
|---|---|
| `format` | `1` |
| `name` | The person or product |
| `who` | `person` or `product` |
| `surfaces` | Each surface by name, with its `tone` in a sentence. Usual names: `article`, `title`, `bio`, `interface`, `instructions`. Others are allowed, in lower case |
| `casing` | By surface: `sentence`, `title` or `lower`. For surfaces that hold short lines, such as titles and labels |
| `contractions` | By surface: `use` or `avoid`. Leave a surface out when both are fine |
| `headline` | The `least` and the `most` expressive a title may be: `plain`, `descriptive`, `vivid`, `evocative`. Needed when there is a surface `title` |
| `rules` | Rule cards, below |
| `terms` | What to `write`, the other names it replaces under `not`, the `surfaces`, and a `meaning` if it helps |
| `banned` | A `phrase`, its `surfaces`, and what to write `instead` if there is one |
| `examples` | Approved writing: the `surface`, the `text`, and the `source` it came from, with who approved it |
| `inferred` | The choices nobody has confirmed: the `field`, such as `casing.title` or `rules.no-hype`, and `because` |

## Headline range

| Level | The title |
|---|---|
| `plain` | Names the subject |
| `descriptive` | Names the subject and what happens to it |
| `vivid` | Does that through one concrete detail |
| `evocative` | Opens with an image that the piece explains |

At every level a reader still has to be able to say what the piece is about.

## Rule cards

| Field | Holds |
|---|---|
| `id` | A short name in lower case, such as `no-hype` |
| `rule` | What to do, in one line |
| `reason` | Why this voice does it |
| `surfaces` | Where it applies. There is no "everywhere": name each one |
| `do`, `dont` | Lists of whole examples, one or more each |
| `whyNot` | What goes wrong in the Don't |
| `check` | How it is checked, below |
| `source` | The answer or the text it came from |
| `replaces` | Optional. Defaults of an interface checker that this rule replaces on its surfaces |

| `check.by` | Also needs | Finds |
|---|---|---|
| `banned` | `of`: phrases listed under `banned` | Those phrases |
| `terms` | `of`: terms listed under `terms` | Another name for them, or their capitals lost |
| `casing` | | A line in another casing |
| `contractions` | | The form this voice avoids |
| `sentence` | `max`: a number of words | A longer sentence |
| `pattern` | `pattern`: a regular expression, read without regard to capitals | Any match |
| `reader` | `ask`: a question a person can answer from the text | Nothing. It is listed for a reader |

A phrase inside one of the voice's own terms is never a fault: with the term "plan B", a ban on "plan" leaves it alone.
A term spelled exactly as `write` keeps its casing everywhere, also at the start of a line. In any other casing it is
ordinary text, so "Your Watering Plan" is a fault in sentence case. The cost: "watering plan saved" passes at the start of
a line, because a script cannot tell an ordinary word from a name kept in lower case. To refuse one casing, list it under
`not`: "Tideline" there finds the capital that the term "tideline" never has.

`replaces` takes `please`, `article`, `full stop`, `colon`, `case`, `plain word` and `long`: the wording defaults of
`ui-content`. A choice under `casing` replaces `case` by itself, and a `sentence` card replaces `long`. Faults that keep a
control usable, such as a label that says only "Click here", are not on the list, so no voice can lift them.
Nor can a term: `ui-content` flags a product name that holds "click", such as "Click Track", unless it is passed with `--term`.
