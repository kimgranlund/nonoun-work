#!/usr/bin/env python3
"""corpus-provenance — audit a brand corpus's provenance integrity (the 00-sources trace + attribution).

Mechanizes the two corpus-architecture audit items the 0.4.27 work added (§ Extension point → audit checklist):
  7. Sources retained + traced — every `sources:` reference resolves to a real file in the corpus.
  8. Provenance present       — foundation/positioning artifacts name their `contributors`.

HARD failure (exit 1): a `sources:` entry that resolves to no file in the corpus — a **broken trace**, the
exact defect retention exists to prevent (the evidence an artifact claims to rest on isn't there). ADVISORY
(WARN, exit 0): a `sources:` ref that resolves but lives outside `00-sources`, and a 01–02 artifact with no
`contributors`. The discipline is gated where it's a real defect, advisory where it's a judgment call.

Usage:
  corpus-provenance <corpus>     # audit a brand corpus (exit 1 on a broken source trace)
  corpus-provenance selftest     # the gate proves itself
Stdlib only; Python 3.8+. Detects both conventions — flat (NN-layer--name.md) and folder (NN-layer/name.md) —
and resolves a `sources:` ref across the two (a flat-style ref still resolves in a folder corpus, and back).
"""
import importlib.util
import os
import re
import sys

LAYERS = ("00-sources", "01-foundation", "02-positioning", "03-identity", "04-expression",
          "05-voice", "06-product", "07-guidelines", "08-evaluation")
ATTRIB_LAYERS = ("01-foundation", "02-positioning")  # layers where missing attribution is worth a warning
_LAYER_RE = "|".join(re.escape(layer) for layer in LAYERS)
FLAT_RE = re.compile(rf"^({_LAYER_RE})--(.+)\.md$")


def _docs(root):
    out = []
    for r, _d, files in os.walk(root):
        for f in files:
            if f.lower().endswith(".md"):
                out.append(os.path.relpath(os.path.join(r, f), root).replace(os.sep, "/"))
    return sorted(out)


def _layer_of(rel):
    rel = rel.replace(os.sep, "/")
    m = FLAT_RE.match(rel)
    if m:
        return m.group(1)
    seg = rel.split("/", 1)[0]
    return seg if seg in LAYERS else None


def _load_mcp():
    """Load the sibling brand_corpus_mcp.py by path (works under `python3 -I`, which drops the script dir)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brand_corpus_mcp.py")
    spec = importlib.util.spec_from_file_location("brand_corpus_mcp", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# The frontmatter parse has one home, the corpus MCP server (a single file that ships into stamped artifacts), so
# this audit and the server's document listing read the same `contributors` and `sources`.
_provenance = _load_mcp()._provenance


def _resolve_source(root, ref):
    """(exists, is_under_00_sources). Tries the literal ref + the flat⟷folder translation of a 00-sources
    ref, with a traversal/symlink-escape guard (a ref pointing outside the corpus counts as unresolved)."""
    base = os.path.realpath(root)
    ref = ref.lstrip("./").replace("\\", "/")
    cands = {ref}
    m = re.match(r'^00-sources--(.+)$', ref)
    if m:
        cands.add("00-sources/" + m.group(1))
    m = re.match(r'^00-sources/(.+)$', ref)
    if m:
        cands.add("00-sources--" + m.group(1))
    for c in cands:
        full = os.path.realpath(os.path.join(base, c))
        if (full == base or full.startswith(base + os.sep)) and os.path.isfile(full):
            return True, _layer_of(c) == "00-sources"
    return False, False


def audit(root, out=print):
    hard, warn = [], []
    for rel in _docs(root):
        who, srcs = _provenance(os.path.join(root, rel))
        layer = _layer_of(rel)
        for ref in srcs:
            exists, under = _resolve_source(root, ref)
            if not exists:
                hard.append(f"{rel}: sources → '{ref}' resolves to no file in the corpus (broken trace)")
            elif not under:
                warn.append(f"{rel}: sources → '{ref}' resolves but is not under 00-sources")
        if layer in ATTRIB_LAYERS and not who:
            warn.append(f"{rel}: no `contributors` — {layer} artifacts should name who shaped them")
    for h in hard:
        out(f"  FAIL  {h}")
    for w in warn:
        out(f"  WARN  {w}")
    if hard:
        out(f"RESULT: FAIL ({len(hard)} broken source trace(s), {len(warn)} advisory warning(s))")
        return 1
    out(f"RESULT: PASS (0 broken source traces, {len(warn)} advisory warning(s))")
    return 0


def selftest():
    import shutil
    import tempfile
    fails = []

    def expect(c, m):
        if not c:
            fails.append(m)

    d = tempfile.mkdtemp(prefix="corpus-provenance-selftest-")
    try:
        os.makedirs(os.path.join(d, "00-sources"))
        os.makedirs(os.path.join(d, "01-foundation"))
        open(os.path.join(d, "00-sources", "interview.md"), "w").write("# Interview\n")
        # clean: a real source + contributors → passes with no findings
        open(os.path.join(d, "01-foundation", "position.md"), "w").write(
            '---\ncontributors:\n  - {who: "Muse", role: aspiration, date: 2026-06-20}\n'
            'sources: [00-sources/interview.md]\n---\n# Position\n')
        expect(audit(d, out=lambda *_: None) == 0, "a clean corpus did not pass")
        # dangling source ref → HARD fail (exit 1)
        broken = os.path.join(d, "01-foundation", "broken.md")
        open(broken, "w").write('---\nsources: [00-sources/missing.md]\n---\n# Broken\n')
        expect(audit(d, out=lambda *_: None) == 1, "a dangling source ref was not failed")
        os.remove(broken)
        # a broken trace is found whatever the header holds beside it: a `resources` field, a nested `sources`,
        # or more text than a fixed-size read would take; inline and block lists alike
        missing = "00-sources/missing.md"
        for form in (f"sources: [{missing}]\n", f"sources:\n  - {missing}\n"):
            for before in ("", "resources: [00-sources/interview.md]\n", "meta:\n  sources: [00-sources/interview.md]\n",
                           "description: " + "a" * 8000 + "\n"):
                with open(broken, "w") as fh:
                    fh.write(f"---\n{before}{form}---\n# Broken\n")
                said = []
                rc = audit(d, out=said.append)
                expect(rc == 1 and any("broken.md" in x and missing in x for x in said),
                       f"a missing source after {before[:30]!r} in the form {form!r} was not failed: {said}")
        # other fields are not sources: a missing `resources` or nested ref is no trace
        with open(broken, "w") as fh:
            fh.write(f"---\nresources: [{missing}]\nmeta:\n  sources: [{missing}]\n---\n# Not a trace\n")
        expect(audit(d, out=lambda *_: None) == 0, "a `resources` or nested `sources` field was read as a source trace")
        os.remove(broken)
        # missing attribution on a 01 doc → advisory WARN, still exit 0
        noattr = os.path.join(d, "01-foundation", "noattr.md")
        open(noattr, "w").write("# no frontmatter at all\n")
        warns = []
        expect(audit(d, out=lambda m: warns.append(m)) == 0, "a missing-attribution warning wrongly failed the audit")
        expect(any("no `contributors`" in w for w in warns), "missing attribution was not warned")
        os.remove(noattr)
        # cross-convention: a flat-style source ref resolves to the folder file
        open(os.path.join(d, "01-foundation", "xconv.md"), "w").write(
            '---\ncontributors:\n  - {who: "X", role: author, date: 2026-06-20}\n'
            'sources: [00-sources--interview.md]\n---\n# X\n')
        expect(audit(d, out=lambda *_: None) == 0, "a cross-convention (flat-style) source ref did not resolve")
        # and back: a folder-style source ref resolves to the flat file
        flat = os.path.join(d, "flat")
        os.makedirs(flat)
        for name, body in (("00-sources--call.md", "# Call\n"),
                           ("03-identity--logo.md", "---\nsources:\n  - 00-sources/call.md\n---\n# Logo\n")):
            with open(os.path.join(flat, name), "w") as fh:
                fh.write(body)
        said = []
        expect(audit(flat, out=said.append) == 0 and not any("WARN" in x for x in said),
               f"a folder-style source ref did not resolve in a flat corpus: {said}")
        shutil.rmtree(flat)
        # a source ref outside 00-sources → advisory WARN (not a hard fail)
        open(os.path.join(d, "01-foundation", "wronglayer.md"), "w").write(
            '---\ncontributors:\n  - {who: "Y", role: author, date: 2026-06-20}\n'
            'sources: [01-foundation/position.md]\n---\n# Y\n')
        w2 = []
        expect(audit(d, out=lambda m: w2.append(m)) == 0, "an out-of-layer source ref wrongly hard-failed")
        expect(any("not under 00-sources" in w for w in w2), "an out-of-layer source ref was not warned")
        # a traversal source ref is treated as unresolved (HARD), never followed outside the corpus
        open(os.path.join(d, "01-foundation", "evil.md"), "w").write(
            '---\nsources: [../../etc/passwd]\n---\n# Evil\n')
        expect(audit(d, out=lambda *_: None) == 1, "a traversal source ref was not treated as a broken trace")
    finally:
        shutil.rmtree(d, ignore_errors=True)

    if fails:
        sys.stderr.write("corpus-provenance selftest: FAIL\n")
        for m in fails:
            sys.stderr.write(f"  - {m}\n")
        return 1
    print("corpus-provenance selftest: OK (clean passes; a dangling source ref FAILs, also beside a `resources` "
          "field, a nested `sources` or a long header, in inline and block lists; missing attribution + "
          "out-of-layer refs WARN but pass; flat⟷folder refs resolve; a traversal ref is a broken trace)")
    return 0


def main(argv):
    if argv and argv[0] == "selftest":
        return selftest()
    if not argv or argv[0] in ("-h", "--help"):
        sys.stderr.write(__doc__ or "")
        return 2
    root = argv[0]
    if not os.path.isdir(root):
        sys.stderr.write(f"corpus-provenance: '{root}' is not a directory\n")
        return 2
    return audit(root)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
