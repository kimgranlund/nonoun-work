"""Simulated cross-account transfer proof for code-projects:transfer (T-1134, #334).

Run from the repository root: python3 -B -m unittest discover -s plugins/code-projects/tests -v

Two clones of one local bare remote stand in for the two accounts; no network call and no remote write. A synthetic
source repository has an entry file with a documented test command, a topic branch whose one commit adds a test that
exists nowhere else, a dirty source-only edit and a random private marker kept out of Git. A pickup filled from
skills/transfer/references/pickup-prompt.md carries the credential-free remote, the branch and the full SHA. A clean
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
UNMERGED = re.compile(r'^- Unmerged work.*?: (?P<remote>\S+) (?P<branch>\S+) (?P<sha>[0-9a-f]{40})\b', re.M)
TEST_LINE = re.compile(r'^Test: `(?P<cmd>[^`]+)`$', re.M)


class PickupMismatch(Exception):
    """The fetched commit is not the one the pickup names."""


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


def fill_pickup(remote, branch, sha):
    """Fill the reference template: the unmerged-work line holds the remote, branch and SHA; other brackets get stubs."""
    text = PICKUP_TEMPLATE.read_text(encoding='utf-8')
    prompt = re.search(r'```\n(Pick up .*?)```', text, re.S).group(1)
    line = re.search(r'^- Unmerged work.*$', prompt, re.M).group(0)
    head = line.split(': [', 1)[0]
    fetch = f'git clone {remote} target && cd target && git fetch origin {branch} && git checkout --detach FETCH_HEAD'
    prompt = prompt.replace(line, f'{head}: {remote} {branch} {sha} ({fetch})')
    return re.sub(r'\[[^\]\n]*\]', 'demo-item', prompt)


def check_pickup(pickup, marker):
    """The pickup a target receives: no private marker, and a remote, branch and full SHA it can act on."""
    leaks = pickup.count(marker)
    if leaks:
        raise AssertionError(f'pickup leaks the private marker ({leaks} matches)')
    found = UNMERGED.search(pickup)
    if not found:
        raise AssertionError('pickup has no unmerged-work line with remote, branch and full SHA')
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

        (src / '.private').mkdir()
        (src / '.private/notes.md').write_text(f'Private project context: {self.marker}\n', encoding='utf-8')
        with open(src / '.git/info/exclude', 'a', encoding='utf-8') as fh:
            fh.write('.private/\n')
        with open(src / 'INSTRUCTIONS.md', 'a', encoding='utf-8') as fh:
            fh.write('Source-only draft, not committed.\n')

        self.bare = root / 'remote.git'
        git(root, 'init', '--quiet', '--bare', str(self.bare), env=self.env)
        git(src, 'remote', 'add', 'origin', str(self.bare), env=self.env)
        git(src, 'push', '--quiet', 'origin', 'main', 'topic/demo', env=self.env)
        self.status = git(src, 'status', '--porcelain', '--untracked-files=all', env=self.env)
        self.refs = git(root, 'ls-remote', str(self.bare), env=self.env)
        self.root = root

        sha = '' if CONTROL == 'nosha' else self.sha
        self.pickup = fill_pickup(self.bare.as_uri(), 'topic/demo', sha)
        if CONTROL == 'leak':
            self.pickup += f'\nContext note: {self.marker}\n'

    def tearDown(self):
        self.tmp.cleanup()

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

    def test_broken_pickups_are_refused(self):
        with self.assertRaisesRegex(AssertionError, 'leaks the private marker'):
            check_pickup(self.pickup + self.marker, self.marker)
        with self.assertRaisesRegex(AssertionError, 'no unmerged-work line'):
            check_pickup(fill_pickup(self.bare.as_uri(), 'topic/demo', ''), self.marker)
        with self.assertRaisesRegex(PickupMismatch, 'no full SHA'):
            pick_up(fill_pickup(self.bare.as_uri(), 'topic/demo', ''), self.root / 'target-nosha', self.env)
        self.assertFalse(self.sentinel.exists())


if __name__ == '__main__':
    unittest.main()
