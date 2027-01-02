"""Follow the scoped decision check from the three skill texts without a host."""
import re
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]


def skill(name):
    return (SKILLS / name / 'SKILL.md').read_text(encoding='utf-8')


class Shop(unittest.TestCase):
    def test_before_work(self):
        chain = skill('chain')
        self.assertIn('/sdlc:ask <task dir>', chain.split('## 1. Brief')[1].split('## 2.')[0])
        self.assertIn('/sdlc:ask <task dir>', skill('agent').split('Workflow:')[1].split('\n2.')[0])
        self.assertIn('## Answers', chain.split('## 7. Close out')[1])

    def test_decision(self):
        ask = skill('ask')
        command = re.search(r'`(python3 [^`]+/task_paths.py [^`]+ waits)`', ask)[1]
        scope = re.search(r'`(--scope <task dir>)`', ask)[1]
        answer = re.search(r'^- answer: .*$', ask, re.M)[0]
        with tempfile.TemporaryDirectory() as shop:
            def waits(task=None):
                args = shlex.split(command)
                args[1] = args[1].replace('${CLAUDE_PLUGIN_ROOT}', str(SKILLS.parent))
                if task:
                    args += shlex.split(scope.replace('<task dir>', '.sdlc/' + task))
                return subprocess.check_output(args, cwd=shop, text=True)

            def ticket(name, question):
                path = Path(shop, '.sdlc', name, 'handoff.md')
                path.parent.mkdir(parents=True)
                path.write_text('## Goal\nLabel the price\n' + question + '\n', encoding='utf-8')
                return path

            price = ticket('price', '- waits for you: Which currency?')
            ticket('box', '- waits for others: Pat: Box size?\n  - look again: 2027-02-01')
            self.assertEqual(waits('price').count('Which currency?'), 1)
            self.assertNotIn('Box size?', waits('price'))
            self.assertIn('## Waits for you: 0', waits('box'))
            reply = (answer.replace('YYYY-MM-DD', '2027-01-01')
                     .replace('<the question as the list prints it>', 'Which currency?')
                     .replace("<the person's words>", 'USD').removesuffix(', for <version>'))
            with price.open('a', encoding='utf-8') as file:
                file.write('\n## Answers\n\n' + reply + '\n')
            self.assertNotIn('Which currency?', waits('price'))
            remaining = waits()
            self.assertIn('## Waits for you: 0', remaining)
            self.assertIn('## Waits for others: 1', remaining)
            self.assertIn('Pat: Box size?', remaining)
            self.assertIn('look again: 2027-02-01', remaining)

            self.assertIn('only the hash after ` at `', ask)
            item = Path(shop, 'checkout.txt')
            item.write_text('first', encoding='utf-8')
            review = ticket('review', '- waits for you: Approve checkout?\n  - version of: checkout.txt')
            version = re.search(r'checkout.txt at ([0-9a-f]{40})', waits('review'))[1]
            approval = (answer.replace('YYYY-MM-DD', '2027-01-01')
                        .replace('<the question as the list prints it>', 'Approve checkout?')
                        .replace("<the person's words>", 'yes').replace('<version>', version))
            with review.open('a', encoding='utf-8') as file:
                file.write('\n## Answers\n\n' + approval + '\n')
            self.assertIn('## Waits for you: 0', waits('review'))
            item.write_text('second', encoding='utf-8')
            self.assertIn('old answer, not used', waits('review'))


if __name__ == '__main__':
    unittest.main()
