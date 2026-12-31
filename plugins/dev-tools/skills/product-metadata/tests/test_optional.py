"""Pillow is optional: what happens in a Python without it. These tests need no Pillow, and hide it where it is installed."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import guard
import assets

PLAN = guard.SKILL / 'examples/pictures/plan.json'
HIDE = 'import sys; sys.modules["PIL"] = None; '


def python(code, *args):
    return subprocess.run([sys.executable, '-B', '-c', code, *map(str, args)], cwd=guard.SKILL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


class WithoutPillow(unittest.TestCase):
    def test_the_audit_and_the_discovery_load_nothing_of_the_picture_part(self):
        for script in ('audit', 'discover'):
            ran = python(f'import sys; sys.path.insert(0, "scripts"); import {script}; print(sorted({{"PIL", "assets"}} & set(sys.modules)))')
            self.assertEqual((ran.returncode, ran.stdout), (0, '[]\n'), script)

    def test_the_command_says_how_to_get_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            new = Path(tmp) / 'new'
            ran = python(HIDE + 'import runpy; sys.argv = sys.argv[1:]; sys.path.insert(0, "scripts"); runpy.run_path(sys.argv[0], run_name="__main__")',
                         'scripts/assets.py', PLAN, new)
            self.assertEqual(ran.returncode, 2, ran.stdout)
            self.assertEqual(ran.stdout, 'NOT RUN: the pictures need Pillow 10.1 or newer, with FreeType. To get it: python3 -m venv pictures-env, then '
                             'pictures-env/bin/python -m pip install "Pillow>=10.1", and run this command with pictures-env/bin/python.\n')
            self.assertFalse(new.exists())

    def test_its_tests_are_reported_as_not_run(self):
        ran = python(HIDE + 'import unittest; unittest.main(module=None)', 'discover', '-s', 'tests/pictures')
        self.assertEqual(ran.returncode, 0, ran.stdout)
        self.assertIn('NOT RUN: the pictures need Pillow', ran.stdout)
        self.assertIn('Ran 1 test in', ran.stdout)
        self.assertIn('OK (skipped=1)', ran.stdout)

    def test_which_pillow_is_enough(self):
        for version, freetype, enough in (('10.1.0', True, True), ('10.2.0', True, True), ('10.1.0rc1', True, True), ('11.0.0', True, True), ('12.3.0', True, True),
                                          ('10.0.1', True, False), ('9.5.0', True, False), ('11.3.0', False, False)):
            with self.subTest(version=version, freetype=freetype), \
                    patch.object(assets, 'PIL', SimpleNamespace(__version__=version)), \
                    patch.object(assets, 'features', SimpleNamespace(check=lambda name: freetype and name == 'freetype2'), create=True):
                self.assertEqual(assets.missing() == '', enough)


if __name__ == '__main__':
    unittest.main()
