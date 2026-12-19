#!/usr/bin/env python3
"""cache_probe.py: measure whether request interception changes a cache-only export.

  cache_probe.py [--engines chromium,firefox,webkit] [--headed] [--json <path>]
  cache_probe.py selftest
  cache_probe.py gate        the check.sh job: selftest, then the chromium probe run by $CACHE_PROBE_PYTHON (default
                             this interpreter); a probe that cannot run (exit 3) prints `skip:` and the gate passes

Opt-in and local. It needs an external Python Playwright installation (a scratch venv; browsers from
`python -m playwright install`), binds 127.0.0.1 on an assigned port, and loads no remote asset. check.sh runs
it as the `cache_probe` job through `gate`, which skips the browser legs where Playwright is missing.

Fixture: a loopback server serves `/` (the page), `/warm.png` (`Cache-Control: public, max-age=3600`)
and `/cold.png` (`Cache-Control: no-store`) with distinct synthetic bytes, and counts requests per path.
The server count is the evidence, never what the browser harness reports.

Legs, per engine, each in a fresh browser context against a fresh server:
  A        routing off. Warm-up fetches both assets (counts must be 1/1), then the export fetches each
           with `mode: 'same-origin', cache: 'only-if-cached'`.
  B        the same with pass-through routing (`context.route('**/*', continue_)`) set before warm-up.
  A2       A repeated after B.
  control  routing off, export forced to the network with `cache: 'reload'`. The same no-extra-request
           check must fail here even though the export holds both files; if it passes, the counter is
           not wired to the export path and the probe examines nothing.

Export rule (the synthetic product under test): an asset whose cache lookup succeeds is exported and its
bytes compared with the served bytes; a lookup that throws or returns a non-OK status is omitted with a
warning naming it.

Leg verdicts:
  PASS          warm.png exported with the right bytes, cold.png omitted with a warning, counts unchanged.
  FAIL          the export reached the network (a server count rose) or exported wrong bytes.
  UNOBSERVED    no extra request, but warm.png missed the cache, so the claim was not observed.
  INCONCLUSIVE  the fixture did not reach its start state (warm-up counts not 1/1, a page error).
  UNSUPPORTED   the engine could not run the leg (launch or routing API error).
The control's expected verdict is FAIL; its row reads `control bites: yes|no`.

Engine attribution compares B with A and A2: `harness effect` when A and A2 both PASS and B differs;
`no routing effect` when all three agree; `baseline unexpected` when A or A2 is not PASS, which is not
attributed to routing alone. The result is fresh evidence for one engine and version, not a universal
expectation.

The control bites when a server count rose during its export. Exit codes: 0 at least one engine ran,
every run control bit and every teardown verified (leg verdicts, INCONCLUSIVE included, are reported,
not turned into an exit code); 1 a control did not bite or a teardown failed; 2 usage error; 3 nothing ran (Playwright missing
or every engine skipped), which is unverified, not a pass.
"""
import argparse
import datetime
import http.server
import json
import platform
import socket
import sys
import threading

WARM = b"\x89PNG\r\n\x1a\n" + b"synthetic-warm-asset-v1" + bytes(range(16))
COLD = b"\x89PNG\r\n\x1a\n" + b"synthetic-cold-asset-v1" + bytes(range(16, 32))
ASSETS = {
    "/warm.png": (WARM, "public, max-age=3600"),
    "/cold.png": (COLD, "no-store"),
}
PAGE = b"<!doctype html><meta charset=utf-8><link rel=icon href=data:,><title>cache probe</title><p>probe"
ENGINES = ("chromium", "firefox", "webkit")
EXIT_SKIPPED = 3

# Runs in the page. Warm-up reads each body fully so the cache entry is committed before the export.
WARMUP_JS = """async () => {
  const out = {};
  for (const p of ['/warm.png', '/cold.png']) {
    const r = await fetch(p);
    const b = new Uint8Array(await r.arrayBuffer());
    out[p] = {status: r.status, hex: Array.from(b, x => x.toString(16).padStart(2, '0')).join('')};
  }
  return out;
}"""

EXPORT_JS = """async (cacheMode) => {
  const exported = {}, warnings = [];
  for (const p of ['/warm.png', '/cold.png']) {
    try {
      const r = await fetch(p, {mode: 'same-origin', cache: cacheMode});
      if (!r.ok) { warnings.push(`omitted ${p}: status ${r.status}`); continue; }
      const b = new Uint8Array(await r.arrayBuffer());
      exported[p] = Array.from(b, x => x.toString(16).padStart(2, '0')).join('');
    } catch (e) {
      warnings.push(`omitted ${p}: ${e.name}`);
    }
  }
  return {exported, warnings};
}"""


class Fixture:
    """Loopback server on an assigned port; counts requests per path."""

    def __init__(self):
        self.counts = {}
        self.lock = threading.Lock()
        fixture = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                path = self.path.split("?", 1)[0]
                with fixture.lock:
                    fixture.counts[path] = fixture.counts.get(path, 0) + 1
                if path in ASSETS:
                    body, cache = ASSETS[path]
                    ctype = "image/png"
                elif path == "/":
                    body, cache, ctype = PAGE, "no-store", "text/html; charset=utf-8"
                else:
                    self.send_response(404)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", cache)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def origin(self):
        return "http://127.0.0.1:%d" % self.port

    def snapshot(self):
        with self.lock:
            return {p: self.counts.get(p, 0) for p in ASSETS}

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def closed(self):
        if self.thread.is_alive():
            return False
        try:
            with socket.create_connection(("127.0.0.1", self.port), timeout=1):
                return False
        except OSError:
            return True


def classify(leg, warmup_counts, warmup_ok, export, before, after):
    """Return (verdict, reasons) for one leg. Pure; selftest covers it."""
    reasons = []
    if warmup_counts != {"/warm.png": 1, "/cold.png": 1} or not warmup_ok:
        return "INCONCLUSIVE", ["warm-up did not reach 1/1 with the served bytes: %s" % warmup_counts]
    delta = {p: after[p] - before[p] for p in ASSETS}
    extra = any(d > 0 for d in delta.values())
    warm_hex = export["exported"].get("/warm.png")
    warm_in = warm_hex is not None
    if warm_in and warm_hex != WARM.hex():
        reasons.append("warm.png exported with wrong bytes")
    cold_hex = export["exported"].get("/cold.png")
    if cold_hex is not None and cold_hex != COLD.hex():
        reasons.append("cold.png exported with wrong bytes")
    cold_warned = any("/cold.png" in w for w in export["warnings"])
    if cold_hex is None and not cold_warned:
        reasons.append("cold.png omitted without a warning naming it")
    if extra:
        reasons.append("export reached the network: delta %s" % delta)
        return "FAIL", reasons
    if reasons:
        return "FAIL", reasons
    if not warm_in:
        return "UNOBSERVED", ["warm.png missed the cache with no extra request; claim not observed"]
    if cold_hex is not None:
        return "UNOBSERVED", ["cold.png served from cache despite no-store; fallback not observed"]
    return "PASS", ["warm exported from cache, cold omitted with warning, counts unchanged"]


def attribute(verdicts):
    a, b, a2 = verdicts.get("A"), verdicts.get("B"), verdicts.get("A2")
    if None in (a, b, a2) or "UNSUPPORTED" in (a, b, a2):
        return "incomplete"
    if a != "PASS" or a2 != "PASS":
        return "baseline unexpected (A=%s, A2=%s): not attributed to routing alone" % (a, a2)
    if b == "PASS":
        return "no routing effect"
    return "harness effect: routing changed the result (B=%s)" % b


def run_leg(browser, leg, routing, cache_mode):
    fixture = Fixture()
    context = None
    row = {"leg": leg, "routing": "on" if routing else "off", "export_cache": cache_mode,
           "warmup_cache": "default", "origin": fixture.origin}
    try:
        context = browser.new_context()
        if routing:
            context.route("**/*", lambda route: route.continue_())
        page = context.new_page()
        page.goto(fixture.origin + "/")
        warm = page.evaluate(WARMUP_JS)
        warmup_counts = fixture.snapshot()
        warmup_ok = (warm["/warm.png"]["hex"] == WARM.hex() and warm["/cold.png"]["hex"] == COLD.hex())
        before = fixture.snapshot()
        export = page.evaluate(EXPORT_JS, cache_mode)
        after = fixture.snapshot()
        verdict, reasons = classify(leg, warmup_counts, warmup_ok, export, before, after)
        row.update({
            "counts_after_warmup": warmup_counts, "counts_before_export": before, "counts_after_export": after,
            "exported": sorted(p for p in export["exported"]), "warnings": export["warnings"],
            "verdict": verdict, "reasons": reasons,
        })
    except Exception as exc:  # noqa: BLE001 - any engine error is reported, not raised
        row.update({"verdict": "UNSUPPORTED", "reasons": ["%s: %s" % (type(exc).__name__, str(exc).splitlines()[0])]})
    finally:
        if context is not None:
            try:
                context.close()
            except Exception:  # noqa: BLE001
                pass
        fixture.close()
        row["server_closed"] = fixture.closed()
    return row


def run_engine(pw, name, headed):
    result = {"engine": name, "headless": not headed}
    try:
        browser = getattr(pw, name).launch(headless=not headed)
    except Exception as exc:  # noqa: BLE001
        result["skip"] = "launch failed: %s" % str(exc).splitlines()[0]
        return result
    try:
        result["version"] = browser.version
        legs = [("A", False, "only-if-cached"), ("B", True, "only-if-cached"),
                ("A2", False, "only-if-cached"), ("control", False, "reload")]
        result["legs"] = [run_leg(browser, *leg) for leg in legs]
    finally:
        browser.close()
        result["browser_disconnected"] = not browser.is_connected()
    verdicts = {r["leg"]: r["verdict"] for r in result["legs"]}
    control = result["legs"][-1]
    before, after = control.get("counts_before_export"), control.get("counts_after_export")
    result["control_bites"] = bool(before and after and any(after[p] > before[p] for p in ASSETS))
    result["attribution"] = attribute(verdicts)
    result["teardown_ok"] = result["browser_disconnected"] and all(r["server_closed"] for r in result["legs"])
    return result


def fmt_counts(c):
    return "%d/%d" % (c["/warm.png"], c["/cold.png"]) if c else "-"


def report(meta, results):
    print("cache_probe: %s, playwright %s, python %s, %s" % (meta["date"], meta["playwright"], meta["python"], meta["platform"]))
    print("cache settings: warm.png 'public, max-age=3600'; cold.png 'no-store'; export fetch mode same-origin")
    for r in results:
        if "skip" in r:
            print("%s: SKIPPED (%s)" % (r["engine"], r["skip"]))
            continue
        print("%s %s headless=%s" % (r["engine"], r["version"], r["headless"]))
        print("  leg      routing  export-cache    warm-up  before  after  exported              verdict")
        for leg in r["legs"]:
            print("  %-8s %-8s %-15s %-8s %-7s %-6s %-21s %s" % (
                leg["leg"], leg["routing"], leg["export_cache"], fmt_counts(leg.get("counts_after_warmup")),
                fmt_counts(leg.get("counts_before_export")), fmt_counts(leg.get("counts_after_export")),
                ",".join(p.strip("/") for p in leg.get("exported", [])) or "none", leg["verdict"]))
            for reason in leg["reasons"]:
                print("           %s" % reason)
            for w in leg.get("warnings", []):
                print("           warning: %s" % w)
        print("  control bites: %s" % ("yes" if r["control_bites"] else "NO (counter not wired to the export path)"))
        print("  attribution: %s" % r["attribution"])
        print("  teardown: %s" % ("ok (browser disconnected, listeners and threads closed)" if r["teardown_ok"] else "FAILED"))


def probe(args):
    try:
        from playwright.sync_api import sync_playwright
        import importlib.metadata as md
        pw_version = md.version("playwright")
    except ImportError:
        print("cache_probe: UNSUPPORTED: Python Playwright is not importable in %s; nothing ran, result unverified."
              % sys.executable)
        print("  install it in a scratch venv: python3 -m venv <dir> && <dir>/bin/pip install playwright"
              " && <dir>/bin/python -m playwright install chromium firefox webkit")
        return EXIT_SKIPPED
    engines = [e.strip() for e in args.engines.split(",") if e.strip()]
    bad = [e for e in engines if e not in ENGINES]
    if bad:
        print("cache_probe: unknown engine %s (choose from %s)" % (",".join(bad), ",".join(ENGINES)), file=sys.stderr)
        return 2
    meta = {"date": datetime.date.today().isoformat(), "playwright": pw_version,
            "python": platform.python_version(), "platform": platform.platform()}
    with sync_playwright() as pw:
        results = [run_engine(pw, e, args.headed) for e in engines]
    report(meta, results)
    if args.json:
        with open(args.json, "w") as fh:
            json.dump({"meta": meta, "results": results}, fh, indent=2)
    ran = [r for r in results if "skip" not in r]
    if not ran:
        print("cache_probe: every engine skipped; nothing ran, result unverified.")
        return EXIT_SKIPPED
    faults = [r["engine"] for r in ran if not r["control_bites"] or not r["teardown_ok"]]
    if faults:
        print("cache_probe: probe fault in %s (control did not bite or teardown failed)" % ",".join(faults))
        return 1
    return 0


def selftest():
    one = {"/warm.png": 1, "/cold.png": 1}
    two = {"/warm.png": 2, "/cold.png": 2}
    good = {"exported": {"/warm.png": WARM.hex()}, "warnings": ["omitted /cold.png: TypeError"]}
    miss = {"exported": {}, "warnings": ["omitted /warm.png: TypeError", "omitted /cold.png: status 504"]}
    both = {"exported": {"/warm.png": WARM.hex(), "/cold.png": COLD.hex()}, "warnings": []}
    cases = [
        ("pass", classify("A", one, True, good, one, one)[0], "PASS"),
        ("cache miss is unobserved", classify("B", one, True, miss, one, one)[0], "UNOBSERVED"),
        ("network reload fails", classify("control", one, True, both, one, two)[0], "FAIL"),
        ("wrong bytes fail", classify("A", one, True, {"exported": {"/warm.png": "00"}, "warnings": ["/cold.png"]}, one, one)[0], "FAIL"),
        ("silent omission fails", classify("A", one, True, {"exported": {"/warm.png": WARM.hex()}, "warnings": []}, one, one)[0], "FAIL"),
        ("bad warm-up inconclusive", classify("A", two, True, good, two, two)[0], "INCONCLUSIVE"),
        ("routing effect", attribute({"A": "PASS", "B": "UNOBSERVED", "A2": "PASS"}).split(":")[0], "harness effect"),
        ("baseline unexpected", attribute({"A": "UNOBSERVED", "B": "PASS", "A2": "UNOBSERVED"}).split(" (")[0], "baseline unexpected"),
        ("no effect", attribute({"A": "PASS", "B": "PASS", "A2": "PASS"}), "no routing effect"),
    ]
    failed = 0
    for name, got, want in cases:
        if got == want:
            print("ok: cache_probe: %s" % name)
        else:
            failed += 1
            print("FAIL: cache_probe: %s: got %r want %r" % (name, got, want))
    fx = Fixture()
    fx.close()
    if fx.closed():
        print("ok: cache_probe: fixture teardown")
    else:
        failed += 1
        print("FAIL: cache_probe: fixture teardown")
    return 1 if failed else 0


def gate():
    """selftest, then the chromium probe in $CACHE_PROBE_PYTHON; exit 3 (nothing ran) is a printed skip."""
    if selftest():
        return 1
    import os
    import subprocess
    py = os.environ.get("CACHE_PROBE_PYTHON") or sys.executable
    sys.stdout.flush()
    rc = subprocess.run([py, "-B", os.path.abspath(__file__), "--engines", "chromium"], stdin=subprocess.DEVNULL).returncode
    if rc == EXIT_SKIPPED:
        print("skip: cache_probe browser legs: no runnable Playwright chromium in %s (set CACHE_PROBE_PYTHON to a venv"
              " python with Playwright); the selftest above ran" % py)
        return 0
    return rc


def main(argv):
    if argv[:1] == ["selftest"]:
        return selftest()
    if argv[:1] == ["gate"]:
        return gate()
    ap = argparse.ArgumentParser(description="Measure whether request interception changes a cache-only export.")
    ap.add_argument("--engines", default=",".join(ENGINES))
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--json")
    return probe(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
