"""Simulated cross-account transfer proof for code-projects:transfer (T-1134, #334).

Run from the repository root: python3 -B -m unittest discover -s plugins/code-projects/tests -v

Two clones of one local bare remote stand in for the two accounts; no network call and no remote write. A synthetic
source repository has an entry file with a documented test command, a topic branch whose one commit adds a test that
exists nowhere else, a dirty source-only edit and a random private marker kept out of Git. A pickup filled from
skills/transfer/references/pickup-prompt.md, its placeholders substituted in place, carries the credential-free remote,
the branch, the full SHA and the guarded fetch, SHA check and checkout chain the reference shows (the tests read the
chain from it, so removing the comparison from the reference fails the suite); a template that lost one of those
placeholders fails the proof even though the fixture knows the values (#348). The generated checkout steps chain with
&& so a SHA mismatch stops before checkout; they run in clean Bash with the remote and SHA as positional arguments, and
a copy with the comparison stripped (or the old `|| stop; checkout` form) fails the proof (#352). A second branch,
`feature/price$USD`, sits at a different commit: the chain copied from each rendered pickup (values single-quoted, as
the reference says) checks out each branch's own commit, the raw name lets Bash expand $USD and fails, and a template
whose fetch names a fixed branch fails the second branch even though the metadata names it correctly (#359). A clean
target clone given a different full SHA stops on the mismatch before any test runs; given the right pickup it fetches,
matches FETCH_HEAD to the SHA and runs the documented test to exit 0. The marker has zero matches in every pushed object
and in the pickup, and the source's git status is unchanged. What stays unverified live is listed in targets.md.

Negative control: CODE_PROJECTS_TRANSFER_CONTROL=leak (the pickup carries the marker) or =nosha (the pickup omits the
SHA) breaks the pickup, and test_correct_pickup_runs_the_documented_test then fails.
"""
import os
import re
import secrets
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PICKUP_TEMPLATE = HERE.parent / 'skills/transfer/references/pickup-prompt.md'
CONTROL = os.environ.get('CODE_PROJECTS_TRANSFER_CONTROL', '')
# A second branch whose name holds a literal dollar sign: unquoted in the chain, Bash expands $USD (#359).
PRICE_BRANCH = 'feature/price$USD'
UNMERGED = re.compile(r'^- Unmerged work.*?: (?P<remote>\S+) (?P<branch>\S+) (?P<sha>[0-9a-f]{40})\b', re.M)
TEST_LINE = re.compile(r'^Test: `(?P<cmd>[^`]+)`$', re.M)
UNMERGED_FIELDS = ('[credential-free remote]', '[branch]', '[commit SHA]')
CHAIN = re.compile(r'\((git clone --quiet --no-checkout .*?)\)(?=\. )')
STEP_ORDER = ('git fetch origin', 'git rev-parse FETCH_HEAD', 'git checkout --detach FETCH_HEAD')
SHA_GATE = 'test "$(git rev-parse FETCH_HEAD)" = {sha} && git checkout --detach FETCH_HEAD'
# The pre-#352 sequence: `stop` is no command, so checkout ran after a mismatch. Kept as a control.
LEGACY_STEPS = ('git clone {remote} target; cd target; git fetch origin {branch}; '
                'test "$(git rev-parse FETCH_HEAD)" = {sha} || stop; git checkout --detach FETCH_HEAD')


class PickupMismatch(Exception):
    """The fetched commit is not the one the pickup names."""


class TemplateFieldMissing(Exception):
    """The pickup template lost a placeholder the transfer needs."""


def git(cwd, *args, env=None):
    out = subprocess.run(['git', *args], cwd=cwd, env=env, capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(f'git {" ".join(args)}: {out.stderr.strip()}')
    return out.stdout


def git_env(home):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(HOME=str(home), GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0',
               GIT_AUTHOR_NAME='Fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
               GIT_COMMITTER_NAME='Fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid')
    return env


def template_chain(template=None):
    """The guarded chain as the reference shows it, placeholders unfilled; the reference is the one source."""
    text = PICKUP_TEMPLATE.read_text(encoding='utf-8') if template is None else template
    unmerged = re.search(r'^- Unmerged work.*$', text, re.M)
    found = CHAIN.search(unmerged.group(0)) if unmerged else None
    if not found:
        raise TemplateFieldMissing('pickup template unmerged-work line lacks the guarded checkout chain')
    return found.group(1)


def checkout_steps(remote, branch, sha, template=None):
    """The fetch and checkout steps a pickup carries, read from the reference; each argument is a shell word
    (quoted value or "$1")."""
    steps = template_chain(template)
    for field, value in (('[credential-free remote]', remote), ('[branch]', branch), ('[commit SHA]', sha)):
        steps = steps.replace(field, value)
    return steps


def strip_sha_check(steps):
    """Negative control: drop the comparison, keep all three step markers."""
    stripped = re.sub(r'test "\$\(git rev-parse FETCH_HEAD\)" = \S+ && ', 'git rev-parse FETCH_HEAD && ', steps)
    assert stripped != steps and all(step in stripped for step in STEP_ORDER), stripped
    return stripped


def fill_pickup(remote, branch, sha, template=None):
    """Fill the reference template in place: each transfer placeholder must be present and gets its value; other
    brackets get stubs. A template that lost a transfer field raises TemplateFieldMissing, whatever the caller knows."""
    text = PICKUP_TEMPLATE.read_text(encoding='utf-8') if template is None else template
    prompt = re.search(r'```\n(Pick up .*?)```', text, re.S).group(1)
    steps = checkout_steps(shlex.quote(remote), shlex.quote(branch), shlex.quote(sha), template=text)
    prompt = prompt.replace(f'({template_chain(text)})', f'({steps})')
    values = {'[credential-free remote]': remote, '[branch]': branch, '[commit SHA]': sha,
              '[clean checkout and commit]': f'a clean clone of {remote} at {sha or "the commit below"}'}
    unmerged = re.search(r'^- Unmerged work.*$', prompt, re.M)
    for field in UNMERGED_FIELDS:
        if not unmerged or field not in unmerged.group(0):
            raise TemplateFieldMissing(f'pickup template unmerged-work line lacks {field}')
    for field, value in values.items():
        if field not in text:
            raise TemplateFieldMissing(f'pickup template lacks {field}')
        prompt = prompt.replace(field, value)
    return re.sub(r'\[[^\]\n]*\]', 'demo-item', prompt)


def check_pickup(pickup, marker):
    """The pickup a target receives: no private marker, and a remote, branch and full SHA it can act on."""
    leaks = pickup.count(marker)
    if leaks:
        raise AssertionError(f'pickup leaks the private marker ({leaks} matches)')
    found = UNMERGED.search(pickup)
    if not found:
        raise AssertionError('pickup has no unmerged-work line with remote, branch and full SHA')
    line = pickup[found.start():pickup.index('\n', found.start())]
    at = [line.find(step) for step in STEP_ORDER]
    if -1 in at or at != sorted(at):
        raise AssertionError('pickup steps are not fetch, then SHA check, then checkout')
    if not any(SHA_GATE.format(sha=word) in line for word in (found['sha'], f"'{found['sha']}'")):
        raise AssertionError('pickup checkout is not gated on the pickup SHA')
    return found['remote'], found['branch'], found['sha']


def pick_up(pickup, target, env):
    """Target side: clean clone, fetch the named branch, refuse a wrong commit, then run the documented test."""
    found = UNMERGED.search(pickup)
    if not found:
        raise PickupMismatch('no full SHA in the pickup')
    remote, branch, sha = found['remote'], found['branch'], found['sha']
    git(target.parent, 'clone', '--quiet', remote, target.name, env=env)
    git(target, 'fetch', '--quiet', 'origin', branch, env=env)
    fetched = git(target, 'rev-parse', 'FETCH_HEAD', env=env).strip()
    if fetched != sha:
        raise PickupMismatch(f'FETCH_HEAD {fetched} is not the pickup SHA {sha}')
    git(target, 'checkout', '--quiet', '--detach', 'FETCH_HEAD', env=env)
    head = git(target, 'rev-parse', 'HEAD', env=env).strip()
    cmd = TEST_LINE.search((target / 'AGENTS.md').read_text(encoding='utf-8'))['cmd']
    run = subprocess.run(shlex.split(cmd), cwd=target, env=env, capture_output=True, text=True)
    return head, run


class TransferProof(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.env = git_env(root)
        self.sentinel = root / 'tests-ran'
        self.env['TRANSFER_SENTINEL'] = str(self.sentinel)
        self.marker = 'private-' + secrets.token_hex(16)

        src = self.src = root / 'source'
        (src / 'tests').mkdir(parents=True)
        (src / 'AGENTS.md').write_text('# Demo project\n\nRead INSTRUCTIONS.md before any change.\n\n'
                                       'Test: `python3 -B -m unittest discover -s tests -v`\n', encoding='utf-8')
        (src / 'INSTRUCTIONS.md').write_text('# Instructions\n\nOne lane per task; a separate session reviews.\n',
                                             encoding='utf-8')
        (src / 'tests/test_base.py').write_text(
            'import os, pathlib, unittest\n\n\nclass Base(unittest.TestCase):\n'
            '    def test_base(self):\n'
            '        pathlib.Path(os.environ["TRANSFER_SENTINEL"]).touch()\n', encoding='utf-8')
        git(src, 'init', '--quiet', '-b', 'main', env=self.env)
        git(src, 'add', '-A', env=self.env)
        git(src, 'commit', '--quiet', '-m', 'base', env=self.env)
        self.base_sha = git(src, 'rev-parse', 'HEAD', env=self.env).strip()

        git(src, 'switch', '--quiet', '-c', 'topic/demo', env=self.env)
        (src / 'tests/test_topic.py').write_text(
            'import unittest\n\n\nclass Topic(unittest.TestCase):\n'
            '    def test_topic_commit_only(self):\n        self.assertEqual(2 + 2, 4)\n', encoding='utf-8')
        git(src, 'add', '-A', env=self.env)
        git(src, 'commit', '--quiet', '-m', 'topic: add the commit-unique test', env=self.env)
        self.sha = git(src, 'rev-parse', 'HEAD', env=self.env).strip()

        git(src, 'switch', '--quiet', '-c', PRICE_BRANCH, 'main', env=self.env)
        (src / 'tests/test_price.py').write_text(
            'import unittest\n\n\nclass Price(unittest.TestCase):\n'
            '    def test_price_commit_only(self):\n        self.assertEqual(3 * 3, 9)\n', encoding='utf-8')
        git(src, 'add', '-A', env=self.env)
        git(src, 'commit', '--quiet', '-m', 'price: add the second branch test', env=self.env)
        self.price_sha = git(src, 'rev-parse', 'HEAD', env=self.env).strip()
        git(src, 'switch', '--quiet', 'topic/demo', env=self.env)

        (src / '.private').mkdir()
        (src / '.private/notes.md').write_text(f'Private project context: {self.marker}\n', encoding='utf-8')
        with open(src / '.git/info/exclude', 'a', encoding='utf-8') as fh:
            fh.write('.private/\n')
        with open(src / 'INSTRUCTIONS.md', 'a', encoding='utf-8') as fh:
            fh.write('Source-only draft, not committed.\n')

        self.bare = root / 'remote.git'
        git(root, 'init', '--quiet', '--bare', str(self.bare), env=self.env)
        git(src, 'remote', 'add', 'origin', str(self.bare), env=self.env)
        git(src, 'push', '--quiet', 'origin', 'main', 'topic/demo', PRICE_BRANCH, env=self.env)
        self.status = git(src, 'status', '--porcelain', '--untracked-files=all', env=self.env)
        self.refs = git(root, 'ls-remote', str(self.bare), env=self.env)
        self.root = root

        sha = '' if CONTROL == 'nosha' else self.sha
        self.pickup = fill_pickup(self.bare.as_uri(), 'topic/demo', sha)
        if CONTROL == 'leak':
            self.pickup += f'\nContext note: {self.marker}\n'

    def tearDown(self):
        self.tmp.cleanup()

    def run_steps(self, steps, sha, name):
        """Run only the fixture's generated steps in clean Bash, isolated Git config and a fresh directory, with the
        local remote and SHA as $1 and $2; run the target's documented test only if the steps exit 0."""
        work = self.root / name
        work.mkdir()
        env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'HOME': str(self.root), 'LC_ALL': 'C',
               'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_TERMINAL_PROMPT': '0'}
        run = subprocess.run(['bash', '--noprofile', '--norc', '-c', steps, 'bash', self.bare.as_uri(), sha],
                             cwd=work, env=env, capture_output=True, text=True)
        target = work / 'target'
        head = subprocess.run(['git', 'rev-parse', '-q', '--verify', 'HEAD'], cwd=target, env=self.env,
                              capture_output=True, text=True).stdout.strip() if (target / '.git').exists() else None
        if run.returncode == 0:
            cmd = TEST_LINE.search((target / 'AGENTS.md').read_text(encoding='utf-8'))['cmd']
            subprocess.run(shlex.split(cmd), cwd=target, env=self.env, capture_output=True, text=True)
        return run, target, head

    def assert_mismatch_stops(self, steps, name):
        run, target, head = self.run_steps(steps, self.base_sha, name)
        self.assertNotEqual(run.returncode, 0, 'a SHA mismatch did not stop the steps')
        self.assertNotEqual(head, self.sha, 'the mismatched topic commit was checked out')
        self.assertFalse((target / 'tests/test_topic.py').exists(), 'the topic file was checked out')
        self.assertFalse(self.sentinel.exists(), 'a test ran after a SHA mismatch')

    def assert_source_and_remote_unchanged(self):
        self.assertEqual(git(self.src, 'status', '--porcelain', '--untracked-files=all', env=self.env), self.status)
        self.assertEqual(git(self.root, 'ls-remote', str(self.bare), env=self.env), self.refs)

    def test_fixture_baseline(self):
        self.assertEqual(git(self.src, 'rev-parse', 'HEAD', env=self.env).strip(), self.sha)
        self.assertIn(f'{self.sha}\trefs/heads/topic/demo', self.refs)
        self.assertEqual((self.src / '.private/notes.md').read_text(encoding='utf-8').count(self.marker), 1)
        self.assertIn(' M INSTRUCTIONS.md', self.status)
        self.assertNotIn('.private', self.status)

    def test_marker_absent_from_pushed_history(self):
        objects = subprocess.run(['git', 'cat-file', '--batch-all-objects', '--batch'], cwd=self.bare, env=self.env,
                                 capture_output=True, check=True).stdout
        self.assertGreater(len(objects), 0)
        self.assertEqual(objects.count(self.marker.encode()), 0)
        self.assertEqual(git(self.bare, 'log', '--all', '-p', env=self.env).count(self.marker), 0)

    def test_wrong_sha_stops_before_any_test(self):
        pickup = fill_pickup(self.bare.as_uri(), 'topic/demo', self.base_sha)
        self.assertNotEqual(self.base_sha, self.sha)
        with self.assertRaisesRegex(PickupMismatch, f'FETCH_HEAD {self.sha} is not the pickup SHA {self.base_sha}'):
            pick_up(pickup, self.root / 'target-wrong', self.env)
        self.assertFalse(self.sentinel.exists(), 'a test ran before the SHA check')
        self.assert_source_and_remote_unchanged()

    def test_correct_pickup_runs_the_documented_test(self):
        remote, branch, sha = check_pickup(self.pickup, self.marker)
        self.assertEqual((remote, branch, sha), (self.bare.as_uri(), 'topic/demo', self.sha))
        head, run = pick_up(self.pickup, self.root / 'target', self.env)
        self.assertEqual(head, self.sha)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('test_topic_commit_only', run.stderr)
        self.assertIn('Ran 2 tests', run.stderr)
        self.assertTrue(self.sentinel.exists())
        self.assert_source_and_remote_unchanged()

    def test_generated_steps_are_in_the_pickup(self):
        steps = checkout_steps(shlex.quote(self.bare.as_uri()), 'topic/demo', self.sha)
        self.assertIn(f'({steps})', fill_pickup(self.bare.as_uri(), 'topic/demo', self.sha))

    def test_generated_steps_check_out_the_exact_commit(self):
        run, target, head = self.run_steps(checkout_steps('"$1"', 'topic/demo', '"$2"'), self.sha, 'run-match')
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(head, self.sha)
        detached = subprocess.run(['git', 'symbolic-ref', '-q', 'HEAD'], cwd=target, env=self.env)
        self.assertEqual(detached.returncode, 1, 'HEAD is not detached')
        self.assertTrue((target / 'tests/test_topic.py').exists())
        self.assertTrue(self.sentinel.exists())
        self.assert_source_and_remote_unchanged()

    def test_generated_steps_stop_on_a_mismatch(self):
        self.assert_mismatch_stops(checkout_steps('"$1"', 'topic/demo', '"$2"'), 'run-mismatch')
        self.assert_source_and_remote_unchanged()

    def test_mismatch_check_catches_unguarded_checkout(self):
        for name, steps in (('run-legacy', LEGACY_STEPS.format(remote='"$1"', branch='topic/demo', sha='"$2"')),
                            ('run-stripped', strip_sha_check(checkout_steps('"$1"', 'topic/demo', '"$2"')))):
            with self.subTest(name), self.assertRaises(AssertionError):
                self.assert_mismatch_stops(steps, name)
            self.sentinel.unlink(missing_ok=True)
        self.assert_source_and_remote_unchanged()

    def test_stripped_comparison_fails_the_pickup_check(self):
        pickup = fill_pickup(self.bare.as_uri(), 'topic/demo', self.sha)
        stripped = strip_sha_check(pickup)
        with self.assertRaisesRegex(AssertionError, 'not gated on the pickup SHA'):
            check_pickup(stripped, self.marker)
        legacy = pickup.replace(checkout_steps(shlex.quote(self.bare.as_uri()), 'topic/demo', self.sha),
                                LEGACY_STEPS.format(remote=self.bare.as_uri(), branch='topic/demo', sha=self.sha))
        self.assertNotEqual(legacy, pickup)
        with self.assertRaisesRegex(AssertionError, 'not gated on the pickup SHA'):
            check_pickup(legacy, self.marker)

    def test_broken_pickups_are_refused(self):
        with self.assertRaisesRegex(AssertionError, 'leaks the private marker'):
            check_pickup(self.pickup + self.marker, self.marker)
        with self.assertRaisesRegex(AssertionError, 'no unmerged-work line'):
            check_pickup(fill_pickup(self.bare.as_uri(), 'topic/demo', ''), self.marker)
        with self.assertRaisesRegex(PickupMismatch, 'no full SHA'):
            pick_up(fill_pickup(self.bare.as_uri(), 'topic/demo', ''), self.root / 'target-nosha', self.env)
        self.assertFalse(self.sentinel.exists())

    def test_reference_without_the_comparison_fails(self):
        template = PICKUP_TEMPLATE.read_text(encoding='utf-8')
        stripped = template.replace('test "$(git rev-parse FETCH_HEAD)" = [commit SHA] && ', '')
        self.assertNotEqual(stripped, template)
        pickup = fill_pickup(self.bare.as_uri(), 'topic/demo', self.sha, template=stripped)
        with self.assertRaisesRegex(AssertionError, 'not fetch, then SHA check, then checkout'):
            check_pickup(pickup, self.marker)
        with self.assertRaisesRegex(TemplateFieldMissing, 'lacks the guarded checkout chain'):
            fill_pickup(self.bare.as_uri(), 'topic/demo', self.sha, template=template.replace('git clone --quiet', 'git clone'))
        self.assertIn('stop and report', template)

    def test_template_missing_sha_field_fails(self):
        template = PICKUP_TEMPLATE.read_text(encoding='utf-8')
        self.assertIn(' [commit SHA]', template)
        for broken in (template.replace(' [commit SHA]', ''), template.replace('[commit SHA]', '[commit]')):
            with self.assertRaisesRegex(TemplateFieldMissing, re.escape('unmerged-work line lacks [commit SHA]')):
                fill_pickup(self.bare.as_uri(), 'topic/demo', self.sha, template=broken)
        self.assertEqual(fill_pickup(self.bare.as_uri(), 'topic/demo', self.sha, template=template),
                         fill_pickup(self.bare.as_uri(), 'topic/demo', self.sha))

    def test_quoted_and_bare_sha_both_pass_the_pickup_check(self):
        url, branch = self.bare.as_uri(), PRICE_BRANCH
        bare = fill_pickup(url, branch, self.price_sha)
        quoted_steps = checkout_steps(f"'{url}'", f"'{branch}'", f"'{self.price_sha}'")
        quoted = bare.replace(template_chain(bare), quoted_steps)
        self.assertNotEqual(quoted, bare)
        self.assertIn(f"= '{self.price_sha}' &&", quoted)
        self.assertIn(f'= {self.price_sha} &&', bare)
        self.assert_branch_checkout(quoted_steps, self.price_sha, 'tests/test_price.py', 'run-quoted-sha')
        for pickup in (bare, quoted):
            self.assertEqual(check_pickup(pickup, self.marker), (url, branch, self.price_sha))
        mismatch = bare.replace(template_chain(bare), checkout_steps(f"'{url}'", f"'{branch}'", f"'{self.sha}'"))
        with self.assertRaisesRegex(AssertionError, 'not gated on the pickup SHA'):
            check_pickup(mismatch, self.marker)
        self.assert_source_and_remote_unchanged()

    def test_rendered_pickup_orders_fetch_check_checkout(self):
        pickup = fill_pickup(self.bare.as_uri(), 'topic/demo', self.sha)
        self.assertNotIn('[', pickup.split('\n- Merged since', 1)[0].split('Start check:', 1)[1])
        self.assertIn(f'a clean clone of {self.bare.as_uri()} at {self.sha}', pickup)
        check_pickup(pickup, self.marker)
        swapped = pickup.replace('git checkout --detach FETCH_HEAD', 'CHECKOUT').replace(
            'git fetch origin', 'git checkout --detach FETCH_HEAD && git fetch origin').replace(
            ' && CHECKOUT', '')
        self.assertNotEqual(swapped, pickup)
        self.assertTrue(all(step in swapped for step in STEP_ORDER))
        with self.assertRaisesRegex(AssertionError, 'not fetch, then SHA check, then checkout'):
            check_pickup(swapped, self.marker)


    def assert_branch_checkout(self, steps, sha, wanted, name):
        """The steps check out exactly `sha`, detached, with the branch's own test file and not the other's."""
        self.sentinel.unlink(missing_ok=True)
        run, target, head = self.run_steps(steps, sha, name)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(head, sha)
        detached = subprocess.run(['git', 'symbolic-ref', '-q', 'HEAD'], cwd=target, env=self.env)
        self.assertEqual(detached.returncode, 1, 'HEAD is not detached')
        for test_file in ('tests/test_topic.py', 'tests/test_price.py'):
            self.assertEqual((target / test_file).exists(), test_file == wanted, test_file)
        self.assertTrue(self.sentinel.exists())

    def branches(self):
        return (('topic/demo', self.sha, 'tests/test_topic.py'), (PRICE_BRANCH, self.price_sha, 'tests/test_price.py'))

    def test_published_chain_checks_out_each_branch(self):
        self.assertNotEqual(self.price_sha, self.sha)
        self.assertIn(f'{self.price_sha}\trefs/heads/{PRICE_BRANCH}', self.refs)
        for i, (branch, sha, wanted) in enumerate(self.branches()):
            with self.subTest(branch):
                pickup = fill_pickup(self.bare.as_uri(), branch, sha)
                self.assertEqual(check_pickup(pickup, self.marker), (self.bare.as_uri(), branch, sha))
                self.assertIn(f'git fetch origin {shlex.quote(branch)} &&', pickup)
                self.assert_branch_checkout(template_chain(pickup), sha, wanted, f'run-branch-{i}')
        self.assert_source_and_remote_unchanged()

    def test_raw_dollar_branch_is_expanded(self):
        raw = checkout_steps('"$1"', PRICE_BRANCH, '"$2"')
        run, target, head = self.run_steps(raw, self.price_sha, 'run-raw')
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("couldn't find remote ref feature/price", run.stderr)
        self.assertNotIn(PRICE_BRANCH, run.stderr)
        self.assertNotEqual(head, self.price_sha)
        self.assertFalse((target / 'tests/test_price.py').exists())
        self.assert_branch_checkout(checkout_steps('"$1"', shlex.quote(PRICE_BRANCH), '"$2"'), self.price_sha,
                                    'tests/test_price.py', 'run-quoted')
        self.assert_source_and_remote_unchanged()

    def test_fixed_fetch_argument_fails_the_second_branch(self):
        template = PICKUP_TEMPLATE.read_text(encoding='utf-8')
        fixed = template.replace('git fetch origin [branch]', 'git fetch origin topic/demo')
        self.assertNotEqual(fixed, template)
        (topic, topic_sha, topic_file), (price, price_sha, price_file) = self.branches()
        self.assert_branch_checkout(template_chain(fill_pickup(self.bare.as_uri(), topic, topic_sha, template=fixed)),
                                    topic_sha, topic_file, 'run-fixed-topic')
        pickup = fill_pickup(self.bare.as_uri(), price, price_sha, template=fixed)
        self.assertEqual(check_pickup(pickup, self.marker), (self.bare.as_uri(), price, price_sha))
        with self.assertRaises(AssertionError):
            self.assert_branch_checkout(template_chain(pickup), price_sha, price_file, 'run-fixed-price')
        self.assertFalse((self.root / 'run-fixed-price/target/tests/test_price.py').exists())
        self.assert_source_and_remote_unchanged()

    def test_second_branch_mismatch_stops(self):
        pickup = fill_pickup(self.bare.as_uri(), PRICE_BRANCH, self.sha)
        run, target, head = self.run_steps(template_chain(pickup), self.sha, 'run-price-mismatch')
        self.assertNotEqual(run.returncode, 0, 'a SHA mismatch did not stop the steps')
        self.assertNotEqual(head, self.price_sha)
        self.assertFalse((target / 'tests/test_price.py').exists(), 'the price file was checked out')
        self.assertFalse(self.sentinel.exists(), 'a test ran after a SHA mismatch')
        self.assert_source_and_remote_unchanged()


if __name__ == '__main__':
    unittest.main()
