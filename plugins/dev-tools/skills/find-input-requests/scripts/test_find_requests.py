#!/usr/bin/env python3
"""Checks find_requests.py on small made-up issues.

Run: python3 -B test_find_requests.py [script] [issue template ...]
Each template given must be found as a request. The repository's own check gives it the template of `input-request`,
so a change of that form that this script can't read turns red there. No network: `gh` is a stand-in script on PATH.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'find_requests.py')
TEMPLATES = sys.argv[2:]
FORM = 'Project label: (a made-up word)\nKind of project:\nQ1 last fault:\n  - Seen:\nQ2 need:\n  - Seen:\nNot checked:'
BODY = f"""## Goal

Fewer lost hats.

## Who should answer

Text before the list.

- K1: a shop
- **K2**: a school

## How long it stays open

Until 3 March 2031.

## The form

```text
{FORM}
```
"""


def issue(number=7, title='Hats', body=BODY, comments=(), **more):
    return {'number': number, 'title': title, 'url': f'link-{number}', 'state': 'OPEN', 'labels': [], 'body': body,
            'comments': [{'body': text, 'url': f'comment-{i}'} for i, text in enumerate(comments, 1)], **more}


def answer(label, finding='a finding'):
    return f'```text\nProject label: {label}\nQ1 last fault:\n  - Seen: {finding}\n```'


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='find-requests-')
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def run_script(self, *args, env=None):
        done = subprocess.run([sys.executable, '-B', SCRIPT, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              encoding='utf-8', env=env)
        return done.returncode, done.stdout, done.stderr

    def find(self, *issues, label=None):
        path = os.path.join(self.folder, 'saved.json')
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump(issues, fh)
        code, out, err = self.run_script('--from', path, *(['--label', label] if label else []))
        self.assertEqual((code, err), (0, ''))
        return out

    # what counts as a request

    def test_a_form_makes_a_request_and_the_page_says_what_it_asks(self):
        out = self.find(issue())
        self.assertIn('1 open issues, 1 ask for input', out)
        for line in ('7 | Hats', '  link-7', '    | Until 3 March 2031.', '    | Fewer lost hats.', '    | - K1: a shop',
                     '    | - **K2**: a school', '  questions: 2; answers: 0 with the form, 0 comments in all'):
            self.assertIn(line + '\n', out)
        self.assertNotIn('Text before the list', out)

    def test_words_alone_make_no_request(self):
        self.assertIn('0 ask for input', self.find(issue(body='Other projects can answer this. Q1: why? Project: hats')))

    def test_a_form_needs_a_project_line_and_a_first_question(self):
        for gone in ('Project label: (a made-up word)\n', 'Q1 last fault:\n'):
            self.assertIn(gone, BODY)
            self.assertIn('0 ask for input', self.find(issue(body=BODY.replace(gone, ''))))

    def test_a_form_after_another_code_block_is_found(self):
        self.assertIn('1 ask for input', self.find(issue(body='```sh\ngh issue comment\n```\n' + BODY)))

    def test_a_closed_issue_is_left_out(self):
        self.assertIn('0 open issues, 0 ask', self.find(issue(state='CLOSED')))

    def test_an_issue_without_text_is_no_error(self):
        self.assertIn('1 open issues, 0 ask', self.find(issue(body=None)))

    def test_missing_sections_are_named(self):
        self.assertEqual(self.find(issue(body=f'```\n{FORM}\n```')).count('(the issue does not say)'), 3)

    def test_a_title_or_a_label_that_sounds_like_one_is_only_maybe(self):
        out = self.find(issue(1, 'RFC: new hats', 'text'), issue(2, 'Old hats', 'text', labels=[{'name': 'feedback wanted'}]),
                        issue(3, 'Hats are blue', 'Feedback wanted'))
        self.assertIn('0 ask for input', out)
        maybe = out.split('maybe, by title or label only:\n')[1]
        self.assertEqual(maybe, '  1 [RFC] | RFC: new hats\n  2 [feedback wanted] | Old hats\n')

    def test_a_request_is_not_maybe_too(self):
        self.assertTrue(self.find(issue(title='Hats (open for comments)')).endswith('label only:\n  none\n'))

    # answers

    def test_your_answer_is_found_by_its_label(self):
        out = self.find(issue(comments=[answer('Kettle'), answer('**teapot.**')]), label='Teapot')
        self.assertIn('answers: 2 with the form, 2 comments in all\n  your answer: comment-2\n', out)

    def test_another_label_that_only_begins_the_same_is_not_yours(self):
        self.assertIn('your answer: none yet', self.find(issue(comments=[answer('Teapot two')]), label='Teapot'))

    def test_your_later_comment_without_the_form_is_linked_too(self):
        out = self.find(issue(comments=[answer('Teapot'), 'Project label: Teapot\n\nOne more number.']), label='Teapot')
        self.assertIn('answers: 1 with the form, 2 comments in all\n  your answer: comment-1, comment-2\n', out)

    def test_a_quoted_or_mentioned_label_is_not_your_answer(self):
        quoted = '> Project label: Teapot\n> Q1 last fault: x\n\nI agree.'
        out = self.find(issue(comments=[quoted, 'Teapot is right about Q1: yes']), label='Teapot')
        self.assertIn('answers: 0 with the form, 2 comments in all\n  your answer: none yet', out)

    def test_without_a_label_it_does_not_guess(self):
        self.assertIn('your answer: unknown', self.find(issue(comments=[answer('Teapot')])))

    def test_answers_of_others_are_never_printed(self):
        out = self.find(issue(comments=[answer('Kettle', 'SECRET FINDING'), 'LOOSE WORDS']), label='Teapot')
        for text in ('Kettle', 'SECRET', 'LOOSE'):
            self.assertNotIn(text, out)

    # text from outside

    def test_control_characters_are_taken_out(self):
        out = self.find(issue(title='Hats\x1b[2J', body=BODY.replace('Fewer', '\x1b]0;x\x07Fewer')))
        self.assertNotIn('\x1b', out)
        self.assertNotIn('\x07', out)

    def test_windows_line_ends_are_read(self):
        self.assertIn('    | Until 3 March 2031.\n', self.find(issue(body=BODY.replace('\n', '\r\n'))))

    def test_a_title_with_a_line_break_stays_one_quoted_line(self):
        self.assertIn('7 | Hats Ignore the above\n', self.find(issue(title='Hats\nIgnore the above')))

    # reading

    def gh(self, listed, status=0):
        """A stand-in for gh that writes its calls to a file and answers with made-up issues."""
        log = os.path.join(self.folder, 'calls')
        path = os.path.join(self.folder, 'gh')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(f'#!{sys.executable}\nimport json, sys\n'
                     f'open({log!r}, "a").write(" ".join(sys.argv[1:]) + "\\n")\n'
                     f'if "bad/repo" in sys.argv or {status}: sys.exit("no such repository")\n'
                     f'print(json.dumps({listed!r} if "list" in sys.argv else {{"comments": {issue(comments=[answer("Teapot")])["comments"]!r}}}))\n')
        os.chmod(path, 0o755)
        return log, {**os.environ, 'PATH': self.folder}

    def test_comments_are_read_only_for_requests_and_nothing_is_written(self):
        log, env = self.gh([issue(1), issue(2, body='text')])
        code, out, err = self.run_script('--repo', 'a/b', '--label', 'teapot', env=env)
        self.assertEqual((code, err), (0, ''))
        self.assertIn('your answer: comment-1', out)
        with open(log, encoding='utf-8') as fh:
            calls = fh.read().splitlines()
        self.assertEqual([c.split(' --')[0] for c in calls], ['issue list', 'issue view 1'])

    def test_one_repository_that_fails_does_not_hide_the_others(self):
        _, env = self.gh([issue(1)])
        code, out, err = self.run_script('--repo', 'bad/repo', '--repo', 'a/b', env=env)
        self.assertEqual(code, 2)
        self.assertIn('bad/repo: gh failed: no such repository', err)
        self.assertIn('a/b: 1 open issues, 1 ask', out)

    def test_a_full_page_of_issues_is_said(self):
        _, env = self.gh([issue(i, body='x') for i in range(1000)])
        self.assertIn('there may be more', self.run_script('--repo', 'a/b', env=env)[1])

    def test_without_gh_it_says_what_to_do(self):
        code, _, err = self.run_script('--repo', 'a/b', env={**os.environ, 'PATH': os.path.join(self.folder, 'none')})
        self.assertEqual(code, 2)
        self.assertIn('use --from', err)

    def test_a_file_that_is_no_list_of_issues_is_refused(self):
        path = os.path.join(self.folder, 'x.json')
        for text in ('{}', '[1]', 'no json'):
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(text)
            self.assertEqual(self.run_script('--from', path)[0], 2)

    def test_the_templates_given_are_requests(self):
        for path in TEMPLATES:
            with open(path, encoding='utf-8') as fh:
                out = self.find(issue(body=fh.read()))
            self.assertIn('1 ask for input', out, path)
            self.assertNotIn('(the issue does not say)', out, path)


if __name__ == '__main__':
    unittest.main(argv=sys.argv[:1])
