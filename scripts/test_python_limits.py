"""Version-independent limits at the boundary of standalone skills."""
import sys
import tempfile
import unittest
from pathlib import Path

plugins = Path(__file__).resolve().parents[1] / 'plugins'
review_skill = plugins / 'context/skills/cross-repo-review'
metadata_skill = plugins / 'dev-tools/skills/product-metadata'
source = plugins / 'sdlc/scripts/json_limits.py'
copy = plugins / 'dev-tools/skills/skill-report-card/scripts/json_limits.py'
if __name__ == '__main__' and len(sys.argv) == 5:
    review_skill, metadata_skill, source, copy = map(Path, sys.argv[1:])
sys.path[:0] = [str(review_skill / 'scripts'), str(metadata_skill / 'scripts')]
import discover
import review
import json_limits


class Limits(unittest.TestCase):
    def test_generated_copy(self):
        for path in (copy, metadata_skill / 'scripts/json_limits.py'):
            self.assertEqual(path.read_bytes().split(b'\n', 1)[1], source.read_bytes())

    def test_repeated_keys(self):
        self.assertEqual(json_limits.loads('{"x":1,"x":2}'), {'x': 2})
        with self.assertRaises(ValueError):
            json_limits.loads('{"x":1,"x":2}', unique=True)
        with self.assertRaises(ValueError):
            json_limits.loads('{"x":' + '[' * 600 + '1' + ']' * 600 + ',"x":2}')

    def test_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'package.json'
            for n in (98, 99, 600, 1100):
                path.write_text('{"dependencies":{"wxt":"*"},"extra":' + '[' * n + '0' + ']' * n + '}')
                self.assertEqual('wxt-project' in discover.hints(path), n == 98)

    def test_search(self):
        class Repo:
            def search(self, pattern, paths, names):
                return pattern.search('control'), []

        for field in ('pattern', 'control'):
            for n in (800, 801, 1000):
                item = dict(pattern='absent', control='control', paths=[])
                word = item[field]
                # Keep the short expression valid and the control present.
                item[field] = word + '(?#' + 'x' * (n - len(word) - 4) + ')'
                errors, _ = review.search_problems(Repo(), item)
                self.assertEqual(errors, [] if n == 800 else [f'search {field}: more than 800 characters'])
            item[field] = '(' * 495 + word + ')' * 495
            self.assertEqual(review.search_problems(Repo(), item)[0], [f'search {field}: more than 800 characters'])


if __name__ == '__main__':
    unittest.main(argv=sys.argv[:1] if len(sys.argv) == 5 else sys.argv)
