"""Recorded, offline GitHub calls for the release readback."""
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("readback", Path(__file__).with_name("read-release-back.py"))
readback = importlib.util.module_from_spec(spec)
spec.loader.exec_module(readback)
TAG, SHA = "v1.0.3", "a" * 40
REPORT = "docs/reports/2026-01-01-release-1-0-3.md"
CATALOG = ".agents/plugins/marketplace.json"
MANIFEST = "plugins/sample/.codex-plugin/plugin.json"


class Readback(unittest.TestCase):
    def setUp(self):
        self.files = {REPORT: "Marketplace release: `sample` 2.0.1."}
        for path in (CATALOG, ".claude-plugin/marketplace.json"):
            self.files[path] = json.dumps({"plugins": [{"name": "sample"}]})
        for host in ("claude", "codex"):
            self.files[f"plugins/sample/.{host}-plugin/plugin.json"] = json.dumps(dict(name="sample", version="2.0.1"))
        self.run_data = dict(id=17, event="push", head_branch=TAG, head_sha=SHA, status="completed", conclusion="success",
                             path=".github/workflows/release-check.yml", html_url="https://example.org/17",
                             run_started_at="2026-01-01T01:00:00Z", updated_at="2026-01-01T01:10:44Z")
        self.runs = [self.run_data]
        self.branches = [{"ref": "refs/heads/stable", "object": {"sha": "b" * 40}}]
        self.calls = []
        self.asset = b"builder"

    def fake(self, command, *, stderr=None):
        self.calls.append(command)
        prefix = ["gh", "release", "download", TAG, "-R", readback.REPO, "-p"]
        if command == prefix + ["fill-worksheet.mjs", "-O", "-"]:
            return self.asset
        if command == prefix + ["fill-worksheet.mjs.sha256", "-O", "-"]:
            return (hashlib.sha256(b"builder").hexdigest() + "  fill-worksheet.mjs\n").encode()
        self.assertEqual(command[:4], ["gh", "api", "--method", "GET"])
        base = "repos/" + readback.REPO + "/"
        self.assertTrue(command[4].startswith(base))
        path = command[4][len(base):]
        if path == "commits/refs%2Ftags%2F" + TAG:
            data = {"sha": SHA}
        elif path == "git/matching-refs/heads/stable":
            data = self.branches
        elif path == "git/matching-refs/tags/v1.0.":
            data = [{"ref": "refs/tags/v1.0." + n} for n in ("10", "9", "11-rc1")]
        elif path == "commits/refs%2Ftags%2Fv1.0.10":
            data = {"sha": "b" * 40}
        elif path == f"git/trees/{SHA}?recursive=1":
            data = dict(truncated=False, tree=[dict(type="blob", path=p, sha=str(i)) for i, p in enumerate(self.files)])
        elif path.startswith("git/blobs/"):
            self.assertEqual(command[5:], ["-H", "Accept: application/vnd.github.raw+json"])
            return list(self.files.values())[int(path.split("/")[-1])].encode()
        else:
            self.assertEqual(path, "actions/workflows/release-check.yml/runs?event=push&head_sha=" + SHA)
            data = {"workflow_runs": self.runs}
        return json.dumps(data).encode()

    def read(self):
        out = io.StringIO()
        with patch.object(subprocess, "check_output", self.fake), redirect_stdout(out):
            readback.main(TAG)
        return out.getvalue()

    def test_early_cli(self):
        # Replay the successful requests up to a chosen failure using a real CLI process.
        self.read()
        responses = [self.fake(cmd).decode() for cmd in list(self.calls)]
        cases = [
            (0, "gh: Not Found (HTTP 404)", "tag v1.0.3 does not exist"),
            (0, "gh: No commit found for SHA (HTTP 422)", "tag v1.0.3 does not exist"),
            (0, "error connecting to api.github.com\ncheck your internet connection", "network"),
            (0, "To get started with GitHub CLI, please run: gh auth login", "sign in"),
            (7, "gh: Bad credentials (HTTP 401)", "sign in"),
            (7, "release not found", "node scripts/worksheet-bundle.mjs attach v1.0.3"),
            (8, "no assets match the file pattern", "node scripts/worksheet-bundle.mjs attach v1.0.3"),
            (7, "unexpected error\nprivate detail", "download failed"),
        ]
        with tempfile.TemporaryDirectory() as folder:
            gh = Path(folder) / "gh"
            gh.write_text("""#!/bin/sh
read n <counter
echo $((n + 1)) >counter
if [ "$n" = "$STOP" ]; then printf '%b\\n' "$MESSAGE" >&2; exit 1; fi
cat "answer$n"
""")
            gh.chmod(0o755)
            for i, answer in enumerate(responses):
                (Path(folder) / f"answer{i}").write_text(answer)
            for stop, message, reason in cases:
                with self.subTest(message=message):
                    (Path(folder) / "counter").write_text("0\n")
                    env = dict(os.environ, PATH=folder + os.pathsep + os.environ["PATH"], STOP=str(stop), MESSAGE=message)
                    result = subprocess.run([sys.executable, str(Path(readback.__file__).resolve()), TAG],
                                            cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    lines = result.stdout.splitlines()
                    self.assertIn(reason, lines[-1])
                    self.assertNotIn("['gh'", result.stdout)
                    self.assertNotIn("private detail", result.stdout)
                    if " attach " in reason:
                        self.assertEqual(len(lines), 2)
                        self.assertIn("2 manifests match, both catalogs name 1 plugin", lines[0])
                    else:
                        self.assertEqual(len(lines), 1)
                        self.assertNotIn(" attach ", result.stdout)

    def test_rows(self):
        text = self.read()
        self.assertEqual(len(text.splitlines()), 2)
        self.assertIn("2 manifests match, both catalogs name 1 plugin", text)
        self.assertIn("[run 17](https://example.org/17) in 644 s", text)
        self.assertEqual(len(self.calls), 13)

    def test_stable_follows_newest_even_when_reading_an_older_release(self):
        self.branches[0]["object"]["sha"] = SHA
        with self.assertRaisesRegex(ValueError, f"stable.*{SHA}.*v1.0.10.*{'b' * 40}"):
            self.read()

    def test_no_stable(self):
        self.branches = [{"ref": "refs/heads/stable-test", "object": {"sha": SHA}}]
        note = io.StringIO()
        with patch.object(sys, "stderr", note):
            self.assertEqual(len(self.read().splitlines()), 2)
        self.assertIn("no stable branch", note.getvalue())

    def test_refuse_write(self):
        for call in (["gh", "api", "--method", "POST", "repos/example"], ["gh", "release", "upload", TAG]):
            with self.assertRaises(AssertionError):
                self.fake(call)

    def test_bad_files(self):
        for key, wrong, message in [(MANIFEST, '{"name":"sample","version":"2.0.0"}', "plugin.json"),
                                    (CATALOG, '{"plugins":[]}', "missing .*sample"),
                                    (REPORT, "Marketplace release: `sample`.", "missing version for sample")]:
            with self.subTest(key=key), patch.dict(self.files, {key: wrong}), self.assertRaisesRegex(ValueError, message):
                self.read()

    def test_no_matching_run(self):
        for runs in ([], [dict(self.run_data, head_branch="v1.0.2")], [dict(self.run_data, head_branch="main")],
                     [dict(self.run_data, event="workflow_dispatch")], [dict(self.run_data, head_sha="b"*40)]):
            self.runs = runs
            with self.subTest(runs=runs), self.assertRaisesRegex(ValueError, "no release-check"):
                self.read()

    def test_incomplete_or_failed(self):
        for status, result, message in [("in_progress", None, "still in_progress"), ("completed", "failure", "failure")]:
            self.run_data.update(status=status, conclusion=result)
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, message):
                self.read()

    def test_bad_download(self):
        self.asset = b"wrong bytes"
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.read()


if __name__ == "__main__":
    unittest.main()
