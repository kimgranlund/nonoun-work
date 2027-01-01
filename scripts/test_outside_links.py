"""Offline tests for outside-links.py. All HTTP goes to a loopback server."""
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("links", Path(__file__).with_name("outside-links.py"))
links = importlib.util.module_from_spec(spec)
spec.loader.exec_module(links)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.calls.append((self.path, dict(self.headers)))
        self.send_response(200 if self.path == "/unexpected" else int(self.path[1:]))
        self.send_header("Location", "/unexpected")
        self.send_header("Set-Cookie", "session=ignored")
        self.end_headers()

    def log_message(self, *args):
        pass


class OutsideLinks(unittest.TestCase):
    def test_status_request_and_redirect(self):
        with patch.dict(os.environ, {}, clear=True), ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            server.calls = []
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_port}"
            cases = {"answers": [200, 204, 302, 307], "moved for good": [301, 308],
                     "gone": [404, 410], "refused to an automatic reader": [401, 403, 405, 429, 451],
                     "no answer": [408, 500, 503]}
            try:
                for group, codes in cases.items():
                    for code in codes:
                        with self.subTest(code=code):
                            result, detail = links.request(f"{base}/{code}")
                            self.assertEqual(result, group)
                            if code in (301, 308):
                                self.assertIn(base + "/unexpected", detail)
            finally:
                server.shutdown()
                thread.join()
            self.assertEqual([path for path, _ in server.calls],
                             [f"/{code}" for codes in cases.values() for code in codes])
            for _, headers in server.calls:
                self.assertLessEqual(set(headers), {"Host", "User-Agent", "Connection", "Accept-Encoding"})

    def test_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            skill = root / "plugins/demo/skills/sample"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "[One](https://DOCS.ORG/path(a)#top) <https://docs.org/path(a)#more>\n"
                "See https://docs.org/other, and `https://docs.org`.\n"
                "https://example.com https://x.example.net https://example.org/a https://site.example\n"
                "https://host.test https://localhost http://127.0.0.1 https://[::1] https://a.internal\n"
                "https://user:secret@docs.org https://docs.org/?token=secret https://docs.org/<name>\n")
            (root / "plugins/demo/README.md").write_text("https://docs.org/other.")
            (root / "outside.md").write_text("https://docs.org/outside")
            (skill / "skip.txt").write_text("https://docs.org/text")
            pages = links.inventory(root)
            self.assertEqual(set(pages), {"https://docs.org/", "https://docs.org/other", "https://docs.org/path(a)"})
            self.assertEqual(len(pages["https://docs.org/other"]), 2)
            with patch.object(links, "ROOT", root), patch("sys.argv", ["script"]), \
                    patch.object(links, "probe", return_value=("answers", "200")) as probe, \
                    patch.object(links.time, "sleep") as sleep, redirect_stdout(io.StringIO()) as output:
                links.main()
            self.assertEqual([call.args[0] for call in probe.call_args_list], sorted(pages))
            self.assertEqual([call.args for call in sleep.call_args_list], [(1,), (1,)])
            self.assertIn("answers (3)", output.getvalue())
            self.assertIn("plugins/demo/README.md:1", output.getvalue())

    def test_dry_run(self):
        with patch("sys.argv", ["script", "--list"]), \
                patch.object(links, "probe", return_value=("answers", "200")) as probe, \
                patch.object(links, "inventory", return_value={"https://docs.org/": []}), \
                redirect_stdout(io.StringIO()) as output:
            links.main()
        probe.assert_not_called()
        self.assertEqual(output.getvalue(), "https://docs.org/\n")

    def test_timeout(self):
        with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("probe", 10)) as run:
            self.assertEqual(links.probe("https://docs.org/"), ("no answer", "timeout"))
            self.assertEqual(run.call_args.kwargs["timeout"], 10)

    def test_proxy_credentials(self):
        records = [(None, None, None, None, ("8.8.8.8", 0))]
        with patch.object(links.socket, "getaddrinfo", return_value=records), \
                patch.object(links, "getproxies", return_value={"https": "http://user:password@proxy.test"}), \
                patch.object(links, "request") as get:
            self.assertEqual(links.public_request("https://docs.org/")[0], "no answer")
            get.assert_not_called()

    def test_nonpublic_dns(self):
        records = [(None, None, None, None, (ip, 0)) for ip in ("8.8.8.8", "10.0.0.1")]
        with patch.object(links.socket, "getaddrinfo", return_value=records), patch.object(links, "request") as get:
            self.assertEqual(links.public_request("https://docs.org/")[0], "no answer")
            get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
