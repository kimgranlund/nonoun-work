#!/usr/bin/env python3
"""brand-corpus-mcp.py — a minimal MCP (Model Context Protocol) stdio server for brand-corpus retrieval.

The live-data complement to the `brand-corpus` skill (which teaches corpus structure). It demonstrates
the MCP-as-curated-perimeter pattern: a small set of TASK-LEVEL, read-only tools scoped to one
directory, not a 1:1 filesystem wrapper. The corpus is found from the project the server runs in: walk up from
CLAUDE_PROJECT_DIR (else the working directory) to the first `00-meta` corpus manifest, also under a `brand/`
subfolder (`_resolve_corpus`). BRAND_CORPUS_DIR (alias BRAND_CORPUS_ROOT, or the plugin's optional `corpus_dir`
userConfig) overrides discovery. With no corpus found, the tools return a clear "not configured" message
rather than failing. Codex starts the plugin's server in the plugin's own folder, which says nothing about the
open project: discovery does not run from there, and the message gives the setup step (`_start_dir`).

Protocol: JSON-RPC 2.0 over newline-delimited stdin/stdout (initialize / tools/list / tools/call / ping).
Stdlib only (Python 3.8+). Read-only: no tool writes, deletes, or executes anything. Tool-level
failures are returned with isError:true so the model can tell a failure from real corpus content.

Private layers never leave the maintainer face, through this server either: critic name maps (any
`.name-map*` file) and the client-notes, private and notes layers (`client-notes`, `private`, `notes`, with or
without `NN-`, or flat `NN-client-notes--doc.md`) are never listed, searched, or read; a read of one answers "not found".
`_is_private` below is the one home of that rule; brand_stamp.py imports it from this file, which
travels as a single file into every stamped artifact.
"""
import json
import os
import re
import sys

NAME, VERSION = "brand-corpus", "0.1.0"
# Canonical corpus-root env var is BRAND_CORPUS_DIR; BRAND_CORPUS_ROOT is accepted as a back-compat
# alias (some hand-wired servers, e.g. an earlier Node build, used the ROOT name). See
# skills/brand-corpus/references/mcp-wiring.md.
OVERRIDE_VARS = ("BRAND_CORPUS_DIR", "BRAND_CORPUS_ROOT")
# Discovery manifests, checked in this order at each directory walking up; the corpus root is the folder
# holding `00-meta` (T-0937 folder convention, T-0944 flat form).
MANIFESTS = ("00-meta/corpus.json", "00-meta--corpus.json", "brand/00-meta/corpus.json", "brand/00-meta--corpus.json")
# Where get_brand_tokens looks, in order; the first readable file wins. The expression layer is tried in both layouts.
TOKEN_PATHS = ("tokens.json", "design-tokens.json", "tokens.css", "01-foundation/tokens.json") + tuple(
    sep + f for sep in ("04-expression/", "04-expression--") for f in ("tokens.css", "tokens.json", "design-tokens.json"))
PLACEHOLDER = re.compile(r"\$\{[^}]*\}")
PLUGIN_MANIFESTS = (".claude-plugin/plugin.json", ".codex-plugin/plugin.json")


def _override(env):
    """The explicit corpus override, or "". Empty values and unexpanded placeholders such as
    `${user_config.corpus_dir}` (a host that passes the token through literally) count as unset."""
    for var in OVERRIDE_VARS:
        val = (env.get(var) or "").strip()
        if val and not PLACEHOLDER.search(val):
            return val
    return ""


def _under(path, root):
    path, root = os.path.realpath(path), os.path.realpath(root)
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def _plugin_root(script=None):
    """The folder that would be this server's plugin: the parent of the server file's folder, by real path."""
    return os.path.dirname(os.path.dirname(os.path.realpath(script or __file__)))


def _bundled(path, script=None):
    """True when `path` lies inside the plugin this server belongs to: `_plugin_root` holding a plugin manifest, never a
    folder an environment variable names. Links in `path` resolve first, so one leaving the plugin does not count."""
    plugin = _plugin_root(script)
    return any(os.path.isfile(os.path.join(plugin, m)) for m in PLUGIN_MANIFESTS) and _under(path, plugin)


def _start_dir(env=None, cwd=None, script=None):
    """The directory that stands for the open project: CLAUDE_PROJECT_DIR, else `cwd`, else the process working
    directory. "" when the project is unknown: Codex starts the installed plugin's server inside the plugin folder
    (the one holding `.codex-mcp.json`), so that working directory is the plugin cache, not a project."""
    env = os.environ if env is None else env
    start = (env.get("CLAUDE_PROJECT_DIR") or "").strip()
    if start and not PLACEHOLDER.search(start):
        return start
    start = cwd or os.getcwd()
    plugin = _plugin_root(script)
    if os.path.isfile(os.path.join(plugin, ".codex-mcp.json")) and _under(start, plugin):
        return ""
    return start


def _resolve_corpus(env=None, cwd=None, script=None):
    """Return (corpus_root, start_dir). An override wins; otherwise walk up from `_start_dir` to the filesystem
    root and take the first directory holding a manifest in MANIFESTS. corpus_root is "" when nothing is found,
    and start_dir is "" too when the open project is unknown."""
    env = os.environ if env is None else env
    explicit = _override(env)
    if explicit:
        return (explicit, "")
    start = _start_dir(env, cwd, script)
    if not start:
        return ("", "")
    d = os.path.abspath(start)
    while True:
        for rel in MANIFESTS:
            if os.path.isfile(os.path.join(d, rel)):
                return (os.path.join(d, "brand") if rel.startswith("brand/") else d, start)
        parent = os.path.dirname(d)
        if parent == d:
            return ("", start)
        d = parent


def _binding_note(env=None, cwd=None, script=None):
    """What an answer from an override must add: the corpus lies outside the open project (the nearest folder with a
    `.git`, else the start directory), or the project is unknown so nobody checked. "" when there is nothing to say, which
    includes a corpus bundled in the server's own plugin (`_bundled`)."""
    env = os.environ if env is None else env
    explicit = _override(env)
    if not explicit or _bundled(explicit, script):
        return ""
    start = _start_dir(env, cwd, script)
    if not start:
        return (f"Binding: this answer comes from the BRAND_CORPUS_DIR override, {explicit}. This server cannot tell which "
                "project is open, so check that this corpus belongs to it.")
    project = d = os.path.abspath(start)
    while os.path.dirname(d) != d:
        if os.path.exists(os.path.join(d, ".git")):  # a folder, or a file in a linked worktree
            project = d
            break
        d = os.path.dirname(d)
    if _under(explicit, project):
        return ""
    return (f"Binding: this answer comes from the BRAND_CORPUS_DIR override, {explicit}, which is outside the open project "
            f"{project}.")


CORPUS, SEARCHED_FROM = _resolve_corpus()
NOTE = _binding_note()

# The private layers (maintainer decision 2026-12-03): matched on NAMES only, never by opening a file.
FLAT_DOC = re.compile(r"^(\d\d-[a-z][a-z0-9-]*)--(.+)\.md$")
PRIVATE_LAYER = re.compile(r"^(?:\d\d-)?(?:client-notes|private|notes)$")


def _is_private(name):
    """True for a path segment that never leaves the maintainer face: a critic name map (`.name-map*`) or the
    client-notes, private or notes layer (`client-notes`, `private`, `notes`, each with or without `NN-`, or a flat
    `NN-client-notes--doc.md`). Case is
    ignored, so a case-insensitive filesystem cannot serve `.NAME-MAP.md` past the rule."""
    name = name.lower()
    if name.startswith(".name-map"):
        return True
    m = FLAT_DOC.match(name)
    if m and (PRIVATE_LAYER.match(m.group(1)) or m.group(2).startswith(".name-map")):
        return True
    return bool(PRIVATE_LAYER.match(name[:-3] if name.endswith(".md") else name))


TOOLS = [
    {"name": "list_brand_documents",
     "description": "List the brand corpus documents (markdown files), each with its provenance from frontmatter — the contributors who shaped it (— by …) and the 00-sources files it was synthesized from (← …). Use to see what exists, who added it, and what it was built from before fetching. Design token files are not listed: use get_brand_tokens.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "search_brand",
     "description": "Search the brand corpus for a term and return matching file:line snippets. Use to locate where a concept is defined.",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "fetch_brand_section",
     "description": "Return the full text of one corpus document. `path` is relative to the corpus root.",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
    {"name": "outline_brand_document",
     "description": "Return the markdown heading outline of one corpus document. `path` is relative to the corpus root.",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
    {"name": "get_brand_tokens",
     "description": "Return the brand's design tokens: the first of tokens.json / design-tokens.json / tokens.css found at the corpus root or in the 04-expression layer (folder or flat), or 01-foundation/tokens.json. A miss covers only those paths, not the whole corpus.",
     "inputSchema": {"type": "object", "properties": {}}},
]


def _no_corpus():
    if CORPUS:
        return (f"brand-corpus is not configured: the override corpus directory {CORPUS} does not exist. "
                "Fix BRAND_CORPUS_DIR (the plugin's `corpus_dir` option) or unset it to discover the corpus from the project.")
    if not SEARCHED_FROM:
        return ("brand-corpus is not configured: BRAND_CORPUS_DIR is not set, and this server does not know which project is "
                "open. The host started it in the plugin's own folder, and Codex documents no way for a plugin's server to "
                "learn the open project. This is not an empty brand: no project was searched.\n"
                "Setup, once per project: add these lines to `.codex/config.toml` in the project root, trust the project in "
                "Codex, and start a new session there. Leave out `cwd`, so the server starts in the open project:\n"
                "[mcp_servers.brand-corpus]\ncommand = \"python3\"\n"
                f"args = [{json.dumps(os.path.realpath(__file__), ensure_ascii=False)}]\n"
                "For one session instead, start Codex with BRAND_CORPUS_DIR set to the absolute path of this project's corpus.\n"
                "Until then, read the open project's files directly: the corpus is the folder that holds "
                "`00-meta/corpus.json` or `00-meta--corpus.json`, often `brand/`.")
    return (f"brand-corpus is not configured: no corpus manifest found walking up from {SEARCHED_FROM or '(unknown)'} "
            f"(looked for {', '.join(MANIFESTS)} in each directory). "
            "Add a corpus with a 00-meta manifest to the project, or set BRAND_CORPUS_DIR "
            "(the plugin's optional `corpus_dir` option) to a corpus directory to override discovery.")


def _safe(path):
    """Resolve `path` under CORPUS, rejecting traversal/symlink escape. Returns abs path or None."""
    base = os.path.realpath(CORPUS)
    full = os.path.realpath(os.path.join(base, path))
    if full == base or full.startswith(base + os.sep):
        return full
    return None


def _readable(path):
    """`_safe`, plus the private-layer gate: None when any segment of the resolved path under the corpus
    root is private (catches `x/../.name-map.md` and in-corpus symlink aliases). Every read tool uses it."""
    full = _safe(path)
    if full is None:
        return None
    rel = os.path.relpath(full, os.path.realpath(CORPUS))
    if rel != "." and any(_is_private(seg) for seg in rel.split(os.sep)):
        return None
    return full


def _md_files():
    """List corpus prose files. Skips any entry whose realpath escapes the corpus (symlink/traversal) or
    that the private-layer gate refuses, so the enumeration surface never advertises a document the read
    guard would refuse (Simon's nit). Private dirs are pruned, never walked."""
    base = os.path.realpath(CORPUS)
    out = []
    for root, dirs, files in os.walk(base, followlinks=False):
        dirs[:] = [d for d in dirs if not _is_private(d)]
        for f in sorted(files):
            if not f.lower().endswith((".md", ".mdx", ".txt")):
                continue
            rel = os.path.relpath(os.path.join(root, f), base)
            if _readable(rel) is None:
                continue
            out.append(rel)
    return sorted(out)


def _frontmatter(full):
    """The lines between a doc's opening and closing `---`, read to the closing one whatever the header's
    length. None when the doc has no frontmatter or cannot be read."""
    try:
        with open(full, encoding="utf-8-sig", errors="replace") as fh:
            if fh.readline().rstrip() != "---":
                return None
            lines = []
            for line in fh:
                if line.rstrip() == "---":
                    return lines
                lines.append(line.rstrip("\n"))
    except OSError:
        pass
    return None


def _scalars(text, end=""):
    """The comma-separated YAML scalars in `text`, up to an unquoted `end` character. A quote opens only at the
    start of a scalar and ` #` starts a comment, so `founder's.md` and `"a, b.md"` both survive."""
    out, cur, quote, i = [], "", "", 0
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == quote:
                quote = ""
            else:
                cur += ch
        elif ch in "\"'" and not cur.strip():
            quote = ch
        elif ch == "#" and (i == 0 or text[i - 1].isspace()):
            while i + 1 < len(text) and text[i + 1] != "\n":
                i += 1
        elif end and ch == end:
            break
        elif end and ch == ",":
            out.append(cur)
            cur = ""
        else:
            cur += ch
        i += 1
    return [" ".join(s.split()) for s in out + [cur] if s.strip()]


def _sources(lines):
    """The top-level `sources` list of a frontmatter block, inline (`[a, b]`) or block (`- a`). The key is matched
    whole at the start of a line, so `resources` and a nested `sources` are other fields."""
    for i, line in enumerate(lines):
        m = re.match(r"""(?:sources|"sources"|'sources')\s*:(?:\s+(.*))?$""", line)
        if not m:
            continue
        value, rest = (m.group(1) or "").strip(), lines[i + 1:]
        if value.startswith("["):  # an inline list may wrap; it ends at `]` or at the next top-level key
            for n, ln in enumerate(rest):
                if re.match(r"[^\s\[\]#,-][^,]*:(?:\s|$)", ln):
                    rest = rest[:n]
                    break
            return _scalars("\n".join([value[1:]] + rest), "]")
        if value and not value.startswith("#"):
            return []
        src = []
        for ln in rest:
            item = re.match(r"\s*-(?:\s+(.*))?$", ln)
            if item:
                src += _scalars(item.group(1) or "")
            elif ln.strip() and not ln.lstrip().startswith("#"):
                break
        return src
    return []


def _provenance(full):
    """Pull `contributors` (the `who` of each) + `sources` from a doc's YAML frontmatter, without a yaml
    dependency. Returns (contributors:list[str], sources:list[str]); ([], []) when there is no frontmatter.
    The one home of this parse: corpus_provenance.py audits with it, so the listing and the audit agree.
    Tolerant by design: provenance is advisory metadata, never a parse the server should fail on."""
    lines = _frontmatter(full)
    if lines is None:
        return ([], [])
    fm = "\n".join(lines)
    who = [w.strip() for w in re.findall(r'who:\s*["\']?([^"\',}\n]+)', fm) if w.strip()]
    return (who, _sources(lines))


def call(name, args):
    """Return (text, is_error). is_error=True marks a tool-level failure (bad input / not found / not
    configured), distinct from valid content the model should read."""
    if not CORPUS or not os.path.isdir(CORPUS):
        return (_no_corpus(), True)
    if name == "list_brand_documents":
        files = _md_files()
        if not files:
            return ("Brand corpus documents:\n  (none found)", False)
        lines = []
        for p in files:
            full = _readable(p)
            who, src = _provenance(full) if full else ([], [])
            extra = (f"  — by {', '.join(who)}" if who else "") + (f"  ← {', '.join(src)}" if src else "")
            lines.append(f"  {p}{extra}")
        return ("Brand corpus documents (— by contributors · ← sources):\n" + "\n".join(lines), False)
    if name == "search_brand":
        q = (args.get("query") or "").strip()
        if not q:
            return ("search_brand: provide a `query`.", True)
        rx = re.compile(re.escape(q), re.I)
        hits = []
        for rel in _md_files():
            full = _readable(rel)
            if not full:
                continue
            try:
                for i, line in enumerate(open(full, encoding="utf-8", errors="replace"), 1):
                    if rx.search(line):
                        hits.append(f"{rel}:{i}: {line.strip()[:120]}")
                        if len(hits) >= 40:
                            break
            except OSError:
                continue
            if len(hits) >= 40:
                break
        return (f"search '{q}' — {len(hits)} match(es):\n" + ("\n".join(hits) if hits else "  (no matches)"), False)
    if name in ("fetch_brand_section", "outline_brand_document"):
        full = _readable(args.get("path", ""))
        if not full or not os.path.isfile(full):
            return (f"{name}: '{args.get('path','')}' not found in the corpus.", True)
        try:
            text = open(full, encoding="utf-8", errors="replace").read()
        except OSError as e:
            return (f"{name}: cannot read — {e}", True)
        if name == "fetch_brand_section":
            return (text[:20000] + ("\n…[truncated at 20000 chars]" if len(text) > 20000 else ""), False)
        heads = [ln.rstrip() for ln in text.splitlines() if ln.lstrip().startswith("#")]
        return ("Outline:\n" + ("\n".join(heads) if heads else "  (no headings)"), False)
    if name == "get_brand_tokens":
        for cand in TOKEN_PATHS:
            full = _readable(cand)
            if full and os.path.isfile(full):
                raw = open(full, encoding="utf-8", errors="replace").read()
                body = raw[:20000] + ("\n…[truncated at 20000 chars]" if len(raw) > 20000 else "")
                return (f"# {cand}\n" + body, False)
        return (f"get_brand_tokens: no public tokens file at the paths searched ({', '.join(TOKEN_PATHS)}). No other "
                "path was searched, so this does not confirm that the brand has no tokens.", False)
    return (f"unknown tool: {name}", True)


def _send(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def _result(mid, result):
    _send({"jsonrpc": "2.0", "id": mid, "result": result})


def _error(mid, code, message):
    _send({"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}})


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            continue
        method, mid = msg.get("method"), msg.get("id")
        if method == "initialize":
            _result(mid, {"protocolVersion": "2024-11-05",
                          "capabilities": {"tools": {}},
                          "serverInfo": {"name": NAME, "version": VERSION}})
        elif method in ("notifications/initialized", "initialized", "notifications/cancelled"):
            continue  # notifications: no response
        elif method == "ping":
            _result(mid, {})
        elif method == "tools/list":
            _result(mid, {"tools": TOOLS})
        elif method == "tools/call":
            params = msg.get("params", {}) or {}
            text, is_error = call(params.get("name", ""), params.get("arguments", {}) or {})
            texts = [text] + ([NOTE] if NOTE and os.path.isdir(CORPUS) else [])
            _result(mid, {"content": [{"type": "text", "text": t} for t in texts], "isError": is_error})
        elif mid is not None:
            _error(mid, -32601, f"method not found: {method}")
    return 0


def selftest():
    """Exercise the path guard (`_safe`/`_md_files`) against traversal, absolute-path, symlink, and
    prefix-sibling escape, plus a tools smoke, a provenance-frontmatter parse, the token paths and corpus discovery. This server is copied verbatim into every stamped
    artifact (brand-stamp `_copy_mcp`), so this test travels with the hand-rolled guard and catches
    divergence across copies. No external corpus needed. Exit 0 = pass, 1 = fail."""
    import tempfile
    import shutil
    global CORPUS, SEARCHED_FROM
    fails = []
    def check(cond, label):
        if not cond:
            fails.append(label)
    tmp = tempfile.mkdtemp(prefix="brand-corpus-selftest-")
    try:
        corpus = os.path.join(tmp, "corpus")
        outside = os.path.join(tmp, "outside")
        evil = os.path.join(tmp, "corpus-evil")  # prefix-sibling: shares the "corpus" prefix, must NOT pass
        os.makedirs(os.path.join(corpus, "01-foundation"))
        os.makedirs(outside)
        os.makedirs(evil)
        open(os.path.join(corpus, "01-foundation", "strategy.md"), "w", encoding="utf-8").write("# Strategy\nhello world\n")
        open(os.path.join(corpus, "tokens.json"), "w", encoding="utf-8").write('{"color":"red"}\n')
        open(os.path.join(outside, "secret.md"), "w", encoding="utf-8").write("# SECRET\n")
        open(os.path.join(evil, "secret.md"), "w", encoding="utf-8").write("# SECRET\n")
        link = os.path.join(corpus, "escape")
        try:
            os.symlink(outside, link)
            symlinks_ok = True
        except (OSError, NotImplementedError):
            symlinks_ok = False  # e.g. Windows without privilege — skip just the symlink assertion

        CORPUS = corpus
        # _safe: legitimate paths resolve…
        check(_safe("01-foundation/strategy.md") is not None, "valid corpus path was rejected")
        check(_safe("") is not None, "corpus root was rejected")
        # …and every escape is refused
        check(_safe("../outside/secret.md") is None, "parent traversal accepted")
        check(_safe("../../etc/passwd") is None, "deep traversal accepted")
        check(_safe("/etc/passwd") is None, "absolute path accepted")
        check(_safe("../corpus-evil/secret.md") is None, "prefix-sibling accepted (trailing os.sep guard missing)")
        if symlinks_ok:
            check(_safe("escape/secret.md") is None, "symlink escape accepted")
        # _md_files: enumeration includes the real doc, never advertises an escaped one
        listed = _md_files()
        check("01-foundation/strategy.md" in listed, "valid doc not enumerated")
        check(not any("secret" in p for p in listed), "escaped doc was enumerated")
        # call(): the guard holds at the tool layer, and the read tools work
        _, err = call("fetch_brand_section", {"path": "../outside/secret.md"})
        check(err, "fetch_brand_section served a path outside the corpus")
        txt, err = call("list_brand_documents", {})
        check(not err and "strategy.md" in txt, "list_brand_documents failed")
        txt, err = call("get_brand_tokens", {})
        check(not err and "color" in txt, "get_brand_tokens failed")
        txt, err = call("search_brand", {"query": "hello"})
        check(not err and "strategy.md" in txt, "search_brand failed")
        # provenance: frontmatter contributors + sources surface (Q1 source trace + Q2 attribution)
        os.makedirs(os.path.join(corpus, "00-sources"))
        open(os.path.join(corpus, "00-sources", "interview.md"), "w", encoding="utf-8").write("# Interview\n")
        open(os.path.join(corpus, "01-foundation", "position.md"), "w", encoding="utf-8").write(
            '---\ncontributors:\n  - {who: "Muse", role: aspiration, date: 2026-06-19}\n'
            'sources: [00-sources/interview.md]\n---\n# Position\n')
        who, src = _provenance(os.path.join(corpus, "01-foundation", "position.md"))
        check(who == ["Muse"], "provenance did not parse inline contributors")
        check(src == ["00-sources/interview.md"], "provenance did not parse inline sources")
        check(_provenance(os.path.join(corpus, "01-foundation", "strategy.md")) == ([], []),
              "provenance invented metadata on a plain (no-frontmatter) doc")
        open(os.path.join(corpus, "01-foundation", "block.md"), "w", encoding="utf-8").write(
            '---\nsources:\n  - 00-sources/a.md\n  - 00-sources/b.md\n---\n# B\n')
        check(_provenance(os.path.join(corpus, "01-foundation", "block.md"))[1] == ["00-sources/a.md", "00-sources/b.md"],
              "provenance did not parse block-form sources")
        txt, err = call("list_brand_documents", {})
        check(not err and "— by Muse" in txt and "← 00-sources/interview.md" in txt,
              "list_brand_documents did not surface provenance")

        # exact top-level `sources`, whole header, both list forms; the listing shows the missing trace
        def fm_sources(header):
            doc = os.path.join(corpus, "01-foundation", "header.md")
            open(doc, "w", encoding="utf-8").write(f"---\n{header}---\n# H\n")
            row = [ln for ln in call("list_brand_documents", {})[0].splitlines() if "header.md" in ln]
            got = _provenance(doc)[1]
            check(row == ["  01-foundation/header.md" + (f"  ← {', '.join(got)}" if got else "")],
                  f"listing and parse disagree: {row} against {got}")
            os.remove(doc)
            return got
        gone = "00-sources/missing.md"
        for form in (f"sources: [{gone}]\n", f"sources:\n  - {gone}\n", f"sources:\n- {gone}\n"):
            for before in ("", "resources: [00-sources/input.md]\n", "resources:\n  - 00-sources/input.md\n",
                           "meta:\n  sources: [00-sources/input.md]\n", "description: " + "a" * 8000 + "\n"):
                got = fm_sources(before + form)
                check(got == [gone], f"sources after {before[:30]!r} in the form {form!r} read as {got}")
        for header, want in (
                ("resources: [00-sources/input.md]\nmeta:\n  sources: [00-sources/input.md]\n", []),
                ("sources: []\nother:\n  - x.md\n", []),
                ("sources: [\n  a.md, # first\n  'b, c.md'\n]\nresources: [x.md]\n", ["a.md", "b, c.md"]),
                ("sources: # raw\n  - founder's.md  # note\n\n  # next\n  - \"b.md\"\nresources:\n  - x.md\n",
                 ["founder's.md", "b.md"])):
            check(fm_sources(header) == want, f"sources of {header!r} read as {fm_sources(header)}, want {want}")

        # design tokens: found in both layouts and at the root; a miss states its scope and reveals nothing private
        css = ":root { --control-size: 48px; }\n"
        def tokens_of(name, *rels):
            global CORPUS
            keep, CORPUS = CORPUS, os.path.join(tmp, name)
            try:
                for rel in ("01-foundation/position.md",) + rels:
                    full = os.path.join(CORPUS, rel)
                    os.makedirs(os.path.dirname(full), exist_ok=True)
                    open(full, "w", encoding="utf-8").write("# Position\n" if rel.endswith(".md") else css)
                return call("get_brand_tokens", {})[0]
            finally:
                CORPUS = keep
        for n, rel in enumerate(TOKEN_PATHS):
            got = tokens_of(f"tok{n}", rel)
            check(got == f"# {rel}\n{css}", f"token lookup missed {rel}: {got!r}")
        check("04-expression/tokens.css" in TOKEN_PATHS and "04-expression--tokens.css" in TOKEN_PATHS,
              "the expression layer is not among the token paths")
        check(tokens_of("tokboth", "tokens.css", "04-expression/tokens.css").startswith("# tokens.css"),
              "a root tokens file no longer comes first")
        empty = tokens_of("tokempty")
        check("at the paths searched" in empty and "does not confirm" in empty and all(p in empty for p in TOKEN_PATHS),
              f"a token miss does not state its scope: {empty!r}")
        check(tokens_of("tokpriv", "private/tokens.css", "04-private/tokens.json", ".name-map-tokens.json") == empty,
              "a private-only corpus answers the token lookup differently from an empty one")

        # private layers (T-0939): fixture names only; list, search and read never return them
        priv = {".name-map.md": "PRIVTOKA", "01-foundation/.name-map.md": "PRIVTOKB",
                "03-client-notes/kickoff.md": "PRIVTOKC", "client-notes/call.md": "PRIVTOKD",
                "05-client-notes--intro.md": "PRIVTOKE",
                "private/a.md": "PRIVTOKF", "04-private/b.md": "PRIVTOKG", "notes/c.md": "PRIVTOKH",
                "04-notes/d.md": "PRIVTOKI", "06-private--e.md": "PRIVTOKJ", "07-notes--f.md": "PRIVTOKK"}
        for rel, tok in priv.items():
            os.makedirs(os.path.dirname(os.path.join(corpus, rel)), exist_ok=True)
            open(os.path.join(corpus, rel), "w", encoding="utf-8").write(f"# Private\n{tok} hello\n")
        def leaks():
            """What list, search and every read path return of the private fixtures."""
            out = []
            listed = call("list_brand_documents", {})[0]
            out += [rel for rel in priv if rel in listed]
            found = call("search_brand", {"query": "PRIVTOK"})[0]
            out += [tok for tok in priv.values() if tok in found]
            reads = list(priv) + ["01-foundation/../.name-map.md", ".NAME-MAP.md"]
            if symlinks_ok:
                alias = os.path.join(corpus, "01-foundation", "alias.md")
                if not os.path.lexists(alias):
                    os.symlink(os.path.join(corpus, "03-client-notes", "kickoff.md"), alias)
                reads.append("01-foundation/alias.md")
            for tool in ("fetch_brand_section", "outline_brand_document"):
                for rel in reads:
                    txt, err = call(tool, {"path": rel})
                    if not err:
                        out.append(f"{tool}:{rel}")
            return out
        got = leaks()
        check(got == [], f"private layer served: {got}")
        txt, err = call("fetch_brand_section", {"path": "01-foundation/strategy.md"})
        check(not err and "hello world" in txt, "private-layer gate refused a public doc")
        check(_readable("") is not None, "private-layer gate refused the corpus root")
        # negative control: the same probes with the filter disabled return the private layers
        global _is_private
        rule = _is_private
        _is_private = lambda _name: False
        try:
            got_off = leaks()
        finally:
            _is_private = rule
        check(all(r in got_off for r in priv) and all(t in got_off for t in priv.values())
              and "fetch_brand_section:03-client-notes/kickoff.md" in got_off,
              f"negative control: filter off did not serve the private layers: {got_off}")
        # T-0941: private and notes widen the rule; near-miss names stay public (negative control on the pattern)
        for nm in ("private", "04-private", "notes", "04-notes", "06-private--e.md", "07-notes--f.md", "PRIVATE", "04-Notes"):
            check(_is_private(nm), f"_is_private missed {nm}")
        for nm in ("privateer", "05-notes-review", "01-foundation", "01-foundation--notes.md", "denotes", "08-evaluation"):
            check(not _is_private(nm), f"_is_private caught the public name {nm}")

        # T-0948: discovery from the project, override, placeholder, nothing found
        def mk(rel):
            full = os.path.join(tmp, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            open(full, "w", encoding="utf-8").write("{}\n")
            return full
        def root_of(env, cwd):
            r = _resolve_corpus(env, cwd)[0]
            return os.path.realpath(r) if r else ""
        mk("proj/00-meta/corpus.json")
        nested = os.path.join(tmp, "proj", "a", "b")
        os.makedirs(nested)
        want = os.path.realpath(os.path.join(tmp, "proj"))
        check(root_of({}, nested) == want, "discovery: nested working directory did not find the 00-meta manifest")
        check(root_of({"CLAUDE_PROJECT_DIR": nested}, outside) == want,
              "discovery: CLAUDE_PROJECT_DIR was not the start directory")
        mk("withbrand/brand/00-meta/corpus.json")
        os.makedirs(os.path.join(tmp, "withbrand", "src"))
        check(root_of({}, os.path.join(tmp, "withbrand", "src")) == os.path.realpath(os.path.join(tmp, "withbrand", "brand")),
              "discovery: brand/ subfolder corpus not found")
        mk("flat/00-meta--corpus.json")
        check(root_of({}, os.path.join(tmp, "flat")) == os.path.realpath(os.path.join(tmp, "flat")),
              "discovery: flat 00-meta--corpus.json manifest not found")
        check(_resolve_corpus({"BRAND_CORPUS_DIR": outside}, nested)[0] == outside, "override: BRAND_CORPUS_DIR did not win")
        check(_resolve_corpus({"BRAND_CORPUS_ROOT": outside}, nested)[0] == outside, "override: BRAND_CORPUS_ROOT alias did not win")
        for raw in ("${user_config.corpus_dir}", "  ", ""):
            check(root_of({"BRAND_CORPUS_DIR": raw}, nested) == want, f"override: {raw!r} was not treated as unset")
        nowhere = os.path.join(tmp, "nowhere", "deep")
        os.makedirs(nowhere)
        CORPUS, SEARCHED_FROM = _resolve_corpus({}, nowhere)
        txt, err = call("list_brand_documents", {})
        check(CORPUS == "" and err and "not configured" in txt and nowhere in txt and "BRAND_CORPUS_DIR" in txt,
              f"nothing found: expected the not-configured message naming the search start, got {txt!r}")

        # T-1256: Codex starts the installed plugin's server in the plugin folder. Real processes, public markers.
        import subprocess
        def project(rel, marker):
            mk(f"{rel}/brand/00-meta/corpus.json")
            for name, text in (("01-foundation/position.md", marker), ("private/a.md", "PRIVTOK " + marker)):
                full = os.path.join(tmp, rel, "brand", name)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                open(full, "w", encoding="utf-8").write(f"# P\nMARK {text}\n")
            return os.path.join(os.path.realpath(tmp), rel)
        one, two, tree, above = (project(rel, marker) for rel, marker in (
            ("one", "ONE"), ("two", "TWO"), ("one/wt/tree", "TREE"), ("above", "ABOVE")))
        os.makedirs(os.path.join(one, ".git"))
        os.makedirs(os.path.join(one, "src"))
        open(os.path.join(tree, ".git"), "w", encoding="utf-8").write("gitdir: elsewhere\n")  # a linked worktree, inside project one
        plugin = os.path.join(above, "cache", "brand-design")  # an unrelated corpus lies above the plugin cache
        os.makedirs(os.path.join(plugin, "scripts"))
        server = os.path.join(plugin, "scripts", "brand_corpus_mcp.py")
        shutil.copy(os.path.abspath(__file__), server)
        def ask(cwd, script=None, **env):
            req = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": "search_brand", "arguments": {"query": "MARK"}}}
            env = dict({k: os.environ[k] for k in ("PATH", "SYSTEMROOT") if k in os.environ}, PYTHONIOENCODING="utf-8", **env)
            r = subprocess.run([sys.executable, script or server], cwd=cwd, env=env, input=json.dumps(req) + "\n",
                               capture_output=True, encoding="utf-8", timeout=60)
            res = json.loads(r.stdout)["result"]
            return ("\n".join(c["text"] for c in res["content"]), res["isError"])
        # negative control: without the marker file the plugin folder is an ordinary start, and the walk leaves it
        txt, err = ask(plugin)
        check(not err and "MARK ABOVE" in txt, f"control: an ordinary folder no longer walks up: {txt!r}")
        open(os.path.join(plugin, ".codex-mcp.json"), "w", encoding="utf-8").write("{}\n")
        for cwd in (plugin, os.path.join(plugin, "scripts")):
            txt, err = ask(cwd)
            check(err and "MARK" not in txt and all(w in txt for w in (
                "BRAND_CORPUS_DIR is not set", "not an empty brand", ".codex/config.toml", json.dumps(server, ensure_ascii=False),
                "Codex documents no way", "read the open project's files directly")), f"codex: unknown project not refused: {txt!r}")
        for root, marker in ((one, "ONE"), (two, "TWO"), (tree, "TREE")):
            corpus_dir = os.path.join(root, "brand")
            for how, (txt, err) in (("project-scoped entry", ask(root)), ("CLAUDE_PROJECT_DIR", ask(plugin, CLAUDE_PROJECT_DIR=root)),
                                    ("override inside", ask(root, BRAND_CORPUS_DIR=corpus_dir))):
                check(not err and f"MARK {marker}" in txt and txt.count("MARK ") == 1 and "Binding:" not in txt,
                      f"{how}: wrong answer for {marker}: {txt!r}")
            txt, err = ask(plugin, BRAND_CORPUS_DIR=corpus_dir)
            check(not err and f"MARK {marker}" in txt and "PRIVTOK" not in txt and "cannot tell which project is open" in txt,
                  f"codex: override for {marker} not served, or the unknown project not said: {txt!r}")
        txt, err = ask(os.path.join(one, "src"), BRAND_CORPUS_DIR=os.path.join(one, "brand"))
        check(not err and "Binding:" not in txt, f"override: a nested working directory was called outside: {txt!r}")
        for root in (two, tree):
            for txt, err in (ask(root, BRAND_CORPUS_DIR=os.path.join(one, "brand")),
                             ask(plugin, CLAUDE_PROJECT_DIR=root, BRAND_CORPUS_DIR=os.path.join(one, "brand"))):
                check(not err and "MARK ONE" in txt and f"outside the open project {root}" in txt,
                      f"override outside {root} not served, or the mismatch not said: {txt!r}")

        # T-1310: a plugin's own bundled files get no Binding line. The fixtures are hand-made, so they travel with this file.
        def installed(name, marker):
            root = project(f"installed/{name}", marker)
            os.makedirs(os.path.join(root, "bin"))
            shutil.copy(os.path.abspath(__file__), os.path.join(root, "bin", "brand-corpus-mcp.py"))
            return (root, os.path.join(root, "brand"), os.path.join(root, "bin", "brand-corpus-mcp.py"))
        own, own_brand, own_server = installed("own-brand", "OWN")
        codex, codex_brand, codex_server = installed("codex-brand", "CODEX")
        other, other_brand, _other_server = installed("other-brand", "OTHER")
        mk("installed/other-brand/.claude-plugin/plugin.json")
        open(os.path.join(own, ".codex-mcp.json"), "w", encoding="utf-8").write("{}\n")  # lets the project be unknown
        txt, err = ask(one, own_server, BRAND_CORPUS_DIR=own_brand)
        check(not err and f"outside the open project {one}" in txt, f"control: no manifest, yet no Binding line: {txt!r}")
        txt, err = ask(own, own_server, BRAND_CORPUS_DIR=own_brand)
        check(not err and "cannot tell which project is open" in txt, f"control: no manifest, project unknown: {txt!r}")
        mk("installed/own-brand/.claude-plugin/plugin.json")
        mk("installed/codex-brand/.codex-plugin/plugin.json")
        for how, marker, (txt, err) in (
                ("another project", "OWN", ask(one, own_server, BRAND_CORPUS_DIR=own_brand)),
                ("CLAUDE_PROJECT_DIR", "OWN", ask(own, own_server, BRAND_CORPUS_DIR=own_brand, CLAUDE_PROJECT_DIR=two)),
                ("project unknown", "OWN", ask(own, own_server, BRAND_CORPUS_DIR=own_brand)),
                ("Codex manifest only", "CODEX", ask(one, codex_server, BRAND_CORPUS_DIR=codex_brand))):
            check(not err and f"MARK {marker}" in txt and txt.count("MARK ") == 1 and "Binding:" not in txt,
                  f"bundled, {how}: {txt!r}")
        txt, err = ask(two, own_server, BRAND_CORPUS_DIR=os.path.join(one, "brand"))
        check(not err and f"outside the open project {two}" in txt, f"a project corpus outside the plugin was exempt: {txt!r}")
        txt, err = ask(two, own_server, BRAND_CORPUS_DIR=other_brand, CLAUDE_PLUGIN_ROOT=other)
        check(not err and "MARK OTHER" in txt and f"outside the open project {two}" in txt,
              f"a second plugin's corpus was exempt: {txt!r}")
        if symlinks_ok:
            os.symlink(os.path.join(one, "brand"), os.path.join(own, "linked"))
            txt, err = ask(two, own_server, BRAND_CORPUS_DIR=os.path.join(own, "linked"))
            check(not err and "MARK ONE" in txt and f"outside the open project {two}" in txt,
                  f"a link leaving the plugin was exempt: {txt!r}")
            via = os.path.join(tmp, "via", "bin", "server.py")
            os.makedirs(os.path.dirname(via))
            os.symlink(own_server, via)
            txt, err = ask(one, via, BRAND_CORPUS_DIR=own_brand)
            check(not err and "MARK OWN" in txt and "Binding:" not in txt,
                  f"the plugin was not found from the server's real path: {txt!r}")

        # the same through a real stamp. brand_stamp.py is not beside a stamped copy of this file, which skips this.
        stamp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brand_stamp.py")
        if not os.path.isfile(stamp):
            print("brand-corpus-mcp selftest: stamped-plugin case skipped, no brand_stamp.py beside this copy")
        else:
            mk("source/00-meta/corpus.json")
            os.makedirs(os.path.join(tmp, "source", "01-foundation"))
            open(os.path.join(tmp, "source", "01-foundation", "position.md"), "w", encoding="utf-8").write("# P\nMARK STAMP\n")
            r = subprocess.run([sys.executable, stamp, "plugin", os.path.join(tmp, "source"), "--name", "demo", "--stage", "1",
                                "-o", os.path.join(tmp, "stamped")], capture_output=True, encoding="utf-8", timeout=60)
            check(r.returncode == 0, f"stamp failed: {r.stderr}")
            if r.returncode == 0:
                made = os.path.realpath(os.path.join(tmp, "stamped", "plugin", "demo-brand"))
                with open(os.path.join(made, ".mcp.json"), encoding="utf-8") as fh:
                    wiring = fh.read().replace("${CLAUDE_PLUGIN_ROOT}", json.dumps(made)[1:-1])  # as the host expands it
                entry = json.loads(wiring)["mcpServers"]["brand-corpus"]
                txt, err = ask(two, entry["args"][0], **entry["env"])
                check(not err and "MARK STAMP" in txt and txt.count("MARK ") == 1 and "Binding:" not in txt,
                      f"a stamped plugin's own corpus, from another project: {txt!r}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if fails:
        sys.stderr.write("brand-corpus-mcp selftest: FAIL\n")
        for f in fails:
            sys.stderr.write(f"  - {f}\n")
        return 1
    print("brand-corpus-mcp selftest: OK")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("selftest", "--selftest"):
        sys.exit(selftest())
    try:
        sys.exit(main())
    except (BrokenPipeError, KeyboardInterrupt):
        sys.exit(0)
