"""Check the documented GitHub CLI arguments without a token or repository."""
import re
import shlex
import unittest
from pathlib import Path

REFERENCES = Path(__file__).resolve().parents[1] / 'references'


class Setup(unittest.TestCase):
    def test_label_names(self):
        for page, name in [('repository-setup.md', 'review-opus'), ('status-page.md', 'waiting-on-shop')]:
            with self.subTest(page=page):
                source = (REFERENCES / page).read_text(encoding='utf-8')
                commands = re.findall(r'`(gh label create[^`]*?)`', source)
                self.assertTrue(commands)
                for command in commands:
                    args = shlex.split(command.replace('$login', 'shop').replace('$label', 'review-opus'))
                    self.assertEqual(args, ['gh', 'label', 'create', name])
