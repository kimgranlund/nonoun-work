# When the harness changes the behavior under test

A test instrument can replace the mechanism it is meant to observe. Ask which runtime behavior
each fixture replaces, and how to observe that behavior independently when the claim depends on
it.

## 1. The cache example

The claim: a cache-only export reuses assets the page already loaded and makes no new requests.

The failure: a browser test intercepts requests to count asset loads. In the affected
environment, enabling interception disables the HTTP cache. The cache-only lookup then misses
even for an asset the page loaded, and the test reports a bug the product does not have, or
hides one it does.

Setup, all synthetic and local:

1. A local HTTP server serves `warm.png` with `Cache-Control: max-age=3600` and `cold.png` with
   `Cache-Control: no-store`. The server counts requests per path; that count is the evidence,
   not anything the browser harness reports.
2. Load the page once; it fetches both assets. Server counts: `warm.png` 1, `cold.png` 1.
3. Run the cache-only export.

Check both the result and the request count:

- `warm.png` is in the export, from the cache.
- `cold.png` follows the documented fallback (for example: omitted with a warning naming it).
- Server counts after export are still 1 and 1. Any increase means the export went to the
  network.

## 2. Compare with interception enabled

Run the same fixture twice, once with request interception off (counting at the server only) and
once with it on. Record the configuration with each run: browser engine and version, headless
or headed, interception on or off, cache disabled flag, and the harness version.

| Run | Interception | `warm.png` in export | Server count after export |
| --- | --- | --- | --- |
| A | off | yes | 1 / 1 |
| B | on | no (cache miss) | 1 / 1 or higher |

Run B differing from run A in the same environment shows the harness, not the product, changed
the result. Keep run A as the evidence for the claim and record run B as a harness limitation.

## 3. Other instruments that replace the mechanism

- Fake clocks: a fake timer advances time on demand, so it hides a real timeout racing a slow
  callback and skips the event loop ordering the real clock produces. Pair it with one run on
  the real clock for any claim about ordering or expiry.
- Mocked permission prompts: an auto-granted prompt never shows the denied, dismissed or
  "ask again later" paths, and never blocks the thread the way a real prompt can. The deny path
  needs its own check against the real prompt or a host setting that denies.
- Development-only asset loading: a dev server serves files unbundled, uncached and from source
  paths, so a missing asset in the built bundle, a wrong base path, or a cache header only
  production sets never shows. Run the claim against the built output served the way production
  serves it.

Use a representative integration check when the claim is about the replaced mechanism itself
(caching, time, permissions, asset resolution), or when a fixture's replacement could flip the
result. A unit check with the fixture still covers the logic around the mechanism.

## 4. Verdicts

Each example ends in one verdict line. Behavior the run did not observe is named UNVERIFIED with
the check that would observe it.

> Claim (cache-only export makes no new requests): PASS on run A when `warm.png` is in the export
> and the server counts after export are 1 and 1. The evidence is the server's counter, with run
> A's configuration recorded.

> Run B: not a product verdict. Recorded as a harness limitation: with interception on,
> `warm.png` missed the cache in the recorded engine and version.

> Browser behavior (request interception disables the HTTP cache): UNVERIFIED beyond the one
> engine and version run B used. Neither run observed the browser's cache itself, only its
> effect on the export; other engines, versions and the headed mode were not run. Outstanding
> check: repeat runs A and B in each engine and mode the claim covers and record the server count
> and the export contents per run.

> Fake clocks, mocked permission prompts, development-only assets: UNVERIFIED for any claim about
> real ordering, the deny path, or the built bundle until the paired real-clock run, real-prompt
> check, or built-output run named in section 3 has been observed.

## Negative control

The variable that bites is whether the export hits the network. Make the export ignore the cache
(force a network fetch for every asset). Run A must go red: the server count for `warm.png`
rises to 2. If the server count stays at 1, the counter is not wired to the export path and
the check examines nothing. Run B's interception is not a valid negative control, because it
breaks the cache from the harness side and leaves the product unchanged.
