<!-- sdlc:managed:start v3 sha256:dcb5544a952d -->
# Adding a document

1. Pick the home in [the docs contract](CONTEXT.md); [the layout](layout.md) lists any extra homes.
2. Name it lowercase kebab-case; reports lead with `YYYY-MM-DD-`. A home whose `## Kinds` form in [the layout](layout.md) is numbered (such as `NNNN-slug.md`) takes the next number from `docs_check.py next docs/<home>`, or by hand: read the highest existing number and held ref, then run `git update-ref refs/sdlc/doc-ids/<home>/<NNNN> "$(printf 'docs/<home>/<NNNN>\n' | git hash-object -w --stdin)" ""`, which is create-only.
3. Never edit a folder's `INDEX.md` by hand: `onboard.py setup` generates it and lists the new document there. A description of the document belongs in the folder's `CONTEXT.md`.
4. Put dated evidence in its own file under `reports/`. Do not add it to an entry file.
5. Find the document's type in `specs/doc-standards/README.md`, when this repository has it, and follow the card its row names.
<!-- sdlc:managed:end -->
