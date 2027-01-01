import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'scripts'
VALIDATE = SCRIPTS / 'validate_pipeline.py'
TO_CASES = SCRIPTS / 'logs_to_cases.py'
REPORT = SCRIPTS / 'unclassified_report.py'
PEERS = ROOT.parent
VALIDATE_SUITE = PEERS / 'evaluation-system' / 'scripts' / 'validate_suite.py'
VALIDATE_KOS = PEERS / 'context-system' / 'scripts' / 'validate_kos.py'
sys.path.insert(0, str(SCRIPTS))
import validate_pipeline as vp  # noqa: E402
from logs_to_cases import split_for  # noqa: E402

BROKEN = ('fixtures/broken-pipeline.yaml', '--vocabulary', 'fixtures/broken-vocabulary.yaml',
          '--gates', 'fixtures/broken-gates.yaml',
          '--question-set', 'fixtures/intake-unpinned.question-set.yaml',
          '--question-set', 'fixtures/intake-checker.question-set.yaml')
CHECKER_SET = ROOT / 'fixtures' / 'intake-checker.question-set.yaml'
VALIDATE_QUESTIONS = PEERS / 'decision-questions' / 'scripts' / 'validate_questions.py'
SAMPLE = ('fixtures/sample-log.jsonl', '--pipeline', 'fixtures/sample-pipeline.yaml')
BRIEF_ERRORS = {'unrouted-class', 'unknown-resolver', 'unresolved-route', 'missing-unclassified-route',
                'auto-unclassified', 'no-fallthrough', 'autonomy-matrix', 'unknown-gate', 'gate-not-passed',
                'abstain-range', 'model-question-set', 'question-set-role', 'broader-fallback',
                'missing-rule-repair-route', 'unknown-class', 'class-not-accepted', 'gate-scope'}


def run(script, *args, cwd=ROOT):
    return subprocess.run([sys.executable, '-B', str(script), *args], cwd=cwd, capture_output=True, text=True)


def rules(stdout):
    return Counter(m.group(1) for m in re.finditer(r'^(?:ERROR|WARNING) (\S+) ', stdout, re.M))


PIPELINE = '''id: p
version: 1
classes: [{id: a, definition: The first kind.}, {id: b, definition: The second kind.}]
scheme: main
cascade: [{classifier_id: desk, kind: human}]
routes: {a: ra, b: rb}
unclassified_route: backlog
resolvers:
  - {id: ra, accepts: [a], output_type: x, side_effects: none, autonomy: manual}
  - {id: backlog, accepts: [unclassified], output_type: x, side_effects: none, autonomy: manual}
'''


def write(folder, name, text):
    path = Path(folder) / name
    path.write_text(text, encoding='utf-8')
    return str(path)


def with_rb(rb, gates=None):
    """The inline pipeline above, with resolver rb as given, validated with an optional gates registry."""
    folder = tempfile.mkdtemp()
    pipeline = write(folder, 'p.yaml', PIPELINE + f'  - {rb}\n')
    args = [pipeline]
    if gates is not None:
        args += ['--gates', write(folder, 'gates.yaml', yaml.safe_dump({'gates': gates}))]
    return run(VALIDATE, *args)


class ValidatePipelineTests(unittest.TestCase):
    def test_documented_starter_command(self):
        template = (ROOT / 'templates/pipeline.yaml').read_text(encoding='utf-8')
        command = re.search(r'^# +python3 scripts/validate_pipeline.py .+', template, re.M)
        self.assertIsNotNone(command)
        result = run(VALIDATE, *shlex.split(command[0][1:])[2:])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('0 error(s), 0 warning(s), inferred stage 0', result.stdout)

    def test_walkthrough_abstention_reaches_a_person(self):
        guide = (ROOT / 'references/growth.md').read_text(encoding='utf-8')
        example = re.search(r'```jsonl?\n(.*?)\n```', guide, re.S)
        self.assertIsNotNone(example)
        with tempfile.TemporaryDirectory() as folder:
            log = write(folder, 'log.jsonl', example[1])
            records, problems = vp.read_log([log])
            self.assertFalse(problems)
            self.assertEqual(len(records), 2)
            classification, resolution = records
            pipeline = yaml.safe_load((ROOT / SAMPLE[2]).read_text(encoding='utf-8'))
            self.assertEqual(classification['pipeline_id'], pipeline['id'])
            self.assertEqual(classification['label'], 'unclassified')
            self.assertEqual(resolution['item_id'], classification['item_id'])
            self.assertEqual(resolution['pipeline_id'], pipeline['id'])
            self.assertEqual(resolution['resolver_id'], pipeline['unclassified_route'])
            self.assertEqual(resolution['decided_by'], 'human')
            self.assertEqual(resolution['status'], 'deferred')
            self.assertNotIn('corrected_label', resolution)
            report = run(REPORT, log, *SAMPLE[1:])
            self.assertIn(classification['item_id'], report.stdout.split('## Ungrouped')[-1])
            cases = run(TO_CASES, log, *SAMPLE[1:])
            self.assertIn('0 case(s), 0 in holdout; left out: 1 unclassified', cases.stderr)

    def test_template_passes_with_starter_scheme_and_empty_gates(self):
        result = run(VALIDATE, 'templates/pipeline.yaml', '--vocabulary', 'templates/scheme.yaml',
                     '--gates', str(PEERS / 'evaluation-system' / 'templates' / 'gates.yaml'))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(rules(result.stdout), Counter())
        self.assertIn('inferred stage 0', result.stdout)

    @unittest.skipUnless(VALIDATE_KOS.exists(), 'context-system is not installed beside this skill')
    def test_starter_scheme_is_a_valid_kos_vocabulary(self):
        for path in ('templates/scheme.yaml', 'fixtures/sample-vocabulary.yaml'):
            result = run(VALIDATE_KOS, path)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_broken_fixture_trips_every_error_rule_but_schema_once(self):
        result = run(VALIDATE, *BROKEN)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(set(vp.ERROR_RULES[1:]), BRIEF_ERRORS)
        self.assertEqual(rules(result.stdout), Counter(vp.ERROR_RULES[1:]))

    def test_output_is_deterministic_and_names_subject_field_and_fix(self):
        first = run(VALIDATE, *BROKEN).stdout
        self.assertEqual(first, run(VALIDATE, *BROKEN).stdout)
        for line in first.splitlines()[:-1]:
            self.assertRegex(line, r'^(ERROR|WARNING) \S+ \S+ \S+: .+ Fix: .+')

    def test_autonomy_matrix_cells(self):
        passed = [{'id': 'g', 'slice': 'b', 'status': 'passed'}]
        cases = [
            ('{id: rb, accepts: [b], output_type: x, side_effects: none, autonomy: suggest}', None, Counter()),
            ('{id: rb, accepts: [b], output_type: x, side_effects: reversible, autonomy: suggest}', None, Counter()),
            ('{id: rb, accepts: [b], output_type: x, side_effects: irreversible, autonomy: manual}', None, Counter()),
            ('{id: rb, accepts: [b], output_type: x, side_effects: none, autonomy: auto, promotion_gate: g}',
             passed, Counter()),
            ('{id: rb, accepts: [b], output_type: x, side_effects: irreversible, autonomy: suggest}', None,
             Counter({'autonomy-matrix': 1})),
            ('{id: rb, accepts: [b], output_type: x, side_effects: irreversible, autonomy: suggest, promotion_gate: g}',
             passed, Counter()),
            ('{id: rb, accepts: [b], output_type: x, side_effects: irreversible, autonomy: auto, promotion_gate: g}',
             passed, Counter({'autonomy-matrix': 1})),
            ('{id: rb, accepts: [b], output_type: x, side_effects: irreversible, autonomy: auto, promotion_gate: g, '
             'review_sample_rate: 0.1}', passed, Counter()),
            ('{id: rb, accepts: [b], output_type: x, side_effects: reversible, autonomy: auto, promotion_gate: g}',
             [{'id': 'g', 'status': 'insufficient_n'}], Counter({'gate-not-passed': 1})),
        ]
        for rb, gates, expected in cases:
            with self.subTest(rb=rb):
                result = with_rb(rb, gates)
                found = rules(result.stdout)
                found.pop('peer-absent', None)
                self.assertEqual(found, expected, result.stdout)

    def sample(self, *changes, gate=None):
        """The sample pipeline with each (old, new) text change, validated strictly with an optional gate."""
        text = (ROOT / 'fixtures/sample-pipeline.yaml').read_text()
        for old, new in changes:
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, new)
        folder = tempfile.mkdtemp()
        args = [write(folder, 'p.yaml', text), '--vocabulary', 'fixtures/sample-vocabulary.yaml', '--strict']
        if gate is not None:
            args += ['--gates', write(folder, 'g.yaml', yaml.safe_dump({'gates': [gate]}))]
        return run(VALIDATE, *args)

    def test_promotion_scope(self):
        old = 'a reply and, when owed, a refund request\n    side_effects: none\n    autonomy: manual'
        auto = (old, 'a refund\n    side_effects: irreversible\n    autonomy: auto\n    promotion_gate: g\n'
                     '    review_sample_rate: 0.25')
        gate = {'id': 'g', 'suite_id': 'support-triage-classification', 'pinned_target_version': 'model-2026-10',
                'metric': 'pass_rate', 'slice': 'billing', 'threshold': 0.95, 'min_n': 100,
                'action': 'automate billing', 'owner': 'triage', 'status': 'passed'}
        unscoped = {k: v for k, v in gate.items() if k != 'slice'}
        shared = (auto, ('outage: on-call', 'outage: billing-desk'), ('accepts: [billing]', 'accepts: [billing, outage]'))
        catch_all = (auto, ('unclassified_route: triage-backlog', 'unclassified_route: billing-desk'),
                     ('accepts: [billing]', 'accepts: [billing, unclassified]'))
        unrouted = (auto, ('billing: billing-desk', 'billing: on-call'), ('accepts: [outage]', 'accepts: [outage, billing]'))
        cases = [
            ('billing', (auto,), gate, Counter()),
            ('foreign', (auto,), dict(gate, slice='outage'), Counter({'gate-scope': 1})),
            ('aggregate', (auto,), dict(gate, slice='all'), Counter({'gate-scope': 1})),
            ('missing', (auto,), unscoped, Counter({'gate-scope': 1})),
            ('several', (auto,), dict(gate, slice=['billing']), Counter({'gate-scope': 1})),
            ('open', (auto,), dict(gate, status='open'), Counter({'gate-not-passed': 1})),
            ('shared', shared, gate, Counter({'gate-scope': 1})),
            ('unclassified too', catch_all, gate, Counter({'auto-unclassified': 1, 'gate-scope': 1})),
            ('no route, own slice', unrouted, gate, Counter()),
            ('no route, foreign slice', unrouted, dict(gate, slice='outage'), Counter({'gate-scope': 1})),
        ]
        for name, changes, record, expected in cases:
            with self.subTest(name):
                result = self.sample(*changes, gate=record)
                self.assertEqual(rules(result.stdout), expected, result.stdout)
                self.assertEqual(result.returncode, 1 if expected else 0, result.stdout)
        self.assertRegex(self.sample(*shared, gate=gate).stdout, r"gate-scope support-triage:billing-desk .*'outage'")

    def test_route_acceptance(self):
        to_on_call = ('billing: billing-desk', 'billing: on-call')
        cases = [
            ('baseline', (), None),
            ('shared target', (to_on_call, ('accepts: [outage]', 'accepts: [outage, billing]')), None),
            ('incompatible route', (to_on_call,),
             (Counter({'class-not-accepted': 1}), 'support-triage:billing ', "'on-call'")),
            ('incompatible fallback', (('unclassified_route: triage-backlog', 'unclassified_route: billing-desk'),),
             (Counter({'class-not-accepted': 1}), 'support-triage:unclassified ', "'billing-desk'")),
            ('undeclared class', (('accepts: [billing]', 'accepts: [unknown]'),),
             (Counter({'unknown-class': 1, 'class-not-accepted': 1}), 'support-triage:billing-desk ', "'unknown'")),
            ('missing target', (('unclassified_route: triage-backlog', 'unclassified_route: missing'),),
             (Counter({'unknown-resolver': 1}), 'support-triage:unclassified ', "'missing'")),
        ]
        for name, changes, expected in cases:
            with self.subTest(name):
                result = self.sample(*changes)
                self.assertEqual(result.returncode, 1 if expected else 0, result.stdout)
                found, subject, target = expected or (Counter(), '', '')
                self.assertEqual(rules(result.stdout), found, result.stdout)
                self.assertTrue(any(subject in line and target in line for line in result.stdout.splitlines()),
                                result.stdout)

    def test_malformed_accepts_is_reported_not_raised(self):
        result = self.sample(('accepts: [billing]', 'accepts: [billing, [outage]]'))
        self.assertEqual(rules(result.stdout), Counter({'unknown-class': 1}), result.stdout + result.stderr)
        result = self.sample(('accepts: [billing]', 'accepts: billing'))
        self.assertEqual(rules(result.stdout), Counter({'schema': 1}), result.stdout + result.stderr)

    def test_promoted_stage_and_no_registry_means_no_gate_can_pass(self):
        rb = '{id: rb, accepts: [b], output_type: x, side_effects: none, autonomy: auto, promotion_gate: g}'
        passed = with_rb(rb, [{'id': 'g', 'slice': 'b', 'status': 'passed'}])
        self.assertEqual(passed.returncode, 0, passed.stdout)
        self.assertIn('inferred stage 3', passed.stdout)
        missing = with_rb(rb)
        self.assertEqual(missing.returncode, 1)
        self.assertEqual(rules(missing.stdout), Counter({'gate-not-passed': 1, 'peer-absent': 2}))

    def test_inline_classes_without_vocabulary_warn_peer_absent(self):
        result = with_rb('{id: rb, accepts: [b], output_type: x, side_effects: none, autonomy: manual}')
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(rules(result.stdout), Counter({'peer-absent': 1}))

    def test_final_rule_step_can_fall_through_but_final_model_needs_a_threshold(self):
        folder = tempfile.mkdtemp()
        base = PIPELINE + '  - {id: rb, accepts: [b], output_type: x, side_effects: none, autonomy: manual}\n'
        for cascade, expected in [('[{classifier_id: r, kind: rule}]', Counter()),
                                  ('[{classifier_id: o, kind: observed, abstain_below: 0.9}]', Counter()),
                                  ('[{classifier_id: m, kind: model, abstain_below: 0.7}]',
                                   Counter({'model-question-set': 1})),
                                  ('[{classifier_id: m, kind: model, abstain_below: 0}]',
                                   Counter({'no-fallthrough': 1, 'model-question-set': 1}))]:
            with self.subTest(cascade=cascade):
                text = base.replace('[{classifier_id: desk, kind: human}]', cascade)
                found = rules(run(VALIDATE, write(folder, 'p.yaml', text)).stdout)
                found.pop('peer-absent', None)
                self.assertEqual(found, expected)

    def model_pipeline(self, folder, cascade, rb_autonomy='manual', review=0.5, role='checker', model=None,
                       extra=''):
        """The inline pipeline with the given cascade and the checker question set, its bands and role adjusted."""
        text = (PIPELINE + f'  - {{id: rb, accepts: [b], output_type: x, side_effects: none, autonomy: {rb_autonomy}}}\n'
                + '  - {id: fixer, accepts: [unclassified], output_type: x, side_effects: none, autonomy: manual}\n'
                + extra).replace('[{classifier_id: desk, kind: human}]', cascade)
        qs = CHECKER_SET.read_text().replace('id: intake-checker', 'id: qs').replace(
            'review: 0}', f'review: {review}}}').replace('role: checker', f'role: {role}')
        if model:
            qs = qs.replace('model: example-model-2026-11-01', f'model: {model}')
        return [write(folder, 'p.yaml', text), '--question-set', write(folder, 'qs.yaml', qs)]

    @unittest.skipUnless(VALIDATE_QUESTIONS.exists(), 'decision-questions is not installed beside this skill')
    def test_model_steps_read_a_valid_question_set_whose_role_covers_the_routes(self):
        folder = tempfile.mkdtemp()
        model = '[{classifier_id: m, kind: model, question_set: qs}, {classifier_id: desk, kind: human}]'
        cases = [
            (dict(), Counter()),
            (dict(model='latest'), Counter({'model-question-set': 1})),
            (dict(rb_autonomy='suggest'), Counter({'question-set-role': 1})),
            (dict(cascade='[{classifier_id: m, kind: model, question_set: other}]'), Counter({'model-question-set': 1})),
            (dict(rb_autonomy='suggest', model='latest'), Counter({'model-question-set': 1})),
        ]
        for options, expected in cases:
            with self.subTest(options=options):
                cascade = options.pop('cascade', model)
                result = run(VALIDATE, *self.model_pipeline(folder, cascade, **options))
                found = rules(result.stdout)
                found.pop('peer-absent', None)
                self.assertEqual(found, expected, result.stdout)
        # With no --question-set at all, the step is reported peer-absent, not guessed at.
        text = self.model_pipeline(folder, model)[0]
        result = run(VALIDATE, text)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn('no question set was given', result.stdout)

    @unittest.skipUnless(VALIDATE_QUESTIONS.exists(), 'decision-questions is not installed beside this skill')
    def test_promoted_question_set_without_role_evidence_fails_the_model_step(self):
        model = '[{classifier_id: m, kind: model, question_set: qs}, {classifier_id: desk, kind: human}]'
        gate = {'id': 'kind-gate', 'question_id': 'kind', 'status': 'passed', 'basis': ['owner'],
                'pinned_target_version': 'example-model-2026-11-01'}
        evidence = {'kind-gate': {'preselection': {'ref': 'run.json', 'split': 'holdout', 'act': 0.9}}}
        for recorded, expected in [(evidence, Counter()), ({}, Counter({'model-question-set': 1}))]:
            with self.subTest(recorded=recorded):
                folder = tempfile.mkdtemp()
                pipeline, flag, path = self.model_pipeline(folder, model, rb_autonomy='suggest', role='suggester')
                data = dict(yaml.safe_load(Path(path).read_text()), gate_ids=['kind-gate'], role_evidence=recorded)
                write(folder, 'qs.yaml', yaml.safe_dump(data))
                result = run(VALIDATE, pipeline, flag, path, '--gates',
                             write(folder, 'g.yaml', yaml.safe_dump({'gates': [gate]})))
                found = rules(result.stdout)
                found.pop('peer-absent', None)
                self.assertEqual(found, expected, result.stdout)

    @unittest.skipUnless(VALIDATE_QUESTIONS.exists(), 'decision-questions is not installed beside this skill')
    def test_final_model_falls_through_by_its_review_band(self):
        folder = tempfile.mkdtemp()
        final = '[{classifier_id: m, kind: model, question_set: qs}]'
        for review, expected in [(0.5, Counter()), (0, Counter({'no-fallthrough': 1}))]:
            with self.subTest(review=review):
                result = run(VALIDATE, *self.model_pipeline(folder, final, review=review))
                found = rules(result.stdout)
                found.pop('peer-absent', None)
                self.assertEqual(found, expected, result.stdout)

    @unittest.skipUnless(VALIDATE_QUESTIONS.exists(), 'decision-questions is not installed beside this skill')
    def test_rule_and_model_steps_need_a_rule_repair_route(self):
        folder = tempfile.mkdtemp()
        cascade = ('[{classifier_id: r, kind: KIND}, {classifier_id: m, kind: model, question_set: qs}, '
                   '{classifier_id: desk, kind: human}]')
        for kind, extra, expected in [
                ('rule', '', Counter({'missing-rule-repair-route': 1})),
                ('observed', '', Counter({'missing-rule-repair-route': 1})),
                ('rule', 'rule_repair_route: fixer\n', Counter()),
                ('rule', 'rule_repair_route: nobody\n', Counter({'unknown-resolver': 1})),
                ('human', '', Counter())]:
            with self.subTest(kind=kind, extra=extra):
                args = self.model_pipeline(folder, cascade.replace('KIND', kind), extra=extra)
                result = run(VALIDATE, *args)
                found = rules(result.stdout)
                found.pop('peer-absent', None)
                self.assertEqual(found, expected, result.stdout)

    def test_broader_fallback_needs_a_hierarchy(self):
        folder = tempfile.mkdtemp()
        vocab = Path(ROOT / 'fixtures/sample-vocabulary.yaml').read_text()
        hierarchy = vocab + ('  - {id: refund, prefLabel: refund, definition: A request to return a charge.,'
                             ' scheme: support, broader: [billing]}\n')
        pipeline = Path(ROOT / 'fixtures/sample-pipeline.yaml').read_text()
        for text, vocabulary, expected in [
                (pipeline.replace('routes:', 'fallback: broader\nroutes:'), vocab, Counter({'broader-fallback': 1})),
                (pipeline.replace('routes:', 'fallback: broader\nroutes:').replace(
                    '  billing: billing-desk\n', '  billing: billing-desk\n  refund: billing-desk\n').replace(
                    'accepts: [billing]', 'accepts: [billing, refund]'),
                 hierarchy, Counter()),
                (pipeline.replace('routes:', 'fallback: unclassified\nroutes:'), vocab, Counter()),
                (pipeline.replace('routes:', 'fallback: nearest\nroutes:'), vocab, Counter({'schema': 1}))]:
            with self.subTest(text=text[-60:], vocabulary=len(vocabulary)):
                result = run(VALIDATE, write(folder, 'p.yaml', text), '--vocabulary', write(folder, 'v.yaml', vocabulary))
                self.assertEqual(rules(result.stdout), expected, result.stdout)

    def test_typed_evidence_and_level_in_log_records(self):
        folder = tempfile.mkdtemp()
        record = json.loads(Path(ROOT / 'fixtures/sample-log.jsonl').read_text().splitlines()[0])
        good = dict(record, log_id='g', evidence=[{'kind': 'answer', 'ref': 'team', 'value': 'billing'}],
                    level='broader', model_version='example-model-2026-11-01')
        good.pop('rationale')
        bad = dict(record, log_id='b', evidence=['rule-2'], level='coarse')
        log = write(folder, 'log.jsonl', json.dumps(good) + '\n' + json.dumps(bad) + '\n')
        result = run(VALIDATE, 'fixtures/sample-pipeline.yaml', '--vocabulary', 'fixtures/sample-vocabulary.yaml',
                     '--log', log, '--today', '2026-10-31')
        self.assertEqual(rules(result.stdout)['schema'], 1, result.stdout)
        self.assertIn(':2 record:', result.stdout)
        self.assertIn('`level` is', result.stdout)
        self.assertIn('`evidence[0]` is not', result.stdout)

    def test_unknown_key_and_reserved_route_are_schema_errors(self):
        folder = tempfile.mkdtemp()
        text = PIPELINE.replace('routes: {a: ra, b: rb}', 'routes: {a: ra, b: ra, unclassified: backlog}\nqueue: x')
        result = run(VALIDATE, write(folder, 'p.yaml', text))
        self.assertEqual(rules(result.stdout)['schema'], 2, result.stdout)

    def test_log_warnings(self):
        result = run(VALIDATE, 'fixtures/sample-pipeline.yaml', '--vocabulary', 'fixtures/sample-vocabulary.yaml',
                     '--log', 'fixtures/sample-log.jsonl', '--today', '2026-10-31')
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(rules(result.stdout), Counter({'unclassified-share': 1}))
        self.assertIn('6 of 15 items', result.stdout)
        folder = tempfile.mkdtemp()
        text = Path(ROOT / 'fixtures/sample-pipeline.yaml').read_text().replace(
            'accepts: [outage]\n    output_type: an incident record\n    side_effects: none\n    autonomy: manual',
            'accepts: [outage, legal-hold]\n    output_type: an incident record\n    side_effects: none\n    autonomy: suggest')
        vocab = Path(ROOT / 'fixtures/sample-vocabulary.yaml').read_text() + (
            '  - {id: legal-hold, prefLabel: legal hold, definition: A ticket from counsel asking to keep records.,'
            ' scheme: support}\n')
        text = text.replace('  account-access: access-desk\n', '  account-access: access-desk\n  legal-hold: on-call\n')
        result = run(VALIDATE, write(folder, 'p.yaml', text), '--vocabulary', write(folder, 'v.yaml', vocab),
                     '--log', 'fixtures/sample-log.jsonl', '--today', '2026-10-31', '--max-unclassified-share', '0.5',
                     '--strict')
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(rules(result.stdout), Counter({'idle-class': 1, 'unreviewed-suggest': 1}))

    def test_malformed_log_record_is_a_schema_error(self):
        folder = tempfile.mkdtemp()
        lines = Path(ROOT / 'fixtures/sample-log.jsonl').read_text().splitlines()[:2]
        record = json.loads(lines[1])
        del record['decided_by']
        record['confidence'] = 0.9
        log = write(folder, 'bad.jsonl', lines[0] + '\n' + json.dumps(record) + '\nnot json\n')
        result = run(VALIDATE, 'fixtures/sample-pipeline.yaml', '--vocabulary', 'fixtures/sample-vocabulary.yaml',
                     '--log', log)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(rules(result.stdout)['schema'], 2, result.stdout)
        self.assertIn('`decided_by` is missing', result.stdout)
        self.assertIn('`confidence` is not a resolution field', result.stdout)
        self.assertEqual(run(TO_CASES, log, '--pipeline', 'fixtures/sample-pipeline.yaml').returncode, 1)

    def test_unreadable_input_exits_2(self):
        self.assertEqual(run(VALIDATE, 'missing.yaml').returncode, 2)
        self.assertEqual(run(VALIDATE, 'templates/pipeline.yaml', '--vocabulary', 'missing.yaml').returncode, 2)
        self.assertEqual(run(REPORT, 'missing.jsonl', '--pipeline', 'fixtures/sample-pipeline.yaml').returncode, 2)

    def test_log_schema_names_the_spine_fields(self):
        schema = json.loads((ROOT / 'templates' / 'log.schema.json').read_text())
        self.assertEqual(set(schema['properties']),
                         set(vp.ENVELOPE_FIELDS + vp.CLASSIFICATION_FIELDS + vp.RESOLUTION_FIELDS))
        self.assertEqual(set(schema['required']), set(vp.ENVELOPE_FIELDS))
        branches = {b['properties']['record']['const']: set(b['required']) for b in schema['oneOf']}
        self.assertEqual(branches, {'classification': set(vp.CLASSIFICATION_REQUIRED),
                                    'resolution': set(vp.RESOLUTION_REQUIRED)})
        self.assertEqual(set(schema['definitions']['Item']['properties']), set(vp.ITEM_FIELDS))


class LogsToCasesTests(unittest.TestCase):
    def suite(self, *extra):
        result = run(TO_CASES, *SAMPLE, *extra)
        self.assertEqual(result.returncode, 0, result.stderr)
        return yaml.safe_load(result.stdout), result

    def test_sample_log_becomes_production_cases(self):
        suite, result = self.suite()
        self.assertEqual(len(Path(ROOT / 'fixtures/sample-log.jsonl').read_text().splitlines()), 30)
        cases = {c['id']: c for c in suite['cases']}
        self.assertEqual(len(cases), 10)
        self.assertIn('left out: 5 unclassified', result.stderr)
        self.assertEqual(cases['case-i-004']['expected'], 'account-access')   # corrected_label wins
        self.assertEqual(cases['case-i-004']['added_because'], 'l-008')
        self.assertEqual(cases['case-i-015']['expected'], 'billing')          # unclassified, then corrected
        self.assertEqual(cases['case-i-001']['added_because'], 'l-001')       # human cascade step
        self.assertEqual(cases['case-i-001']['input']['subject'], 'Charged twice for October')
        for case in cases.values():
            self.assertEqual(case['source'], 'production')
            self.assertEqual(case['split'], split_for(case['id'][len('case-'):], 20))
        self.assertEqual(suite['slices'], ['account-access', 'billing', 'outage'])

    def test_split_is_a_stable_hash(self):
        self.assertEqual(split_for('i-004', 20), 'holdout')
        self.assertEqual(split_for('i-001', 20), 'dev')
        self.assertEqual(split_for('i-001', 100), 'holdout')
        self.assertEqual(split_for('i-004', 0), 'dev')

    def test_human_step_is_matched_by_classifier_id_after_a_step_is_added_in_front(self):
        folder = tempfile.mkdtemp()
        text = Path(ROOT / 'fixtures/sample-pipeline.yaml').read_text().replace(
            'cascade:\n', 'cascade:\n  - {classifier_id: billing-keywords, kind: rule}\n')
        result = run(TO_CASES, 'fixtures/sample-log.jsonl', '--pipeline', write(folder, 'p.yaml', text))
        cases = {c['id']: c for c in yaml.safe_load(result.stdout)['cases']}
        self.assertEqual(cases['case-i-001']['added_because'], 'l-001')

    @unittest.skipUnless(VALIDATE_SUITE.exists(), 'evaluation-system is not installed beside this skill')
    def test_suite_passes_the_evaluation_system_validator(self):
        folder = tempfile.mkdtemp()
        out = str(Path(folder) / 'suite.yaml')
        self.assertEqual(run(TO_CASES, *SAMPLE, '--out', out).returncode, 0)
        for extra in ([], ['--vocabulary', 'fixtures/sample-vocabulary.yaml']):
            result = run(VALIDATE_SUITE, out, *extra)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class UnclassifiedReportTests(unittest.TestCase):
    def test_output_preserves_inputs_and_matches_stdout(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, later = root / 'first.jsonl', root / 'later.jsonl'
            pipeline, vocab = root / 'pipeline.yaml', root / 'vocabulary.yaml'
            records = (ROOT / 'fixtures/sample-log.jsonl').read_bytes().splitlines(keepends=True)
            first.write_bytes(b''.join(records[:2]))
            later.write_bytes(b''.join(records[2:]))
            pipeline.write_bytes((ROOT / 'fixtures/sample-pipeline.yaml').read_bytes())
            vocab.write_bytes((ROOT / 'fixtures/sample-vocabulary.yaml').read_bytes())
            args = (first, later, '--pipeline', pipeline, '--vocabulary', vocab)
            command = [sys.executable, '-B', REPORT, *args]
            screen = subprocess.run(command, capture_output=True)
            self.assertEqual(screen.returncode, 0, screen.stderr)
            out = root / 'output'
            result = run(REPORT, *args, '--out', out)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(out.read_bytes(), screen.stdout)

            hard, link = root / 'hard', root / 'link'
            os.link(later, hard)
            link.symlink_to(later)
            nested = root / 'nested'
            nested.mkdir()
            originals = {p: p.read_bytes() for p in (first, later, pipeline, vocab)}
            targets = [(p, p) for p in originals]
            targets.extend([(later, hard), (later, link), (later, nested / '..' / later.name)])
            for source, target in targets:
                with self.subTest(target=target):
                    result = run(REPORT, *args, '--out', target)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn(str(source), result.stderr)
                    self.assertEqual({p: p.read_bytes() for p in originals}, originals)

    def test_sample_log_yields_a_candidate_with_evidence_ids(self):
        result = run(REPORT, *SAMPLE, '--vocabulary', 'fixtures/sample-vocabulary.yaml')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('### 1. `data-export` (4 items, rationale tag `data-export`)', result.stdout)
        self.assertIn('Evidence: i-010 (l-019), i-011 (l-021), i-012 (l-023), i-013 (l-025)', result.stdout)
        self.assertIn('| billing | account-access | i-004 (l-008) |', result.stdout)
        self.assertIn('- i-014 (l-027): #feedback', result.stdout)
        self.assertEqual(result.stdout, run(REPORT, *SAMPLE, '--vocabulary', 'fixtures/sample-vocabulary.yaml').stdout)

    def test_min_items_and_keyword_grouping(self):
        self.assertIn('None: no rationale tag', run(REPORT, *SAMPLE, '--min-items', '5').stdout)
        folder = tempfile.mkdtemp()
        records = []
        for n, subject in enumerate(['Invoice archive missing', 'Old invoice archive', 'Archive of receipts']):
            records.append({'log_id': f'l-{n}', 'at': '2026-10-01', 'pipeline_id': 'support-triage',
                            'pipeline_version': 1, 'record': 'classification', 'item_id': f'x-{n}',
                            'item': {'id': f'x-{n}', 'source': 's', 'payload': {'subject': subject},
                                     'received_at': '2026-10-01'},
                            'label': 'unclassified', 'level': 'exact', 'confidence': None, 'rationale': 'unsure',
                            'classifier_id': 'triage-lead', 'cascade_step': 0})
        log = write(folder, 'log.jsonl', ''.join(json.dumps(r) + '\n' for r in records))
        result = run(REPORT, log, '--pipeline', 'fixtures/sample-pipeline.yaml')
        self.assertIn('`archive` (3 items, shared keyword `archive`)', result.stdout)
        self.assertIn('evidence: [l-0, l-1, l-2]', result.stdout)

    def test_candidate_matching_an_existing_concept_is_a_definition_gap(self):
        folder = tempfile.mkdtemp()
        vocab = Path(ROOT / 'fixtures/sample-vocabulary.yaml').read_text() + (
            '  - {id: data-export, prefLabel: data export, definition: Records delivered as a file., scheme: support}\n')
        result = run(REPORT, *SAMPLE, '--vocabulary', write(folder, 'v.yaml', vocab))
        self.assertIn('Matches the existing concept `data-export`', result.stdout)
        self.assertNotIn('Proposed `context-system` vocabulary change', result.stdout)


class PackagingTests(unittest.TestCase):
    def test_skill_md_is_at_most_300_lines(self):
        self.assertLessEqual(len((ROOT / 'SKILL.md').read_text().splitlines()), 300)

    def test_trigger_suite_has_10_activating_and_5_non_activating_cases(self):
        suite = yaml.safe_load((ROOT / 'evals' / 'trigger-activation.suite.yaml').read_text())
        counts = Counter(c['expected']['activates'] for c in suite['cases'])
        self.assertEqual(counts, Counter({True: 10, False: 5}))
        for case in suite['cases']:
            self.assertEqual(case['tags'], ['should-activate' if case['expected']['activates'] else 'should-not-activate'])

    @unittest.skipUnless(VALIDATE_SUITE.exists(), 'evaluation-system is not installed beside this skill')
    def test_trigger_suite_validates(self):
        result = run(VALIDATE_SUITE, 'evals/trigger-activation.suite.yaml')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
