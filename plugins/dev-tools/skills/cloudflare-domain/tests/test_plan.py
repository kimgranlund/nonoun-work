import json
import contextlib
import io
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.plan import main, plan


class Plan(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("nowind.json").read_text())

    def test_nowind_repeat(self):
        self.data["records"][-1]["content"] = "KimGranlund.github.io."
        self.assertEqual(plan(self.data)["action"], "keep")

    def test_wildcard_only(self):
        self.data["records"].pop()
        result = plan(self.data)
        self.assertEqual(result["action"], "create")
        self.assertEqual(result["preserve"], [["*.nonoun.io", "CNAME"]])
        self.assertFalse(result["desired"]["proxied"])

    def test_collisions_and_no_secret_output(self):
        for kind in ("A", "AAAA", "TXT", "NS", "MX", "CNAME"):
            row = {"name": self.data["host"], "type": kind, "content": "private"}
            result = plan(dict(self.data, records=self.data["records"] + [row]))
            self.assertEqual(result["action"], "review")
            self.assertNotIn("private", json.dumps(result))

    def test_proxy_or_target_change(self):
        for override in (dict(proxied=True), dict(target="new.example.org")):
            self.assertEqual(plan(dict(self.data, **override))["action"], "review")

    def test_refuse_uncertain_scope(self):
        for override in (dict(attached=False), dict(complete=False), dict(proxied=0),
                         dict(host="nonoun.io"), dict(host="*.nonoun.io"), dict(host="xnonoun.io"),
                         dict(target="nowind.nonoun.io"), dict(target="foo.example/a"),
                         dict(records=[{"name": "other.org", "type": "A"}]), dict(records=None)):
            with self.subTest(override=override), self.assertRaises(ValueError):
                plan(dict(self.data, **override))

    def test_changed_inventory(self):
        snapshots = [json.dumps(dict(self.data, records=[])), json.dumps(self.data)]
        stderr = io.StringIO()
        with patch("sys.argv", ["plan.py", "old", "--recheck", "new"]), \
                patch.object(Path, "read_text", side_effect=snapshots), \
                contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
            main()
        self.assertEqual(error.exception.code, 2)
        self.assertIn("inventory changed", stderr.getvalue())
