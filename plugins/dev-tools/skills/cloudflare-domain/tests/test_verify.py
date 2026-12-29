"""Offline Nowind route sample. All network and DNS responses are synthetic."""
import contextlib
import io
import unittest
from unittest.mock import patch

from scripts.verify import check, options

ROOT = "https://nowind.nonoun.io/"
OLD = "https://kimgranlund.github.io/nowind/"
DOC = "site/docs/c-button.html"
CANVAS = "site/playground/studio/canvas.html"
TITLE = "NOWIND · Runtime CSS for Agents and Generative UI"


def xml(*urls):
    rows = "".join(f"<url><loc>{u}</loc></url>" for u in urls)
    return ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + rows + '</urlset>').encode()


def page(url):
    return (f'<head><title>{TITLE}</title><link href="{url}" rel="canonical">'
            '<meta name="google-site-verification" content="fixture"></head>').encode()


class Verification(unittest.TestCase):
    def setUp(self):
        self.args = options().parse_args([
            ROOT, "--http", "--old", OLD, "--page", DOC, "--noindex", CANVAS,
            "--sitemap", "sitemap.xml", "--expected", "2", "--tag", "--title", TITLE, "--all"])
        self.body = {ROOT: page(ROOT), ROOT + DOC: page(ROOT + DOC),
                     ROOT + CANVAS: b'<head><title>Canvas</title><meta name="robots" content="noindex"></head>',
                     ROOT + "sitemap.xml": xml(ROOT, ROOT + DOC)}
        self.redirect = {OLD + path: ROOT + path for path in ("", DOC, DOC + "?ref=bookmark")}
        self.redirect["http://nowind.nonoun.io/"] = ROOT
        self.header = {}
        self.visited = []

    def get(self, url):
        self.visited.append(url)
        if url in self.redirect:
            return 301, self.redirect[url], "", b""
        return 200, "", self.header.get(url, ""), self.body[url]

    def run_check(self):
        with contextlib.redirect_stdout(io.StringIO()):
            check(self.args, self.get)

    def test_nowind(self):
        self.run_check()
        self.assertEqual(set(self.visited), self.body.keys() | self.redirect.keys())

    def test_changed_dns(self):
        self.args.cname = "kimgranlund.github.io"
        with patch("scripts.verify.subprocess.run") as dig:
            dig.return_value.stdout = "another.example.org."
            with self.assertRaisesRegex(ValueError, "CNAME"):
                self.run_check()
            dig.return_value.stdout = "kimgranlund.github.io.\n"
            self.run_check()

    def test_old_canonical(self):
        self.body[ROOT + DOC] = page(OLD + DOC)
        with self.assertRaisesRegex(ValueError, "canonical"):
            self.run_check()

    def test_lost_query(self):
        self.redirect[OLD + DOC + "?ref=bookmark"] = ROOT + DOC
        with self.assertRaisesRegex(ValueError, "permanent redirect"):
            self.run_check()

    def test_duplicate_sitemap_url(self):
        self.body[ROOT + "sitemap.xml"] = xml(ROOT, ROOT + DOC, ROOT + DOC)
        self.args.expected = 3
        with self.assertRaisesRegex(ValueError, "duplicate sitemap URL"):
            self.run_check()

    def test_sitemap_rejects_escape_and_non_https(self):
        self.args.old = None
        self.args.http = False
        for url in [OLD + DOC, ROOT + "../escape", ROOT + "%2e%2e/x", "http://nowind.nonoun.io/"]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.body[ROOT + "sitemap.xml"] = xml(ROOT, url)
                self.run_check()
            self.assertNotIn(url, self.visited)

    def test_noindex_leak(self):
        self.args.expected = 3
        self.body[ROOT + "sitemap.xml"] = xml(ROOT, ROOT + DOC, ROOT + CANVAS)
        with self.assertRaisesRegex(ValueError, "excluded page"):
            self.run_check()

    def test_unlisted_page_robots(self):
        self.body[ROOT + CANVAS] = page(ROOT + CANVAS)
        with self.assertRaisesRegex(ValueError, "missing noindex"):
            self.run_check()

    def test_header_blocks_public_doc(self):
        self.header[ROOT + DOC] = "googlebot: noindex, nofollow"
        with self.assertRaisesRegex(ValueError, "indexing blocked"):
            self.run_check()

    def test_wrong_project_or_tag(self):
        for before, after in [(b"NOWIND", b"OTHER"), (b"google-site-verification", b"other")]:
            self.body[ROOT] = page(ROOT).replace(before, after)
            with self.assertRaises(ValueError):
                self.run_check()

    def test_limit(self):
        self.args.limit = 1
        with self.assertRaisesRegex(ValueError, "limit"):
            self.run_check()
        self.assertNotIn(ROOT, self.visited)
