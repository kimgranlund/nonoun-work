"""Exercise the shipped readers on Python 3.9 and newer. Context validators need PyYAML."""
import argparse
from contextlib import redirect_stderr
import io
import datetime
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CONTEXT = ROOT / 'plugins/context/skills'
PIPELINE = CONTEXT / 'classify-and-resolve'
SUITE = CONTEXT / 'evaluation-system'
FOG = CONTEXT / 'context-fog-of-war'
METADATA = ROOT / 'plugins/dev-tools/skills/product-metadata'
if __name__ == '__main__' and sys.argv[1:2] == ['--inputs']:
    PIPELINE, SUITE, FOG, METADATA, parser, booking = (Path(arg).resolve() for arg in sys.argv[2:])
    if not parser.is_file() or not booking.is_file():
        raise FileNotFoundError('missing date reader')
    del sys.argv[1:]
sys.path.insert(0, str(ROOT / 'plugins/sdlc/scripts'))

import cost_estimate
import daily_report
import digest
import dispatch
import docs_check
import fleet_collect
import gate_lock
import inventory
import iso_dates
import lane_closing
import proposals
import report
import task_paths
from traces import table
from traces.detectors import cost


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


coordination = load(ROOT / 'scripts/coordination-look.py')
tickets = load(ROOT / 'scripts/ticket-costs.py')
release = load(ROOT / 'scripts/read-release-back.py')
DAY = '2026-12-31'
UTC = DAY + 'T12:34:56Z'
SHORT = DAY + 'T12:34:56.1+00:00'
BAD = ('20261231', '2026-W53-4')


class Dates(unittest.TestCase):
    def test_common_forms(self):
        # Two scripts also run without the plugin. Keep all three grammars in step.
        discover = load(FOG / 'scripts/discover.py')
        for read in (iso_dates.timestamp, discover.session_time, lambda s: gate_lock.quiet_when(s, 0)):
            for suffix in ('', 'T12', ' 12:34', 'T12:34:56.123', 'T12:34:56.123456',
                           'T12:34:56+00:00', 'T12:34:56-05:30:30.123456'):
                with self.subTest(read=read, suffix=suffix):
                    self.assertIsNotNone(read(DAY + suffix))
            for suffix in ('X12:34.123', 'X12:34:56', '\t12:34', 'T1234', 'T12:34:56,123', 'T12:34:56.1234', 'T12:34:56+05'):
                with self.subTest(read=read, suffix=suffix), self.assertRaises(ValueError):
                    read(DAY + suffix)

    def test_days(self):
        today = datetime.date(2026, 12, 31)
        for read in (docs_check._dates, digest.day):
            self.assertEqual(read(DAY), today)
            for value in (*BAD, UTC, SHORT, '2026-02-29'):
                with self.subTest(read=read, value=value):
                    if read is digest.day:
                        with self.assertRaises(argparse.ArgumentTypeError):
                            read(value)
                    else:
                        self.assertIsNone(read(value))
        for value in (DAY, *BAD):
            with self.subTest(value=value):
                self.assertEqual(' (now)' in task_paths.look_again(value, today), value == DAY)
            record = f"""---
id: P-0001
title: Sample
status: candidate
pattern: replan
occurrences: 1
created: {value}
---
## Evidence
## Proposed change
"""
            with self.subTest(proposal=value):
                self.assertEqual(proposals.parse(record)[2] is None, value == DAY)

    def test_options(self):
        for script, args in (
            (PIPELINE / 'scripts/validate_pipeline.py', ['templates/pipeline.yaml']),
            (SUITE / 'scripts/validate_suite.py', ['templates/suite.yaml']),
            (Path(task_paths.__file__), ['waits', '--no-issues']),
            (Path(docs_check.__file__), []),
        ):
            for value in (DAY, *BAD):
                with self.subTest(script=script.name, value=value), tempfile.TemporaryDirectory() as folder:
                    cwd = script.parents[1] if CONTEXT in script.parents else folder
                    result = subprocess.run([sys.executable, '-B', str(script), *args, '--today', value],
                                            cwd=cwd, capture_output=True, text=True)
                    self.assertNotIn('Traceback', result.stderr)
                    self.assertEqual(result.returncode == 2, value != DAY, result.stderr)
                    if value != DAY:
                        self.assertIn(value, result.stderr)

    def test_suite_records(self):
        suite = load(SUITE / 'scripts/validate_suite.py')
        self.assertEqual(suite.as_date(DAY), datetime.date(2026, 12, 31))
        for value in (*BAD, 20261231):
            self.assertIsNone(suite.as_date(value))

    def test_times(self):
        for read in (daily_report.parse_iso, digest.iso, dispatch.iso_epoch, fleet_collect.parse_ts,
                     inventory.parse_date, report.parse_ts, table._stamp, cost._stamp, tickets.timestamp,
                     coordination.timestamp):
            for value in (UTC, DAY + 'T12:34:56.123+05:30', DAY + ' 12:34:56.123456-04:00'):
                with self.subTest(read=read, value=value):
                    self.assertIsNotNone(read(value))
            for value in (*BAD, *(d + 'T12:34:56Z' for d in BAD), DAY + 'T123456+00:00',
                          DAY + 'T12:34:56+0000', SHORT):
                with self.subTest(read=read, value=value):
                    if read is report.parse_ts and value == SHORT:
                        self.assertEqual(read(value).microsecond, 100000)
                    elif read is coordination.timestamp:
                        with self.assertRaises(ValueError):
                            read(value)
                    else:
                        self.assertIsNone(read(value))
        self.assertEqual(fleet_collect.parse_ts(DAY + 'T12:34:56.123456789Z').microsecond, 123456)

    def test_quiet(self):
        self.assertIsInstance(gate_lock.quiet_when(DAY + 'T13:05', 0), int)
        for value in (*BAD, SHORT, UTC):
            with self.assertRaises(ValueError):
                gate_lock.quiet_when(value, 0)

    def test_bare_date_with_zone(self):
        self.assertIsNone(inventory.parse_date(DAY + 'Z'))
        with patch.object(dispatch, 'proc_start_epoch', return_value=2e9):
            self.assertFalse(dispatch.pid_reused(42, DAY + 'Z'))

    def test_attempts(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(dispatch, 'proc_start_epoch', return_value=2e9):
            queue = Path(folder) / lane_closing.PRUNE_REL
            queue.parent.mkdir(parents=True)
            for value in (UTC, SHORT, BAD[0], BAD[1]):
                with self.subTest(pid=value):
                    self.assertEqual(dispatch.pid_reused(42, value), value == UTC)
                queue.write_text(json.dumps([dict(name='agent', recorded_at=value)]))
                with self.subTest(prune=value), patch.object(lane_closing, 'utcnow', return_value=digest.iso(UTC)):
                    self.assertEqual(lane_closing.prune_queued(SimpleNamespace(top=folder), 'agent'), value == UTC)

    def test_transcript(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'trace.jsonl'
            end = DAY + 'T12:35:00Z'
            path.write_text(json.dumps(dict(timestamp=SHORT)))
            self.assertIsNone(cost_estimate.transcript_last(path))
            path.write_text('\n'.join(json.dumps(dict(timestamp=t)) for t in (SHORT, end)))
            self.assertIsNone(cost_estimate.transcript_activity(path)[1])
            self.assertIsNone(cost_estimate.derived_duration_ms(SHORT, path))
            self.assertEqual(cost_estimate.derived_duration_ms(UTC, path), 4000)

    def test_release(self):
        run = dict(id=1, head_branch='tag', head_sha='sha', event='push', status='completed', html_url='url',
                   path='.github/workflows/release-check.yml', conclusion='success', run_started_at=UTC, updated_at=UTC)
        with patch.object(release, 'api', return_value={'workflow_runs': [run]}):
            self.assertEqual(release.ci('tag', 'sha')[0], 'success')
            run['updated_at'] = SHORT
            with self.assertRaises(ValueError):
                release.ci('tag', 'sha')

    def test_metadata(self):
        skill = METADATA
        with patch.object(sys, 'path', sys.path.copy()):
            guard = load(skill / 'tests/guard.py')
            import audit
            import assets
            import reconcile
            for script, example in ((audit, 'input.json'), (reconcile, 'claims.json')):
                for value in BAD:
                    with self.subTest(script=script, value=value), redirect_stderr(io.StringIO()) as error:
                        with self.assertRaises(SystemExit):
                            guard.run(script, skill / 'examples/site' / example, '--as-of', value)
                        self.assertIn('--as-of', error.getvalue())
            with guard.guarded():
                for value in (DAY, *BAD):
                    with self.subTest(listing=value):
                        self.assertEqual(audit.current(dict(checked=value, validThrough=value),
                                                       datetime.date(2026, 12, 31)), value == DAY)
                    with self.subTest(picture=value):
                        if value == DAY:
                            assets.day(value, 'review')
                        else:
                            with self.assertRaises(audit.Bad):
                                assets.day(value, 'review')

    def test_sessions(self):
        scripts = FOG / 'scripts'
        discover = load(scripts / 'discover.py')
        with tempfile.TemporaryDirectory() as folder, patch.object(sys, 'path', [str(scripts), *sys.path]):
            repo = Path(folder).resolve()
            claude = repo / str(repo).replace('/', '-')
            claude.mkdir()
            for name, stamp in [('good', UTC), ('bad', SHORT)]:
                meta = dict(id=name, cwd=str(repo), timestamp=stamp)
                (repo / (name + '.jsonl')).write_text(json.dumps(dict(type='session_meta', payload=meta)))
                (claude / (name + '.jsonl')).write_text(json.dumps(dict(type='user', sessionId=name, **meta)))
            for read in (discover.discover, discover.discover_claude):
                with self.subTest(read=read):
                    self.assertEqual(read(repo, repo)['id'], 'good')


if __name__ == '__main__':
    unittest.main()
