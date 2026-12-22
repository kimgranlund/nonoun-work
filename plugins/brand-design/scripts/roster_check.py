#!/usr/bin/env python3
"""roster-check — mechanical validator for a council's references/roster.md.

Proves the roster-file contract (council-rules' references/roster-file-contract.md):
unique handles, handle<->persona-file bijection against the council's critics/ directory,
every row's sub-councils cell non-empty, `full` never used as a literal sub-council value, every
`## Groups` entry resolving to a seated active handle or the literal VACANT, one `leads:`
declaration per ordinary sub-council a row names, matching that sub-council's active lead row
(VACANT only when it has none; `full` and `advisory` are never leads keys), role/status
values drawn from their fixed enums, the reserved `advisory` sub-council's exact pairing
with `role: advisor`, and the `## Role agents` mapping section (dangling agent handle,
a role with no mapped agent, a reserved-name key). A VACANT lead is a named WARNING,
never a failure; an ordinary sub-council with zero seated active critics (declared via
a `leads:` entry) is a named WARNING at the same severity; a zero-member `advisory`
sub-council is a named INFO line, narrower still — it is that reserved sub-council's
normal steady state until a user mints one via /make-critic.

With --hosts it also checks a project council's entry points, each host alone (T-1264):
make-council's references/project-council.md holds the layout and an example. The project is
--project, or the nearest folder above the council that holds .git. The role agents are then
judged per host instead of beside the roster.

Usage:
  roster_check.py <council-skill-dir>   # e.g. brand-design/skills/check-brand-council
  roster_check.py <council-skill-dir> --hosts claude,codex [--project <dir>]
  roster_check.py selftest

Exit codes: 0 = clean (warnings/infos allowed), 1 = a real violation found, 2 = usage
error (missing roster.md, missing critics/ dir, bad arguments). Stdlib only (Python 3.8+).
"""
import os
import re
import subprocess
import sys

ROLE_ENUM = {"lead", "member", "advisor"}
STATUS_ENUM = {"active", "retired"}
ADVISORY = "advisory"
RESERVED = ("full", ADVISORY)
CHAIR = "chair"


class RosterError(Exception):
    """Usage-level problem (exit 2) — file/dir missing, table unparsable."""


def _parse_table(text):
    """Return list of row dicts from the first markdown table in text."""
    lines = text.splitlines()
    rows = []
    header = None
    in_table = False
    for line in lines:
        stripped = line.strip()
        if not stripped.startswith("|"):
            if in_table:
                break
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            in_table = True
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue  # separator row
        if len(cells) != len(header):
            continue
        rows.append(dict(zip(header, cells)))
    if header is None:
        raise RosterError("no markdown table found in roster.md")
    required = {"handle", "sub-councils", "role", "status", "seated", "fixture"}
    missing = required - set(header)
    if missing:
        raise RosterError(f"roster.md table missing column(s): {sorted(missing)}")
    return rows


def _parse_groups(text):
    """Return (groups, groups_kv, errors). `groups`: {group_name: [tokens]} from the '## Groups'
    section's '- name: a=b, c=d' lines (values only, as before). `groups_kv`: {group_name:
    {key: value}} for entries actually written in 'key=value' shape — used to recover which
    ordinary sub-councils the 'leads' entry declares (its keys), since `groups` alone keeps
    only the values. `errors`: declarations the two dicts would otherwise drop or overwrite (a
    repeated group name or key, an empty value, a `leads` entry without a key)."""
    m = re.search(r"^##\s*Groups\s*$", text, re.M)
    if not m:
        return {}, {}, []
    body = text[m.end():]
    nxt = re.search(r"^##\s+", body, re.M)
    if nxt:
        body = body[:nxt.start()]
    groups = {}
    groups_kv = {}
    errors = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("-"):
            continue
        line = line.lstrip("-").strip()
        if ":" not in line:
            continue
        name, rest = line.split(":", 1)
        name = name.strip()
        if name in groups:
            errors.append(f"group '{name}' is declared more than once")
        # entries are "sub=handle, sub2=handle2" or a plain comma list of handles
        tokens = []
        kv = {}
        for part in rest.split(","):
            part = part.strip()
            if "=" in part:
                k, v = part.split("=", 1)
                k, v = k.strip(), v.strip()
                if k in kv:
                    errors.append(f"group '{name}' declares '{k}' more than once")
                if not k or not v:
                    errors.append(f"group '{name}' has an incomplete entry '{part}'")
                if v:
                    tokens.append(v)
                    kv[k] = v
            elif part:
                tokens.append(part)
                if name == "leads":
                    errors.append(f"group 'leads' entry '{part}' names no sub-council "
                                  f"(expected <sub-council>=<handle>|VACANT)")
        groups[name] = tokens
        if kv:
            groups_kv[name] = kv
    return groups, groups_kv, errors


def _parse_role_agents(text):
    """Return {role: agent_handle} from the '## Role agents' section's '- role: handle' lines,
    or None if the section is entirely absent (distinct from an empty section)."""
    m = re.search(r"^##\s*Role agents\s*$", text, re.M)
    if not m:
        return None
    body = text[m.end():]
    nxt = re.search(r"^##\s+", body, re.M)
    if nxt:
        body = body[:nxt.start()]
    mapping = {}
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("-"):
            continue
        line = line.lstrip("-").strip()
        if ":" not in line:
            continue
        role, handle = line.split(":", 1)
        role, handle = role.strip(), handle.strip()
        if role and handle:
            mapping[role] = handle
    return mapping


def check_roster(roster_dir, per_host=False):
    """roster_dir: a council skill's directory (e.g. .../check-brand-council).
    per_host: leave the role agents' files to check_hosts, which judges them for each host.
    Returns (violations, warnings, infos) — three lists of strings."""
    roster_path = os.path.join(roster_dir, "references", "roster.md")
    critics_dir = os.path.join(roster_dir, "references", "critics")
    if not os.path.isfile(roster_path):
        raise RosterError(f"no roster.md at {roster_path}")
    if not os.path.isdir(critics_dir):
        raise RosterError(f"no critics/ directory at {critics_dir}")

    text = open(roster_path, encoding="utf-8").read()
    rows = _parse_table(text)
    groups, groups_kv, group_errors = _parse_groups(text)
    role_agents = _parse_role_agents(text)

    violations = list(group_errors)
    warnings = []
    infos = []

    # unique handles, checked before the set below collapses repeats
    handle_list = [r["handle"] for r in rows if r.get("handle")]
    roster_handles = set(handle_list)
    for h in sorted(roster_handles):
        if handle_list.count(h) > 1:
            violations.append(f"handle '{h}' has {handle_list.count(h)} roster rows, expected one")
    file_handles = set()
    for fn in os.listdir(critics_dir):
        m = re.fullmatch(r"critic-(.+)\.md", fn)
        if m:
            file_handles.add(m.group(1))

    # bijection
    for h in sorted(roster_handles - file_handles):
        violations.append(f"roster row '{h}' has no matching critic-{h}.md file")
    for h in sorted(file_handles - roster_handles):
        violations.append(f"critic-{h}.md exists on disk but has no roster.md row")

    active_handles = {r["handle"] for r in rows if r.get("status") == "active"}

    for r in rows:
        handle = r.get("handle", "<blank>")
        subs = [s.strip() for s in r.get("sub-councils", "").split(",") if s.strip()]
        if not subs:
            violations.append(f"'{handle}' has an empty sub-councils cell")
        if "full" in subs:
            violations.append(f"'{handle}' lists reserved name 'full' as a sub-council")
        role = r.get("role", "")
        if role not in ROLE_ENUM:
            violations.append(
                f"'{handle}' has unknown role '{role}' (expected lead|member|advisor)"
            )
        # advisory <-> advisor pairing is exact and bidirectional
        if ADVISORY in subs and role != "advisor":
            violations.append(
                f"'{handle}' lists '{ADVISORY}' in sub-councils but role is '{role}', "
                f"not 'advisor'"
            )
        if role == "advisor" and subs != [ADVISORY]:
            violations.append(
                f"'{handle}' has role 'advisor' but sub-councils is {subs!r}, "
                f"not exactly ['{ADVISORY}']"
            )
        status = r.get("status", "")
        if status not in STATUS_ENUM:
            violations.append(f"'{handle}' has unknown status '{status}' (expected active|retired)")
        if not r.get("seated", "").strip():
            violations.append(f"'{handle}' has an empty seated cell")
        if not r.get("fixture", "").strip():
            violations.append(f"'{handle}' has an empty fixture cell")

    # at most one lead per sub-council
    lead_subs = {}
    for r in rows:
        if r.get("role") == "lead":
            for s in [x.strip() for x in r.get("sub-councils", "").split(",") if x.strip()]:
                lead_subs.setdefault(s, []).append(r.get("handle"))
    for sub, handles in lead_subs.items():
        if len(handles) > 1:
            violations.append(f"sub-council '{sub}' has more than one lead row: {handles}")

    # groups: every token resolves to VACANT or a seated active handle
    for gname, tokens in groups.items():
        for tok in tokens:
            if tok == "VACANT":
                warnings.append(f"group '{gname}' has a VACANT slot")
                continue
            if tok not in active_handles:
                violations.append(
                    f"group '{gname}' references '{tok}', which is not a seated active handle"
                )

    # leads: one declaration per ordinary sub-council, naming its active lead row or a real vacancy
    leads = groups_kv.get("leads", {})
    for sub in RESERVED:
        if sub in leads:
            violations.append(f"group 'leads' declares reserved name '{sub}', which has no lead")
    declared = {sub: h for sub, h in leads.items() if sub not in RESERVED}
    memberships = {}
    for r in rows:
        for sub in [s.strip() for s in r.get("sub-councils", "").split(",") if s.strip()]:
            if sub not in RESERVED:
                memberships.setdefault(sub, []).append(r)
    for sub, members in memberships.items():
        if sub not in declared:
            violations.append(
                f"sub-council '{sub}' ({', '.join(r.get('handle', '') for r in members)}) has no "
                f"'leads:' declaration (name its lead, or VACANT)"
            )
    for sub, handle in declared.items():
        active_leads = [
            r.get("handle") for r in memberships.get(sub, [])
            if r.get("role") == "lead" and r.get("status") == "active"
        ]
        if handle == "VACANT":
            if active_leads:
                violations.append(
                    f"group 'leads' declares '{sub}' VACANT, but {active_leads} is its active lead"
                )
        elif handle in active_handles and handle not in active_leads:
            violations.append(
                f"group 'leads' declares '{handle}' for '{sub}', but its active lead row is "
                f"{active_leads or 'missing (declare VACANT)'}"
            )

    # advisory: zero active advisors is legal-by-design (user-minted, never shipped seated) —
    # reported as a named INFO line, never a warning or failure
    advisor_count = sum(
        1 for r in rows
        if r.get("status") == "active" and ADVISORY in
        [s.strip() for s in r.get("sub-councils", "").split(",") if s.strip()]
    )
    if advisor_count == 0:
        infos.append(
            f"'{ADVISORY}' sub-council has no seated critics — expected until a user mints "
            f"one via /make-critic"
        )

    # ordinary sub-councils are enumerated from the required 'leads' group's own keys
    # (roster-file-contract.md: "one entry per sub-council, naming that sub-council's lead
    # handle, or VACANT") — 'full' (the computed union) and 'advisory' (no lead concept) are
    # rejected as leads-group keys above, so this list is exactly the ordinary sub-councils.
    ordinary_subcouncils = list(declared)
    for sub in ordinary_subcouncils:
        seated = sum(
            1 for r in rows
            if r.get("status") == "active"
            and sub in [s.strip() for s in r.get("sub-councils", "").split(",") if s.strip()]
        )
        if seated == 0:
            warnings.append(
                f"sub-council '{sub}' has no seated active critics — an ordinary sub-council "
                f"may legitimately start empty (e.g. newly declared), same severity as a "
                f"VACANT lead"
            )

    # '## Role agents' mapping: dangling handle -> FAIL, unmapped role -> WARNING, a key that
    # is neither 'chair' nor a declared ordinary sub-council (incl. the reserved 'advisory') ->
    # FAIL. Section entirely absent is treated as an empty mapping (every role unmapped).
    agents_dir = os.path.normpath(os.path.join(roster_dir, os.pardir, os.pardir, "agents"))
    known_roles = {CHAIR} | set(ordinary_subcouncils)
    mapping = role_agents or {}
    for role, handle in mapping.items():
        if role not in known_roles:
            reason = (
                f"'{role}' is the reserved 'advisory' sub-council, which has no role agent"
                if role == ADVISORY
                else f"'{role}' is neither 'chair' nor a 'leads:'-declared ordinary sub-council"
            )
            violations.append(f"'## Role agents' names '{role}' as a key, but {reason}")
            continue
        if not per_host and not _agent_resolves(handle, agents_dir):
            violations.append(
                f"'## Role agents' entry '{role}' -> '{handle}' has no matching "
                f"agents/{handle}.md file (beside the roster or in brand-design's own agents/)"
            )
    for role in sorted(known_roles - set(mapping.keys())):
        warnings.append(
            f"role '{role}' has no '## Role agents' entry — an addressable seat not yet mapped"
        )

    return violations, warnings, infos


PLUGIN_NAME = "brand-design"
PLUGIN_AGENTS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "agents")
)


def _agent_resolves(handle, agents_dir):
    """A '## Role agents' handle resolves beside the roster first (<roster>/../../agents), then
    in this plugin's own agents/ (a project-local council reusing brand-design's agents). The
    plugin fallback accepts a bare handle or the 'brand-design:<handle>' qualified name; a
    handle with any other prefix or a path separator is looked up locally only."""
    if os.path.isfile(os.path.join(agents_dir, f"{handle}.md")):
        return True
    bare = handle[len(PLUGIN_NAME) + 1:] if handle.startswith(PLUGIN_NAME + ":") else handle
    if not bare or ":" in bare or "/" in bare or os.sep in bare:
        return False
    return os.path.isfile(os.path.join(PLUGIN_AGENTS_DIR, f"{bare}.md"))


HOSTS = {
    # option value: (name in the output, skill folder, role folder, role file extension)
    "claude": ("Claude Code", ".claude/skills", ".claude/agents", ".md"),
    "codex": ("Codex", ".agents/skills", ".codex/agents", ".toml"),
}
NAME_MAP = ".name-map.md"


class Problem(Exception):
    """One thing wrong with one file; the message names the file."""


class Missing(Problem):
    """The path does not exist, in any case."""


def _on_disk(root, rel, links=0):
    """The path of rel below root with every symlink followed, still relative to root. Each part
    must be spelled as its folder lists it: isfile() accepts any case on macOS and Windows, and
    the same path then fails in a checkout on Linux."""
    if os.path.isabs(rel):
        raise Problem(f"{rel} is an absolute path, not one from the project root")
    if links > 20:
        raise Problem(f"{rel} goes through a loop of symlinks")
    done = []
    parts = [p for p in rel.split("/") if p not in ("", ".")]
    for i, part in enumerate(parts):
        if part == "..":
            if not done:
                raise Problem(f"{rel} leaves the project")
            done.pop()
            continue
        folder = os.path.join(root, *done)
        names = os.listdir(folder) if os.path.isdir(folder) else []
        if part not in names:
            other = [n for n in names if n.casefold() == part.casefold()]
            if other:
                raise Problem(f"{rel} is in the wrong case: on disk '{part}' is '{other[0]}'")
            raise Missing(f"{rel} does not exist")
        full = os.path.join(folder, part)
        if os.path.islink(full):
            target = os.readlink(full)
            if os.path.isabs(target):
                raise Problem(f"{rel} goes through a symlink to the absolute path {target}")
            return _on_disk(root, "/".join(done + [target] + parts[i + 1:]), links + 1)
        done.append(part)
    return "/".join(done)


def _git_ignores(root, rel):
    """True or False, or None when root is not in a Git checkout. The user's global ignore file
    does not count: nobody else's checkout has it."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        code = subprocess.run(
            ["git", "-C", root, "-c", f"core.excludesFile={os.devnull}", "check-ignore", "-q",
             "--", rel], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
    except OSError:
        return None
    return {0: True, 1: False}.get(code)


def _load(root, rel):
    """(path as on disk, text) of a file that a clean checkout will also have."""
    path = _on_disk(root, rel)
    try:
        with open(os.path.join(root, path), encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        raise Problem(f"{rel} cannot be read: {e}")
    # Git answers for a symlink, not for a path behind one, so ask for the first link and the file.
    parts = rel.split("/")
    links = (p for p in ("/".join(parts[:i + 1]) for i in range(len(parts)))
             if os.path.islink(os.path.join(root, p)))
    for name in (next(links, None), path):
        if name and _git_ignores(root, name):
            raise Problem(f"{name} is ignored by Git, so a clean checkout lacks it")
    return path, text


def _frontmatter(text):
    """The top-level keys of a Markdown header; a folded or block value is joined."""
    m = re.match(r"---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", text, re.S)
    data, key = {}, None
    for line in m.group(1).split("\n") if m else []:
        top = re.match(r"([\w-]+):(?:\s+(.*))?$", line)
        if top:
            key, value = top.group(1), (top.group(2) or "").strip()
            data[key] = "" if re.fullmatch(r"[>|][+-]?", value) else value.strip("\"'")
        elif key and line[:1] in (" ", "\t"):
            data[key] = (data[key] + " " + line.strip()).strip()
    return data


_ESCAPES = {"b": "\b", "t": "\t", "n": "\n", "f": "\f", "r": "\r", '"': '"', "\\": "\\"}
_TOML_SPACE = re.compile(r"(?:[ \t\r\n]|#[^\n]*)*")
_TOML_KEY = re.compile(r"([A-Za-z0-9_-]+)[ \t]*=[ \t]*")
_TOML_TABLE = re.compile(r"\[\[[^\[\]\n]+\]\]|\[[^\[\]\n]+\]")
_TOML_STRING = re.compile(
    r'"""(?P<mb>(?:[^"\\]|\\.|"{1,2}(?!"))*)"""'
    r"|'''(?P<ml>(?:[^']|'{1,2}(?!'))*)'''"
    r'|"(?!"")(?P<b>(?:[^"\\\n]|\\[^\n])*)"'
    r"|'(?!'')(?P<l>[^'\n]*)'", re.S)
_TOML_PLAIN = re.compile(r"(?:true|false|[+-]?\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)(?![\w.:+-])")


def _toml_value(text, pos):
    if text[pos:pos + 1] == "[":
        items, pos = [], _TOML_SPACE.match(text, pos + 1).end()
        while text[pos:pos + 1] != "]":
            value, pos = _toml_value(text, pos)
            items.append(value)
            pos = _TOML_SPACE.match(text, pos).end()
            if text[pos:pos + 1] == ",":
                pos = _TOML_SPACE.match(text, pos + 1).end()
            elif text[pos:pos + 1] != "]":
                raise ValueError("an array is not closed")
        return items, pos + 1
    m = _TOML_STRING.match(text, pos)
    if not m:
        m = _TOML_PLAIN.match(text, pos)
        if not m:
            raise ValueError("a value is missing, not closed, or of a kind this check does not read")
        return m.group(), m.end()
    kind = m.lastgroup
    raw = m.group(kind)
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", raw):
        raise ValueError("a string holds a control character")
    if kind in ("mb", "ml") and raw[:1] == "\n":
        raw = raw[1:]
    if kind in ("l", "ml"):
        return raw, m.end()
    if kind == "mb":
        raw = re.sub(r"(?<!\\)((?:\\\\)*)\\[ \t]*\n\s*", r"\1", raw)

    def char(e):
        code = e.group(1)
        if code[0] in "uU" and len(code) > 1:
            if 0xD800 <= int(code[1:], 16) <= 0xDFFF:
                raise ValueError(f"\\{code} is not a character")
            return chr(int(code[1:], 16))
        if code not in _ESCAPES:
            raise ValueError(f"unknown escape \\{code}")
        return _ESCAPES[code]
    return re.sub(r"\\(u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|.)", char, raw), m.end()


def _parse_toml(text):
    """The top-level keys of an agent file. Python 3.9 has no tomllib, so every version uses this
    reader and gives the same verdict. It reads strings, arrays and plain values, and skips over
    tables; anything else is a ValueError with the line, never a silent pass."""
    text = text.replace("\r\n", "\n")
    data, seen, pos = {}, set(), 0
    table = None
    while True:
        pos = _TOML_SPACE.match(text, pos).end()
        if pos >= len(text):
            return data
        line = text.count("\n", 0, pos) + 1
        header = _TOML_TABLE.match(text, pos)
        key = _TOML_KEY.match(text, pos)
        if header:
            if header.group() in seen and not header.group().startswith("[["):
                raise ValueError(f"line {line}: {header.group()} is set twice")
            seen.add(header.group())
            pos, table = header.end(), (header.group(), pos)
        elif key:
            if (table, key.group(1)) in seen:
                raise ValueError(f"line {line}: '{key.group(1)}' is set twice")
            seen.add((table, key.group(1)))
            try:
                value, pos = _toml_value(text, key.end())
            except (ValueError, OverflowError) as e:
                raise ValueError(f"line {line}: {e}")
            if table is None:
                data[key.group(1)] = value
        else:
            raise ValueError(f"line {line}: expected 'key = value' or a table, "
                             f"with plain keys")
        if not re.compile(r"[ \t]*(?:#[^\n]*)?(?:\n|$)").match(text, pos):
            raise ValueError(f"line {line}: unexpected text after the value")


def _source(text, rel):
    """The path on the file's `Source:` line, or None when it has none."""
    found = re.findall(r"^Source: `([^`\n]+)`", text, re.M)
    if len(found) > 1:
        raise Problem(f"{rel} has {len(found)} 'Source:' lines, expected one")
    return found[0] if found else None


def _require(data, keys, rel):
    for key in keys:
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise Problem(f"{rel} has no '{key}'")


def _check_skill_entry(root, host, council):
    """The host's skill folder holds an entry named like the council that leads to its SKILL.md."""
    name = os.path.basename(council)
    rel = f"{HOSTS[host][1]}/{name}/SKILL.md"
    path, text = _load(root, rel)
    front = _frontmatter(text)
    _require(front, ("name", "description"), rel)
    if front["name"] != name:
        raise Problem(f"{rel} has the name '{front['name']}', expected '{name}'")
    procedure = f"{council}/SKILL.md"
    if path == procedure:
        return  # the council itself lives here, or the entry is a symlink to it
    source = _source(text, rel)
    if source is None:
        raise Problem(f"{rel} has no 'Source: `{procedure}`' line")
    try:
        target, _ = _load(root, source)
    except Problem as e:
        raise Problem(f"{rel} points to a bad skill path: {e}")
    if target != procedure:
        raise Problem(f"{rel} points to {source}, expected {procedure}")


def _check_role_entry(root, host, role, handle):
    """The host can dispatch this role by its handle. Returns a warning or None."""
    label, _, folder, ext = HOSTS[host]
    bare = handle[len(PLUGIN_NAME) + 1:] if handle.startswith(PLUGIN_NAME + ":") else handle
    if not re.fullmatch(r"[\w.-]+", bare):
        raise Problem(f"role '{role}' names '{handle}', which is not a project or "
                      f"{PLUGIN_NAME} agent")
    rel = f"{folder}/{bare}{ext}"
    in_plugin = f"{bare}.md" in os.listdir(PLUGIN_AGENTS_DIR)
    if bare == handle:
        try:
            _on_disk(root, rel)
        except Missing:
            if not in_plugin:
                raise Problem(f"role '{role}' -> '{handle}': {rel} does not exist")
        else:
            in_plugin = False
    elif not in_plugin:
        raise Problem(f"role '{role}' -> '{handle}': {PLUGIN_NAME} has no such agent")
    if in_plugin:
        # The council runner reads the Chair's text from the plugin. Codex registers no plugin
        # agent, so any other role needs a project file there.
        if host == "codex" and role != CHAIR:
            raise Problem(f"role '{role}' -> '{handle}': {label} has no {PLUGIN_NAME} agents, "
                          f"map the role to a project agent with a {folder}/<name>{ext}")
        return None
    path, text = _load(root, rel)
    if ext == ".toml":
        try:
            data = _parse_toml(text)
        except ValueError as e:
            raise Problem(f"{rel} is not readable TOML: {e}")
        _require(data, ("name", "description", "developer_instructions"), rel)
        text = data["developer_instructions"]
    else:
        data = _frontmatter(text)
        _require(data, ("name", "description"), rel)
    if data["name"] != handle:
        raise Problem(f"{rel} has the name '{data['name']}', but role '{role}' maps to '{handle}'")
    source = _source(text, rel)
    if source is None:
        return f"{rel} has no 'Source:' line, so it is judged as the whole role text"
    try:
        _, body = _load(root, source)
    except Problem as e:
        raise Problem(f"{rel} points to a bad role path: {e}")
    if _frontmatter(body).get("name") != handle:
        raise Problem(f"{rel} points to {source}, which is not the role text of '{handle}'")
    return None


def check_hosts(council_dir, hosts, project=None):
    """Check a project council's entry points. Returns {label: (violations, warnings)} with the
    label 'Council' for what every host shares, then one per host, each judged alone."""
    council_dir = os.path.realpath(council_dir)
    root = os.path.realpath(project) if project else council_dir
    while not project and not os.path.exists(os.path.join(root, ".git")):
        if os.path.dirname(root) == root:
            raise RosterError("no Git checkout above the council; name the project with --project")
        root = os.path.dirname(root)
    try:
        council = _on_disk(root, os.path.relpath(council_dir, root).replace(os.sep, "/"))
    except Problem as e:
        raise RosterError(f"the council is not inside {root}: {e}")
    if not council:
        raise RosterError("the council folder and the project folder are the same")

    violations, warnings = [], []
    results = {"Council": (violations, warnings)}
    name_map = f"{council}/{NAME_MAP}"
    ignored = _git_ignores(root, name_map)
    if ignored is None:
        warnings.append(f"{root} is not a Git checkout, so no ignore rule was checked")
    elif not ignored:
        violations.append(f"{name_map} is not ignored by Git: add '/{name_map}' to .gitignore "
                          f"before you write the map")
    critics = sorted(os.listdir(os.path.join(council_dir, "references", "critics")))
    for rel in ["roster.md"] + [f"critics/{c}" for c in critics if c.startswith("critic-")]:
        try:
            _load(root, f"{council}/references/{rel}")
        except Problem as e:
            violations.append(str(e))

    with open(os.path.join(council_dir, "references", "roster.md"), encoding="utf-8") as f:
        text = f.read()
    # an illegal key already failed in check_roster; no host has to serve it
    legal = {CHAIR} | set(_parse_groups(text)[1].get("leads", {})) - set(RESERVED)
    mapping = {r: h for r, h in (_parse_role_agents(text) or {}).items() if r in legal}
    for host in hosts:
        violations, warnings = results.setdefault(HOSTS[host][0], ([], []))
        try:
            _check_skill_entry(root, host, council)
        except Problem as e:
            violations.append(str(e))
        for role, handle in mapping.items():
            try:
                warning = _check_role_entry(root, host, role, handle)
                if warning:
                    warnings.append(warning)
            except Problem as e:
                violations.append(str(e))
    return results


def _main_hosts(argv):
    import argparse
    parser = argparse.ArgumentParser(prog="roster_check.py")
    parser.add_argument("council")
    parser.add_argument("--hosts", required=True, help="comma-separated: " + ", ".join(HOSTS))
    parser.add_argument("--project", help="project root (default: the Git checkout)")
    try:
        args = parser.parse_args(argv)
    except SystemExit as e:
        return e.code
    hosts = list(dict.fromkeys(h.strip() for h in args.hosts.split(",")))
    unknown = [h for h in hosts if h not in HOSTS]
    if unknown:
        sys.stderr.write(f"roster-check: unknown host {unknown}, expected {', '.join(HOSTS)}\n")
        return 2
    try:
        violations, warnings, infos = check_roster(args.council, per_host=True)
        results = check_hosts(args.council, hosts, args.project)
    except RosterError as e:
        sys.stderr.write(f"roster-check: {e}\n")
        return 2
    results["Council"] = (violations + results["Council"][0], warnings + results["Council"][1])
    for i in infos:
        print(f"INFO: Council: {i}")
    for label, (_, warns) in results.items():
        for w in warns:
            print(f"WARN: {label}: {w}")
    for label, (fails, _) in results.items():
        for v in fails:
            print(f"FAIL: {label}: {v}")
    for label, (fails, warns) in results.items():
        verdict = f"FAIL ({len(fails)})" if fails else "OK"
        print(f"roster-check: {label}: {verdict}, {len(warns)} warning(s)")
    return 1 if any(fails for fails, _ in results.values()) else 0


def main(argv):
    if argv and argv[0] in ("selftest", "--selftest"):
        return selftest()
    if any(a.split("=")[0] in ("--hosts", "--project") for a in argv):
        return _main_hosts(argv)
    if len(argv) != 1:
        sys.stderr.write("usage: roster_check.py <council-skill-dir> "
                         "[--hosts claude,codex [--project <dir>]]|selftest\n")
        return 2
    try:
        violations, warnings, infos = check_roster(argv[0])
    except RosterError as e:
        sys.stderr.write(f"roster-check: {e}\n")
        return 2
    for i in infos:
        print(f"INFO: {i}")
    for w in warnings:
        print(f"WARN: {w}")
    if violations:
        for v in violations:
            print(f"FAIL: {v}")
        return 1
    print(f"roster-check: OK ({len(warnings)} warning(s), {len(infos)} info line(s))")
    return 0


def selftest():
    import tempfile
    fails = []

    def expect(cond, msg):
        if not cond:
            fails.append(msg)

    DEMO_AGENTS = ("demo-chair-agent", "demo-strategy-agent", "demo-design-agent")

    def make_council(tmp, roster_text, handles, agent_files=DEMO_AGENTS):
        # Mirrors the real layout: <plugin>/skills/<council>/... and <plugin>/agents/*.md,
        # siblings — roster_check.py's agents_dir resolves two levels up from the skill dir.
        plugin_dir = os.path.join(tmp, "plugin")
        d = os.path.join(plugin_dir, "skills", "council")
        os.makedirs(os.path.join(d, "references", "critics"), exist_ok=True)
        with open(os.path.join(d, "references", "roster.md"), "w", encoding="utf-8") as f:
            f.write(roster_text)
        for h in handles:
            open(os.path.join(d, "references", "critics", f"critic-{h}.md"), "w").write("# x\n")
        if agent_files:
            agents_dir = os.path.join(plugin_dir, "agents")
            os.makedirs(agents_dir, exist_ok=True)
            for name in agent_files:
                open(os.path.join(agents_dir, f"{name}.md"), "w").write("# agent\n")
        return d

    valid_roster = """\
| handle | sub-councils | role | status | seated | fixture |
|---|---|---|---|---|---|
| a-b | strategy | lead | active | 2026-08-01 | inline |
| c-d | strategy | member | active | 2026-08-01 | inline |
| e-f | design | member | active | 2026-08-01 | inline |

## Groups

- leads: strategy=a-b, design=VACANT

## Role agents

- chair: demo-chair-agent
- strategy: demo-strategy-agent
- design: demo-design-agent
"""

    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, valid_roster, ["a-b", "c-d", "e-f"])
        violations, warnings, infos = check_roster(d)
        expect(violations == [], f"valid roster wrongly flagged: {violations}")
        expect(len(warnings) == 1 and "VACANT" in warnings[0],
               f"expected exactly one VACANT warning (role-agent mapping is complete), got {warnings}")
        expect(len(infos) == 1 and ADVISORY in infos[0],
               f"expected exactly one advisory-empty INFO (no advisory rows in this fixture), "
               f"got {infos}")
        rc = main([d])
        expect(rc == 0, f"main() should exit 0 on a valid roster with only a VACANT warning, got {rc}")

    # negative: orphan persona file (no roster row)
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, valid_roster, ["a-b", "c-d", "e-f", "g-h"])
        violations, _, _ = check_roster(d)
        expect(any("g-h" in v and "no roster.md row" in v for v in violations),
               f"orphan persona file not caught: {violations}")

    # negative: roster row with no matching file
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, valid_roster, ["a-b", "c-d"])  # missing e-f
        violations, _, _ = check_roster(d)
        expect(any("e-f" in v and "no matching critic" in v for v in violations),
               f"dangling roster row not caught: {violations}")

    # negative: empty sub-councils cell
    empty_subs = valid_roster.replace("| e-f | design | member", "| e-f |  | member")
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, empty_subs, ["a-b", "c-d", "e-f"])
        violations, _, _ = check_roster(d)
        expect(any("empty sub-councils" in v for v in violations),
               f"empty sub-councils cell not caught: {violations}")

    # negative: 'full' used as a literal sub-council value
    full_literal = valid_roster.replace("| e-f | design |", "| e-f | full |")
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, full_literal, ["a-b", "c-d", "e-f"])
        violations, _, _ = check_roster(d)
        expect(any("reserved name 'full'" in v for v in violations),
               f"literal 'full' sub-council value not caught: {violations}")

    # negative: dangling group handle
    dangling_group = valid_roster.replace("design=VACANT", "design=nobody")
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, dangling_group, ["a-b", "c-d", "e-f"])
        violations, _, _ = check_roster(d)
        expect(any("nobody" in v for v in violations),
               f"dangling group handle not caught: {violations}")

    # negative: unknown role/status
    bad_role = valid_roster.replace("| c-d | strategy | member |", "| c-d | strategy | chair |")
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, bad_role, ["a-b", "c-d", "e-f"])
        violations, _, _ = check_roster(d)
        expect(any("unknown role" in v for v in violations),
               f"unknown role value not caught: {violations}")

    # negative: two leads in the same sub-council
    two_leads = valid_roster.replace("| c-d | strategy | member |", "| c-d | strategy | lead |")
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, two_leads, ["a-b", "c-d", "e-f"])
        violations, _, _ = check_roster(d)
        expect(any("more than one lead" in v for v in violations),
               f"double-lead sub-council not caught: {violations}")

    # positive: a correctly-seated advisor row -> clean, and the empty-advisory INFO disappears
    with_advisor = valid_roster.replace(
        "|---|---|---|---|---|---|\n",
        "|---|---|---|---|---|---|\n"
        "| g-h | advisory | advisor | active | 2026-08-21 | unpromoted, inline |\n",
    )
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, with_advisor, ["a-b", "c-d", "e-f", "g-h"])
        violations, _, infos = check_roster(d)
        expect(violations == [], f"a correctly-seated advisor row was wrongly flagged: {violations}")
        expect(infos == [], f"a seated advisor should clear the empty-advisory INFO, got {infos}")

    # negative: 'advisory' in sub-councils but role isn't 'advisor'
    advisory_wrong_role = with_advisor.replace(
        "| g-h | advisory | advisor |", "| g-h | advisory | member |"
    )
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, advisory_wrong_role, ["a-b", "c-d", "e-f", "g-h"])
        violations, _, _ = check_roster(d)
        expect(any("g-h" in v and "not 'advisor'" in v for v in violations),
               f"advisory row with non-advisor role not caught: {violations}")

    # negative: role 'advisor' but sub-councils isn't exactly ['advisory']
    advisor_wrong_subs = with_advisor.replace(
        "| g-h | advisory | advisor |", "| g-h | strategy | advisor |"
    )
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, advisor_wrong_subs, ["a-b", "c-d", "e-f", "g-h"])
        violations, _, _ = check_roster(d)
        expect(any("g-h" in v and "not exactly" in v for v in violations),
               f"advisor role with wrong sub-councils not caught: {violations}")

    # negative: an ordinary sub-council declared (via 'leads') with zero seated active
    # critics -> a named WARNING, same severity as a VACANT lead, distinct from advisory's INFO
    empty_ordinary = valid_roster.replace(
        "- leads: strategy=a-b, design=VACANT",
        "- leads: strategy=a-b, design=VACANT, creative=VACANT",
    ).replace(
        "- design: demo-design-agent",
        "- design: demo-design-agent\n- creative: demo-creative-agent",
    )
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(
            tmp, empty_ordinary, ["a-b", "c-d", "e-f"],
            agent_files=DEMO_AGENTS + ("demo-creative-agent",),
        )
        violations, warnings, _ = check_roster(d)
        expect(violations == [], f"a newly-declared empty ordinary sub-council wrongly failed: {violations}")
        expect(any("creative" in w and "no seated active critics" in w for w in warnings),
               f"empty ordinary sub-council ('creative') not caught as a WARNING: {warnings}")
        rc = main([d])
        expect(rc == 0, f"main() should exit 0 on an empty ordinary sub-council, got {rc}")

    # positive: role-agent mapping complete and every handle resolves -> no mapping violations
    # or warnings (already proven by the baseline valid_roster case above; restated here as its
    # own explicit case so a future edit to the baseline can't silently stop covering this)
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, valid_roster, ["a-b", "c-d", "e-f"])
        violations, warnings, _ = check_roster(d)
        expect(not any("Role agents" in v for v in violations),
               f"a complete, resolvable role-agent mapping was wrongly flagged: {violations}")
        expect(not any("Role agents" in w for w in warnings),
               f"a complete role-agent mapping wrongly warned about an unmapped role: {warnings}")

    # negative: dangling role-agent handle (mapped name has no agents/<handle>.md file) -> FAIL
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(
            tmp, valid_roster, ["a-b", "c-d", "e-f"],
            agent_files=("demo-chair-agent", "demo-design-agent"),  # demo-strategy-agent missing
        )
        violations, _, _ = check_roster(d)
        expect(any("demo-strategy-agent" in v and "no matching" in v for v in violations),
               f"dangling role-agent handle not caught: {violations}")

    # negative: a role with no '## Role agents' entry at all -> WARNING, never a FAIL
    missing_role_entry = valid_roster.replace("- design: demo-design-agent\n", "")
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, missing_role_entry, ["a-b", "c-d", "e-f"])
        violations, warnings, _ = check_roster(d)
        expect(not any("design" in v and "Role agents" in v for v in violations),
               f"an unmapped role was wrongly FAILed instead of warned: {violations}")
        expect(any("design" in w and "no '## Role agents' entry" in w for w in warnings),
               f"unmapped role 'design' not caught as a WARNING: {warnings}")

    # negative: '## Role agents' section entirely absent -> treated as every role unmapped
    # (warnings only, never a FAIL)
    no_role_agents_section = valid_roster.split("\n## Role agents")[0] + "\n"
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(tmp, no_role_agents_section, ["a-b", "c-d", "e-f"])
        violations, warnings, _ = check_roster(d)
        expect(not any("Role agents" in v for v in violations),
               f"an absent '## Role agents' section wrongly failed: {violations}")
        expect(sum(1 for w in warnings if "no '## Role agents' entry" in w) == 3,
               f"expected one unmapped-role warning each for 'chair', 'strategy', and 'design' "
               f"(chair + this fixture's two leads keys), got {warnings}")

    # negative: '## Role agents' names the reserved 'advisory' sub-council -> FAIL
    role_agents_advisory = valid_roster.replace(
        "- design: demo-design-agent",
        "- design: demo-design-agent\n- advisory: demo-advisory-agent",
    )
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(
            tmp, role_agents_advisory, ["a-b", "c-d", "e-f"],
            agent_files=DEMO_AGENTS + ("demo-advisory-agent",),
        )
        violations, _, _ = check_roster(d)
        expect(any("advisory" in v and "reserved" in v for v in violations),
               f"'## Role agents' naming the reserved 'advisory' sub-council not caught: {violations}")

    # negative: '## Role agents' names a key that is neither 'chair' nor a declared sub-council
    role_agents_unknown_key = valid_roster.replace(
        "- design: demo-design-agent",
        "- design: demo-design-agent\n- marketing: demo-marketing-agent",
    )
    with tempfile.TemporaryDirectory() as tmp:
        d = make_council(
            tmp, role_agents_unknown_key, ["a-b", "c-d", "e-f"],
            agent_files=DEMO_AGENTS + ("demo-marketing-agent",),
        )
        violations, _, _ = check_roster(d)
        expect(any("marketing" in v and "neither 'chair' nor" in v for v in violations),
               f"'## Role agents' naming an undeclared role not caught: {violations}")

    # project-local council: handles absent beside the roster resolve against brand-design's own
    # agents/ (bare or 'brand-design:'-qualified); a handle found nowhere still FAILs
    for qualified in ("council-chair-agent", "brand-design:council-chair-agent"):
        with tempfile.TemporaryDirectory() as tmp:
            d = make_council(
                tmp, valid_roster.replace("- chair: demo-chair-agent", f"- chair: {qualified}"),
                ["a-b", "c-d", "e-f"],
                agent_files=("demo-strategy-agent", "demo-design-agent"),
            )
            violations, _, _ = check_roster(d)
            expect(not any("Role agents" in v for v in violations),
                   f"plugin agent '{qualified}' did not resolve for a project-local roster: "
                   f"{violations}")
    for bogus in ("no-such-agent", "brand-design:no-such-agent", "other-plugin:council-chair-agent"):
        with tempfile.TemporaryDirectory() as tmp:
            d = make_council(
                tmp, valid_roster.replace("- chair: demo-chair-agent", f"- chair: {bogus}"),
                ["a-b", "c-d", "e-f"],
                agent_files=("demo-strategy-agent", "demo-design-agent"),
            )
            violations, _, _ = check_roster(d)
            expect(any(bogus in v and "no matching" in v for v in violations),
                   f"unresolvable role agent '{bogus}' not caught: {violations}")

    # lead declarations and unique handles: each mutation of the valid roster fails main() on its
    # own, with exactly the one violation it plants (a fresh council per case)
    leads_line = "- leads: strategy=a-b, design=VACANT"
    c_row = "| c-d | strategy | member | active | 2026-08-01 | inline |\n"
    for name, old, new, expected in (
        ("missing handle as lead", "strategy=a-b", "strategy=missing", "'missing', which is not"),
        ("member declared lead", "strategy=a-b", "strategy=c-d", "'c-d' for 'strategy'"),
        ("lead from another council", "strategy=a-b", "strategy=e-f", "'e-f' for 'strategy'"),
        ("duplicate handle", c_row, c_row * 2, "handle 'c-d' has 2 roster rows"),
        ("undeclared membership", "| e-f | design |", "| e-f | video |", "sub-council 'video' (e-f)"),
        ("false vacancy", "strategy=a-b", "strategy=VACANT", "declares 'strategy' VACANT"),
        ("reserved advisory", leads_line, leads_line + ", advisory=VACANT", "reserved name 'advisory'"),
        ("reserved full", leads_line, leads_line + ", full=VACANT", "reserved name 'full'"),
        ("repeated leads key", leads_line, "- leads: strategy=c-d, strategy=a-b, design=VACANT",
         "declares 'strategy' more than once"),
        ("repeated leads line", leads_line, "- leads: strategy=c-d\n" + leads_line,
         "'leads' is declared more than once"),
        ("empty leads value", leads_line, leads_line + ", creative=", "incomplete entry 'creative='"),
        ("leads entry without a key", leads_line, leads_line + ", a-b", "names no sub-council"),
    ):
        expect(valid_roster.count(old) == 1, f"{name}: fixture text {old!r} not found once")
        with tempfile.TemporaryDirectory() as tmp:
            d = make_council(tmp, valid_roster.replace(old, new), ["a-b", "c-d", "e-f"])
            violations, _, _ = check_roster(d)
            expect(len(violations) == 1 and expected in violations[0],
                   f"{name}: expected one violation naming {expected!r}, got {violations}")
            rc = main([d])
            expect(rc == 1, f"{name}: main() should exit 1, got {rc}")

    _selftest_hosts(expect)

    # usage-error path: missing roster.md / missing critics dir -> exit 2
    with tempfile.TemporaryDirectory() as tmp:
        empty_dir = os.path.join(tmp, "nope")
        os.makedirs(empty_dir)
        rc = main([empty_dir])
        expect(rc == 2, f"missing roster.md should exit 2 (usage error), got {rc}")

    # usage-error path: wrong arg count
    rc_argc = main([])
    expect(rc_argc == 2, f"no args should exit 2, got {rc_argc}")

    if fails:
        sys.stderr.write("roster_check selftest: FAIL\n")
        for m in fails:
            sys.stderr.write(f"  - {m}\n")
        return 1
    print("roster_check selftest: OK (bijection both directions, empty sub-councils, reserved "
          "'full', dangling group handle, unknown role/status, double-lead, duplicate handle, "
          "undeclared membership, wrong, falsely vacant, reserved, repeated or incomplete "
          "'leads:' declarations, VACANT-is-warning-"
          "not-failure, zero-advisor-is-info-not-failure, advisory<->advisor exact pairing both "
          "directions, empty-ordinary-sub-council-is-warning, '## Role agents' mapping "
          "(dangling handle FAIL, plugin-agent fallback bare and brand-design:-qualified, unmapped role WARNING incl. section-absent, reserved-name and "
          "undeclared-key FAIL), both usage-error paths, and with --hosts the make-council "
          "example for one host and both plus one broken copy per rule, all correctly caught)")
    return 0


EXAMPLE = os.path.join(PLUGIN_AGENTS_DIR, os.pardir, "skills", "make-council", "references",
                       "project-council.md")


def _example_files():
    """{path: text} from the 'File `path`:' blocks of make-council's example."""
    with open(EXAMPLE, encoding="utf-8") as f:
        return dict(re.findall(r"^File `([^`]+)`:\n\n```\w*\n(.*?)^```$", f.read(), re.M | re.S))


def _selftest_hosts(expect):
    import contextlib
    import io
    import tempfile

    files = _example_files()
    council = "council/skills/bakery-council"
    roster = council + "/references/roster.md"
    convener = "bakery-label-convener"
    claude_skill, codex_skill = (f"{d}/skills/bakery-council/SKILL.md" for d in (".claude", ".agents"))
    claude_role, codex_role = f".claude/agents/{convener}.md", f".codex/agents/{convener}.toml"
    body = f"council/agents/{convener}.md"

    def run(change=None, hosts="claude,codex", git=True, links=(), extra=()):
        """Write a changed copy of the example, check it, return (exit code, output)."""
        tree = dict(files)
        for path, text in (change or {}).items():
            if text is None:
                del tree[path]
            else:
                tree[path] = text
        with tempfile.TemporaryDirectory() as tmp:
            for path, text in tree.items():
                full = os.path.join(tmp, path)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8") as f:
                    f.write(text)
            for path, target in links:
                os.makedirs(os.path.dirname(os.path.join(tmp, path)), exist_ok=True)
                os.symlink(target.replace("TMP", tmp), os.path.join(tmp, path))
            if git:
                env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
                subprocess.run(["git", "init", "-q", tmp], check=True, env=env)
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                rc = main([os.path.join(tmp, council)] + (["--hosts", hosts] if hosts else [])
                          + ([] if git or not hosts else ["--project", tmp])
                          + [a.replace("TMP", tmp) for a in extra])
            return rc, out.getvalue()

    def edit(path, old, new):
        expect(files[path].count(old) >= 1, f"example {path} no longer holds {old!r}")
        return {path: files[path].replace(old, new)}

    def moved(old, new):
        return {old: None, new: files[old]}

    # the example passes: plain, for each host with only that host's files, and for both
    for name, change, hosts in (
        ("plain", {}, None), ("both", {}, "claude,codex"),
        ("claude only", {codex_skill: None, codex_role: None}, "claude"),
        ("codex only", {claude_skill: None, claude_role: None}, "codex"),
        ("whole role text in the TOML, no Markdown role", {
            claude_skill: None, claude_role: None, body: None,
            codex_role: f'name = "{convener}"\ndescription = "d"\ndeveloper_instructions = "Do it."\n'},
         "codex"),
        ("bare Chair handle", edit(roster, "brand-design:council", "council"), "claude,codex"),
    ):
        rc, out = run(change, hosts)
        expect(rc == 0 and "FAIL" not in out, f"example, {name}: expected a pass, got {rc}: {out}")
        expect(("no 'Source:' line" in out) == name.startswith("whole"), f"example, {name}: {out}")

    # the mapping shown in SKILL.md is the example's
    with open(os.path.join(os.path.dirname(EXAMPLE), os.pardir, "SKILL.md"), encoding="utf-8") as f:
        expect(_parse_role_agents(f.read()) == _parse_role_agents(files[roster]),
               "make-council's SKILL.md and its example show different role mappings")

    # a council that already lives in a host's skill folder, and an entry that is a symlink
    rc, out = run({codex_skill: None}, links=[(".agents/skills/bakery-council", "../../" + council)])
    expect(rc == 0, f"a relative symlink as the entry should pass: {out}")
    rc, out = run({codex_skill: None}, links=[(".agents/skills/bakery-council", "TMP/" + council)])
    expect(rc == 1 and "FAIL: Codex" in out and "absolute path" in out, f"absolute symlink: {out}")

    rc, out = run({codex_skill: None}, links=[(".agents/skills/bakery-council", "bakery-council")])
    expect(rc == 1 and "FAIL: Codex" in out and "loop of symlinks" in out, f"symlink loop: {out}")
    rc, out = run({codex_skill: None, ".gitignore": files[".gitignore"] + "/.agents/skills/*\n"},
                  links=[(".agents/skills/bakery-council", "../../" + council)])
    expect(rc == 1 and "FAIL: Codex" in out and "clean checkout lacks it" in out,
           f"ignored symlink: {out}")

    # without Git the ignore rules are named as unchecked, not passed over in silence
    rc, out = run(git=False)
    expect(rc == 0 and "no ignore rule was checked" in out, f"no Git checkout: {out}")

    # the user's own ignore file does not cover the map, and a GIT_* variable of the caller changes nothing
    with tempfile.TemporaryDirectory() as home:
        os.makedirs(os.path.join(home, ".config", "git"))
        with open(os.path.join(home, ".config", "git", "ignore"), "w", encoding="utf-8") as f:
            f.write(".name-map.md\n")
        kept = dict(os.environ)
        try:
            os.environ["HOME"] = home
            os.environ["XDG_CONFIG_HOME"] = os.path.join(home, ".config")
            rc, out = run({".gitignore": "x\n"})
            expect(rc == 1 and "is not ignored by Git" in out, f"only a global ignore file: {out}")
            os.environ["GIT_DIR"] = os.path.join(home, "none")
            rc, out = run()
            expect(rc == 0 and "no ignore rule was checked" not in out, f"GIT_DIR of the caller: {out}")
        finally:
            os.environ.clear()
            os.environ.update(kept)

    # each broken copy fails for the named part only, and the other parts stay OK
    toml, md = files[codex_role], files[claude_role]
    source = f"Source: `{council}/SKILL.md`"
    for name, part, change, expected in (
        ("unknown role key judge", "Council",
         edit(roster, "- chair:", "- judge: brand-design:brand-judge\n- chair:"), "neither 'chair' nor"),
        ("unknown role key critic-shell", "Council",
         edit(roster, "- chair:", "- critic-shell: brand-design:brand-judge\n- chair:"),
         "neither 'chair' nor"),
        ("name map not ignored", "Council", {".gitignore": "x\n"}, "is not ignored by Git"),
        ("persona ignored", "Council",
         {".gitignore": files[".gitignore"] + "critic-crumb-c.md\n"}, "clean checkout lacks it"),
        ("roster ignored", "Council", {".gitignore": files[".gitignore"] + "roster.md\n"},
         "clean checkout lacks it"),
        ("missing skill entry", "Codex", {codex_skill: None}, "does not exist"),
        ("broken skill path", "Codex", edit(codex_skill, source, "Source: `council/none/SKILL.md`"),
         "bad skill path"),
        ("skill path out of the project", "Codex", edit(codex_skill, source, "Source: `../SKILL.md`"),
         "leaves the project"),
        ("absolute skill path", "Codex", edit(codex_skill, source, f"Source: `/{council}/SKILL.md`"),
         "is an absolute path"),
        ("skill path to a folder", "Codex", edit(codex_skill, source, f"Source: `{council}`"),
         "cannot be read"),
        ("skill path to another file", "Codex", edit(codex_skill, source, f"Source: `{body}`"),
         "expected council/"),
        ("skill entry without a source", "Codex", edit(codex_skill, source, "Read the council."),
         "has no 'Source:"),
        ("two sources", "Codex", edit(codex_skill, source, source + "\n" + source), "expected one"),
        ("skill entry name", "Codex", edit(codex_skill, "name: bakery-council", "name: bakery"),
         "has the name 'bakery'"),
        ("skill entry description", "Codex", edit(codex_skill, "description:", "about:"),
         "has no 'description'"),
        ("skill folder case", "Codex", moved(codex_skill, codex_skill.replace("bakery", "Bakery")),
         "wrong case"),
        ("skill path case", "Codex", edit(codex_skill, source, source.replace("bakery", "Bakery")),
         "wrong case"),
        ("role folder case", "Codex", moved(codex_role, codex_role.replace(".codex", ".Codex")),
         "wrong case"),
        ("skill entry ignored", "Codex", {".gitignore": files[".gitignore"] + "/.agents/\n"},
         "clean checkout lacks it"),
        ("missing role file", "Codex", {codex_role: None}, f"{codex_role} does not exist"),
        ("malformed TOML", "Codex", {codex_role: toml.replace(f'"{convener}"', f'"{convener}', 1)},
         "not readable TOML"),
        ("wrong role name", "Codex", {codex_role: toml.replace(f'"{convener}"', '"other"', 1)},
         "has the name 'other'"),
        ("role without instructions", "Codex", edit(codex_role, "developer_instructions", "notes"),
         "has no 'developer_instructions'"),
        ("broken role path", "Codex", edit(codex_role, body, "council/agents/none.md"), "bad role path"),
        ("role path to another role", "Codex", edit(codex_role, body, roster), "not the role text"),
        ("Claude Code role name", "Claude Code", {claude_role: md.replace(convener, "other", 1)},
         "has the name 'other'"),
        ("Claude Code skill entry", "Claude Code", {claude_skill: None}, "does not exist"),
    ):
        rc, out = run(change)
        failed = {line.split(":")[1].strip() for line in out.splitlines() if line.startswith("FAIL")}
        expect(rc == 1 and failed == {part} and expected in out,
               f"{name}: expected only {part} to fail with {expected!r}, got {rc}: {out}")
        for other in {"Council", "Claude Code", "Codex"} - {part}:
            expect(f"roster-check: {other}: OK" in out, f"{name}: {other} should be OK: {out}")
        if part == "Codex":
            rc, out = run(change, hosts="claude")
            expect(rc == 0, f"{name}: Claude Code alone should pass: {out}")

    # role handles: a plugin agent, a plugin agent Codex cannot dispatch, and unknown ones
    for name, handle, bad, expected in (
        ("plugin convener", "brand-design:strategy-convener", {"Codex"}, "map the role to"),
        ("unknown plugin agent", "brand-design:none", {"Claude Code", "Codex"},
         "brand-design has no such agent"),
        ("another plugin", "other:council-chair-agent", {"Claude Code", "Codex"},
         "not a project or brand-design agent"),
    ):
        rc, out = run(edit(roster, f"- label: {convener}", f"- label: {handle}"))
        failed = {line.split(":")[1].strip() for line in out.splitlines() if line.startswith("FAIL")}
        expect(failed == bad and expected in out,
               f"{name}: expected {bad} to fail with {expected!r}, got {out}")

    # the TOML reader
    for text, value in (
        ('a = "x\\n\\u00e9" # c\n', "x\n\u00e9"), ("a = 'C:\\x'", "C:\\x"),
        ('a = """\nx "y" \\\n  z"""', 'x "y" z'), ("a = '''\nit's'''\n", "it's"),
        ('a = "k"\nb = ["x", # c\n  "y",]\n[t]\na = 1\n[[u.v]]\na = true\n[[u.v]]\na = false\n', "k"),
        ('a = "k"\r\nb = 2\r\n', "k"),
    ):
        try:
            got = _parse_toml(text).get("a")
        except ValueError as e:
            got = e
        expect(got == value, f"TOML {text!r}: expected {value!r}, got {got!r}")
    for text in ('a = "x', 'a = x', 'a "x"', 'a = "x" y', 'a = "x" b = "y"', 'a = "x"\na = "y"', 'a = "\\q"', 'a =',
                 'a = ["x"', 'a = ["x" "y"]', 'a = """x', '[t\na = 1', 'a = "x\ty\x01"', 'a = "\\U99999999"',
                 'a = "\\ud800"', 'a = 1x', 'a = "x"\n[t]\n[t]'):
        try:
            expect(False, f"TOML {text!r} should be refused, got {_parse_toml(text)}")
        except ValueError:
            pass

    # usage errors
    for argv in (["--hosts", "pi"], ["--hosts", ""], ["--hosts"], ["--hosts", "claude", "--project", os.devnull]):
        rc, out = run(hosts=None, extra=argv)
        expect(rc == 2, f"{argv} should exit 2, got {rc}: {out}")
    rc, out = run(hosts=None, git=False, extra=["--hosts", "claude"])
    expect(rc == 2 and "name the project with --project" in out, f"no project found: {rc}: {out}")
    rc, out = run(hosts=None, extra=["--hosts", "claude", "--project", "TMP/" + council])
    expect(rc == 2 and "are the same" in out, f"council is the project: {rc}: {out}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
