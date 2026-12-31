# Checks

## Choose the browser

By default the checks look for Playwright from the working folder and try installed Chrome first, then Playwright’s Chromium. Set `PLAYWRIGHT_FROM` to use only the packages in a particular project’s `node_modules`. Set `CHROME_PATH` to use only that browser executable. If a choice fails, the check names the variable, prints `NOT RUN` and exits 3. Unset the variable to restore the default.

`node scripts/test.mjs --no-browser` tests those choices with stand-ins. With or without that flag, the test removes its own temporary folder on exit.

## `check-page.mjs`

The result includes the Chromium version that ran the check.

| It looks at | It finds |
|---|---|
| The page at 1920, 1440, 1200, 1000, 390 and 320px, in light and dark by turns | Sideways scrolling, cut-off previews, content against the window's edge, blocks that touch |
| Every section id and every old id | Links that break or land under the header, the wrong section marked, a mark nobody can see |
| Every combination of options in every form | A combination the picker can't reach, code that isn't the record's, Copy on when there is nothing to copy |
| The example and each matrix cell | A preview that shows nothing |
| The page, the Markdown and the record | A section or a named fact that one of them lacks, private text |
| The head and the visible links | An agent that can't get from the page to its Markdown |
| The drawing, at every size | A length that isn't the record's |
| The page with scripts off | A missing first example |
| Every request | An address that nothing answered |

`--ignore <pattern>` accepts a request that is allowed to fail, such as a web font. `--open` lets requests reach the network. `--widths 1440,390` is for quick runs.

## `--self-test`

It takes one to three minutes. It breaks the page in up to nine ways and expects each to be caught. It refuses to start on a page that has a problem already, because every break would look caught. `MISSED` means the check has a hole for this page: fix the check before you trust a pass. A break that doesn't apply (no old ids, no known lengths) is left out, so read which ones ran.

## What none of them prove

- Whether the text is true, clear or enough. Read it.
- Whether the page looks right. Take screenshots at a wide and a narrow width, in both themes, and look.
- Firefox and Safari, screen readers, forced colors, or a zoomed page. The checks use Chromium.
- Hover, focus and pressed looks of the component.
- That live addresses work, when `--serve` answered them from a folder.
- That an agent does better with the files.

Say which of these you did another way, and which nobody did.

## Move them into the kit

A check that lives only in a handoff stops running. Port the claims into the kit's own test setup: one test per claim, each shown failing once. Keep the kit's test tool and its browsers.
