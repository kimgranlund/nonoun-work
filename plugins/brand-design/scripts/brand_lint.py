#!/usr/bin/env python3
"""brand-lint — structural brand-smell checker (the mechanizable slice of the Foundation Canon's "bullshit filter").

SCOPE (be honest): this checks only PATTERN-MATCHABLE STRUCTURAL smells —
archetype language, the vision/mission/values template, fictional personas, brand-DNA/essence
word-clouds, and values stated without trade-offs. It does NOT judge cultural authority or
"is this on brand" — that is irreducible judgment and lives in the brand-methodology skill +
the council. A clean brand-lint says "no structural tells," never "this brand is good."

Usage:
  brand-lint <file.md>...     # lint files (put `--` before a name that starts with a dash)
  brand-lint --tree <dir>     # lint every .md file under a directory, whatever its name holds
  brand-lint -                # lint stdin
  brand-lint --hook           # PostToolUse hook mode: read event JSON on stdin, lint the
                              #   written .md/.txt file, print advisory findings, ALWAYS exit 0
  brand-lint corpus-init <corpus-dir> --convention {flat|folder}
                              # scaffold step: write the corpus manifest (00-meta), keep an existing one
  brand-lint --corpus <corpus-dir>
                              # check the corpus manifest; exit 1 if it is missing or malformed

Exit codes of the lint forms: 0 = every selected file was read and none has a finding; 1 = every selected file
was read and at least one has a finding (advisory: the caller decides); 2 = the review is incomplete (a path or
directory could not be read, or nothing was selected) or the usage is wrong. 2 outranks 1, and the findings of
the files that could be read are still printed. Each failed path is named on stderr.

The corpus manifest is one small JSON file in the 00-meta layer: 00-meta/corpus.json (folder) or
00-meta--corpus.json (flat). It records the corpus layout version, its convention, and the
brand-design kit version that created it, plus an optional `include` object (`skills` and `agents`
arrays of project-root-relative paths that brand_stamp.py carries into the plugin and skill forms;
an absolute or `..` path is malformed) (skills/brand-corpus/references/corpus-architecture.md).
Stdlib only (Python 3.8+).
"""
import datetime
import json
import os
import re
import sys

SMELLS = [
    ("ARCHETYPE",
     re.compile(r"\b(brand\s+archetypes?|(?:the\s+)?(hero|sage|outlaw|magician|innocent|explorer|ruler|creator|caregiver|everyman|jester|lover)\s+archetype|(?:12|twelve)\s+archetypes)\b", re.I),
     "the Foundation Canon rejects archetypes — they substitute a borrowed taxonomy for specific cultural research"),
    ("VMV-TEMPLATE",
     re.compile(r"\b(vision,?\s+mission,?\s+(?:and\s+)?values|mission\s+statement|our\s+mission\s+is\s+to|our\s+vision\s+is\b|core\s+values\s*:)", re.I),
     "the vision/mission/values template is a corporate default, not a brand foundation — name the cultural conviction instead"),
    ("PERSONA",
     re.compile(r"\b((buyer|user|customer|audience)\s+personas?\b|meet\s+[A-Z][a-z]+,?\s+(?:a\s+)?\d{2}[\s-]?year[\s-]?old)", re.I),
     "demographic personas are market research, not cultural research — they describe what customers do, not what the world means"),
    ("BRAND-DNA",
     re.compile(r"\bbrand\s+(dna|essence)\b", re.I),
     "brand DNA / essence word-clouds assert distinctiveness without earning it through cultural depth"),
]

EMPTY_VALUES = {
    "integrity", "excellence", "innovation", "passion", "quality", "respect",
    "teamwork", "authenticity", "trust", "collaboration", "accountability", "transparency",
}
# Contrastive constructions only — a real value names what it gives up. Bare " not "/" before "
# were dropped: any incidental negation must not defuse a genuine empty-values list.
TRADEOFF_MARKERS = (" over ", " instead of ", "we choose", "even when", "at the expense",
                    "rather than", " never ", " refuse", " sacrifice", " trade ")


BULLET = re.compile(r"^(\s*)([-*•+]|\d+[.)])\s+\S")
RULE = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")  # a thematic break such as `* * *` is not a bullet
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
VMV_TITLE = re.compile(r"^(?:\d+[.)]\s+)?(?:our\s+)?(?:core\s+)?(vision|mission|values)\s*:?$", re.I)


def _marker(line):
    """A bullet's marker kind (`-`, `*`, `.` for `1.`), or None when the line is no bullet."""
    m = BULLET.match(line)
    return m.group(2)[-1] if m and not RULE.match(line) else None


def _blocks(lines):
    """The text blocks as [(first line number, lines)]. A blank line or a heading starts a new block, but a list
    stays one block across blank lines: its sibling bullets, their indented text, and an intro line that ends in
    a colon. So a loose list and a compact one read the same."""
    blocks, cur, start, marker, gap = [], [], 0, None, False
    for i, line in enumerate(lines, 1):
        if not line.strip():
            gap = bool(cur)
            continue
        kind = _marker(line)
        if cur and HEADING.match(line):
            joins = False
        elif not gap:
            joins = True
        elif marker:
            joins = kind == marker or bool(re.match(r" {2,}|\t", line))
        else:
            joins = bool(kind) and cur[-1].rstrip().rstrip("*_").endswith(":")
        if cur and not joins:
            blocks.append((start, cur))
            cur, marker = [], None
        if not cur:
            start = i
        elif gap:
            cur.append("")
        cur.append(line)
        marker = marker or kind
        gap = False
    if cur:
        blocks.append((start, cur))
    return blocks


def _vmv_headings(lines):
    """The first of three consecutive sibling headings titled Vision, Mission and Values, in any order, as
    (line number, line), or None. Siblings share a level and a parent section; deeper headings do not separate
    them, and headings inside a code fence do not count."""
    runs, fence = {}, None  # level -> [(title or None, line number)] in the current parent section
    for i, line in enumerate(lines, 1):
        f = FENCE.match(line)
        if f and fence is None:
            fence = f.group(1)
            continue
        if fence is not None:
            if f and f.group(1).startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
            continue
        h = HEADING.match(line)
        if not h:
            continue
        level = len(h.group(1))
        runs = {lv: run for lv, run in runs.items() if lv <= level}
        title = VMV_TITLE.match(h.group(2).strip("*_ "))
        run = runs.setdefault(level, [])
        run.append((title.group(1).lower() if title else None, i))
        if {t for t, _ in run[-3:]} == {"vision", "mission", "values"}:
            first = run[-3][1]
            return first, lines[first - 1]
    return None


def lint_text(text):
    findings = []
    lines = text.splitlines()
    for i, line in enumerate(lines, 1):
        for name, rx, why in SMELLS:
            m = rx.search(line)
            if m:
                snippet = line.strip()[:90]
                findings.append((name, i, snippet, why))
    # doc-level: the same template spread over three sibling headings
    vmv = _vmv_headings(lines)
    if vmv:
        name, _, why = next(s for s in SMELLS if s[0] == "VMV-TEMPLATE")
        findings.append((name, vmv[0], vmv[1].strip()[:90] + " (sibling vision, mission and values headings)", why))
    # doc-level: a VALUES LIST stated without trade-offs. Localized to a single block (not scattered
    # across unrelated prose) AND only when the block reads like a values list — so ordinary use of
    # "quality"/"excellence"/"innovation" in unrelated sentences doesn't trip it (Scott W. N1).
    for start, blk_lines in _blocks(lines):
        blk = "\n".join(blk_lines)
        blow = blk.lower()
        present = {v for v in EMPTY_VALUES if re.search(r"\b" + re.escape(v) + r"\b", blow)}
        looks_like_values = ("value" in blow) or bool(re.search(r"(?m)^\s*[-*•\d]", blk))
        if len(present) >= 3 and looks_like_values and not any(mk in blow for mk in TRADEOFF_MARKERS):
            at = next(n for n, ln in enumerate(lines[start - 1:], start)
                      if any(re.search(r"\b" + v + r"\b", ln.lower()) for v in present))
            findings.append(("VALUES-WITHOUT-TRADEOFFS", at,
                             "values: " + ", ".join(sorted(present)[:6]),
                             "values that exclude nothing are not values — a real value names what the brand gives up for it"))
            break
    return findings


# Corpus manifest (00-meta). LAYOUT_VERSION names the corpus layout this kit writes; raise it when the
# layer set or the naming conventions change, so an upgrade tool can tell an older corpus apart.
LAYOUT_VERSION = 1
MANIFEST = {"folder": os.path.join("00-meta", "corpus.json"), "flat": "00-meta--corpus.json"}
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")


def _kit_version():
    """brand-design's own version, read from the plugin manifest next to this script."""
    pj = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".claude-plugin", "plugin.json")
    with open(pj, encoding="utf-8") as fh:
        return json.load(fh)["version"]


def corpus_init(corpus, convention):
    """Write the corpus manifest for a new corpus. An existing manifest is kept, never overwritten."""
    if convention not in MANIFEST:
        print(f"brand-lint: --convention must be flat or folder, got {convention!r}", file=sys.stderr)
        return 2
    present = [c for c, rel in MANIFEST.items() if os.path.exists(os.path.join(corpus, rel))]
    if present:
        print(f"brand-lint: corpus manifest already present ({MANIFEST[present[0]]}); left as is")
        return 0
    path = os.path.join(corpus, MANIFEST[convention])
    os.makedirs(os.path.dirname(path) or corpus, exist_ok=True)
    manifest = {
        "layout_version": LAYOUT_VERSION,
        "convention": convention,
        "kit": {"plugin": "brand-design", "version": _kit_version()},
        "created": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
    }
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(manifest, indent=2) + "\n")
    print(f"brand-lint: wrote corpus manifest {path}")
    return 0


INCLUDE_KINDS = ("skills", "agents")


def include_problems(inc):
    """Problems with a manifest's optional `include` object ([] = ok): `skills` and `agents` arrays of
    paths relative to the project root, which brand_stamp.py copies into the plugin and skill forms."""
    if not isinstance(inc, dict):
        return [f"include must be an object with skills and agents arrays, got {inc!r}"]
    bad = [f"include has an unknown key {k!r} (expected skills, agents)" for k in inc if k not in INCLUDE_KINDS]
    for kind in INCLUDE_KINDS:
        paths = inc.get(kind, [])
        if not isinstance(paths, list):
            bad.append(f"include.{kind} must be a list of paths, got {paths!r}")
            continue
        for p in paths:
            if not isinstance(p, str) or not p.strip():
                bad.append(f"include.{kind} entries must be non-empty path strings, got {p!r}")
            elif os.path.isabs(p) or p.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", p):
                bad.append(f"include.{kind} path must be relative to the project root, got {p!r}")
            elif ".." in re.split(r"[\\/]", p):
                bad.append(f"include.{kind} path must not climb out with '..', got {p!r}")
    return bad


def lint_corpus(corpus):
    """Findings for the corpus manifest: [(code, rel_path, message)]. Empty means present and well formed."""
    present = [c for c, rel in MANIFEST.items() if os.path.isfile(os.path.join(corpus, rel))]
    if not present:
        return [("CORPUS-MANIFEST-MISSING", MANIFEST["folder"],
                 f"no corpus manifest; run `brand_lint.py corpus-init <corpus> --convention flat|folder` "
                 f"to write {MANIFEST['folder']} (folder) or {MANIFEST['flat']} (flat)")]
    if len(present) > 1:
        return [("CORPUS-MANIFEST-MALFORMED", MANIFEST["folder"],
                 f"both {MANIFEST['folder']} and {MANIFEST['flat']} exist; a corpus keeps one manifest")]
    where = present[0]
    rel = MANIFEST[where]
    bad = []
    try:
        with open(os.path.join(corpus, rel), encoding="utf-8") as fh:
            m = json.load(fh)
    except (OSError, ValueError) as e:
        return [("CORPUS-MANIFEST-MALFORMED", rel, f"not valid JSON: {e}")]
    if not isinstance(m, dict):
        return [("CORPUS-MANIFEST-MALFORMED", rel, "not a JSON object")]
    lv = m.get("layout_version")
    if isinstance(lv, bool) or not isinstance(lv, int) or lv < 1:
        bad.append(f"layout_version must be a positive integer, got {lv!r}")
    conv = m.get("convention")
    if conv not in MANIFEST:
        bad.append(f"convention must be flat or folder, got {conv!r}")
    elif conv != where:
        bad.append(f"convention is {conv!r} but the manifest sits at the {where} path {rel}")
    kit = m.get("kit")
    if not isinstance(kit, dict):
        bad.append(f"kit must be an object with plugin and version, got {kit!r}")
    else:
        if not isinstance(kit.get("plugin"), str) or not kit["plugin"]:
            bad.append(f"kit.plugin must be a non-empty string, got {kit.get('plugin')!r}")
        if not isinstance(kit.get("version"), str) or not VERSION_RE.match(kit["version"]):
            bad.append(f"kit.version must be a version string, got {kit.get('version')!r}")
    if "include" in m:
        bad += include_problems(m["include"])
    return [("CORPUS-MANIFEST-MALFORMED", rel, b) for b in bad]


def _render(path, findings):
    out = [f"brand-lint: {len(findings)} structural smell(s) in {path}"]
    for name, ln, snip, why in findings:
        out.append(f"  [{name}] line {ln}: {snip}")
        out.append(f"      → {why}")
    return "\n".join(out)


def _tree_files(root):
    """(files, errors): every .md file under root, sorted, and (path, reason) for each directory that could not
    be listed. A linked directory is walked once; `.git` is skipped."""
    files, errors, seen = [], [], set()

    def failed(e):
        errors.append((e.filename or root, e.strerror or str(e)))

    for dp, dirs, names in os.walk(root, onerror=failed, followlinks=True):
        real = os.path.realpath(dp)
        if real in seen:
            dirs[:] = []
            continue
        seen.add(real)
        dirs[:] = sorted(d for d in dirs if d != ".git")
        files += [os.path.join(dp, n) for n in names if n.lower().endswith(".md")]
    return sorted(files), errors


def _lint_files(paths, errors=()):
    """Lint every path and return the exit code: 2 when any path failed, else 1 on a finding, else 0."""
    failed, any_found = list(errors), False
    for path in paths:
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError) as e:
            failed.append((path, e))
            continue
        findings = lint_text(text)
        if findings:
            any_found = True
            print(_render(path, findings))
        else:
            print(f"brand-lint: clean — {path}")
    for path, why in failed:
        print(f"brand-lint: cannot read {path}: {why}", file=sys.stderr)
    if failed:
        print(f"brand-lint: INCOMPLETE: {len(failed)} path(s) not reviewed; this is not a clean result", file=sys.stderr)
        return 2
    return 1 if any_found else 0


def _hook():
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    ti = event.get("tool_input", {}) or {}
    path = ti.get("file_path", "") or ""
    if not path.lower().endswith((".md", ".txt", ".mdx")):
        return 0  # only brand artifacts (prose); stay quiet otherwise
    text = ti.get("content")
    if text is None:
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            return 0
    findings = lint_text(text)
    if findings:
        print("⚠ brand-lint (advisory — structural smells only, not a cultural verdict):")
        print(_render(path, findings))
    return 0  # advisory: never block a write


def selftest():
    import io
    import os
    import tempfile
    fails = []

    def expect(cond, msg):
        if not cond:
            fails.append(msg)

    # lint_text: reverse control — ordinary brand prose must come back clean
    clean = ("The studio ships one accent color and says no to the rest. Terracotta over blue, "
             "always. The mark stays quiet so the work can be loud.\n")
    expect(lint_text(clean) == [], f"clean prose flagged (false positive): {lint_text(clean)}")

    # inversion fixtures — each structural smell must be caught by name
    cases = {
        "ARCHETYPE": "Our brand speaks as the Sage archetype, wise and knowing.\n",
        "VMV-TEMPLATE": "Our mission is to empower creators everywhere.\n",
        "PERSONA": "Meet Sarah, a 34-year-old marketing manager who loves productivity apps.\n",
        "BRAND-DNA": "This captures our brand DNA in one word cloud.\n",
    }
    for code, text in cases.items():
        names = {f[0] for f in lint_text(text)}
        expect(code in names, f"missed {code} smell in {text!r}")

    # VALUES-WITHOUT-TRADEOFFS: doc-level, localized to a values-shaped block
    values_no_tradeoff = "Our values:\n- integrity\n- excellence\n- innovation\n"
    expect(any(f[0] == "VALUES-WITHOUT-TRADEOFFS" for f in lint_text(values_no_tradeoff)),
           "values list with no trade-off language was not flagged")
    # reverse control: the same three empty-values words, but WITH a trade-off marker, must NOT flag
    values_with_tradeoff = "Our values:\n- integrity\n- excellence\n- innovation, chosen over speed\n"
    expect(not any(f[0] == "VALUES-WITHOUT-TRADEOFFS" for f in lint_text(values_with_tradeoff)),
           "a values list WITH trade-off language was wrongly flagged")
    # reverse control: incidental, non-values use of the same words must not trip the doc-level check
    incidental = "The build has excellent test coverage. Quality tooling caught the innovation regression.\n"
    expect(not any(f[0] == "VALUES-WITHOUT-TRADEOFFS" for f in lint_text(incidental)),
           "incidental prose (not a values list) was wrongly flagged as VALUES-WITHOUT-TRADEOFFS")

    # equivalent Markdown: a loose list reads like the compact one, at the line of its first empty value
    def at(code, text):
        return [f[1] for f in lint_text(text) if f[0] == code]

    def loose(text):
        return text.replace("\n", "\n\n")

    vals, vmv = "VALUES-WITHOUT-TRADEOFFS", "VMV-TEMPLATE"
    for label, text, want in (
            ("compact list", values_no_tradeoff, [2]), ("loose list", loose(values_no_tradeoff), [3]),
            ("blank line only after the intro", values_no_tradeoff.replace(":\n", ":\n\n"), [3]),
            ("list under a heading", "## Values\n\n* integrity\n\n* excellence\n\n* innovation\n", [3]),
            ("loose numbered list", "1. integrity\n\n2. excellence\n\n3. innovation\n", [1]),
            ("item text between bullets", "- integrity\n\n  We keep our word.\n\n- excellence\n\n- innovation\n", [1]),
            ("compact trade-off", values_with_tradeoff, []), ("loose trade-off", loose(values_with_tradeoff), []),
            ("trade-off in item text", "- integrity\n\n  chosen over speed\n\n- excellence\n\n- innovation\n", []),
            ("trade-off in the intro", "Our values, chosen over speed:\n\n- integrity\n\n- excellence\n\n- innovation\n", []),
            ("an unrelated trade-off before the list", "Red over blue.\n\n- integrity\n\n- excellence\n\n- innovation\n", [3]),
            ("unrelated sections", "## Hiring\n\n- integrity\n\n## Build\n\n- excellence\n\n## Lab\n\n- innovation\n", []),
            ("unrelated compact sections", "## Hiring\n- integrity\n## Build\n- excellence\n## Lab\n- innovation\n", []),
            ("lists split by a paragraph", "- integrity\n\nThe build:\n\n- excellence\n\nThe lab.\n\n- innovation\n", []),
            ("incidental prose", loose(incidental.replace(". ", ".\n")), [])):
        expect(at(vals, text) == want, f"{label}: {vals} at {at(vals, text)}, want {want}")
    headings = "## Vision\nOur future is open.\n## Mission\nServe teams.\n## Values\nOpenness.\n"
    for label, text, want in (
            ("one line", "Intro.\n\nVision, mission and values\n", [3]), ("sibling headings", headings, [1]),
            ("loose sibling headings", "# Brand\n\n" + loose(headings), [3]),
            ("another order and level", "# B\n### Our Mission\n#### Why\n### Our Vision\n### Core Values ###\n", [2]),
            ("mixed levels", headings.replace("## Mission", "### Mission"), []),
            ("an unrelated sibling between", headings.replace("## Mission", "## Team\nUs.\n## Mission"), []),
            ("different parent sections", "# A\n## Vision\n## Mission\n# B\n## Values\n", []),
            ("longer titles", "## Vision tests\n## Mission control\n## Values in JSON\n", []),
            ("a code fence", "```md\n" + headings + "```\n", []),
            ("incidental words", "The mission was long.\n\nHer vision is sharp.\n\nThe values are integers.\n", [])):
        expect(at(vmv, text) == want, f"{label}: {vmv} at {at(vmv, text)}, want {want}")

    # _hook(): the equivalent forms are reported from the event content and still exit 0
    old_stdin, old_stdout = sys.stdin, sys.stdout
    sys.stdin = io.StringIO(json.dumps({"tool_input": {"file_path": "brand.md",
                                                       "content": headings + "\n" + loose(values_no_tradeoff)}}))
    sys.stdout = io.StringIO()
    try:
        rc_eq, eq_out = _hook(), sys.stdout.getvalue()
    finally:
        sys.stdin, sys.stdout = old_stdin, old_stdout
    expect(rc_eq == 0 and vals in eq_out and vmv in eq_out,
           f"--hook on loose values and sibling headings: exit {rc_eq}, {eq_out!r}")

    # _hook(): advisory only — a smelly write is reported but NEVER blocks (always exit 0)
    with tempfile.TemporaryDirectory() as td:
        smelly = os.path.join(td, "brand.md")
        open(smelly, "w", encoding="utf-8").write(cases["ARCHETYPE"])
        event = json.dumps({"tool_input": {"file_path": smelly}})
        old_stdin, old_stdout = sys.stdin, sys.stdout
        sys.stdin, sys.stdout = io.StringIO(event), io.StringIO()
        try:
            rc = _hook()
            hook_out = sys.stdout.getvalue()
        finally:
            sys.stdin, sys.stdout = old_stdin, old_stdout
        expect(rc == 0, f"--hook mode must always exit 0 (advisory), got {rc}")
        expect("ARCHETYPE" in hook_out, "--hook mode did not report the structural smell it found")

        # a non-.md/.txt/.mdx write is skipped entirely (not brand prose)
        pyfile = os.path.join(td, "script.py")
        open(pyfile, "w", encoding="utf-8").write(cases["ARCHETYPE"])
        event2 = json.dumps({"tool_input": {"file_path": pyfile}})
        sys.stdin, sys.stdout = io.StringIO(event2), io.StringIO()
        try:
            rc2 = _hook()
        finally:
            sys.stdin, sys.stdout = old_stdin, old_stdout
        expect(rc2 == 0, "--hook mode on a non-prose file must still exit 0")

        # malformed hook event (not valid JSON) must not crash — advisory, exit 0
        sys.stdin, sys.stdout = io.StringIO("not json{{{"), io.StringIO()
        try:
            rc3 = _hook()
        finally:
            sys.stdin, sys.stdout = old_stdin, old_stdout
        expect(rc3 == 0, "--hook mode on a malformed event must not crash (exit 0)")

    # main(): file-arg mode — a smelly file exits 1, a clean file exits 0
    with tempfile.TemporaryDirectory() as td:
        bad = os.path.join(td, "bad.md")
        good = os.path.join(td, "good.md")
        open(bad, "w", encoding="utf-8").write(cases["PERSONA"])
        open(good, "w", encoding="utf-8").write(clean)
        old_stdout, old_stderr = sys.stdout, sys.stderr
        sys.stdout, sys.stderr = io.StringIO(), io.StringIO()
        try:
            rc_bad = main([bad])
            rc_good = main([good])
        finally:
            sys.stdout, sys.stderr = old_stdout, old_stderr
        expect(rc_bad == 1, "main() did not exit 1 on a file with a real structural smell")
        expect(rc_good == 0, "main() did not exit 0 on a clean file")

    # file selection and the 0/1/2 contract (issue #455), as a caller runs it; a real process, so an
    # unwanted stdin read is visible: the sentinel on stdin holds a smell and must never be reported
    import subprocess

    def cli(cwd, *argv):
        r = subprocess.run([sys.executable, "-I", os.path.abspath(__file__), *argv], cwd=cwd, text=True,
                           encoding="utf-8", input=cases["BRAND-DNA"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        expect("<stdin>" not in r.stdout, f"{argv} read stdin")
        return r.returncode, r.stdout, r.stderr

    with tempfile.TemporaryDirectory() as td:
        def put(rel, text):
            path = os.path.join(td, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            return path

        smelly = put("corpus/01-foundation/Brand Values.md", "Our values: integrity, excellence, innovation.\n")
        plain = put("clean/lamps.md", "We sell lamps.\n")
        put("none/notes.txt", "not Markdown\n")
        for argv, want, found, failed in (
                (["--tree", "corpus"], 1, True, None), (["--tree", "clean"], 0, False, None),
                (["--tree", "none"], 2, False, "none"), (["--tree", "absent"], 2, False, "absent"),
                (["--tree"], 2, False, None), ([], 2, False, None), (["--nope", plain], 2, False, "--nope"),
                ([smelly], 1, True, None), ([plain, smelly], 1, True, None), ([plain], 0, False, None),
                (["missing.md"], 2, False, "missing.md"), (["missing.md", plain], 2, False, "missing.md"),
                (["missing.md", smelly], 2, True, "missing.md"), ([smelly, "missing.md"], 2, True, "missing.md")):
            code, out, err = cli(td, *argv)
            expect(code == want, f"{argv}: exit {code}, want {want}")
            expect((vals in out) == found, f"{argv}: finding {'lost' if found else 'invented'}: {out!r}")
            expect(failed is None or failed in err, f"{argv}: stderr does not name {failed}: {err!r}")
            expect("Traceback" not in err, f"{argv}: crashed: {err!r}")
        expect("lamps.md" in cli(td, "missing.md", plain)[1], "a missing path hid the readable file's result")
        # more names and failures: a newline and a leading dash survive; a file that is not UTF-8 is a failed read
        put("odd/a\nb.md", cases["PERSONA"])
        put("odd/-x.md", "We sell lamps.\n")
        code, out, _ = cli(os.path.join(td, "odd"), "--tree", ".")
        expect(code == 1 and "PERSONA" in out and "-x.md" in out, f"--tree lost an odd name: {code} {out!r}")
        expect(cli(os.path.join(td, "odd"), "--", "-x.md")[0] == 0, "`--` did not pass a dash-led name")
        with open(os.path.join(td, "odd", "latin.md"), "wb") as fh:
            fh.write(b"caf\xe9\n")
        code, out, err = cli(td, "--tree", "odd")
        expect(code == 2 and "PERSONA" in out and "latin.md" in err, f"a non-UTF-8 file: {code} {out!r} {err!r}")
        locked = os.path.join(td, "clean", "locked")
        os.makedirs(locked)
        os.chmod(locked, 0)
        try:
            if not os.access(locked, os.R_OK):  # root can list it anyway
                code, _, err = cli(td, "--tree", "clean")
                expect(code == 2 and "locked" in err, f"an unlistable directory passed: {code} {err!r}")
        finally:
            os.chmod(locked, 0o700)

    # corpus manifest (00-meta): present, missing, malformed, with the main() exit codes
    with tempfile.TemporaryDirectory() as td:
        def quiet(argv):
            old_out, old_err = sys.stdout, sys.stderr
            sys.stdout, sys.stderr = io.StringIO(), io.StringIO()
            try:
                return main(argv), sys.stdout.getvalue()
            finally:
                sys.stdout, sys.stderr = old_out, old_err

        def codes(corpus):
            return {f[0] for f in lint_corpus(corpus)}

        folder = os.path.join(td, "folder")
        os.makedirs(os.path.join(folder, "01-foundation"))
        # negative control: a corpus with no manifest gets a finding and exit 1
        expect(codes(folder) == {"CORPUS-MANIFEST-MISSING"}, f"missing manifest not flagged: {lint_corpus(folder)}")
        expect(quiet(["--corpus", folder])[0] == 1, "--corpus on a corpus with no manifest did not exit 1")
        # present: the scaffold step writes a manifest that lints clean
        expect(quiet(["corpus-init", folder, "--convention", "folder"])[0] == 0, "corpus-init folder failed")
        mpath = os.path.join(folder, MANIFEST["folder"])
        expect(os.path.isfile(mpath), "corpus-init did not write 00-meta/corpus.json")
        expect(lint_corpus(folder) == [], f"a fresh folder manifest was flagged: {lint_corpus(folder)}")
        expect(quiet(["--corpus", folder])[0] == 0, "--corpus on a corpus with a good manifest did not exit 0")
        written = json.load(open(mpath, encoding="utf-8"))
        expect(written.get("kit", {}).get("version") == _kit_version(), "manifest kit.version is not the kit's version")
        expect(written.get("layout_version") == LAYOUT_VERSION, "manifest layout_version is not LAYOUT_VERSION")
        # corpus-init keeps an existing manifest
        open(mpath, "w", encoding="utf-8").write(json.dumps(dict(written, created="2000-01-01")))
        quiet(["corpus-init", folder, "--convention", "flat"])
        expect(json.load(open(mpath, encoding="utf-8")).get("created") == "2000-01-01",
               "corpus-init overwrote an existing manifest")
        expect(not os.path.exists(os.path.join(folder, MANIFEST["flat"])), "corpus-init wrote a second manifest")
        # malformed: each defect is a finding and exit 1
        malformed = {
            "invalid JSON": "{not json",
            "not an object": "[1, 2]",
            "missing kit": json.dumps({"layout_version": 1, "convention": "folder"}),
            "bad kit.version": json.dumps(dict(written, kit={"plugin": "brand-design", "version": "latest"})),
            "bool layout_version": json.dumps(dict(written, layout_version=True)),
            "wrong convention": json.dumps(dict(written, convention="flat")),
            "include not an object": json.dumps(dict(written, include=["skills/x"])),
            "include.skills not a list": json.dumps(dict(written, include={"skills": "skills/x"})),
            "absolute include path": json.dumps(dict(written, include={"agents": ["/etc/agent.md"]})),
            "include path with ..": json.dumps(dict(written, include={"skills": [".claude/skills/../../x"]})),
            "unknown include key": json.dumps(dict(written, include={"commands": []})),
        }
        for label, body in malformed.items():
            open(mpath, "w", encoding="utf-8").write(body)
            expect(codes(folder) == {"CORPUS-MANIFEST-MALFORMED"}, f"malformed manifest ({label}) not flagged")
            expect(quiet(["--corpus", folder])[0] == 1, f"--corpus on a malformed manifest ({label}) did not exit 1")
        # a well-formed include lints clean
        open(mpath, "w", encoding="utf-8").write(json.dumps(dict(written, include={
            "skills": [".claude/skills/council"], "agents": [".claude/agents/chair.md"]})))
        expect(lint_corpus(folder) == [], f"a good include was flagged: {lint_corpus(folder)}")
        # flat convention: the manifest is 00-meta--corpus.json at the corpus root
        flat = os.path.join(td, "flat")
        os.makedirs(flat)
        quiet(["corpus-init", flat, "--convention", "flat"])
        expect(os.path.isfile(os.path.join(flat, MANIFEST["flat"])), "corpus-init did not write 00-meta--corpus.json")
        expect(lint_corpus(flat) == [], f"a fresh flat manifest was flagged: {lint_corpus(flat)}")
        expect(quiet(["corpus-init", flat, "--convention", "nested"])[0] == 2, "corpus-init accepted a bad convention")

    if fails:
        sys.stderr.write("brand-lint selftest: FAIL\n")
        for m in fails:
            sys.stderr.write(f"  - {m}\n")
        return 1
    print("brand-lint selftest: OK (clean prose passes; archetype/VMV/persona/brand-DNA each caught; "
          "values-without-trade-offs flagged, trade-off language + incidental word use both clear it; "
          "loose lists and sibling vision/mission/values headings read like the compact forms, with unrelated "
          "sections, mixed heading levels and code fences clean; "
          "--hook mode is always advisory (exit 0) on smelly/clean/non-prose/malformed input; "
          "file and --tree modes read every selected path intact and exit 0 clean, 1 on a finding, 2 on a missing, "
          "unreadable or empty selection with readable findings kept and stdin unread; "
          "corpus manifest: corpus-init writes one that lints clean and keeps an existing one, "
          "missing and eleven malformed cases (five of them a bad include) each flagged with exit 1, "
          "a good include lints clean)")
    return 0


def main(argv):
    if argv and argv[0] == "selftest":
        return selftest()
    if "--hook" in argv:
        return _hook()
    if argv and argv[0] == "corpus-init":
        rest = argv[1:]
        conv = None
        if "--convention" in rest:
            i = rest.index("--convention")
            conv = rest[i + 1] if i + 1 < len(rest) else None
            rest = rest[:i] + rest[i + 2:]
        if len(rest) != 1 or conv is None:
            print("usage: brand-lint corpus-init <corpus-dir> --convention {flat|folder}", file=sys.stderr)
            return 2
        return corpus_init(rest[0], conv)
    if "--corpus" in argv:
        i = argv.index("--corpus")
        if i + 1 >= len(argv) or not os.path.isdir(argv[i + 1]):
            print("usage: brand-lint --corpus <corpus-dir> (an existing directory)", file=sys.stderr)
            return 2
        corpus = argv[i + 1]
        findings = lint_corpus(corpus)
        if not findings:
            print(f"brand-lint: corpus manifest ok in {corpus}")
            return 0
        print(f"brand-lint: {len(findings)} corpus manifest finding(s) in {corpus}")
        for code, rel, msg in findings:
            print(f"  [{code}] {rel}: {msg}")
        return 1
    if argv == ["-"]:
        text = sys.stdin.read()
        if not text.strip():
            print("brand-lint: nothing to review on stdin", file=sys.stderr)
            return 2
        findings = lint_text(text)
        print(_render("<stdin>", findings) if findings else "brand-lint: clean (no structural smells)")
        return 1 if findings else 0
    if argv and argv[0] == "--tree":
        if len(argv) != 2:
            print("usage: brand-lint --tree <dir>", file=sys.stderr)
            return 2
        files, errors = _tree_files(argv[1])
        if not files and not errors:
            print(f"brand-lint: no Markdown files under {argv[1]}; nothing was reviewed", file=sys.stderr)
            return 2
        return _lint_files(files, errors)
    cut = argv.index("--") if "--" in argv else len(argv)
    unknown = [a for a in argv[:cut] if a.startswith("-")]
    paths = argv[:cut] + argv[cut + 1:]
    if unknown or not paths:
        print(f"brand-lint: {'unknown option ' + unknown[0] if unknown else 'no file selected'} "
              "(usage: brand-lint <file.md>... | --tree <dir> | -)", file=sys.stderr)
        return 2
    return _lint_files(paths)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
