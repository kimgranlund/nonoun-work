"""Contracts for the Claude Code cloud session setup.

Adapt SKILLS_DIR and the entry assertion to the repository. Negative controls:
remove one .claude/skills symlink, then point one at another skill, and confirm
test_every_skill_is_exposed fails each time.
"""
import json
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / 'skills'  # where the repository's skills live; None if only in a harness folder
# Folders each harness scans: Claude Code reads .claude/skills; Codex and Pi read .agents/skills.
LINK_DIRS = [ROOT / '.claude' / 'skills', ROOT / '.agents' / 'skills']


def imports_agents(text):
    """Look for a root entry import outside fenced blocks and inline code."""
    prose = []
    fence = None
    for line in text.splitlines():
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
            continue
        opening = re.match(r' {0,3}(`{3,}|~{3,})', line)
        if opening:
            fence = opening.group(1)
        else:
            prose.append(line)
    # A code span ends at a run of exactly as many backticks as opened it.
    span = r'(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)'
    active = re.sub(span, ' ', '\n'.join(prose), flags=re.S)
    return any(re.fullmatch(r'@(?:\./)*AGENTS\.md', token) for token in active.split())


class CloudSetupTests(unittest.TestCase):
    def test_claude_md_imports_agents_md(self):
        entry = ROOT / 'AGENTS.md'
        claude = (ROOT / 'CLAUDE.md').read_text().strip()
        self.assertTrue(claude, 'CLAUDE.md is empty')
        if not entry.is_file():
            self.assertFalse(imports_agents(claude), 'CLAUDE.md imports a missing AGENTS.md')
            self.skipTest('no AGENTS.md; CLAUDE.md is canonical')
        self.assertTrue(entry.read_text().strip(), 'AGENTS.md is empty')
        lines = claude.splitlines()
        self.assertEqual(['@AGENTS.md'], lines, 'CLAUDE.md must import AGENTS.md so Claude Code loads it')

    def test_every_skill_is_exposed(self):
        if SKILLS_DIR is None:
            self.skipTest('skills live directly in a harness folder')
        skills = {p.name for p in SKILLS_DIR.iterdir() if (p / 'SKILL.md').is_file()}
        for link_dir in LINK_DIRS:
            with self.subTest(link_dir=str(link_dir.relative_to(ROOT))):
                self.assertTrue(link_dir.is_dir(), f'{link_dir.relative_to(ROOT)} is missing; that harness will not discover the skills')
                links = {p.name: p for p in link_dir.iterdir()}
                depth = len(link_dir.relative_to(ROOT).parts)
                self.assertEqual(skills, set(links), f'add or remove the matching {link_dir.relative_to(ROOT)} symlink')
                for name, link in links.items():
                    self.assertTrue(link.is_symlink(), f'{name} must be a symlink, not a copy')
                    self.assertTrue((link / 'SKILL.md').is_file(), f'{name} symlink does not resolve')
                    target = os.readlink(link)
                    self.assertFalse(os.path.isabs(target), f'{name} must be a relative symlink, not {target}')
                    self.assertLessEqual(Path(os.path.normpath(target)).parts.count('..'), depth,
                                         f'{name} symlink leaves the repository: {target}')
                    self.assertEqual((SKILLS_DIR / name).resolve(strict=True), link.resolve(strict=True),
                                     f'{name} must link to its own skill, not {target}')

    def test_skill_names_follow_the_strictest_harness(self):
        for skill in SKILLS_DIR.iterdir() if SKILLS_DIR else []:
            md = skill / 'SKILL.md'
            if not md.is_file():
                continue
            text = md.read_text()
            name = re.search(r'^name:\s*(.+)$', text, re.M)
            desc = re.search(r'^description:\s*(.+)$', text, re.M)
            self.assertTrue(name and desc, f'{skill.name}: name and description are required')
            self.assertRegex(name.group(1).strip(), r'^[a-z0-9-]{1,64}$', f'{skill.name}: lowercase, digits, hyphens, at most 64')
            self.assertEqual(skill.name, name.group(1).strip(), f'{skill.name}: name must match the folder')
            self.assertLessEqual(len(desc.group(1)), 1024, f'{skill.name}: description over 1024 characters')

    def test_agents_md_fits_codex_limit(self):
        if (ROOT / 'AGENTS.md').is_file():
            self.assertLess((ROOT / 'AGENTS.md').stat().st_size, 32 * 1024, 'Codex stops reading AGENTS.md at 32 KiB')

    def test_session_start_hook_runs_setup_only_in_cloud(self):
        settings = json.loads((ROOT / '.claude' / 'settings.json').read_text())
        commands = [h['command'] for e in settings['hooks']['SessionStart'] for h in e['hooks']]
        setup = [c for c in commands if 'scripts/cloud-setup.sh' in c]
        self.assertEqual(1, len(setup))
        self.assertIn('CLAUDE_CODE_REMOTE', setup[0])
        script = ROOT / 'scripts' / 'cloud-setup.sh'
        self.assertTrue(script.is_file())
        self.assertTrue(os.access(script, os.X_OK), 'commit scripts/cloud-setup.sh executable (git update-index --chmod=+x)')


if __name__ == '__main__':
    unittest.main()
