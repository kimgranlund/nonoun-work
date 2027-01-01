# Check a text

Check one text against the rules of one surface. The same steps serve a writer before the draft and a reviewer after it.

1. **Name the surface.** Pick it from the manifest's `surfaces`. If the text belongs to none of them, say so and stop:
   another surface's rules do not fit it.
2. **Read that surface's rules only.** Its tone, casing, contractions, terms, banned phrases, and the cards that name it.
   Look up `inferred` first. The script flags unconfirmed faults but leaves reader questions unmarked.
3. **Run the script.** Replace the sample surfaces and supply your own draft file or inline text.

   ```sh
   node scripts/author.mjs check article draft.md
   node scripts/author.mjs check title --text "Why bed three stayed dry"
   ```

   For a safety warning, possible loss or a financial risk, pass `--warning` on the text you want to protect.
   For example, run `node scripts/author.mjs check article --warning --text "Do not send money twice."`
   The checker keeps full forms in that text even when the voice normally asks for contractions. Check ordinary
   paragraphs separately without the flag. If a replacement conflicts with accessible wording, the checker reports
   the disagreement and leaves the choice of a new phrase to you.

   It uses the nearest `voice.manifest.json`, from the current folder up to the repository's top, or the one after
   `--voice`. In a Markdown file it leaves out code, comments, link targets and front matter.
4. **Judge what is left.** Each line that starts `for a reader` is a question the script cannot answer. Answer it with the
   words that show it, or leave it open for a person.
5. **Report both lists**: faults, with the words, the rule and a new wording; and the reader's questions, answered or open.

| Exit | Meaning |
|---|---|
| 0 | No fault a script can find. The reader's questions are still open |
| 1 | At least one fault |
| 2 | No manifest, a broken one, or a surface it does not have. Nothing was checked |

## Before you change the text

- Keep a sentence that is accurate and safe, even when a rule flags it, and report the conflict. A warning that says "do
  not" stays when the voice likes "don't" and the short form is easier to miss.
- Do not change a quotation. Report it.
- An inferred rule is a question for the owner, not yet a reason to rewrite.
- A rule that keeps flagging good sentences is a fault in the manifest: [maintain](maintain.md) it.

The scripts read English contractions. Casing works in any script with capitals. Phrases match as they are listed: write
each form you mean, because "handcraft" does not find "handcrafted". Fields are described in [manifest](manifest.md).
