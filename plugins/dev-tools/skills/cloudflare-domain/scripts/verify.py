"""Read-only checks for a public HTTPS site with a single XML URL set."""
import argparse
import http.client
import re
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

if __package__:
    from .plan import hostname
else:
    from plan import hostname


def require(condition, why):
    if not condition:
        raise ValueError(why)


def validate(url, root=None):
    require(url.isascii() and not re.search(r"[\x00-\x20\x7f\\#]", url), "invalid URL characters")
    u = urlsplit(url)
    require(u.scheme == "https" and u.netloc == hostname(u.hostname)
            and u.path.startswith("/") and not u.query and "?" not in url,
            "use an absolute HTTPS URL without credentials, port or query")
    require("//" not in u.path and not re.search(r"%(2e|2f|5c)", u.path, re.I)
            and not {".", ".."}.intersection(u.path.split("/")), "ambiguous path")
    if root:
        require(url.startswith(root),
                "URL outside selected root or noncanonical path")
    return u


def fetch(url):
    u = urlsplit(url)
    connection = (http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection)
    client = connection(u.hostname, timeout=12)
    try:
        client.request("GET", u.path + ("?" + u.query if u.query else ""),
                       headers={"User-Agent": "DomainCheck/1.0"})
        response = client.getresponse()
        content = response.read(4_194_305)
        require(len(content) <= 4_194_304, "response exceeds 4 MiB")
        headers = response.headers
        return (response.status, headers.get("Location", ""),
                ",".join(headers.get_all("X-Robots-Tag", [])), content)
    finally:
        client.close()


class Head(HTMLParser):
    def __init__(self, body):
        super().__init__()
        self.active = self.in_title = self.tag = False
        self.title = ""
        self.canonicals, self.robots = [], []
        self.feed(body.decode("utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.active = True
        if tag == "body":
            self.active = False
        if not self.active:
            return
        a = {k: v or "" for k, v in attrs}
        if tag == "title":
            self.in_title = True
        if tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.canonicals.append(a.get("href"))
        if tag == "meta":
            name = a.get("name", "").lower()
            if name in ("robots", "googlebot"):
                self.robots.append(a.get("content", ""))
            if name == "google-site-verification" and a.get("content", "").strip():
                self.tag = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "head":
            self.active = False

    def handle_data(self, data):
        if self.active and self.in_title:
            self.title += data


def entries(xml, root):
    require(b"<!DOCTYPE" not in xml.upper(), "unexpected XML doctype")
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    tree = ET.fromstring(xml.decode("utf-8-sig"))
    require(tree.tag == ns + "urlset" and 0 < len(tree) <= 50000, "expected a nonempty URL set")
    urls = []
    for row in tree:
        loc = row.findall(ns + "loc")
        require(row.tag == ns + "url" and len(loc) == 1 and loc[0].text, "invalid sitemap entry")
        url = loc[0].text
        validate(url, root)
        urls.append(url)
    require(len(set(urls)) == len(urls), "duplicate sitemap URL")
    return urls


def check(args, get=fetch):
    root = args.root
    validate(root)
    require(root.endswith("/"), "root must end in /")
    excluded = [root + p for p in args.noindex]
    samples = [root] + [root + p for p in args.page]
    for url in samples + excluded:
        validate(url, root)
    require(not set(samples).intersection(excluded), "conflicting expectations for the same URL")
    if args.cname:
        target = hostname(args.cname)
        answer = subprocess.run(["dig", "+short", "+time=4", "+tries=1", "CNAME",
                                 urlsplit(root).hostname], capture_output=True, text=True,
                                timeout=10, check=True).stdout.splitlines()
        require(len(answer) == 1 and hostname(answer[0]) == target, "CNAME missing or mismatched")
        print("CNAME matches", target)
    if args.old:
        validate(args.old)
        require(args.old.endswith("/") and args.old != root, "expected a distinct old base ending in /")

    def redirect(source, expected):
        status, loc, _, _ = get(source)
        require(status in (301, 308) and urljoin(source, loc) == expected,
                "expected a direct permanent redirect from " + source + " to " + expected)
        print("redirect OK", source)

    if args.http:
        redirect("http:" + root[6:], root)
    if args.old:
        for url in samples:
            redirect(args.old + url[len(root):], url)
        if len(samples) > 1:
            path = samples[1][len(root):] + "?ref=bookmark"
            redirect(args.old + path, root + path)

    def read(url):
        status, _, robots, body = get(url)
        require(status == 200, "HTTP %s at %s" % (status, url))
        return body, robots

    if args.sitemap is not None:
        xml_url = root + args.sitemap
        validate(xml_url, root)
        urls = entries(read(xml_url)[0], root)
        if args.expected is not None:
            require(len(urls) == args.expected, "unexpected sitemap count " + str(len(urls)))
        require(set(samples) <= set(urls), "expected public page missing from sitemap")
        require(not set(excluded).intersection(urls), "excluded page listed in sitemap")
        print("sitemap OK", len(urls), "unique URLs")
        if args.all:
            require(len(urls) <= args.limit, "over --limit, use samples or confirm a larger limit")
            samples = urls
    else:
        require(not args.all and args.expected is None, "supply --sitemap for sitemap checks")

    for url in samples + excluded:
        body, header = read(url)
        head = Head(body)
        blocked = re.search(r"\b(noindex|none)\b", ",".join([header] + head.robots), re.I)
        require(head.title.strip(), "missing HTML title at " + url)
        if url in excluded:
            require(blocked, "missing noindex at " + url)
        else:
            require(not blocked, "indexing blocked at " + url)
            require(head.canonicals == [url], "missing or wrong canonical at " + url)
        if url == root:
            require(not args.title or args.title == head.title.strip(), "unexpected homepage title")
            require(not args.tag or head.tag, "missing HTML verification tag")
    print("HTTPS and page signals OK", len(samples), "public,", len(excluded), "excluded")


def options():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", help="HTTPS base with trailing slash")
    cli.add_argument("--title", help="exact rendered HTML title expected in the root source")
    cli.add_argument("--cname", help="expected visible target, requires dig")
    cli.add_argument("--old", help="former HTTPS base, including path and trailing slash")
    cli.add_argument("--page", action="append", default=[], help="public path relative to root")
    cli.add_argument("--noindex", action="append", default=[], help="excluded path relative to root")
    cli.add_argument("--sitemap", help="XML URL set path relative to root")
    cli.add_argument("--expected", type=int, help="exact sitemap count")
    cli.add_argument("--limit", type=int, default=200, help="maximum URLs for --all")
    cli.add_argument("--http", action="store_true", help="expect permanent HTTPS redirect")
    cli.add_argument("--all", action="store_true", help="GET every listed page once")
    cli.add_argument("--tag", action="store_true", help="check Google HTML tag presence only")
    return cli


if __name__ == "__main__":
    try:
        check(options().parse_args())
    except (ValueError, OSError, http.client.HTTPException, ET.ParseError, subprocess.SubprocessError) as error:
        sys.exit("verification incomplete: " + str(error))
