#!/usr/bin/env python3
"""Runs both flaky-gates fixtures from their documented commands and checks the recorded results.

Run: python3 plugins/dev-tools/skills/flaky-gates/scripts/test_fixtures.py
"""
import json
import os
import subprocess
import sys
import textwrap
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

    # A leg without a completed observation per worker must end the run without a verdict.

    def faulty(self, setup, *args, deadline=60):
        """Run same_pattern.main() in a subprocess with a fault injected by `setup`."""
        code = (textwrap.dedent('''
            import builtins, os, sys, threading
            import same_pattern as s
            real_open, real_run = open, threading.Thread.run
            LEG = 'shared-writer-4-isolated-2'
        ''') + f's.DEADLINE = {deadline}\n' + textwrap.dedent(setup) + '\nsys.exit(s.main())\n')
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=HERE)
        try:
            p = subprocess.run([sys.executable, '-c', code, *args],
                               capture_output=True, text=True, env=env, timeout=30)
        except subprocess.TimeoutExpired:
            self.fail('the fixture did not terminate')
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        for word in ('verdict', 'shared mutable output', 'resource pressure', 'regression', 'ok  '):
            self.assertNotIn(word, p.stdout + p.stderr)
        self.assertNotIn('Traceback', p.stderr)
        self.assertIn('infrastructure failure', p.stdout)
        return p.stdout

    READ_FAULT = '''
        def fault(path, mode='r', *a, **kw):
            if LEG in str(path) and mode == 'r':
                raise OSError('mock read failure')
            return real_open(path, mode, *a, **kw)
        builtins.open = fault
    '''

    def test_four_read_errors(self):
        out = self.faulty(self.READ_FAULT)
        self.assertEqual(out.count('mock read failure'), 4, out)

    def test_read_errors_in_json(self):
        r = json.loads(self.faulty(self.READ_FAULT, '--json'))
        self.assertEqual(list(r), ['infrastructure failure'])
        self.assertEqual(len(r['infrastructure failure']['errors']), 4)

    def test_early_write_failure_releases_peers(self):
        # DEADLINE is above the subprocess timeout, so only an abort can release the peers in time.
        out = self.faulty('''
            def fault(path, mode='r', *a, **kw):
                if os.path.join(LEG, 'w0', 'result.txt') in str(path) and mode == 'w':
                    raise OSError('mock write failure')
                return real_open(path, mode, *a, **kw)
            builtins.open = fault
        ''')
        self.assertEqual(out.count('mock write failure'), 1, out)

    # Thread.run is replaced so that the n-th worker started ends silently, without a result.
    SILENT = '''
        seen = []
        def run(self):
            seen.append(self)
            if len(seen) != NTH:
                real_run(self)
        threading.Thread.run = run
    '''

    def test_missing_result_with_no_error(self):
        # Worker 1 overall is the shared-writer quiet control, which has no peers.
        self.assertIn('worker 0: no result', self.faulty(self.SILENT.replace('NTH', '1')))

    def test_missing_result_with_peers_waiting(self):
        # Worker 2 overall is in the first four-worker leg; its peers wait at the barrier.
        self.assertIn('no result', self.faulty(self.SILENT.replace('NTH', '2'), deadline=1))

    def test_stuck_worker(self):
        self.assertIn('worker 0: unfinished', self.faulty('''
            def fault(path, mode='r', *a, **kw):
                if os.path.join(LEG, 'w0', 'result.txt') in str(path) and mode == 'r':
                    threading.Event().wait()
                return real_open(path, mode, *a, **kw)
            builtins.open = fault
        ''', deadline=1))


if __name__ == '__main__':
    unittest.main()
