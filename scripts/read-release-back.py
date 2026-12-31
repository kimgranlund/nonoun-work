#!/usr/bin/env python3
"""Read the tagged release and print the last two verification rows without changing GitHub."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugins/sdlc/scripts'))
import iso_dates

REPO = "kimgranlund/nonoun-work"
HOSTS = ("claude", "codex")
BUILDER = "fill-worksheet.mjs"


class MissingAsset(ValueError):
    pass


def gh(*args):
    try:
        return subprocess.check_output(["gh", *args], stderr=subprocess.PIPE)
    except FileNotFoundError:
        raise ValueError("GitHub CLI (gh) is not installed") from None
    except subprocess.CalledProcessError as error:
        message = (error.stderr or b"").decode(errors="replace").lower()
        if error.returncode == 4 or any(s in message for s in (
                "gh auth login", "bad credentials", "http 401", "not logged in", "authentication required")):
            raise ValueError("sign in to GitHub with gh auth login") from None
        if any(s in message for s in ("error connecting", "no such host", "network", "connection refused",
                                      "timeout", "timed out", "could not resolve", "dial tcp", "internet connection")):
            raise ValueError("network unavailable, could not reach GitHub") from None
        if args[:2] == ("release", "download"):
            if any(s in message for s in ("release not found", "no assets", "no matching assets", "http 404")):
                raise MissingAsset(f"missing {args[6]}") from None
            raise ValueError(f"download failed for {args[6]}") from None
        if args[0] == "api" and "/commits/refs%2Ftags%2F" in args[3] and any(
                s in message for s in ("http 404", "http 422", "no commit found", "not found")):
            raise ValueError(f"tag {args[3].split('%2F')[-1]} does not exist") from None
        raise ValueError("GitHub API request failed") from None


def api(path, raw=False):
    opts = ("-H", "Accept: application/vnd.github.raw+json") if raw else ()
    data = gh("api", "--method", "GET", "repos/" + REPO + "/" + path, *opts)
    return data.decode() if raw else json.loads(data)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def published(tag, sha):
    tree = api(f"git/trees/{sha}?recursive=1")
    require(not tree["truncated"], "GitHub returned a truncated release tree")
    files = {x["path"]: x["sha"] for x in tree["tree"] if x["type"] == "blob"}

    def read(path):
        require(path in files, f"{tag} missing {path}")
        return api("git/blobs/" + files[path], raw=True)

    suffix = "-release-" + tag[1:].replace(".", "-") + ".md"
    reports = [p for p in files if p.startswith("docs/reports/") and p.endswith(suffix)]
    require(len(reports) == 1, f"expected one report for {tag}, found {len(reports)}")
    line = next((s for s in read(reports[0]).splitlines() if s.startswith("Marketplace release:")), "")
    pairs = re.findall(r"`([a-z0-9-]+)`\s+(\d+\.\d+\.\d+)(?![\w.-]\w)", line)
    versions = dict(pairs)
    require(len(pairs) == len(versions), "duplicate version in report")
    names = {p.split("/")[1] for p in files if p.startswith("plugins/") and p.count("/") >= 2}
    require(names, "tag has no plugins")
    for name in sorted(names):
        require(name in versions, f"report missing version for {name}")
        for host in HOSTS:
            path = f"plugins/{name}/.{host}-plugin/plugin.json"
            manifest = json.loads(read(path))
            require(manifest.get("name") == name and manifest.get("version") == versions[name],
                    f"{path} expected {name} {versions[name]}, got {manifest.get('name')} {manifest.get('version')}")
    require(names == versions.keys(), f"report names extra plugins {sorted(versions.keys() - names)}")
    for host in ("claude", "agents"):
        path = f".{host}/plugins/marketplace.json" if host == "agents" else ".claude-plugin/marketplace.json"
        catalog = [p["name"] for p in json.loads(read(path))["plugins"]]
        require(sorted(catalog) == sorted(names),
                f"{path}: missing {sorted(names - set(catalog))}, extra {sorted(set(catalog) - names)}, "
                f"duplicates {sorted(n for n in set(catalog) if catalog.count(n) > 1)}")
    return len(names)


def worksheet(tag):
    def download(name):
        return gh("release", "download", tag, "-R", REPO, "-p", name, "-O", "-")

    actual = hashlib.sha256(download(BUILDER)).hexdigest()
    require(download(BUILDER + ".sha256").decode().split() == [actual, BUILDER],
            f"{BUILDER} does not match its attached checksum")
    return actual


def ci(tag, sha):
    runs = api(f"actions/workflows/release-check.yml/runs?event=push&head_sha={sha}")["workflow_runs"]
    # release-check.yml only runs on tag pushes and manual dispatches.
    matches = [r for r in runs if r["head_branch"] == tag and r["head_sha"] == sha
               and r["event"] == "push" and r["path"] == ".github/workflows/release-check.yml"]
    require(matches, f"no release-check run for tag {tag} at {sha}")
    run = max(matches, key=lambda r: r["id"])
    link = f"[run {run['id']}]({run['html_url']})"
    require(run["status"] == "completed", f"{link} for {tag} still {run['status']}")
    start, end = [iso_dates.timestamp(run[k].replace("Z", "+00:00")) for k in ("run_started_at", "updated_at")]
    seconds = int((end - start).total_seconds())
    require(seconds >= 0, f"{link} invalid duration")
    return run["conclusion"], f"{link} in {seconds} s"


def check_stable():
    branches = api("git/matching-refs/heads/stable")
    stable = next((ref for ref in branches if ref["ref"] == "refs/heads/stable"), None)
    if stable is None:
        print("note: no stable branch on GitHub", file=sys.stderr)
        return

    # An older report can be read back after another release. Compare with
    # the highest release number, peeling annotated tags through commits.
    tags = [ref["ref"].removeprefix("refs/tags/") for ref in api("git/matching-refs/tags/v1.0.")
            if re.fullmatch(r"refs/tags/v1\.0\.[0-9]+", ref["ref"])]
    require(tags, "no v1.0.N release tag on GitHub")
    latest = max(tags, key=lambda name: int(name.split(".")[-1]))
    expected = api(f"commits/refs%2Ftags%2F{latest}")["sha"]
    actual = stable["object"]["sha"]
    require(re.fullmatch(r"[0-9a-f]{40}", expected), "invalid newest tag commit")
    require(actual == expected, f"stable at {actual}, newest tag {latest} at {expected}")


def main(tag):
    require(re.fullmatch(r"v1\.0\.\d+", tag), "expected v1.0.N")
    sha = api(f"commits/refs%2Ftags%2F{tag}")["sha"]
    require(re.fullmatch(r"[0-9a-f]{40}", sha), "invalid tag commit")
    n = published(tag, sha)
    try:
        digest = worksheet(tag)
    except MissingAsset as error:
        print(f"{tag}: {2*n} manifests match, both catalogs name {n} plugins", flush=True)
        raise ValueError(f"{error}. Run node scripts/worksheet-bundle.mjs attach {tag}") from None
    check_stable()
    print(f"| Published versions and catalogs read back from `{tag}` on GitHub | {2*n} manifests match, "
          f"both catalogs name {n} plugins, downloaded `{BUILDER}` matches its checksum `{digest[:12]}` |")
    result, detail = ci(tag, sha)
    print(f"| Release CI on the tag | {result}, {detail} |")
    require(result == "success", f"{tag} release-check ended {result}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    try:
        main(parser.parse_args().tag)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"read-release-back: {error}\n")
