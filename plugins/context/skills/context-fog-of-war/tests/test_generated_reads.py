"""Generated and opaque reads: the same bundle is a detour for a source edit and the subject of a package inspection."""
import copy
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from generated_reads import assess, classify, compare, size_only

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'generated-reads'
MARKER = 'SYNTHETIC-PAYLOAD-MARKER-7f3a'


def ledger(name):
    data = json.loads((FIXTURES / (name + '.json')).read_text())
    data['artifacts'] = json.loads((FIXTURES / 'artifacts.json').read_text())
    return data


class GeneratedReads(unittest.TestCase):
    def test_same_bundle_flagged_for_edit_kept_for_inspection(self):
        edit, inspect = assess(ledger('typography-edit')), assess(ledger('package-inspection'))
        self.assertEqual(len(edit['findings']) + len(inspect['findings']), 1)
        self.assertEqual(edit['findings'][0]['eventIds'], ['e2', 'e3', 'e4'])
        self.assertEqual(edit['findings'][0]['mappedSource'], ['src/styles/type.css'])
        self.assertEqual(edit['findings'][0]['state'], 'needs-review')
        self.assertEqual([k['eventId'] for k in inspect['kept']], ['e2'])

    def test_size_only_rule_flags_the_justified_read(self):
        # Control: a size threshold cannot tell the two tasks apart.
        self.assertIn('e2', size_only(ledger('package-inspection'), 10000))
        self.assertIn('e2', size_only(ledger('typography-edit'), 10000))

    def test_classes_need_evidence_and_conflicts_stay_unknown(self):
        artifacts = ledger('typography-edit')['artifacts']
        self.assertEqual(classify('dist/app.min.js', artifacts)['classes'], ['distribution-artifact', 'generated-derivative'])
        self.assertEqual(classify('dist/app.min.js', artifacts)['confidence'], 'high')
        self.assertEqual(classify('vendor/huge.min.js', artifacts)['classes'], ['unknown'])
        artifacts['metadata']['src/styles/type.css'] = {'class': 'generated-derivative', 'basis': 'stale header'}
        self.assertEqual(classify('src/styles/type.css', artifacts)['confidence'], 'unknown')

    def test_volume_counts_each_return_once_and_keeps_measures_apart(self):
        data = ledger('typography-edit')
        data['reads'].insert(1, dict(data['reads'][0]))  # the same return event recorded twice
        v = assess(data)['retrievalBeforeFirstSource']
        self.assertEqual(v['returnedBytes'], {'value': 800, 'status': 'observed', 'meaning': 'returned content'})
        self.assertEqual(v['fileBytes']['value'], 138000)
        self.assertEqual(v['submittedTokens']['value'], None)
        self.assertEqual(v['submittedTokens']['status'], 'unavailable')
        self.assertEqual(v['estimatedTokens']['value'], 200)

    def test_ambiguous_or_uncited_intent_abstains(self):
        for intent, evidence in ((None, {'eventId': 'e1'}), (['source-edit', 'artifact-inspection'], {'eventId': 'e1'}), ('source-edit', {})):
            data = ledger('typography-edit')
            data['task'].update(intent=intent, evidence=evidence)
            result = assess(data)
            self.assertEqual(result['findings'], [])
            self.assertEqual(result['intent'], 'unknown')
            self.assertTrue(result['gaps'])

    def test_truncated_return_is_a_lower_bound(self):
        data = ledger('typography-edit')
        data['reads'][0]['truncated'] = True
        result = assess(data)
        self.assertEqual(result['retrievalBeforeFirstSource']['returnedBytes']['status'], 'partial-lower-bound')
        self.assertEqual(result['truncatedReads'], ['e2'])

    def test_missing_telemetry_and_payload_never_reach_the_report(self):
        data = ledger('typography-edit')
        for r in data['reads']:
            r['returnedBytes'] = None
            r['content'] = MARKER
        text = json.dumps(assess(data))
        self.assertNotIn(MARKER, text)
        self.assertNotIn('"value": 0', text)
        self.assertEqual(assess(data)['retrievalBeforeFirstSource']['returnedBytes']['status'], 'unavailable')

    def test_incomplete_ledger_or_unreached_source_abstains(self):
        data = ledger('typography-edit')
        data['readsComplete'] = False
        self.assertEqual(assess(data)['findings'], [])
        data = ledger('typography-edit')
        data['reads'] = data['reads'][:2]
        result = assess(data)
        self.assertEqual(result['findings'], [])
        self.assertEqual(result['retrievalBeforeFirstSource']['returnedBytes']['status'], 'not-measurable')

    def test_only_literal_true_supports_totals_and_findings(self):
        run = lambda data: {'taskId': 'heading-type-scale', 'revision': 'r1', 'checkId': 'heading-scale-assertion', 'checkResult': 'pass', 'ledger': data}
        for name in ('typography-edit', 'package-inspection'):
            for flag in (False, None, 'missing', 'false', 'true', 1):
                with self.subTest(ledger=name, flag=flag):
                    data = ledger(name)
                    data['readsComplete'] = flag
                    if flag == 'missing':
                        del data['readsComplete']
                    result = assess(data)
                    self.assertEqual(result['findings'], [])
                    self.assertEqual([g for g in result['gaps'] if 'readsComplete' in g['minimumEvidence']], result['gaps'])
                    self.assertEqual(len(result['gaps']), 1)
                    self.assertEqual({(m['value'], m['status']) for m in result['retrievalBeforeFirstSource'].values()}, {(None, 'not-measurable')})
                    self.assertEqual(len(result['retrievalBeforeFirstSource']), 4)
                    complete = ledger('typography-edit')
                    for sides, incomplete, control in (((data, complete), 'recorded', 'replay'), ((complete, data), 'replay', 'recorded')):
                        compared = compare(*map(run, sides))
                        self.assertEqual(compared[incomplete]['returnedBytesBeforeSource'], {'value': None, 'status': 'not-measurable', 'meaning': 'returned content'})
                        self.assertEqual(compared[control]['returnedBytesBeforeSource'], {'value': 800, 'status': 'observed', 'meaning': 'returned content'})

    def test_literal_true_controls_keep_their_statuses(self):
        data = ledger('typography-edit')
        result = assess(data)
        self.assertEqual((len(result['findings']), result['gaps']), (1, []))
        self.assertEqual(result['retrievalBeforeFirstSource']['returnedBytes'], {'value': 800, 'status': 'observed', 'meaning': 'returned content'})
        data['reads'] = data['reads'][2:]
        result = assess(data)
        self.assertEqual(result['findings'], [])
        self.assertEqual({(m['value'], m['status']) for m in result['retrievalBeforeFirstSource'].values()}, {(0, 'observed')})

    def test_incomplete_ledger_gap_is_reported_beside_unknown_intent(self):
        data = ledger('typography-edit')
        data['task']['intent'] = None
        data['readsComplete'] = 'false'
        self.assertEqual(len(assess(data)['gaps']), 2)

    def test_direct_route_replay_keeps_the_check(self):
        recorded = ledger('typography-edit')
        replay = copy.deepcopy(recorded)
        replay['reads'] = replay['reads'][2:]
        run = lambda data: {'taskId': 'heading-type-scale', 'revision': 'r1', 'checkId': 'heading-scale-assertion', 'checkResult': 'pass', 'ledger': data}
        result = compare(run(recorded), run(replay))
        self.assertTrue(result['comparable'])
        self.assertTrue(result['correctnessPreserved'])
        self.assertEqual(result['recorded']['returnedBytesBeforeSource']['value'], 800)
        self.assertEqual(result['replay']['returnedBytesBeforeSource']['status'], 'observed')
        self.assertEqual(result['replay']['returnedBytesBeforeSource']['value'], 0)
        changed = dict(run(replay), revision='r2')
        self.assertFalse(compare(run(recorded), changed)['comparable'])


if __name__ == '__main__':
    unittest.main()
