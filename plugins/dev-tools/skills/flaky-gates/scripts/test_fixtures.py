#!/usr/bin/env python3
"""Runs both flaky-gates fixtures from their documented commands and checks the recorded results.

Run: python3 plugins/dev-tools/skills/flaky-gates/scripts/test_fixtures.py
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def run(script, *args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    return subprocess.run([sys.executable, os.path.join(HERE, script), *args],
                          capture_output=True, text=True, env=env)


class StaleOrder(unittest.TestCase):
    def test_exits_zero(self):
        self.assertEqual(run('stale_order.py').returncode, 0)

    def test_orders_and_verdicts(self):
        p = run('stale_order.py', '--json')
        self.assertEqual(p.returncode, 0, p.stderr)
        stale, clean = json.loads(p.stdout)['cases']
        self.assertEqual([e for _, e in stale['check_first']['exits']], [1, 0, 0])
        self.assertEqual([e for _, e in stale['build_first']['exits']], [0, 0])
        self.assertEqual(stale['check_first']['before'], stale['build_first']['before'])
        self.assertEqual((stale['checkout_verdict'], stale['regenerated_verdict']), ('red', 'green'))
        self.assertEqual((clean['checkout_verdict'], clean['regenerated_verdict']), ('green', 'green'))
        for c in (stale, clean):
            for o in ('check_first', 'build_first'):
                self.assertNotIn('NOTES.md', c[o]['changed'])


class SamePattern(unittest.TestCase):
    def test_exits_zero(self):
        self.assertEqual(run('same_pattern.py').returncode, 0)

    def test_verdicts(self):
        p = run('same_pattern.py', '--json')
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(p.stdout)['results']
        for kind in ('shared-writer', 'pressure', 'readiness'):
            runs = r[kind][0]
            self.assertEqual((runs['parallel']['exit'], runs['isolation']['exit']), (1, 0), kind)
        self.assertTrue(r['shared-writer'][1].startswith('shared mutable output'))
        self.assertTrue(r['pressure'][1].startswith('resource pressure'))
        self.assertTrue(r['readiness'][1].startswith('inconclusive'))
        self.assertTrue(r['pair-only'][1].startswith('inconclusive'))
        self.assertEqual(r['regression'][0]['quiet-control']['exit'], 1)


if __name__ == '__main__':
    unittest.main()
