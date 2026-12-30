"""Every project here is invented."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import guard
import discover

LAST = 'Hints only. A manifest shows what the source says, not what was built, approved or published.'


class Discover(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / 'SENTINEL'
        self.root.mkdir()

    def put(self, name, text):
        file = self.root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, 'utf-8')
        return file

    def look(self, *names, code=0):
        """{path: hints} under the guard, with the last two lines of the output checked."""
        status, text = guard.run(discover, *(names or [self.root]))
        self.assertEqual(status, code, text)
        self.assertNotIn('SENTINEL', text)
        *lines, self.summary, last = text.splitlines()
        self.assertEqual(last, LAST)
        return dict(line.split(': ', 1) for line in lines)

    def hint(self, name, text):
        self.put(name, text)
        found = self.look()
        self.assertNotIn('', found.values())
        found = found.get(name, '')
        (self.root / name).unlink()
        return found

    def test_each_hint(self):
        for text, hint in (
                ('<TITLE>SENTINEL', 'title'), ('<meta name="description" content="SENTINEL">', 'description'), ("name='description", 'description'),
                ('return { description: about }', 'description'), ('const canonical = 1', 'canonical'), ('canonicals.push(url)', 'canonical'),
                ('hreflang="de"', 'locale'), ('og:locale', 'locale'), ('content="noindex"', 'robots'), ('robots.txt', 'robots'), ('X-Robots-Tag: none', 'robots'),
                ('# a\nUser-agent: *', 'robots'), ('the sitemap', 'sitemap'), ('<urlset>', 'sitemap'), ('og:title', 'social'), ('og:url', 'social'),
                ('og:image', 'social'), ('twitter:card', 'social'), ('twitter:image', 'social'), ('twitter:title', 'social'),
                ('application/ld+json', 'structured-data'), ('https://schema.org', 'structured-data'), ("'@type': 'VideoObject'", 'video'),
                ('https://chromewebstore.google.com/detail/a', 'store-link'), ('https://chrome.google.com/webstore/detail/a', 'store-link'),
                ('https://www.figma.com/community/plugin/1', 'store-link'), ('https://apps.apple.com/app/id1', 'store-link'),
                ('https://play.google.com/store/apps', 'store-link'), ('https://addons.mozilla.org/a', 'store-link'),
                ('https://microsoftedge.microsoft.com/addons/a', 'store-link'), ('write llms.txt', 'llms'),
                ('{"description": "a package"}', ''), ('subtitles and titles', ''), ('SENTINEL', '')):
            with self.subTest(text):
                self.assertEqual(self.hint('a.js', text), hint)

    def test_wxt_projects(self):
        for name in ('wxt.config.ts', 'wxt.config.mts', 'wxt.config.cts', 'wxt.config.js', 'wxt.config.mjs', 'wxt.config.cjs'):
            self.assertEqual(self.hint('apps/extension/' + name, 'export default defineConfig({})'), 'wxt-project (publication unknown)')
        for text in ("defineConfig({ manifest: { name: 'SENTINEL' } })", 'defineConfig({ "manifest": () => ({}) })', 'defineConfig({ manifest(env) {} })'):
            self.assertEqual(self.hint('wxt.config.ts', text), 'wxt-project, wxt-manifest (publication unknown)')
        for text in ('{"devDependencies": {"wxt": "1"}}', '{"dependencies": {"wxt": "1"}}'):
            self.assertEqual(self.hint('package.json', text), 'wxt-project (publication unknown)')
        for name, text in (('package.json', '{"name": "wxt", "dependencies": {"other": "1"}, "devDependencies": null}'), ('package.json', '["wxt"]'), ('package.json', '{'), ('package.json', '[' * 100000),
                           ('other.json', '{"dependencies": {"wxt": "1"}}'), ('config.ts', 'const manifest = {}'), ('wxt.config.tsx', 'manifest: 1')):
            self.assertEqual(self.hint(name, text), '', (name, text))

    def test_a_config_is_read_and_never_run(self):
        self.put('wxt.config.js', "require('fs').writeFileSync('ran', 'x')\nexport default defineConfig({ manifest: {} })")
        self.assertIn('wxt-manifest', self.look()['wxt.config.js'])
        self.assertEqual([p.name for p in self.root.iterdir()], ['wxt.config.js'])

    def test_figma_manifests(self):
        good = {'name': 'SENTINEL', 'id': '1', 'api': '1.0.0', 'main': 'code.js', 'editorType': ['figma']}
        for editor in ('figma', 'figjam', 'dev', 'slides', 'buzz'):
            self.assertEqual(self.hint('apps/figma/manifest.json', json.dumps(dict(good, editorType=[editor]))), 'figma-manifest (publication unknown)')
        for change in ({'name': None}, {'api': None}, {'main': None}, {'editorType': None}, {'editorType': 'figma'}, {'editorType': []}, {'editorType': [{}]}, {'editorType': 7}, {'name': 7}, {'editorType': ['other']}):
            self.assertEqual(self.hint('manifest.json', json.dumps({**good, **change})), '', change)
        self.assertEqual(self.hint('manifest.json', json.dumps({'manifest_version': 3, 'name': 'An extension'})), '')
        self.assertEqual(self.hint('other.json', json.dumps(good)), '')

    def test_which_files(self):
        for suffix in ('html', 'htm', 'js', 'mjs', 'cjs', 'ts', 'mts', 'cts', 'jsx', 'tsx', 'vue', 'svelte', 'astro', 'json', 'webmanifest', 'xml', 'txt', 'yml',
                       'yaml', 'toml', 'md', 'mdx', 'HTML'):
            self.assertEqual(self.hint('.output/pages/a.' + suffix, 'og:image'), 'social', suffix)
        for name in ('.env', 'key.pem', 'a.png', '.git/a.js', 'x/node_modules/a.js', '__pycache__/a.js', '.venv/a.js', 'venv/a.js'):
            self.put(name, 'og:image')
        self.assertEqual(self.look(), {})
        self.assertTrue(self.summary.startswith('0 files looked at, 0 not read'))

    def test_what_is_not_read(self):
        good = self.put('good.js', 'og:image')
        (self.root / 'link.js').symlink_to(good)
        (self.root / 'folder').symlink_to(self.root)
        (self.root / 'raw.txt').write_bytes(b'og:image \xff')
        self.put('big.txt', 'og:image'.ljust(4_000_001))
        self.assertEqual(self.look(), {'good.js': 'social', 'big.txt': 'not read', 'link.js': 'not read', 'raw.txt': 'not read'})
        self.assertTrue(self.summary.startswith('4 files looked at, 3 not read'), self.summary)
        self.assertEqual(list(self.look()), ['good.js', 'big.txt', 'link.js', 'raw.txt'])
        self.assertEqual(self.look(good, self.root / 'big.txt', code=2), {'good.js': 'social', 'big.txt': 'not read'})
        self.assertEqual(self.look(self.root / 'none.js', code=2), {'none.js': 'not read'})

    def test_a_large_file_is_read(self):
        self.put('big.txt', 'og:image'.ljust(4_000_000))
        self.assertEqual(self.look(), {'big.txt': 'social'})

    def test_most_hints_first(self):
        self.put('a.js', 'og:image')
        self.put('b.js', 'og:image canonical')
        self.assertEqual(list(self.look()), ['b.js', 'a.js'])

    def test_counts_name_no_file(self):
        self.put('a.js', 'og:image canonical <title> robots.txt sitemap llms.txt')
        self.put('b.js', 'og:image')
        (self.root / 'c.js').symlink_to(self.root / 'a.js')
        self.assertEqual(list(self.look('--counts', self.root).items()), [
            ('canonical', '1'), ('llms', '1'), ('robots', '1'), ('sitemap', '1'), ('social', '2'), ('title', '1')])
        self.assertTrue(self.summary.startswith('3 files looked at, 1 not read'), self.summary)

    def test_a_name_cannot_steer_the_terminal(self):
        self.put('a\x1b[31m.js', 'og:image')
        self.assertEqual(self.look(), {'a\\x1b[31m.js': 'social'})

    def test_command_line_alone(self):
        self.put('a.js', 'og:image')
        done = subprocess.run([sys.executable, '-B', discover.__file__, 'none.js', 'a.js'], cwd=self.root, capture_output=True, text=True, env={'LC_ALL': 'C'})
        self.assertEqual((done.returncode, done.stderr, done.stdout.splitlines()[:2]), (2, '', ['a.js: social', 'none.js: not read']))


if __name__ == '__main__':
    unittest.main()
