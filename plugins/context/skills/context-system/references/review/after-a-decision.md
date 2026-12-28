# After a decision: old sentences, and what holds each rule

Module of the [review guide](guide.md). Paths in commands are relative to the skill root.

Two short jobs. The first looks for sentences that still say the old thing after a decision changed. Every name in such a sentence can be valid, so a link check stays green. The second writes down, for each rule, what notices when it is broken.

Contents: [Who still says the old thing](#who-still-says-the-old-thing) · [The decision file](#the-decision-file) · [Read each place](#read-each-place) · [What holds each rule](#what-holds-each-rule)

## Who still says the old thing

1. Look first for what the project already has: a list of folders that hold history, a check that counts things, a list of places where a rule is repeated. Take the folders and commands from there, and leave the project's own check in place.
2. Write the old and the new decision in one sentence each. Ask the person, or look in the texts, which words people use for them. If somebody has already seen an old sentence, keep it for `known`: it tests your words.
3. Copy [the template](../../templates/changed-decision.json) outside the repository, fill it in, and run:

```sh
python3 scripts/old_sentences.py <decision>.json --root <repository>
```

It changes nothing. It exits 0 when it found nothing, 1 when there is something to read, and 2 when the file cannot be used. Finding nothing does not mean that no old sentence is left.

## The decision file

| Field | Holds |
|---|---|
| `old`, `new` | The decision before and after, one sentence each. Five words in a row that only the old one has count as old words |
| `about` | What the decision is about. A place counts only when one of these is in the sentence, in a heading above it, or in the path of the file |
| `oldWords`, `newWords` | How people say the old and the new thing. Use two or more words together where you can. Endings such as "releases" and "released" do not matter |
| `history` | Optional: more files that tell what was once true, such as `docs/minutes/*`. `*` also matches `/`. Folders and files named `archive`, `history` or `changelog` are left out already |
| `read` | Optional: more files to read, such as `*.py`. Without it only Markdown, text, reStructuredText and AsciiDoc files are read |
| `counts` | Optional: numbers and lists to count, see below |
| `outside` | Optional: texts outside the repository that hold the same rule. They are listed for you to look at by hand, never opened |
| `known` | Optional: old sentences somebody has already seen, `file` and `text`. Each one that the search misses stands under "Not found by this method" |

Each row of `counts` has a `file`, one text and one source:

- `sentence` quotes a part with one number, in digits or as a word up to twelve. `list` quotes the line before a list or a table, and the names in it are compared both ways.
- `folder` counts what stands directly in it, files and folders, or only what fits `match`. `command` is a list of words, such as `["python3", "tools/list_icons.py"]`. It counts the lines the command prints, or takes the number if that is all it prints.

A command runs only with `--run`, in the repository and without a shell. Read it first. Without `--run` the row says "NOT COUNTED".

## Read each place

The output is a list of hints, and it says so. For each place:

1. Open the file and read the text around the line. Decide: it still says the old thing, it is right as it is, or it tells about the past. "Never publish without asking" is in the first list too, because the search does not understand "never".
2. Read the second list last. Those sentences have the old and the new words, so many only tell of the change. Some are still wrong.
3. When most places are wrong hits, make `oldWords` and `about` narrower before you read on. A single common word gives far too many.
4. When a sentence stands under "Not found by this method", add its words and run again. Then read the main text on the subject yourself, because other wordings can be left.
5. Look at each text under "Look at it by hand", or say that you could not.

Show the person the sentences that are really old, each with file and line. Rewriting them is a separate step, with their yes. Report how many places you read, how many were right, which texts were read, and what was not looked at.

## What holds each rule

Copy [the table](../../templates/rule-table.md) and keep it to one page: the rules whose breach costs most, not every sentence with "must".

1. Take the rules from the project's own texts. If the project already keeps such a list, or a check for it, use that and fill only what is missing.
2. For each rule, name what notices a break: a test, a lint, a hook, a gate, or a person who looks at a named moment. If nothing does, write "trust alone". That is an honest answer, and it shows where a check may be worth its cost ([enforcement ladder](../routing/entry-files.md#enforcement-ladder)).
3. For each check, write an example that must fail: the smallest change that breaks the rule.
4. Run each named check once with its bad example, in a copy of the repository, and then once without it. It must fail the first time and pass the second. Write the date in the last column.
5. If the check passes with the bad example, it does not hold the rule. Write "trust alone" and tell the person.

A check you could not run stays "not tried", with the reason. Never write a date for a run that did not happen.
