#!/usr/bin/env python3
"""Prepare a marketplace release in a scratch tree. Never stage, commit or tag it."""
import argparse
import ast
import datetime
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

if __name__ == "__main__" and ({"--check-settings", "--same-as"} & set(sys.argv)):
    sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/sdlc/scripts"))
import plugin_min
import roots

EXAMPLE = {
    "release": "1.0.98", "date": "2026-12-30",
    "versions": {"sdlc": "1.28.0"},
    "summary": "The ticket list shows open lanes.",
    "contents": [["T-0001", "sdlc", "Show open lanes", "independent pass"]],
    "upgrade": "1. Update sdlc and reload the plugins.",
    "untested": "- Windows was not checked.",
    "cost": "No recorded cost.",
}
CHECKS = [
    "`python3 scripts/check-packaging.py`",
    "`python3 plugins/sdlc/scripts/codex_roles.py generate --check`",
    "`bash plugins/sdlc/scripts/check.sh` (full)",
    "`bash scripts/check-design.sh` on Node 22, as in CI",
    "design browser suite (local)",
    "Linux before the tag",
    "Published versions and catalogs read back from `v{release}` on GitHub",
    "Release CI on the tag",
]


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).rstrip("\n")


def version(value):
    if not isinstance(value, str) or not re.fullmatch(r"(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}", value):
        raise ValueError(f"invalid version {value!r}")
    return tuple(map(int, value.split(".")))


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    missing = EXAMPLE.keys() - data.keys()
    extra = data.keys() - EXAMPLE.keys()
    if missing or extra:
        raise ValueError(f"missing fields {sorted(missing)}, unknown fields {sorted(extra)}")
    for name, example in EXAMPLE.items():
        if not isinstance(data[name], type(example)) or (isinstance(example, str) and not data[name].strip()):
            raise ValueError(f"invalid {name}")
    if not data["contents"] or "\n" in data["summary"]:
        raise ValueError("need contents and a one-line summary")
    for i, row in enumerate(data["contents"], 1):
        if not isinstance(row, list) or len(row) != 4 or not all(
                isinstance(cell, str) and cell.strip() and not re.search(r"[\r\n]", cell) for cell in row):
            raise ValueError(f"contents row {i} needs four nonempty single-line strings")
    if datetime.date.fromisoformat(data["date"]).isoformat() != data["date"]:
        raise ValueError("date must be YYYY-MM-DD")
    if version(data["release"])[:2] != (1, 0):
        raise ValueError("release must be 1.0.N")


def released_keys(root, tag):
    """Read the tagged KEYS table without executing code from the tag."""
    source = git(root, "show", f"{tag}:plugins/sdlc/scripts/roots.py")
    for node in ast.parse(source).body:
        if not isinstance(node, ast.Assign) or not any(getattr(t, "id", None) == "KEYS" for t in node.targets):
            continue
        if not isinstance(node.value, ast.Dict):
            break
        keys = set()
        for key, value in zip(node.value.keys, node.value.values):
            if key is not None:
                keys.add(ast.literal_eval(key))
            elif isinstance(value, ast.DictComp) and len(value.generators) == 1:
                # The report thresholds expand as **{'report.' + k: NUMBER for k in (...)}.
                gen, expr = value.generators[0], value.key
                if (not gen.ifs and isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add)
                        and isinstance(expr.right, ast.Name) and expr.right.id == gen.target.id):
                    keys.update(ast.literal_eval(expr.left) + k for k in ast.literal_eval(gen.iter))
                    continue
                raise ValueError(f"cannot read expanded settings in {tag}")
            else:
                raise ValueError(f"cannot read expanded settings in {tag}")
        return keys
    raise ValueError(f"cannot find settings table in {tag}")


def settings_at(root, commit):
    paths = ("AGENTS.md", ".sdlc/config")
    files = git(root, "ls-tree", "--name-only", commit, "--", *paths).splitlines()
    return tuple(git(root, "show", f"{commit}:{path}") if path in files else "" for path in paths)


def check_settings(root, tag, target, commit):
    agents, config = settings_at(root, commit)
    try:
        if not roots.find_settings(agents):
            return
        block = roots.settings_text(agents, config)
    except roots.Broken as error:
        raise ValueError(str(error)) from error
    used = {line.split(":", 1)[0].strip() for line in block.splitlines()
            if line.strip() and not line.lstrip().startswith("#")}
    new = used - released_keys(root, tag)
    if new:
        need, _ = plugin_min.minimum({"block": block, ".sdlc/config": config})
        if not need or not plugin_min.VERSION_RE.fullmatch(need) or plugin_min.below(need, target):
            raise ValueError(f"{tag} does not know {', '.join(sorted(new))}. "
                             f"Set plugin_min: {target} in .sdlc/config on main before the Linux check")


def plan(root, data, base):
    validate(data)
    if git(root, "--no-optional-locks", "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("need a clean tree, keep the data file outside it")
    tag = git(root, "describe", "--tags", "--abbrev=0", "--match", "v1.0.[0-9]*")
    if version(data["release"])[2] != version(tag[1:])[2] + 1:
        raise ValueError(f"release must follow {tag}")
    paths = git(root, "diff", "--no-renames", "--name-only", "-z", tag, "HEAD", "--", "plugins")
    changed = {p.split("/")[1] for p in paths.split("\0") if p.count("/") >= 2}
    versions = data["versions"]
    if changed != versions.keys():
        raise ValueError(f"missing versions {sorted(changed - versions.keys())}, "
                         f"unchanged or unknown {sorted(versions.keys() - changed)}")
    old = {}
    for file in sorted(root.glob("plugins/*/.claude-plugin/plugin.json")):
        name = file.parents[1].name
        old[name] = json.loads(file.read_text())["version"]
        peer = file.parents[1] / ".codex-plugin/plugin.json"
        if json.loads(peer.read_text())["version"] != old[name]:
            raise ValueError(f"{name} manifests disagree")
    for name, val in versions.items():
        if name not in old or version(val) <= version(old[name]):
            raise ValueError(f"{name} needs a higher version")
    check_settings(root, tag, versions.get("sdlc", old["sdlc"]), base)
    return tag[1:], old


def listing(entries):
    parts = [f"`{key}` {val}" for key, val in entries.items()]
    return " and ".join(filter(None, [", ".join(parts[:-1]), *parts[-1:]]))


def report(root, data, previous, market):
    release, date = data["release"], data["date"]
    reports = root / "docs/reports"
    prior, = reports.glob("*-release-" + previous.replace(".", "-") + ".md")
    name = f"{date}-release-{release.replace('.', '-')}.md"
    if list(reports.glob("*-release-" + release.replace(".", "-") + ".md")):
        raise ValueError(f"report for {release} exists")
    lines = [f"# Release {release} ({date})", "",
             f"{market} It follows [release {previous}]({prior.name}).", "",
             "## Contents", "", "| Ticket | Plugin | Change | Verifier |", "|---|---|---|---|"]
    for row in data["contents"]:
        lines.append("| " + " | ".join(re.sub(r"(?<!\\)\|", r"\\|", c) for c in row) + " |")
    for heading, key in [("Upgrade notes", "upgrade"), ("Still UNVERIFIED", "untested"), ("Build cost", "cost")]:
        lines.extend(["", "## " + heading, "", data[key].strip()])
    lines.extend(["", "## Verification", "", "| Check | Result |", "|---|---|"])
    lines.extend(f"| {check.format(release=release)} | PENDING |" for check in CHECKS)
    (reports / name).write_text("\n".join(lines) + "\n")
    index = root / "docs/README.md"
    mark = f"- [Release {previous}](reports/{prior.name})"
    text = index.read_text()
    if text.count(mark) != 1:
        raise ValueError(f"missing or duplicate index entry for {previous}")
    line = f"- [Release {release}](reports/{name}): {data['summary']} {listing(data['versions'])}."
    index.write_text(text.replace(mark, line + "\n" + mark))
    return "docs/reports/" + name


def prepare(root, data, previous, old):
    def run(*args):
        subprocess.run(args, cwd=root, check=True)

    release, date, versions = data["release"], data["date"], data["versions"]
    unchanged = {k: v for k, v in old.items() if k not in versions}
    market = "Marketplace release: " + (listing(versions) or "no plugin changes")
    market += ("; " + listing(unchanged) + " unchanged" if unchanged else "") + "."
    path = report(root, data, previous, market)
    logs = {"CHANGELOG.md": release}
    for name, value in versions.items():
        plugin = root / "plugins" / name
        for host in ("claude", "codex"):
            file = plugin / f".{host}-plugin/plugin.json"
            text, count = re.subn(r'("version"\s*:\s*")[^"]+"', rf'\g<1>{value}"', file.read_text())
            if count != 1:
                raise ValueError(f"{name} needs one version in {host}")
            file.write_text(text)
        if (plugin / "CHANGELOG.md").exists():
            logs[f"plugins/{name}/CHANGELOG.md"] = value
    for rel, val in logs.items():
        file = root / rel
        head = "## [Unreleased]"
        text = file.read_text()
        if text.count(head) != 1:
            raise ValueError(f"{rel} needs one {head}")
        note = (f"Report: [{path}]({path})\n\n{market} {data['summary']}" if rel == "CHANGELOG.md"
                else f"Released in marketplace {release}.")
        file.write_text(text.replace(head, f"{head}\n\n## [{val}] - {date}\n\n{note}"))
    tool = "plugins/sdlc/scripts/changelog.py"
    run(sys.executable, tool, "join", "--date", date, *(f"{k}={v}" for k, v in logs.items()))
    run(sys.executable, tool, "check")
    if "sdlc" in versions:
        roles = "plugins/sdlc/scripts/codex_roles.py"
        run(sys.executable, roles, "generate")
        run(sys.executable, roles, "generate", "--check")
    git(root, "add", "--", path)
    run(sys.executable, "scripts/check-packaging.py")
    run(sys.executable, "plugins/sdlc/scripts/docs_check.py")
    run("claude", "plugin", "validate", ".")


def install(root, scratch, paths):
    # Prepare all replacements on the destination filesystem before touching originals.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        undo = []
        try:
            for i, rel in enumerate(paths):
                dst, source = root / rel, scratch / rel
                backup = Path(tmp) / str(i)
                if dst.exists():
                    os.replace(dst, backup)
                undo.append((dst, backup))
                if source.exists():
                    os.replace(source, dst)
        except BaseException:
            for dst, backup in reversed(undo):
                if backup.exists():
                    os.replace(backup, dst)
                else:
                    dst.unlink(missing_ok=True)
            raise


def same_as(root, tested):
    """Check every commit since the Linux run, including changes later undone."""
    if not re.fullmatch("[0-9a-f]{40}", tested):
        raise ValueError("supply the full Linux commit")
    head = git(root, "rev-parse", "--verify", "refs/remotes/origin/main^{commit}")
    ancestry = subprocess.run(["git", "--no-replace-objects", "merge-base", "--is-ancestor", tested, head], cwd=root)
    if ancestry.returncode == 1:
        paths = git(root, "--no-replace-objects", "diff", "--name-only", "--no-renames", tested, head, "--")
        raise ValueError(f"Linux commit {tested} is not an ancestor of origin/main {head}\n{paths}")
    ancestry.check_returncode()
    work_record = runpy.run_path(str(Path(__file__).with_name("fill-release-report.py")))["work_record"]
    command = ["git", "--no-replace-objects"]
    options = ["--raw", "-z", "--no-renames", "--no-color", "--no-ext-diff", "--ignore-submodules=none"]
    # A merge can discard tested changes when the tested commit is on its
    # second parent. Compare the endpoint trees even if the merge looks empty.
    raw = subprocess.check_output([*command, "diff", *options, tested, head, "--"], cwd=root)
    # Also catch changes later undone, including edits made during merges.
    raw += subprocess.check_output([*command, "log", *options, "--format=", "--diff-merges=first-parent",
                                    "--root", f"{tested}..{head}", "--"], cwd=root)
    changes = raw.split(b"\0")
    if len(changes) % 2 != 1 or changes[-1]:
        raise ValueError("incomplete Git history output")
    bad = set()
    for info, name in zip(changes[::2], changes[1::2]):
        path = os.fsdecode(name)
        old, new = info[1:].split()[:2]
        if not {old, new} <= {b"000000", b"100644"} or not work_record(path, filing=True):
            bad.add(path)
    if bad:
        raise ValueError("changed since Linux check: " + ", ".join(sorted(bad)))
    print(f"Linux commit {tested} matches origin/main {head} apart from ticket records")


def main(root, data, check_only=False):
    refs = git(root, "for-each-ref", "--format=%(refname)", "refs/remotes/origin/main").splitlines()
    ref = "refs/remotes/origin/main" if "refs/remotes/origin/main" in refs else "refs/heads/main"
    base = git(root, "rev-parse", "--verify", ref)
    sha = git(root, "rev-parse", "HEAD")
    previous, old = plan(root, data, base)
    uncovered = runpy.run_path(str(Path(__file__).with_name("fill-release-report.py")))["uncovered"]
    bad = uncovered(base, sha, root)
    if bad:
        raise ValueError("Linux checks main and would miss these changes. "
                         "Land them on main before the Linux check: " + ", ".join(bad))
    if check_only:
        print(f"Settings ready for {data['release']} on main at {base}")
        return
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        scratch = Path(tmp)
        git(root, "clone", "--local", "--quiet", "--no-checkout", ".", tmp)
        git(scratch, "checkout", "--quiet", "--detach", sha)
        prepare(scratch, data, previous, old)
        paths = git(scratch, "diff", "--no-renames", "--name-only", "-z", "HEAD").split("\0")
        if git(root, "rev-parse", "HEAD") != sha or git(root, "status", "--porcelain", "--", ".", ":(exclude)" + scratch.name):
            raise ValueError("checkout changed during preparation")
        install(root, scratch, [p for p in paths if p])
    print("Review git diff and the new report before committing.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--example", action="store_true")
    mode.add_argument("--check-settings", action="store_true", help="check main before Linux without preparing files")
    mode.add_argument("--same-as", metavar="COMMIT", help="compare fetched origin/main with the Linux commit")
    parser.add_argument("data", nargs="?", type=Path)
    args = parser.parse_args()
    if args.example:
        print(json.dumps(EXAMPLE, indent=2))
    elif args.same_as is not None and args.data:
        parser.error("--same-as takes no data file")
    elif args.same_as is None and not args.data:
        parser.error("supply data.json, --same-as COMMIT or --example")
    else:
        try:
            if args.same_as is not None:
                same_as(Path.cwd(), args.same_as)
            else:
                main(Path.cwd(), json.loads(args.data.read_text()), args.check_settings)
        except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as error:
            parser.exit(1, f"prepare-release: {error}\n")
