#!/usr/bin/env python3
"""Check public references in plugin Markdown on demand. Review --list first.

Skip reserved example domains and subdomains (example.com/net/org, .example,
.test, .invalid), local names, literals, URL templates, this repository,
service endpoints and credentials. Only numeric bug IDs are accepted in queries.
Fragments share one page request. Read response headers only (HEAD for tar.gz archives, otherwise GET), without
cookies, credentials, retries or following redirects. Temporary redirects count
as answers. Only HTTP 404 and 410 count as gone. Other failures are inconclusive.
"""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import ipaddress
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, getproxies

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ("answers", "moved for good", "gone", "refused to an automatic reader", "no answer")
SKIP = ("example.com", "example.org", "example.net", "example", "test", "invalid",
        "localhost", "local", "internal", "onion", "account.github.io",
        "name.account-name.workers.dev", "api.github.com", "clients2.google.com",
        "datastudio.google.com", "www.googletagmanager.com")
URL = re.compile(r"""\bhttps?://[^\s"'`>\[\]|]+""", re.I)


def page(raw):
    # Stop at the Markdown delimiter even when another link immediately
    # follows it. Preserve nested parentheses in API and article paths.
    depth = 0
    for index, char in enumerate(raw):
        if char == "(":
            depth += 1
        elif char == ")":
            if not depth:
                raw = raw[:index]
                break
            depth -= 1
    raw = raw.rstrip(".,;:!?*")
    if re.search(r"[<>{}\\]|\$[A-Z]|\.\.\.", raw):
        return None
    try:
        parts = urlsplit(raw)
    except ValueError:
        return None
    host = parts.hostname
    if (not host or host != parts.netloc.lower()
            or not re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", host)
            or any(host == name or host.endswith("." + name) for name in SKIP)
            or (host == "github.com" and parts.path.lower().startswith("/kimgranlund/nonoun-work"))
            or (host == "claude.ai" and parts.path != "/customize/skills")
            or (parts.query and not re.fullmatch("id=[0-9]+", parts.query))):
        return None
    return parts._replace(netloc=host, path=parts.path or "/", fragment="").geturl()


def inventory(root):
    pages = defaultdict(list)
    for path in sorted((root / "plugins").rglob("*.md")):
        if path.is_symlink() or not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
            for raw in URL.findall(line):
                if url := page(raw):
                    pages[url].append(f"{path.relative_to(root)}:{number}")
    return pages


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def request(url):
    path = urlsplit(url).path
    method = "HEAD" if "/tar.gz/" in path or path.endswith(".tar.gz") else "GET"
    try:
        response = build_opener(NoRedirect).open(Request(url, method=method), timeout=8)
    except HTTPError as error:
        response = error
    with response:
        status = response.code
        location = response.headers.get("Location")
        if status in (301, 308) and location:
            return GROUPS[1], f"{status} -> {urljoin(url, location)}"
        if status in (404, 410):
            return GROUPS[2], str(status)
        if status in (401, 403, 405, 407, 418, 429, 451):
            return GROUPS[3], str(status)
        if 200 <= status < 300 or (status in (302, 303, 307) and location):
            return GROUPS[0], str(status)
        return GROUPS[4], str(status)


def public_request(url):
    try:
        host = urlsplit(url).hostname
        for _, _, _, _, addr in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM):
            ip = ipaddress.ip_address(addr[0])
            if not ip.is_global or ip.is_multicast:
                return GROUPS[4], "nonpublic address"
        if any("@" in proxy for proxy in getproxies().values()):
            return GROUPS[4], "proxy credentials"
        return request(url)
    except (URLError, OSError, ValueError) as error:
        return GROUPS[4], type(error).__name__


def probe(url):
    # Limit the whole operation, including DNS and slow header streams.
    try:
        result = subprocess.run([sys.executable, __file__, "--one", url],
                                capture_output=True, timeout=10, check=True)
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        return GROUPS[4], "timeout"
    except subprocess.CalledProcessError:
        return GROUPS[4], "request error"


def site(urls):
    results = []
    for index, url in enumerate(urls):
        if index:
            time.sleep(1)
        group, detail = probe(url)
        results.append((group, url, detail))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="show destinations without network access")
    parser.add_argument("--one", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.one:
        if args.one != page(args.one) or urlsplit(args.one).scheme not in ("http", "https"):
            parser.error("invalid destination")
        print(json.dumps(public_request(args.one)))
        return
    pages = inventory(ROOT)
    hosts = defaultdict(list)
    for url in sorted(pages):
        hosts[urlsplit(url).hostname].append(url)
        if args.list:
            print(url)
    if args.list:
        return
    groups = defaultdict(list)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for results in pool.map(site, sorted(hosts.values(), key=len, reverse=True)):
            for group, url, detail in results:
                groups[group].append(f"{url} ({detail}) " + " ".join(pages[url]))
    for group in GROUPS:
        print(f"{group} ({len(groups[group])})")
        for line in sorted(groups[group]):
            print("  " + line)


if __name__ == "__main__":
    main()
