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

## Runnable probe

[`cache_probe.py`](../scripts/cache_probe.py) runs sections 1 and 2 and the negative control in real
browsers. The `cache_probe` job of `check.sh` runs `cache_probe.py gate`, which runs the selftest and
then the chromium probe, and prints `skip:` when no Playwright is importable there. The probe needs an
external Python Playwright installation, binds 127.0.0.1 on an assigned port and loads nothing remote. Each leg uses a fresh
browser context and a fresh server: A (routing off), B (pass-through routing set before warm-up),
A2 (A again after B) and the control (routing off, export forced to the network with
`cache: 'reload'`). The export is a synthetic stand-in, `fetch` with `mode: 'same-origin'` and
`cache: 'only-if-cached'`, that omits a missed asset with a warning naming it.

### Which interpreter runs the browser legs

The commands need a POSIX shell, Python 3 and an installed SDLC plugin at `CLAUDE_PLUGIN_ROOT`.
Set `PROBE` to the absolute path of the linked script, `PW_PY` to Python with Playwright and
Chromium, and `EMPTY_PY` to Python without Playwright. The install below needs network access,
venv, pip, browser dependencies and a fresh writable `TMPDIR`.

`gate` runs the chromium probe under `$CACHE_PROBE_PYTHON` when it is set and under the interpreter
that started `gate` (`sys.executable`) when it is not. The variable is an override, not a switch: it
is not required. `check.sh` starts `gate` with `python3`, so the browser legs run whenever that
`python3` can import Playwright with a Chromium installed, and skip when it cannot. Set the variable
to point the legs at a venv when `python3` has no Playwright.

| Case | Command | Result |
|---|---|---|
| Unset, Playwright in the running interpreter | `env -u CACHE_PROBE_PYTHON "$PW_PY" "$PROBE" gate` | selftest, then the chromium legs (`chromium 148.0.7778.96 headless=True`, `control bites: yes`); exit 0 |
| Override, working interpreter | `CACHE_PROBE_PYTHON="$PW_PY" "$EMPTY_PY" "$PROBE" gate` | the same legs, run under `$PW_PY`; exit 0 |
| Override, no Playwright | `CACHE_PROBE_PYTHON="$EMPTY_PY" "$PW_PY" "$PROBE" gate` | selftest, `cache_probe: UNSUPPORTED ... nothing ran, result unverified`, then `skip: cache_probe browser legs: no runnable Playwright chromium in <py> ...`; exit 0 |
| Probe alone, no Playwright | `"$EMPTY_PY" "$PROBE" --engines chromium` | the `UNSUPPORTED` message; exit 3 |

Exit 3 is the probe's own code for "nothing ran, unverified". `gate` turns exactly that code into the
printed `skip:` line and exits 0, so a passing job can mean the selftest only: browser behavior is
unverified, not confirmed. Read the job's output for `skip:` before counting the browser legs as run.
Measured on `05513dd71` with Playwright 1.60.0.

```bash
python3 -m venv "$TMPDIR/pw" && "$TMPDIR/pw/bin/pip" install playwright
PLAYWRIGHT_SKIP_BROWSER_GC=1 "$TMPDIR/pw/bin/python" -m playwright install chromium firefox webkit
"$TMPDIR/pw/bin/python" -B "${CLAUDE_PLUGIN_ROOT}/skills/checks-that-bite/scripts/cache_probe.py" --json "$TMPDIR/cache-probe.json"
python3 "${CLAUDE_PLUGIN_ROOT}/skills/checks-that-bite/scripts/cache_probe.py" selftest
```

It prints, per engine and leg, the engine version, headless setting, routing, cache mode, server
counts after warm-up, before and after the export, the exported assets, warnings and a verdict:
PASS, FAIL (a count rose or bytes differ), UNOBSERVED (warm.png missed the cache with no extra
request), INCONCLUSIVE (warm-up not 1/1) or UNSUPPORTED (the engine could not run the leg). An
engine that cannot launch is named as SKIPPED. It then prints whether the control bit, an
attribution (`harness effect` only when A and A2 both pass and B differs; `baseline unexpected`
otherwise, never blamed on routing alone) and a teardown check (browser disconnected, each port
refuses connections, each server thread ended). Exit 0: at least one engine ran, every control bit
and teardown held. Exit 1: a control did not bite, or teardown failed. Exit 3: Playwright is not
importable or every engine skipped; that is unverified, not a pass.

One recorded run, 2026-12-18, Python Playwright 1.60.0, headless, macOS arm64:

| Engine | A | B | A2 | Control (reload) | Attribution |
| --- | --- | --- | --- | --- | --- |
| Chromium 148.0.7778.96 | PASS, warm only, 1/1 | UNOBSERVED, neither, 1/1 | PASS, 1/1 | FAIL, 2/2, bites | harness effect |
| Firefox 150.0.2 | PASS, warm only, 1/1 | UNOBSERVED, neither, 1/1 | PASS, 1/1 | FAIL, 2/2, bites | harness effect |
| WebKit 26.4 | UNOBSERVED, neither, 1/1 | FAIL, both, 2/2 | UNOBSERVED, 1/1 | FAIL, 2/2, bites | baseline unexpected |

These are one run's outcomes, not expectations: rerun the probe for the engine and version a claim
covers. Still unverified: headed mode, any other engine or Playwright version, the cause of
WebKit's baseline miss, and a real packaged export (the probe measures cache-only retrieval
through `fetch`, not a product's export code).
