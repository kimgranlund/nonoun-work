"""An ignored field must not change which reports or events count across Python releases."""
import tempfile
import unittest
from pathlib import Path

import analyze_real_use
import native_traces
import scan
import test_acceptance
import traces

DEEP = b'[' * 600 + b'0' + b']' * 600


def nested(raw):
    return raw[:-1] + b',"extra":' + DEEP + b'}'


class Limits(unittest.TestCase):
    def test_companions(self):
        for name, reason in [('acceptance-report.json', 'invalid-acceptance-json'),
                             ('verification.json', 'invalid-verification'),
                             ('runtime.json', 'invalid-runtime-or-lint-json'),
                             ('lint.json', 'invalid-runtime-or-lint-json')]:
            fixture = test_acceptance.AcceptanceTests()
            fixture.setUp()
            self.addCleanup(fixture.tearDown)
            s = fixture.seed
            s.blobs[name] = nested(s.blobs[name])
            s.data['reports'][name] = test_acceptance.h(s.blobs[name])
            self.assertEqual(s.q()['reason'], reason)

    def test_events(self):
        record = nested(b'{"payload":{"type":"function_call","call_id":"c","input":"/component-variants/x"}}')
        self.assertEqual(native_traces.parse(record)['turns'], [])
        self.assertEqual(traces.parse(record)['coverage']['counts']['malformedRecords'], 1)
        self.assertIsNone(native_traces.command(nested(b'{"cmd":"cat x"}').decode()))

    def test_command_fallback(self):
        example = '{cmd:"cat /component-variants/x"}'
        self.assertEqual(native_traces.command(example), 'cat /component-variants/x')
        for depth in (100, 1100):
            self.assertIsNone(native_traces.command('[' * depth + example + ']' * depth))
        brackets = '[' * 1100
        self.assertEqual(native_traces.command('{cmd:"cat ' + brackets + '"}'), 'cat ' + brackets)

    def test_candidates_and_index(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            path = root / 'report.json'
            path.write_bytes(nested(b'{"skill":"component-variants"}'))
            result = scan.scan([root], root / 'out', ['component-variants'])
            self.assertEqual(result['coverage']['counts']['malformed'], 1)
            path.write_bytes(b'[' + nested(b'{"path":"x"}') + b']')
            with self.assertRaises(ValueError):
                analyze_real_use.analyze(path, root, root)


if __name__ == '__main__':
    unittest.main()
