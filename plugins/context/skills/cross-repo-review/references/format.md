# The files of a review

One folder for each review, outside any public folder, because captures quote private code. The script refuses a folder inside a repository of the review, unless Git ignores it there.

| File | Written by |
|---|---|
| `review.json` | you, from `templates/review.json`; `pin` adds the commits |
| `questions.json` | a copy of a pack, cut down to what the decision needs |
| `captures/<repo>.json` | one reader for each repository |
| `findings.json` | you, after comparing |
| `table.md` | `review.py table` |

`review.json` names each repository with `name`, `path`, `visibility` (`public` or `private`) and `commit`. `pin` takes the commit from `ref`, such as `origin/main`, or from what is checked out when there is no `ref`. A local folder is often behind or on somebody's branch, so look before you pin. A repository without a remote has no `origin/main`: take `ref` out. Call it private when you are not sure. `private_terms` holds more words that must not get out, such as product or customer names. Paths in `packs` start at the review folder.

## A capture

```json
{
  "repo": "meadow",
  "commit": "the full pinned commit",
  "records": [
    {"question": "LANG-01", "answer": "found", "label": "MUST binds", "shows": "rule",
     "claim": "Only MUST marks a binding rule.",
     "evidence": [{"ref": "docs/rules.md:3", "quote": "A rule MUST use the word MUST."}]},
    {"question": "TERM-01", "answer": "absent", "label": "No list of terms",
     "claim": "No file defines the project's terms.",
     "searches": [{"pattern": "glossary|vocabulary|lexicon", "paths": [], "control": "rules"}]},
    {"question": "NAME-05", "answer": "unclear", "label": "Not settled by reading",
     "claim": "The declaration has no field for it.", "needs": "Start the app and look at the tool list."}
  ]
}
```

- A question may have several records. `label` is the short answer for the table.
- `shows`: `practice` (files or code do it), `rule` (a text asks for it), `check` (a program refuses anything else, and something starts that program) or `history` (a recorded decision, mistake or argument). A rule is no proof of practice, so record both when they differ.
- `ref`: `path:line`, `commit:HASH` for a commit message (at least 7 characters of the commit's own hash, not a tag or a branch), or a web address. A quote is exact text from one line. The script looks for it within three lines of the place you name, at the pinned commit. It can't open web addresses and says so.
- `pattern` and `control` are Python regular expressions, without regard to capitals (write `(?-i:MUST)` where capitals count), matched line by line for `^` and `$`. `paths` are files or folders, taken exactly as written, spaces too, and an empty list means the whole repository. They search the text of files. To prove that a file or folder is missing, add `"in": "names"`: then both search the paths.
- `control` must be a real word that surely stands in the same paths. If it isn't found either, the search was broken and proves nothing.
- Links, submodules, files over 2 MB and files that are not in UTF-8 are never searched for text. The script counts them in a note: read that note before you trust `absent`.

## A finding

```json
{"findings": [
  {"id": "rule-words", "questions": ["LANG-01"], "difference": "Two words for a binding rule in one repository",
   "verdict": "contradictory", "reason": "One file says only MUST binds, the other uses shall.",
   "evidence": [
     {"repo": "meadow", "ref": "docs/rules.md:3", "quote": "A rule MUST use the word MUST."},
     {"repo": "meadow", "ref": "docs/api.md:3", "quote": "The server shall refuse a request without a key."}],
   "advice": "change", "cost": "Two lines in docs/api.md", "reread_by": "a fresh reader"}
]}
```

`check` refuses a finding without what its verdict needs: see `judging.md`.
