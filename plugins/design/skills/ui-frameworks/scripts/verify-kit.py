#!/usr/bin/env python3
"""Checks a copied kit the way a project uses it: created, regenerated and rendered in Chromium.

  python3 scripts/verify-kit.py geometry   regenerating tokens.css keeps what the installed recipes read, in every
                                           target and token mode, and a button keeps its height and type
  python3 scripts/verify-kit.py icons      the copy step of SKILL.md > Restyle makes icons.mjs run in a copied kit,
                                           with the default library and with a custom source (no browser)
  python3 scripts/verify-kit.py shadow     the example of SKILL.md > Create a kit renders in a shadow root as it does
                                           in a document
  python3 scripts/verify-kit.py sheet      the guide and the component sheet of examples/component-sheet.mjs mount the
                                           shipped components and match their manifests
      --examples <file> --kit <kit folder>   check a project's own map against its own kit (sheet only)

Each check also breaks its fixture and requires the break to be reported. The browser checks need a folder whose
node_modules has playwright and its Chromium: name it in PW. Fixtures are temporary; every request is answered from
them. Exits 0 when all holds, 1 when a check fails, 2 when it could not run.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
ENV = dict(os.environ, SKILLS_DIR=str(SKILL.parent))
TARGETS = ["web-components", "react", "svelte"]
DENSITIES = ["compact", "default", "loose"]
failures = []


def report(ok, what, detail=""):
    print("%s %s%s" % ("ok  " if ok else "FAIL", what, "" if ok or not detail else ": " + str(detail)))
    if not ok:
        failures.append(what)


def stop(message):
    print("UNVERIFIED " + message, file=sys.stderr)
    sys.exit(2)


# ---------- the fixture ----------
def node(root, *args):
    done = subprocess.run(["node", *map(str, args)], cwd=str(root), env=ENV, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, universal_newlines=True)
    return done.returncode, done.stdout.strip()


def must(root, *args):
    code, text = node(root, *args)
    if code:
        stop("node %s failed: %s" % (" ".join(map(str, args)), text))
    return text


def project(where, components, target="web-components", tokens="used"):
    """A project with a copied kit, made as SKILL.md says: create-kit, then scripts/ and references/ beside it."""
    must(SKILL, "scripts/create-kit.mjs", where / "kit", "--target", target, "--components", components, "--tokens", tokens)
    for folder in ("scripts", "references"):
        shutil.copytree(str(SKILL / folder), str(where / folder), ignore=shutil.ignore_patterns("__pycache__"))
    return where


def edit_config(where, change):
    file = where / "kit/styles/kit.config.json"
    config = json.loads(file.read_text())
    change(config)
    file.write_text(json.dumps(config, indent=2))
    return config


def browse(pages):
    """Runs the pages in Chromium and gives one result per page."""
    pw = os.environ.get("PW", "")
    if not pw or not (Path(pw) / "node_modules/playwright").is_dir():
        stop("set PW to a folder whose node_modules has playwright and its Chromium (PW is %r)" % pw)
    done = subprocess.run(["node", str(SKILL / "scripts/verify-kit-browser.mjs")], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True, input=json.dumps({"playwright": pw, "pages": pages}))
    if done.returncode:
        stop("the browser did not run: " + done.stderr.strip()[-800:])
    return json.loads(done.stdout)


def section(title):
    """One "## " section of SKILL.md."""
    found = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % re.escape(title), (SKILL / "SKILL.md").read_text(), re.M | re.S)
    return found.group(1) if found else ""


# ---------- geometry (#386) ----------
READ = re.compile(r"var\(\s*(--[A-Za-z0-9_-]+)\s*([,)])")
DECLARED = re.compile(r"(--[A-Za-z0-9_-]+)\s*:\s*([^;{}]*)[;}]")


def text_of(file):
    return re.sub(r"/\*.*?\*/", "", file.read_text(), flags=re.S)


def declarations(css):
    out = {}
    for name, value in DECLARED.findall(css):
        out.setdefault(name, []).append(" ".join(value.split()))
    return out


def recipe_reads(where):
    """What the copied stylesheets read without a fallback and do not declare themselves. Independent of tokens.mjs."""
    sheets = [text_of(f) for f in sorted((where / "kit").rglob("*.css")) if f.name not in ("tokens.css", "kit.css")]
    own = {name for css in sheets for name in declarations(css)}
    return {name for css in sheets for name, end in READ.findall(css) if end == ")"} - own


def consumed(where):
    """Every token the recipes reach, with its declared values in order, and the names nothing declares."""
    tokens = declarations(text_of(where / "kit/styles/tokens.css"))
    queue, seen = list(recipe_reads(where)), set()
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        seen.add(name)
        queue += [n for value in tokens.get(name, []) for n, end in READ.findall(value) if end == ")"]
    return {n: tokens[n] for n in seen if n in tokens}, sorted(n for n in seen if n not in tokens)


def derived(config, density):
    rows = json.loads(must(SKILL, SKILL.parent / "ui-geometry/scripts/derive.mjs", "--n", config["n"], "--density", density,
                           "--archetype", config["archetype"], "--kappa", config["kappa"], "--json"))
    return {"--" + row["id"].replace(".", "-"): row["px"] for row in rows}


def geometry_page(where, target):
    tag = '<ui-button variant="primary">Save</ui-button>' if target == "web-components" else '<button data-ui="button" data-variant="primary">Save</button>'
    body = "".join('<div data-density="%s">%s<span data-ui="badge">3</span></div>' % (d, tag) for d in DENSITIES)
    measure = """[...document.querySelectorAll('[data-density]')].map((box) => {
      const [button, badge] = box.children, s = getComputedStyle(button);
      return { height: button.getBoundingClientRect().height, type: parseFloat(s.fontSize), shadow: s.boxShadow, badge: badge.getBoundingClientRect().height };
    })"""
    return {"html": '<!doctype html><html class="light"><link rel="stylesheet" href="kit/styles/kit.css"><body>%s</body></html>' % body,
            "routes": {"kit/": str(where / "kit")}, "steps": [{"eval": measure}]}


def geometry(tmp):
    pages, expect = [], []

    def measure(name, where, target, heights, types, extra=None):
        """Keeps this state of the kit, to be rendered with the others in one browser run."""
        still = tmp / ("page-%d" % len(pages))
        shutil.copytree(str(where / "kit"), str(still / "kit"))
        pages.append(geometry_page(still, target))
        expect.append((name, heights, types, extra))

    for target in TARGETS:
        for mode in ("used", "all"):
            name = "%s, --tokens %s" % (target, mode)
            where = project(tmp / ("%s-%s" % (target, mode)), "button", target, mode)
            before, missing = consumed(where)
            if missing:
                stop("%s: the copy lacks %s before it is regenerated" % (name, missing))
            measure(name + ", as copied", where, target, [28, 32, 36], [14] * 3)
            must(where, "scripts/tokens.mjs")
            after, missing = consumed(where)
            changed = sorted(n for n in before if after.get(n) != before[n])
            report(not missing and not changed, "%s: regenerating keeps the %d properties the recipe reaches" % (name, len(before)),
                   "undeclared %s, changed %s" % (missing, changed))
            code, text = node(where, "scripts/tokens.mjs", "--check")
            report(code == 0, name + ": tokens.mjs --check", text)
            measure(name + ", regenerated", where, target, [28, 32, 36], [14] * 3)
            config = edit_config(where, lambda c: c.update(n=16))
            must(where, "scripts/tokens.mjs")
            rows = [derived(config, d) for d in DENSITIES]
            measure(name + ", n = 16", where, target, [r["--controls-control-h"] for r in rows], [r["--unit-scale-f"] for r in rows])

    # Dependencies beyond the button's own recipe: a style-only recipe, and a token only the config's rings read.
    ring = "--controls-mark-checkbox-box"
    where = project(tmp / "dependencies", "button,badge", "react", "used")
    report(ring not in recipe_reads(where), "fixture: no installed recipe reads " + ring)
    config = edit_config(where, lambda c: c["flatRings"].update({"--raised-shadow-1": "inset 0 0 0 var(%s) red" % ring, "--solid-shadow": "inset 0 0 0 var(%s) red" % ring}))
    must(where, "scripts/tokens.mjs")
    missing = consumed(where)[1]
    report(not missing, "badge and flatRings: every property they reach is declared", missing)
    rows = [derived(config, d) for d in DENSITIES]
    measure("react with a badge and a changed ring", where, "react", [28, 32, 36], [14] * 3,
            ([r["--controls-mark-badge"] for r in rows], [r[ring] for r in rows]))

    # Control: the independent scan, not the generator, must see a declaration go.
    file = where / "kit/styles/tokens.css"
    file.write_text(re.sub(r"--unit-scale-f:[^;]*;", "", file.read_text()))
    missing = consumed(where)[1]
    report(missing == ["--unit-scale-f"], "control: deleting --unit-scale-f is reported", missing)
    measure("control", where, "react", None, None)

    for (name, heights, types, extra), page in zip(expect, browse(pages)):
        rows = page["results"][0] if page["results"] else []
        got = [r["height"] for r in rows], [r["type"] for r in rows]
        if name == "control":
            report(bool(rows) and got[1] != [14] * 3, "control: without --unit-scale-f the label is not 14px", got)
            continue
        report(got == (heights, types) and not page["blocked"], "%s: heights %s, type %s" % (name, heights, types), (got, page["errors"], page["blocked"]))
        if extra:
            report([r["badge"] for r in rows] == extra[0], "%s: badge heights %s" % (name, extra[0]), [r["badge"] for r in rows])
            report(all(" %gpx inset" % px in r["shadow"] for px, r in zip(extra[1], rows)), "%s: rings %s" % (name, extra[1]), [r["shadow"] for r in rows])


# ---------- icons (#387) ----------
def icons(tmp):
    step = re.search(r'mkdir -p "\$out/kit/icons" && cp -R kit/icons/phosphor "\$out/kit/icons/"', section("Restyle"))
    report(bool(step), "SKILL.md > Restyle gives the step that copies the default icon sources")

    def runs(name, where):
        for args in ([], ["--check"]):
            code, text = node(where, "scripts/icons.mjs", *args)
            report(code == 0, "%s: icons.mjs %s" % (name, " ".join(args)), text)

    for target in TARGETS:
        where = project(tmp / target, "button", target)
        before = (where / "kit/styles/icons.css").read_text()
        code, text = node(where, "scripts/icons.mjs")
        report(code != 0 and text.count("is missing") == 15, "control, %s: without the step 15 files are missing" % target, text)
        if step:
            subprocess.run(["bash", "-c", step.group(0)], cwd=str(SKILL), env=dict(ENV, out=str(where)), check=True)
        folder = where / "kit/icons/phosphor"
        report(len(list(folder.glob("*.svg"))) == 15 and (folder / "LICENSE").is_file(), target + ": 15 SVG files and their LICENSE are in the project")
        runs(target + ", default library", where)
        report((where / "kit/styles/icons.css").read_text() == before, target + ": the same icons.css as the copy came with")

    where = tmp / "web-components"
    if (where / "kit/icons/phosphor/check.svg").exists():
        (where / "kit/icons/phosphor/check.svg").unlink()
    code, text = node(where, "scripts/icons.mjs")
    report(code != 0 and text.count("is missing") == 1 and "check: kit/icons/phosphor/check.svg is missing" in text, "control: a removed check.svg fails and is named", text)

    where = project(tmp / "custom", "button")
    (where / "brand-icons").mkdir()
    (where / "brand-icons/tick.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8"><path d="M1 4l2 2 4-4"/></svg>\n')
    edit_config(where, lambda c: c.update(icons={"source": "brand-icons", "library": "Our own", "names": {"check": "tick"}}))
    runs("custom icons.source", where)
    report("M1 4l2 2 4-4" in (where / "kit/styles/icons.css").read_text() and not (where / "kit/icons").exists(), "custom icons.source: its glyph is used, and no Phosphor file is needed")


# ---------- shadow (#388) ----------
SHADOW_READ = """(() => {
  const host = [...document.querySelectorAll('*')].find((el) => el.shadowRoot), el = (host?.shadowRoot ?? document).querySelector('ui-button');
  const s = getComputedStyle(el);
  return { look: { height: el.getBoundingClientRect().height, type: s.fontSize, scheme: s.colorScheme, face: s.backgroundColor, ink: s.color, radius: s.borderRadius },
    scale: s.getPropertyValue('--unit-scale-f'), global: document.styleSheets.length + document.adoptedStyleSheets.length };
})()"""
# Neither a module that fetches before it fills the shadow root nor a stylesheet inside one holds the page's load event back.
SHADOW_WAIT = """(async () => { const drawn = () => [document, ...[...document.querySelectorAll('*')].map((el) => el.shadowRoot).filter(Boolean)].some((root) => root.querySelector('ui-button'));
  for (const end = Date.now() + 5000; !drawn() && Date.now() < end;) await new Promise((done) => setTimeout(done, 20));
  for (const host of document.querySelectorAll('*')) for (const link of host.shadowRoot?.querySelectorAll('link') ?? [])
  if (!link.sheet) await new Promise((done) => { link.onload = link.onerror = done; }); })()"""


def shadow(tmp):
    found = re.search(r"```html\n(.*?)```", section("Create a kit"), re.S)
    report(bool(found) and all(s in found.group(1) for s in ('class="light" data-density="default"', 'data-density="compact"', "attachShadow")),
           "SKILL.md > Create a kit has the shadow root example")
    if failures:
        return
    example = found.group(1)
    where = project(tmp / "shadow", "button", tokens="all")
    shell = '<!doctype html><html lang="en"%s><head>%s</head><body>%s</body></html>'
    link = '<link rel="stylesheet" href="kit/styles/kit.css">'
    adopted = """<div id="panel"></div><script type="module">
      const root = document.querySelector('#panel').attachShadow({ mode: 'open' });
      const sheet = new CSSStyleSheet();
      sheet.replaceSync((await Promise.all(['styles/tokens.css', 'components/button/button.css'].map(async (f) => (await fetch('kit/' + f)).text()))).join('\\n'));
      root.adoptedStyleSheets = [sheet];
      root.innerHTML = `%s`;
    </script>"""
    inner = '<div data-density="%s"><ui-button variant="primary">Test</ui-button></div>'
    names, pages = [], []

    def page(name, html):
        names.append(name)
        pages.append({"html": html, "routes": {"kit/": str(where / "kit")}, "steps": [{"eval": SHADOW_WAIT}, {"eval": SHADOW_READ}]})

    cases = [(theme, density) for theme in ("light", "dark") for density in ("default", "compact")]
    for theme, density in cases:
        html = example.replace('class="light"', 'class="%s"' % theme).replace('data-density="compact"', 'data-density="%s"' % density)
        page("document", shell % (' class="%s" data-density="default"' % theme, link, inner % density))
        page("linked", shell % ("", "", html))
        page("adopted", shell % ("", "", adopted % ('<div class="%s" data-density="default">%s</div>' % (theme, inner % density))))
    page("control", shell % ("", "", example.replace(' data-density="default"', "")))
    results = [p["results"][1] if len(p["results"]) > 1 else stop("%s page: %s" % (n, p["errors"])) for n, p in zip(names, browse(pages))]

    for i, (theme, density) in enumerate(cases):
        doc, linked, sheet = results[3 * i:3 * i + 3]
        want = {"height": 32 if density == "default" else 28, "type": "14px", "scheme": theme}
        good = all(doc["look"][k] == v for k, v in want.items()) and doc["look"]["face"] != "rgba(0, 0, 0, 0)"
        report(good, "document, %s, %s: %spx tall, 14px type, a filled face" % (theme, density, want["height"]), doc)
        for how, got in (("linked kit.css", linked), ("adopted tokens.css and button.css", sheet)):
            report(got["look"] == doc["look"] and got["global"] == 0, "shadow root, %s, %s, %s: as in the document, with no global stylesheet" % (theme, density, how), (got, doc["look"]))
    lost = results[-1]
    report(lost["scale"] == "" and lost["look"]["type"] == "16px", "control: without the default scope --unit-scale-f is empty and the type is 16px", lost)


# ---------- the component sheet (#385) ----------
# The page mounts one view and keeps what the check asks for: `rows`, the events seen per row and the stub calls.
SHEET_PAGE = """<!doctype html><html lang="en" class="light" data-density="default"><head><title>Sheet</title>
<link rel="stylesheet" href="kit/styles/kit.css"></head><body><main></main><script type="module">
  window.events = []; window.calls = [];
  const calls = { save: () => window.calls.push('save'), notify: (on) => window.calls.push('notify ' + on) };
  window.ready = import('./examples/component-sheet.mjs').then(async (module) => { window.documented = module.documented; window.examples = module.examples; window.rows = await module.%s(document.querySelector('main'), calls); });
  window.at = (key) => window.rows.find((r) => r.key === key)?.element;
  for (const type of ['click', 'input', 'change']) document.addEventListener(type, (e) => { const row = window.rows.find((r) => r.row?.status === 'live' && r.element?.contains(e.target)); if (row) window.events.push(row.key + ' ' + type); }, true);
  window.look = (el) => [null, '::before', '::after'].map((p) => { const s = getComputedStyle(el, p); return [s.backgroundColor, s.color, s.outline, s.boxShadow, s.visibility].join(); }).join('|');
</script></body></html>"""
SHEET_ROWS = """(async () => { await window.ready; return { documented: window.documented, given: Object.entries(window.examples).flatMap(([id, by]) => Object.keys(by).map((t) => id + '/' + t)), rows: await Promise.all(window.rows.map(async ({ key, id, target, row, element }) => {
  const m = await fetch(`kit/components/${id}/${id}.manifest.json`).then((r) => r.ok ? r.json() : null).catch(() => null);
  const { mount, ...fields } = row ?? {}, box = element?.getBoundingClientRect();
  const shipped = element && row.status === 'live' && target === 'web-components' ? Object.values(await import(`./kit/components/${id}/${id}.class.js`).catch(() => ({}))).includes(element.constructor) : null;
  const present = !element || !m ? [] : Object.entries(m.parts).filter(([name, p]) => p.kind === 'root' || (p.kind === 'pseudo' ? !['none', 'normal'].includes(getComputedStyle(element, p.pseudo).content) : element.querySelector(`:scope > [data-part="${name}"]`))).map(([name]) => name);
  const figure = document.querySelector(`[data-anatomy="${key}"]`), copy = figure?.querySelector('[inert] > *')?.getBoundingClientRect();
  const labels = (kind) => [...figure.querySelectorAll(`[data-${kind}-label]`)].map((l) => l.getAttribute(`data-${kind}-label`));
  return { key, id, target, row: row ? fields : null, manifest: m, mounted: !!(element && box.width && box.height), shipped, present, size: box && [box.width, box.height],
    anatomy: figure && { enlarged: [copy.width, copy.height], parts: labels('part'), tokens: labels('token'), text: figure.querySelector('[data-part-label="root"]')?.textContent } };
})) }; })()"""
# How the runner brings each state about on a live control. A state it cannot bring about may not be claimed.
EXERCISED = ("hover", "focus-visible", "active", "checked", "disabled")
STATUSES = ("live", "frozen", "proposed", "exempt")


def static_problems(r):
    """What is wrong with one row before it is operated."""
    row, m, out = r["row"], r["manifest"], []
    if row is None:
        return ["it is documented, but no example is registered"]
    if m is None:
        return ["the kit has no component with this id"]
    if row.get("status") not in STATUSES:
        return ["the status %r is not one of %s" % (row.get("status"), ", ".join(STATUSES))]
    status, built = row["status"], m["targets"].get(r["target"])
    if built is None:
        return ["the manifest has no such target"]
    if (built == "built") == (status == "proposed"):
        return ["the example is %s, but the manifest marks the target %s" % (status, built)]
    if status != "live":
        if not row.get("reason"):
            out.append("a %s row gives no reason" % status)
        if status == "frozen" and not r["mounted"]:
            out.append("the mount is empty: nothing matches %s" % row.get("select"))
        return out
    if r["target"] != "web-components":
        return ["this page mounts Web Components only, so a live row is not verified; mark it exempt and name its host"]
    missing = [f for f in ("name", "parts", "states", "key", "event", "call") if not row.get(f)]
    if missing:
        return ["a live row declares no %s" % ", ".join(missing)]
    if not r["mounted"]:
        return ["the mount is empty: nothing matches %s" % row["select"]]
    if not r["shipped"]:
        out.append("the mounted element is not the kit's shipped class")
    for kind, claimed, declared in (("part", row["parts"], m["parts"]), ("state", row["states"], m["states"]), ("key", [row["key"]], m["keys"]), ("event", [row["event"]], m["events"])):
        out += ["the %s %r is not in the manifest" % (kind, c) for c in claimed if c not in declared]
    out += ["the part %r is declared, but the mounted element has none" % p for p in row["parts"] if p in m["parts"] and p not in r["present"]]
    out += ["the part %r is mounted, but the row does not list it" % p for p in r["present"] if p not in row["parts"]]
    out += ["the runner has no way to show the state %r" % s for s in row["states"] if s in m["states"] and s not in EXERCISED]
    return out


def sheet_page(kit, examples, view):
    return {"html": SHEET_PAGE % view, "routes": {"kit/": str(kit), "examples/": str(examples), "references/": str(SKILL / "references")}, "steps": [{"eval": SHEET_ROWS}]}


def live_steps(r, conditions):
    """Named steps that operate one live control: real pointer and keys, then the same on the disabled control."""
    key, row = r["key"], r["row"]
    at = "at(%s)" % json.dumps(key)
    press = " " if row["key"] == "Space" else row["key"]
    read = "({ events: events.splice(0), calls: calls.splice(0) })"

    def see(state):
        return {"eval": "({ on: %s.matches(%s), look: look(%s) })" % (at, json.dumps(conditions[state]), at)}
    synthetic = "for (const key of ['Enter', ' ']) for (const type of ['keydown', 'keyup']) %s.dispatchEvent(new KeyboardEvent(type, { key, bubbles: true, cancelable: true }))" % at
    return [("ax", {"ax": at}), ("", {"away": True}), ("rest", {"eval": "look(%s)" % at}),
            ("", {"hover": at}), ("hover", see("hover")), ("", {"away": True}),
            ("reached", {"tabTo": at}), ("focus-visible", see("focus-visible")), ("focused", {"eval": "look(%s)" % at}),
            ("", {"eval": read}), ("", {"down": press}), ("active", see("active")), ("", {"up": press}), ("released", see("active")),
            ("action", {"eval": read}), ("", {"eval": "document.activeElement.blur()"}), ("checked", see("checked")), ("settled", {"eval": "look(%s)" % at}),
            ("", {"eval": "%s.setAttribute('disabled', '')" % at}), ("disabled", see("disabled")),
            ("", {"click": at}), ("", {"eval": synthetic}), ("dead", {"eval": read}),
            ("", {"eval": "%s.removeAttribute('disabled')" % at}), ("", {"away": True})]


def live_problems(r, got):
    """What operating one live control showed, held against its row and its manifest."""
    row, m, out = r["row"], r["manifest"], []
    if got["ax"]["name"] != row["name"]:
        out.append("the accessible name is %r, not %r" % (got["ax"]["name"], row["name"]))
    if got["ax"]["role"] != m["role"]:
        out.append("the role is %r, not %r" % (got["ax"]["role"], m["role"]))
    if not got["reached"]:
        out.append("Tab does not reach it")
    before = {"hover": "rest", "focus-visible": "rest", "active": "focused", "checked": "rest", "disabled": "settled"}
    for state in (s for s in row["states"] if s in before):
        if not got[state]["on"]:
            out.append("the state %r did not hold when it was brought about" % state)
        elif got[state]["look"] == got[before[state]]:
            out.append("the state %r changes nothing that is painted" % state)
    if "active" in row["states"] and got["released"]["on"]:
        out.append("the press is still held after the key came up")
    others = [e for e in got["action"]["events"] if not e.startswith(r["key"] + " ")]
    if got["action"]["events"].count("%s %s" % (r["key"], row["event"])) != 1:
        out.append("%s dispatched %s, not one %s" % (row["key"], got["action"]["events"], row["event"]))
    if others or got["action"]["calls"] != [row["call"]]:
        out.append("%s caused %s, not %r alone" % (row["key"], others + got["action"]["calls"], row["call"]))
    if "disabled" in row["states"] and (got["dead"]["events"] or got["dead"]["calls"]):
        out.append("disabled, it still acts: %s" % (got["dead"]["events"] + got["dead"]["calls"]))
    if r["anatomy"]:
        w, h = r["size"]
        a = r["anatomy"]
        if a["parts"] != row["parts"] or a["tokens"] != m["tokens"]:
            out.append("the anatomy labels are not the declared parts and tokens")
        if a["text"] != "root: %s × %spx" % tuple("%g" % round(v, 1) for v in (w, h)):
            out.append("the anatomy says %r, but the control is %g by %g" % (a["text"], w, h))
        if any(abs(big - 3 * small) > 0.5 for big, small in zip(a["enlarged"], (w, h))):
            out.append("the anatomy is not the control enlarged three times")
    return out


def examine(kit, views):
    """Mounts each (examples folder, view) and gives [(problems, coverage, rows)]. Only a verified row counts as live."""
    conditions = {s["id"]: s["condition"] for s in json.loads((SKILL / "references/states.json").read_text())["states"]}
    found = []
    for (_, view), page in zip(views, browse([sheet_page(kit, *v) for v in views])):
        outside = [url for url in page["blocked"] if not url.startswith("http://kit.test/")]
        if not page["results"] or page["errors"] or outside:
            stop("the %s did not mount: %s" % (view, page["errors"] + outside))
        found.append(page["results"][0])
    plans, pages = [], []
    for (examples, view), page in zip(views, found):
        static = {r["key"]: static_problems(r) for r in page["rows"]}
        plan = [(r, live_steps(r, conditions)) for r in page["rows"] if (r["row"] or {}).get("status") == "live" and r["shipped"] and r["mounted"]]
        plans.append((static, plan))
        spec = sheet_page(kit, examples, view)
        spec["steps"] += [step for _, steps in plan for _, step in steps]
        pages.append(spec)
    out = []
    for page, (static, plan), run in zip(found, plans, browse(pages)):
        at, problems = 1, {k: list(v) for k, v in static.items()}
        if run["errors"]:
            stop("operating the examples failed: %s" % run["errors"])
        for r, steps in plan:
            if r["row"].get("key"):
                got = {name: value for (name, _), value in zip(steps, run["results"][at:at + len(steps)]) if name}
                if all(r["row"].get(f) for f in ("name", "states", "event", "call")):
                    problems[r["key"]] += live_problems(r, got)
            at += len(steps)
        for key in page["given"]:
            if key not in page["documented"]:
                problems.setdefault(key, []).append("it has an example, but it is not in the documented list")
        coverage = {s: [r["key"] for r in page["rows"] if (r["row"] or {}).get("status") == s and not problems[r["key"]]] for s in STATUSES}
        out.append((["%s: %s" % (k, p) for k, list_ in problems.items() for p in list_], coverage, page["rows"]))
    return out


# Each control changes the sample map in a scratch copy: (name, [(old, new)], what must be reported).
SHEET_CONTROLS = [
    ("missing example", [(r"    'web-components': \{ status: 'live', mount: composition, select: 'ui-button'.*\n", "")],
     "button/web-components: it is documented, but no example is registered"),
    ("empty mount", [("mount: composition, select: 'ui-button'", "mount: () => {}, select: 'ui-button'")],
     "button/web-components: the mount is empty: nothing matches ui-button"),
    ("renamed control", [(">Save draft</ui-button>", ">Save</ui-button>")],
     "button/web-components: the accessible name is 'Save', not 'Save draft'"),
    ("missing part", [('type="submit" variant', 'type="button" variant')],
     "button/web-components: the part 'submit' is declared, but the mounted element has none"),
    ("unsupported state", [("'active', 'disabled'\\], key: 'Enter'", "'active', 'pressed', 'disabled'], key: 'Enter'")],
     "button/web-components: the state 'pressed' is not in the manifest"),
    ("hand-written replica", [('<ui-button ', '<button '), ("</ui-button>", "</button>"), ("select: 'ui-button'", "select: 'form > button'")],
     "button/web-components: the mounted element is not the kit's shipped class"),
    ("coupled actions", [("=> calls.notify\\(", "=> calls.save() + calls.notify(")],
     "checkbox/web-components: Space caused ['save', 'notify true'], not 'notify true' alone"),
    ("action while disabled", [("form.addEventListener\\('submit'", "form.addEventListener('keydown', () => calls.save()); form.addEventListener('submit'")],
     "button/web-components: disabled, it still acts: ['save', 'save']"),
    ("frozen row called live", [("status: 'frozen'", "status: 'live'")],
     "badge/web-components: a live row declares no name, parts, states, key, event, call"),
    ("proposed row called live", [("status: 'proposed'", "status: 'live'")],
     "button/solid: the example is live, but the manifest marks the target planned"),
    ("exempt row called live", [("status: 'exempt'", "status: 'live'")],
     "button/react: this page mounts Web Components only, so a live row is not verified; mark it exempt and name its host"),
]


def sheet(tmp, examples=None, kit=None):
    own = examples is not None
    if kit is None:
        # The whole kit, copied as it is: manifests.mjs asks for the files of every target a manifest calls built.
        where = tmp / "sheet"
        for folder in ("kit", "scripts", "references"):
            shutil.copytree(str(SKILL / folder), str(where / folder), ignore=shutil.ignore_patterns("__pycache__"))
        kit = where / "kit"
        for name in ("no guide", "a guide beside it"):
            code, text = node(where, "scripts/manifests.mjs", "--check")
            report(code == 0, "a kit with %s passes manifests.mjs --check" % name, text)
            shutil.copytree(str(SKILL / "examples"), str(where / "examples"), dirs_exist_ok=True)
        registered = {c["id"] for c in json.loads((kit / "registry.json").read_text())["components"]}
    sample = examples or SKILL / "examples/component-sheet.mjs"
    folders = tmp / "maps"

    def map_folder(name, text):
        (folders / name).mkdir(parents=True)
        (folders / name / "component-sheet.mjs").write_text(text)
        return folders / name
    source = sample.read_text()
    good = map_folder("as written", source)
    views = [(good, "guide"), (good, "sheet")]
    if not own:
        for name, changes, _ in SHEET_CONTROLS:
            text = source
            for old, new in changes:
                text, n = re.subn(old, lambda _: new, text, count=1)
                if n != 1:
                    stop("control %r no longer matches the sample map: %s" % (name, old))
            views.append((map_folder(name, text), "sheet"))
    results = examine(kit, views)

    for (_, view), (problems, coverage, rows) in zip(views[:2], results):
        report(not problems, "%s: every documented example matches its manifest" % view, "\n     " + "\n     ".join(problems))
        for key in coverage["live"]:
            r = next(r for r in rows if r["key"] == key)
            row = r["row"]
            unseen = [s for s in r["manifest"]["states"] if s not in row["states"]]
            print("     %s %s: %s gives one %s and only %r; disabled, nothing. States %s%s" % (view, key, row["key"], row["event"], row["call"],
                  ", ".join(row["states"]), "; not shown: " + ", ".join(unseen) if unseen else ""))
        print("     coverage of the %s: %s" % (view, " · ".join("%s %d%s" % (s, len(keys), " (%s)" % ", ".join(keys) if keys else "") for s, keys in coverage.items())))
    if own:
        return
    counts = {s: len(keys) for s, keys in results[1][1].items()}
    report(counts == {"live": 2, "frozen": 1, "proposed": 1, "exempt": 1}, "each status is counted by itself", counts)
    report(all(r["id"] in registered for r in results[1][2]), "every example id is in the registry")
    for (name, _, wanted), (problems, coverage, _) in zip(SHEET_CONTROLS, results[2:]):
        key = wanted.split(":")[0]
        report(wanted in problems and key not in coverage["live"], "control, %s: %s" % (name, wanted), problems)


CHECKS = {"geometry": geometry, "icons": icons, "shadow": shadow, "sheet": sheet}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("check", choices=sorted(CHECKS))
    parser.add_argument("--examples", type=Path, help="a project's own component-sheet.mjs (sheet only)")
    parser.add_argument("--kit", type=Path, help="the kit folder that map is for (sheet only)")
    args = parser.parse_args()
    if (args.examples is None) != (args.kit is None) or (args.kit and args.check != "sheet"):
        parser.error("--examples and --kit go together, with the sheet check")
    with tempfile.TemporaryDirectory(prefix="verify-kit-") as tmp:
        CHECKS[args.check](Path(tmp).resolve(), **({"examples": args.examples.resolve(), "kit": args.kit.resolve()} if args.kit else {}))
    print("%s: %s" % (args.check, "%d failure(s)" % len(failures) if failures else "all hold"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
