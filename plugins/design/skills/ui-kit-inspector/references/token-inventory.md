# Checking a token reference

A token reference page can look complete while one token is missing and another is listed twice: the totals match. [scripts/check-token-inventory.mjs](../scripts/check-token-inventory.mjs) compares the page with its source, apart from the jig checks:

```
node scripts/check-token-inventory.mjs <page.html or http URL>
node scripts/check-token-inventory.mjs --fixtures
```

The scope is every custom property in the `data-token-source` stylesheet (palette steps, aliases, theme overrides), minus the names in `data-token-exclude`. Rows (`data-token`) are counted, never deduplicated, and samples inside `data-token-example` never count. It fails a missing, duplicated or undeclared row, a row in the wrong group (from the source's `/* group: */` comments), a shown value that differs from the token resolved in each mounted theme, a copy that is not exactly `var(--name)`, and a component whose `data-token-requires` property reads the same at two different values of its token. The script's header lists the markers. [examples/token-reference/index.html](../examples/token-reference/index.html) passes; `--fixtures` runs it and its edited copies from [scripts/fixtures/token-inventory.json](../scripts/fixtures/token-inventory.json), each starting clean. Exit codes are those of `check-jig.mjs`.
