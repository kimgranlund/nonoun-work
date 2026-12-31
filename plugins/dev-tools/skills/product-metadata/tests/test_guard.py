"""The guard itself: what it lets a script write to, and what it stops."""
import os
import tempfile
import unittest
from pathlib import Path

import guard


class Folder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.new = self.tmp / 'new'

    def test_a_write_in_the_folder_goes_through(self):
        (self.tmp / 'link').symlink_to(self.new)
        for name in ('new', 'other/../new', 'link'):  # the folder may be named in another way than the file
            with self.subTest(name), guard.guarded(self.tmp / name):
                self.new.mkdir(exist_ok=True)
                (self.new / 'a.txt').write_text('a')
            (self.new / 'a.txt').unlink()

    def test_no_way_out_of_the_folder(self):
        self.new.mkdir()
        (self.tmp / 'beside').mkdir()
        (self.new / 'link').symlink_to(self.tmp / 'beside')
        for name in ('../beside/a.txt', '../a.txt', 'link/a.txt', '../newer.txt'):
            with self.subTest(name), self.assertRaises(guard.Refused), guard.guarded(self.new):
                (self.new / name).write_text('a')
        with self.assertRaises(guard.Refused), guard.guarded(self.new):
            os.mkdir(self.new / '../made')
        self.assertEqual(sorted(p.name for p in self.tmp.rglob('*')), ['beside', 'link', 'new'])

    def test_without_a_folder_nothing_is_written(self):
        with self.assertRaises(guard.Refused), guard.guarded():
            self.new.mkdir()
        with self.assertRaises(guard.Refused), guard.guarded():
            (self.tmp / 'a.txt').write_text('a')
        self.assertEqual(list(self.tmp.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
