# Maintain a manifest

The manifest is the only place a choice is written. The style guide is generated from it, and nobody edits the guide.

## Change a choice

1. Change `voice.manifest.json`. One choice at a time, with its `source`.
2. Test it, and fix the manifest until it agrees with itself.
3. Generate the guide again.
4. Check the texts already published for that surface, and list the ones that now fail. Rewriting them is a separate job.

## Test the manifest

```sh
node scripts/author.mjs test
```

| The test asks | A fault means |
|---|---|
| Is each Don't caught by its own card, on every surface the card names? | The check is too narrow, or the example shows something else |
| Does each Do pass the rules on every shared surface, allowing capitals to vary between titles and labels? Does a Don’t repeat an approved example? | Two rules contradict each other |
| Does each approved example pass every rule of its surface? | The rule is wrong, or the approval is out of date. Ask the owner |

A card with `by: reader` is listed as not tested. A script cannot catch its Don't, so ask a person: show them the Do and
the Don't without saying which is which.

## Generate the style guide

```sh
node scripts/author.mjs guide
node scripts/author.mjs guide --check
```

The first writes `voice-guide.md` beside the manifest. Its first line says it is generated. The second changes nothing
and exits 1 when the page and the manifest differ, so run it in the project's checks. A page that was not generated is
never replaced.

## Share it

Keep the manifest at the top of the repository, or in the folder of the one product it speaks for: the nearest one wins.
`node scripts/author.mjs schema` prints the format as JSON Schema, for an editor that can use one.
