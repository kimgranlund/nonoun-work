"""Claims against records. Every product, store, look and dashboard here is invented. No test needs a network."""
import copy
import datetime as dt
import json
import re
import subprocess
import sys
import unittest
import unittest.mock
from pathlib import Path

import guard
import reconcile
from test_audit import DAY, EXAMPLE, URL, Site

WEB, PWA, CHROME, FIGMA = range(4)
LISTING = 'https://store.example/item/lantern'
PAGE_ANSWERS = ['page', 'page.icons', 'page.support', 'page.privacy', 'page.legal']
SEARCH = ['fetched', 'processed', 'indexed', 'canonical']


class Claims(Site):
    """A copy of the example, which each test changes and compares under the guard."""

    def claim(self, number, change):
        self.data('claims.json', lambda d: change(d['claims'][number]))

    def record(self, number, question, **fields):
        self.claim(number, lambda c: c['records'][question].update(fields))

    def compare(self, *codes, args=(), day=DAY, private=('vault', 'Restricted', 'invite', 'Trail preview', 'SENTINEL')):
        """The report, after a check of the exact codes, the exit status, the input files and what a shared report shows."""
        before = self.digest()
        status, text = guard.run(reconcile, self.site / 'claims.json', '--json', '--as-of', day, *args)
        self.assertEqual(before, self.digest())
        self.report = json.loads(text)
        self.assertEqual(sorted({f['code'] for f in self.report['findings']}), sorted(set(codes)), text)
        self.assertEqual(status, 2 if 'INPUT_INVALID' in codes else 1 if codes else 0)
        self.assertEqual(self.report['result'] in ('differs', 'incomplete'), bool(codes))
        for word in (*private, str(self.site)):
            self.assertNotIn(word, text)
        return self.report

    def invalid(self, message):
        self.compare('INPUT_INVALID')
        self.assertEqual(self.report['findings'][0]['observed'], message)

    def answer(self, number, name):
        return self.report['claims'][number]['answers'][name]

    def state(self, number, name):
        return self.answer(number, name)['state'], self.answer(number, name)['why']

    def others_match(self, number, *names):
        """Every answer of the report matches, except these of one claim."""
        odd = {(i, name) for i, c in enumerate(self.report['claims']) for name, a in c['answers'].items() if a['state'] != 'matches'}
        self.assertEqual(odd, {(number, name) for name in names})


class Example(Claims):
    def test_everything_matches(self):
        report = self.compare()
        self.assertEqual((report['result'], report['audit']['result'], report['as_of']), ('matches', 'consistent', DAY))
        self.assertEqual(report['counts'], {'matches': 49, 'differs': 0, 'stale': 0, 'unavailable': 0, 'unknown': 0})
        self.assertEqual([(c['claim'], c['channel'], list(c['answers'])) for c in report['claims']], [
            ('claim-1', 'web', PAGE_ANSWERS + ['deployed', 'preview.title', 'preview.description', 'preview.sha256'] + SEARCH),
            ('claim-2', 'pwa', ['page', 'page.manifest', 'package.item', 'package.name', 'package.description', 'package.languages', 'package.icons', 'deployed']),
            ('claim-3', 'chrome', ['package.name', 'package.description', 'package.languages', 'package.icons', 'package.version', 'listing.public',
                                   'listing.item', 'listing.name', 'listing.description', 'listing.languages', 'listing.version', 'listing.support', 'listing.privacy',
                                   'store.state', 'store.version', 'store.item']),
            ('claim-4', 'figma', ['package.item', 'package.name', 'listing.public', 'listing.item', 'listing.name', 'listing.description', 'listing.version',
                                  'listing.support', 'listing.privacy', 'store.state', 'store.version', 'store.item'])])

    def test_each_part_of_a_claim_is_a_field_of_its_own(self):
        """Source, generated file, address and hash, item and version, store state, preview and index, evidence and time."""
        self.compare(args=['--owner'], private=())
        web, _, chrome, _ = self.report['claims']
        built = self.digest()[Path('index.html')][1]
        self.assertEqual((web['source'], web['generated'], web['address']), (
            {'state': 'named', 'value': 'brand sheet, invented at r1'}, {'file': 'index.html', 'sha256': built}, f'"{URL}"'))
        self.assertEqual(web['answers']['deployed'], {'state': 'matches', 'why': '', 'expected': f'"{built}"', 'observed': f'"{built}"',
                                                      'evidence': 'public-page', 'source': 'invented download', 'checked': '2026-12-27T09:30Z'})
        self.assertEqual((chrome['source']['value'], chrome['generated']['file'], chrome['address']), ('release notes, invented at r1', 'chrome.json', f'"{LISTING}"'))
        self.assertEqual([chrome['answers'][k]['observed'] for k in ('listing.item', 'listing.version', 'store.state')], ['"lantern"', '"1.2"', '"published"'])
        self.assertEqual([chrome['answers']['listing.version'][k] for k in ('evidence', 'source', 'checked')], ['public-page', 'invented look, signed out', '2026-12-27T09:30Z'])
        self.assertEqual([chrome['answers']['package.version'][k] for k in ('evidence', 'source', 'checked')], ['file', 'chrome.json', 'in this run'])
        self.assertTrue(all(c['limits'] for c in self.report['claims']))

    def test_what_a_shared_report_shows_of_public_claims(self):
        web, pwa, chrome, figma = self.compare(private=('sheet', 'invented', 'chrome.json', 'index.html'))['claims']
        self.assertEqual([c['address'] for c in (web, pwa, chrome, figma)], [f'"{URL}"', f'"{URL}app/lantern.webmanifest"', f'"{LISTING}"', '"https://store.example/plugin/42"'])
        self.assertEqual({k: chrome['answers']['listing.' + k]['observed'] for k in ('public', 'item', 'name', 'description', 'languages', 'version', 'support')}, {
            'public': '"yes"', 'item': '"lantern"', 'name': '"Lantern"', 'description': '"Keep a packing list beside any map."', 'languages': '"en"; "de"',
            'version': '"1.2"', 'support': f'"{URL}help"'})
        self.assertEqual((pwa['answers']['package.icons']['observed'], chrome['answers']['package.version']['source']), ('"192x192 any"; "512x512 maskable"', 'named'))
        self.assertRegex(web['answers']['deployed']['observed'], '^"[0-9a-f]{64}"$')
        self.assertEqual(self.report['audit'], {'result': 'consistent', 'unknown': 5, 'advice': 0})

    def test_text_report(self):
        text = guard.run(reconcile, self.site / 'claims.json', '--as-of', DAY)[1]
        self.assertTrue(text.startswith('Product claims: matches\nAs of 2026-12-28. matches 49, differs 0, stale 0, unavailable 0, unknown 0.\nAudit: consistent, with 5 unknowns'))
        self.assertIn('\n\nclaim-1 (web), address "https://lantern.example/"\n  source: named\n  generated file: named, SHA-256 ', text)
        self.assertIn('\n  page: matches, the audit of route-1 [file, checked in this run]\n', text)
        self.assertIn('\n  listing.version: matches, "1.2" [public-page, checked 2026-12-27T09:30Z]\n', text)
        self.assertIn('\n  not answered here: whether the page appears for a search, and where; ', text)
        self.assertTrue(text.endswith('This command asked no page, store or search engine.\n'))
        self.assertNotIn('OWNER', text)
        self.record(CHROME, 'listing', name='\x1b[31mred', version='1.1')
        self.claim(WEB, lambda c: [c['records'].pop(k) for k in SEARCH])
        status, text = guard.run(reconcile, self.site / 'claims.json', '--as-of', DAY, '--owner')
        self.assertEqual(status, 1)
        self.assertIn('FOR THE OWNER ONLY, it quotes private values.\n', text)
        self.assertIn('  source: named, brand sheet, invented at r1\n  generated file: index.html, ', text)
        self.assertIn('\n  fetched, processed, indexed, canonical: unknown, nobody recorded it\n', text)
        self.assertIn('\n  listing.version: differs, expected "1.2", observed "1.1", an older version [public-page, invented look, signed out, checked 2026-12-27T09:30Z]\n', text)
        self.assertIn('\n\nDIFFERS claim-3 LISTING listing.name: expected "Lantern", observed "\\u001b[31mred". Ask the owner of the listing.', text)

    def test_text_report_of_a_record_without_a_source(self):
        self.claim(CHROME, lambda c: c['records']['store'].pop('source'))
        self.assertIn('\n  store.state, store.version, store.item: unknown, the record does not name source [dashboard, checked 2026-12-27T09:30Z]\n',
                      guard.run(reconcile, self.site / 'claims.json', '--as-of', DAY, '--owner')[1])

    def test_text_report_of_wrong_claims(self):
        self.write('claims.json', '{')
        self.assertEqual(guard.run(reconcile, self.site / 'claims.json'), (2, 'Product claims: incomplete\n\nDIFFERS input INPUT_INVALID input: expected claims that '
                         'follow references/channels.md, observed claims: not valid JSON, or one key is there twice. Correct this and run it again.\n'
                         'These are records that somebody supplied. This command asked no page, store or search engine.\n'))

    def test_command_line_alone_from_another_folder(self):
        for args, code in ((['--as-of', DAY], 0), ([], 0)):  # without a day it is today, when the records are stale
            done = subprocess.run([sys.executable, '-B', reconcile.__file__, str(self.site / 'claims.json'), '--json', *args], cwd=self.site.parent,
                                  capture_output=True, text=True, env={'LC_ALL': 'C'})
            self.assertEqual((done.returncode, done.stderr), (code, ''))
        self.assertGreaterEqual(json.loads(done.stdout)['as_of'], dt.date.today().isoformat())
        self.write('claims.json', '{')
        done = subprocess.run([sys.executable, '-B', reconcile.__file__, str(self.site / 'claims.json')], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (2, ''))

    def test_it_loads_nothing_of_the_picture_part(self):
        code = 'import sys; sys.path.insert(0, "scripts"); import reconcile; print(sorted({"PIL", "assets"} & set(sys.modules)))'
        done = subprocess.run([sys.executable, '-B', '-c', code], cwd=guard.SKILL, capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout), (0, '[]\n'))

    def test_other_folder_for_pages(self):
        apart = self.site.parent / 'apart'
        apart.mkdir()
        for name in ('claims.json', 'input.json', 'identity.json', 'routes.json', 'evidence.json'):
            (self.site / name).rename(apart / name)
        status, text = guard.run(reconcile, apart / 'claims.json', '--root', self.site, '--as-of', DAY)
        self.assertEqual((status, text.split('\n')[0]), (0, 'Product claims: matches'))


class Records(Claims):
    def test_each_difference_alone(self):
        other = 'f' * 64
        for number, question, fields, name, code in (
                (WEB, 'deployed', {'sha256': other}, 'deployed', 'DEPLOYED'),
                (WEB, 'preview', {'title': 'An old title'}, 'preview.title', 'PREVIEW'),
                (WEB, 'preview', {'description': 'An old text'}, 'preview.description', 'PREVIEW'),
                (WEB, 'preview', {'sha256': other}, 'preview.sha256', 'PREVIEW'),
                (WEB, 'fetched', {'fetched': False}, 'fetched', 'FETCHED'),
                (WEB, 'processed', {'processed': False}, 'processed', 'PROCESSED'),
                (WEB, 'indexed', {'indexed': False}, 'indexed', 'INDEXED'),
                (WEB, 'canonical', {'selected': URL + 'de/'}, 'canonical', 'CANONICAL'),
                (PWA, 'deployed', {'sha256': other}, 'deployed', 'DEPLOYED'),
                (CHROME, 'listing', {'item': 'candle'}, 'listing.item', 'LISTING'),
                (CHROME, 'listing', {'name': 'Candle'}, 'listing.name', 'LISTING'),
                (CHROME, 'listing', {'description': 'Another text'}, 'listing.description', 'LISTING'),
                (CHROME, 'listing', {'languages': ['en']}, 'listing.languages', 'LISTING'),
                (CHROME, 'listing', {'version': '1.1'}, 'listing.version', 'LISTING'),
                (CHROME, 'listing', {'support': URL}, 'listing.support', 'LISTING'),
                (CHROME, 'listing', {'privacy': URL}, 'listing.privacy', 'LISTING'),
                (CHROME, 'store', {'state': 'rejected'}, 'store.state', 'STORE'),
                (CHROME, 'store', {'version': '1.3'}, 'store.version', 'STORE'),
                (FIGMA, 'store', {'item': '43'}, 'store.item', 'STORE')):
            with self.subTest(channel=number, name=name):
                self.record(number, question, **fields)
                self.compare(code)
                self.others_match(number, name)
                self.assertEqual([(f['scope'], f['field']) for f in self.report['findings']], [(f'claim-{number + 1}', name)])
                self.assertTrue(self.report['findings'][0]['action'].endswith('.'))
                self.restore()

    def test_a_record_that_cannot_answer_stays_what_it_is(self):
        """No finding, and never a match."""
        for fields, gone, state, why in (
                ({'validThrough': '2026-12-27'}, (), 'stale', 'the record counts until 2026-12-27'),
                ({'unavailable': True}, (), 'unavailable', 'somebody looked and got no answer'),
                ({'unavailable': True, 'validThrough': '2026-12-27'}, (), 'stale', 'the record counts until 2026-12-27'),
                ({'checked': '2026-12-29'}, (), 'unknown', 'checked after the day of this report'),
                ({}, ('source',), 'unknown', 'the record does not name source'),
                ({}, ('checked',), 'unknown', 'the record does not name checked'),
                ({}, ('validThrough',), 'unknown', 'the record does not name validThrough'),
                ({}, ('evidence',), 'unknown', 'a record without evidence does not show this, it takes public-page'),
                ({}, ('at',), 'unknown', 'the record does not name the address'),
                ({'at': URL + 'de/'}, (), 'unknown', 'the record is about another address'),
                ({}, ('sha256',), 'unknown', 'nothing was found that says it')):
            with self.subTest(why):
                self.record(WEB, 'deployed', **fields)
                self.claim(WEB, lambda c: [c['records']['deployed'].pop(k) for k in gone])
                self.compare()
                self.assertEqual((self.report['result'], self.state(WEB, 'deployed'), self.report['counts'][state]), ('unverified', (state, why), 1))
                self.others_match(WEB, 'deployed')
                self.assertEqual(self.answer(WEB, 'deployed')['observed'], 'nothing' if 'sha256' in gone else self.answer(WEB, 'deployed')['expected'])
                self.restore()
        self.claim(WEB, lambda c: c['records'].pop('deployed'))
        self.compare()
        self.assertEqual(self.state(WEB, 'deployed'), ('unknown', 'nobody recorded it'))
        self.claim(WEB, lambda c: c.pop('records'))
        self.compare()
        self.others_match(WEB, 'deployed', 'preview.title', 'preview.description', 'preview.sha256', *SEARCH)

    def test_a_record_counts_from_its_first_to_its_last_day(self):
        for day, state in (('2026-12-26', 'unknown'), ('2026-12-27', 'matches'), ('2027-01-03', 'matches'), ('2027-01-04', 'stale')):
            self.compare(day=day)
            self.assertEqual(self.answer(CHROME, 'listing.version')['state'], state, day)

    def test_which_evidence_answers_which_question(self):
        kinds = 'public-page', 'preview', 'dashboard', 'receipt', 'markup', 'manifest', 'note'
        for number, question, takes in ((WEB, 'deployed', ['public-page']), (WEB, 'preview', ['preview']), (WEB, 'fetched', ['dashboard']),
                                        (WEB, 'processed', ['dashboard']), (WEB, 'indexed', ['dashboard']), (WEB, 'canonical', ['dashboard']),
                                        (CHROME, 'listing', ['public-page']), (CHROME, 'store', ['dashboard', 'receipt'])):
            for kind in kinds:
                with self.subTest(question=question, kind=kind):
                    self.record(number, question, evidence=kind)
                    self.compare()
                    states = {a['state'] for name, a in self.report['claims'][number]['answers'].items() if name.split('.')[0] == question}
                    self.assertEqual(states, {'matches' if kind in takes else 'unknown'})
            self.restore()

    def test_a_source_that_names_nothing(self):
        for number, field, names in ((WEB, 'support', ['page.support']), (WEB, 'icons', ['page.icons']), (PWA, 'item', ['package.item']),
                                     (CHROME, 'version', ['package.version', 'listing.version', 'store.version']), (CHROME, 'privacy', ['listing.privacy']),
                                     (FIGMA, 'item', ['package.item', 'listing.item', 'store.item'])):
            with self.subTest(field):
                self.claim(number, lambda c: c['facts'].pop(field))
                self.compare()
                self.others_match(number, *names)
                self.assertEqual({self.state(number, name) for name in names}, {('unknown', 'the source names none, so there is nothing to compare')})
                self.restore()
        self.claim(WEB, lambda c: c.pop('sitemap'))
        self.claim(CHROME, lambda c: c.pop('authority'))
        self.claim(FIGMA, lambda c: c['authority'].pop('revision'))
        self.compare()
        self.others_match(WEB, 'fetched', 'processed')
        self.assertEqual(self.report['claims'][FIGMA]['source']['state'], 'unknown')
        self.claim(FIGMA, lambda c: c.update(authority={'revision': 'r1'}))
        self.compare()
        self.assertEqual(self.state(WEB, 'fetched'), ('unknown', 'the source names no address'))
        self.assertEqual([c['source']['state'] for c in self.report['claims']], ['named', 'named', 'unknown', 'unknown'])
        self.claim(CHROME, lambda c: (c.pop('facts'), c.pop('address')))
        self.assertEqual(self.compare()['result'], 'unverified')
        self.assertEqual({a['state'] for name, a in self.report['claims'][CHROME]['answers'].items() if name != 'store.state'}, {'unknown'})


class Store(Claims):
    def test_an_approval_without_a_public_listing(self):
        self.record(CHROME, 'store', state='approved')
        self.claim(CHROME, lambda c: c['records'].pop('listing'))
        self.compare('STORE')
        self.assertEqual((self.answer(CHROME, 'store.state')['observed'], self.answer(CHROME, 'store.state')['state']), ('"approved"', 'differs'))
        self.assertEqual({a['state'] for name, a in self.report['claims'][CHROME]['answers'].items() if name.startswith('listing')}, {'unknown'})
        self.assertEqual(self.state(CHROME, 'listing.version'), ('unknown', 'nobody recorded it'))

    def test_each_state_of_the_store_is_said(self):
        for state in ('draft', 'in-review', 'approved', 'published', 'rejected', 'taken-down'):
            self.record(CHROME, 'store', state=state)
            self.compare(*[] if state == 'published' else ['STORE'])
            self.assertEqual((self.answer(CHROME, 'store.state')['expected'], self.answer(CHROME, 'store.state')['observed']), ('"published"', f'"{state}"'))

    def test_a_dashboard_that_says_published_shows_no_public_page(self):
        self.claim(CHROME, lambda c: c['records'].pop('listing'))
        self.compare()
        self.assertEqual((self.state(CHROME, 'store.state')[0], self.state(CHROME, 'listing.public')[0]), ('matches', 'unknown'))

    def test_a_page_that_is_not_public(self):
        self.record(CHROME, 'listing', public=False)
        self.compare('LISTING')
        self.assertEqual((self.answer(CHROME, 'listing.public')['observed'], self.state(CHROME, 'listing.public')), ('"no"', ('differs', '')))
        self.assertEqual(self.state(CHROME, 'listing.version'), ('unknown', 'no public page was seen'))
        self.claim(CHROME, lambda c: c['records']['listing'].pop('public'))
        self.compare()
        self.assertEqual({self.state(CHROME, k) for k in ('listing.version', 'listing.name')}, {('unknown', 'no public page was seen')})

    def test_a_listing_that_still_shows_an_older_version(self):
        for claimed, shown, why in (('1.2', '1.1', 'an older version'), ('1.10', '1.9', 'an older version'), ('1.2', '1', 'an older version'),
                                    ('1.2', '1.3', ''), ('1.2', '1.02', ''), ('1.2.0', '1.2', ''), ('1.2.0.0', '1.2', ''), ('1.10', '1.1', 'an older version'), ('10', '1', 'an older version'), ('1.2', '1.2-beta', ''), ('1.2 beta', '1.1', '')):
            with self.subTest(claimed=claimed, shown=shown):
                self.restore()
                self.claim(CHROME, lambda c: c['facts'].update(version=claimed))
                self.data('evidence.json', lambda d: d['listings']['lantern'].update(version=claimed, observedVersion=claimed))
                self.swap('chrome.json', '"version": "1.2"', f'"version": "{claimed}"')
                self.record(CHROME, 'store', version=claimed)
                self.record(CHROME, 'listing', version=shown)
                self.compare('LISTING')
                self.others_match(CHROME, 'listing.version')
                self.assertEqual((self.answer(CHROME, 'listing.version')['observed'], self.state(CHROME, 'listing.version')), (f'"{shown}"', ('differs', why)))
                self.assertEqual(self.report['findings'][0]['observed'], f'"{shown}"' + (f' ({why})' if why else ''))

    def test_languages_in_another_order_and_spelling(self):
        self.record(CHROME, 'listing', languages=['DE', 'en'])
        self.compare()
        self.claim(CHROME, lambda c: c['facts'].update(languages=['pt-BR', 'en']))
        self.record(CHROME, 'listing', languages=['en', 'pt_br'])
        self.compare()


class Search(Claims):
    def states(self):
        return [self.answer(WEB, name)['state'] for name in SEARCH]

    def test_all_four_match(self):
        self.compare()
        self.assertEqual(self.states(), ['matches'] * 4)

    def test_valid_markup_alone_shows_none_of_them(self):
        self.claim(WEB, lambda c: [c['records'].pop(name) for name in SEARCH])
        self.assertEqual(self.compare()['audit']['result'], 'consistent')
        self.assertEqual((self.state(WEB, 'page')[0], self.states()), ('matches', ['unknown'] * 4))
        self.restore()
        for name in SEARCH:
            self.record(WEB, name, evidence='markup')
        self.compare()
        self.assertEqual(self.states(), ['unknown'] * 4)
        self.assertEqual(self.state(WEB, 'indexed')[1], 'markup does not show this, it takes dashboard')

    def test_no_answer_stands_for_another(self):
        """With one record alone, the other three stay unknown."""
        for i, name in enumerate(SEARCH):
            self.claim(WEB, lambda c: [c['records'].pop(other) for other in SEARCH if other != name])
            self.compare()
            self.assertEqual(self.states(), ['matches' if i == j else 'unknown' for j in range(4)])
            self.restore()

    def test_fetched_but_not_processed(self):
        self.record(WEB, 'processed', processed=False)
        self.compare('PROCESSED')
        self.assertEqual(self.states(), ['matches', 'differs', 'matches', 'matches'])

    def test_another_address_is_indexed(self):
        self.record(WEB, 'indexed', at=URL + 'de/')
        self.record(WEB, 'canonical', selected=URL + 'de/')
        self.compare('INDEXED', 'CANONICAL')
        self.assertEqual(self.states(), ['matches', 'matches', 'differs', 'differs'])
        self.assertEqual((self.answer(WEB, 'indexed')['observed'], self.state(WEB, 'indexed')[1]), (f'"{URL}de/"', 'another address of the page'))
        self.record(WEB, 'indexed', indexed=False)  # that another address is not indexed says nothing about this one
        self.compare('CANONICAL')
        self.assertEqual(self.state(WEB, 'indexed'), ('unknown', 'the record is about another address'))

    def test_a_stale_preview(self):
        """A chat still shows the old card. The page that is online has the new one."""
        self.record(WEB, 'preview', title='Pack for a day hike', sha256='0' * 64)
        self.compare('PREVIEW')
        self.others_match(WEB, 'preview.title', 'preview.sha256')
        self.assertEqual(self.report['findings'][0]['action'], 'It may be an older copy. Compare it with the page that is online.')

    def test_own_words_for_the_preview(self):
        for tag in ('og:title', 'twitter:title'):
            self.swap('index.html', f'{tag}" content="Pack for a night hike"', f'{tag}" content="Night hike"')
        for tag in ('og:description', 'twitter:description'):
            self.swap('index.html', f'{tag}" content="Read the &quot;dry &amp; warm&quot; checklist &lt;before&gt; dusk."', f'{tag}" content="A list."')
        self.route(0, social_title='Night hike', social_description='A list.')
        built = self.digest()[Path('index.html')][1]
        self.record(WEB, 'deployed', sha256=built)
        self.record(WEB, 'preview', title='Night hike', description='A list.')
        self.compare()
        self.others_match(WEB)

    def test_a_page_without_a_picture(self):
        self.claim(WEB, lambda c: c.update(route='/guides?a=1&b=2', records={}, facts={}))
        self.compare()
        self.assertEqual([name for name in self.report['claims'][WEB]['answers'] if name.startswith('preview')], ['preview.title', 'preview.description'])


class Sources(Claims):
    def test_a_second_source_is_a_finding(self):
        for number, change, field in (
                (WEB, lambda c: c.update(authority={'source': 'SENTINEL', 'revision': 'r2'}), 'authority'),
                (WEB, lambda c: c['facts'].update(item='SENTINEL'), 'item'),
                (WEB, lambda c: c['facts'].update(name='Lantern & Lake'), 'name'),
                (WEB, lambda c: c['facts'].update(description='SENTINEL'), 'description'),
                (WEB, lambda c: c['facts'].update(languages=['en']), 'languages'),
                (PWA, lambda c: c.update(authority={'source': 'SENTINEL'}), 'authority'),
                (PWA, lambda c: c['facts'].update(name='SENTINEL'), 'name')):
            with self.subTest(channel=number, field=field):
                self.claim(number, change)
                self.compare('SECOND_SOURCE')
                self.others_match(number)  # the fact of the audit still counts
                self.assertEqual([(f['scope'], f['field']) for f in self.report['findings']], [(f'claim-{number + 1}', field)])
                self.restore()

    def test_the_audit_knows_the_listing_too(self):
        self.data('evidence.json', lambda d: d['listings']['lantern'].update(version='1.3', observedVersion='1.3'))
        self.compare('SECOND_SOURCE')
        self.assertEqual(self.report['findings'][0]['field'], 'version')
        self.claim(CHROME, lambda c: c['facts'].pop('version'))
        self.compare()

    def test_two_claims_about_one_item(self):
        for number in range(4):
            self.data('claims.json', lambda d: d['claims'].append(copy.deepcopy(d['claims'][number])))
            self.compare('SECOND_SOURCE')
            self.assertEqual([(f['scope'], f['field']) for f in self.report['findings']], [('claim-5', 'claim')])
            self.restore()
        self.claim(CHROME, lambda c: c.pop('address'))
        self.data('claims.json', lambda d: d['claims'].append(copy.deepcopy(d['claims'][CHROME])))
        self.compare()  # two items without an address may be two

    def test_the_output_of_a_framework(self):
        """A template and a route that both write the head, and each kind of fact against the public list of the audit."""
        for code, change in (
                ('META', lambda: self.head('index.html', '<title>Pack for a night hike</title>')),
                ('CANONICAL', lambda: self.head('index.html', f'<link rel="canonical" href="{URL}">')),
                ('SOCIAL', lambda: self.head('index.html', '<meta property="og:title" content="Pack for a night hike">')),
                ('ALTERNATES', lambda: self.head('index.html', f'<link rel="alternate" hreflang="de" href="{URL}de/">')),
                ('ROBOTS', lambda: self.head('index.html', '<meta name="robots" content="noindex">')),
                ('CRAWL', lambda: self.write('robots.txt', 'User-agent: *\nDisallow: /')),
                ('SITEMAP', lambda: self.swap('sitemap.xml', f'<url><loc>{URL}</loc></url>', '')),
                ('JSONLD_TYPES', lambda: self.head('index.html', '<script type="application/ld+json">{"@context": "https://schema.org", "@type": "Thing"}</script>')),
                ('LLMS', lambda: self.write('llms.txt', URL + 'invite'))):
            with self.subTest(code):
                change()
                self.record(WEB, 'deployed', sha256=self.digest()[Path('index.html')][1])
                self.compare(code)
                self.assertEqual(self.report['audit']['result'], 'blocked')
                site = code in ('SITEMAP', 'LLMS')
                self.assertEqual([self.state(n, 'page') for n in (WEB, PWA)], [('matches' if site else 'differs', 'the audit of route-1')] * 2)
                self.others_match(WEB) if site else self.assertEqual(self.report['counts']['differs'], 2)
                self.restore()

    def test_a_page_that_is_not_there(self):
        (self.site / 'index.html').unlink()
        self.compare('PAGE_MISSING')
        self.assertEqual((self.report['claims'][WEB]['generated']['sha256'], list(self.report['claims'][WEB]['answers'])[:2]), ('none', ['page', 'deployed']))
        self.assertEqual(self.state(WEB, 'deployed')[0], 'unknown')
        self.assertEqual(self.state(PWA, 'package.name')[0], 'matches')
        (self.site / 'index.html').write_bytes(b'\xff')
        self.compare('PAGE_MISSING')
        self.assertEqual(self.report['claims'][WEB]['generated']['sha256'], 'none')
        self.write('index.html', '')
        self.assertEqual(guard.run(reconcile, self.site / 'claims.json', '--as-of', DAY)[0], 1)  # an empty page is there, and its hash too
        self.assertIn(f'SHA-256 {reconcile.sha(b"")}', guard.run(reconcile, self.site / 'claims.json', '--as-of', DAY)[1])
        self.restore()
        for error in (AssertionError('SENTINEL'), NotImplementedError('SENTINEL')):  # html.parser gives up in two ways
            with unittest.mock.patch.object(reconcile.audit.Page, 'feed', side_effect=error):
                self.compare('PAGE_MISSING')

    def test_the_audit_is_needed_for_pages_only(self):
        self.data('claims.json', lambda d: (d.pop('audit'), d['claims'].pop(0), d['claims'].pop(0)))
        report = self.compare()
        self.assertEqual((report['result'], report['audit'], len(report['claims'])), ('matches', 'none', 2))
        self.assertNotIn('Audit:', guard.run(reconcile, self.site / 'claims.json', '--as-of', DAY)[1])


class Files(Claims):
    def test_links_and_icons_of_the_page(self):
        for old, new, name, seen in (
                ('href="/help"', 'href="/other"', 'page.support', 'nothing'), ('href="/privacy"', 'href="/other"', 'page.privacy', 'nothing'),
                ('href="/terms"', 'href="/other"', 'page.legal', 'nothing'),
                ('sizes="32x32"', 'sizes="16x16 32x32"', 'page.icons', '"32x32 icon"; ' + reconcile.audit.HIDDEN),
                ('sizes="32x32"', '', 'page.icons', reconcile.audit.HIDDEN),
                ('rel="icon"', 'rel="apple-touch-icon"', 'page.icons', reconcile.audit.HIDDEN),
                ('rel="icon"', 'rel="author"', 'page.icons', 'nothing'),
                ('rel="manifest" href="/app/', 'rel="manifest" href="/apps/', 'page.manifest', 'nothing')):
            with self.subTest(name=name, new=new):
                self.swap('index.html', old, new)
                self.record(WEB, 'deployed', sha256=self.digest()[Path('index.html')][1])
                self.compare('PAGE')
                number = PWA if name == 'page.manifest' else WEB
                self.others_match(number, name)
                self.assertEqual((self.answer(number, name)['observed'], self.state(number, name)[1]), (seen, 'nothing is there' if seen == 'nothing' else ''))
                self.restore()

    def test_a_mail_address(self):
        self.claim(WEB, lambda c: c['facts'].update(support='help@lantern.example'))
        for ref, codes in (('mailto:help@lantern.example', []), ('mailto:other@lantern.example', ['PAGE']), ('tel:5550100', ['PAGE']), ('xmpp://help@lantern.example', ['PAGE']), ('/help@lantern.example', ['PAGE']), ('help@lantern.example', ['PAGE'])):
            with self.subTest(ref):
                self.swap('index.html', 'href="/help"', f'href="{ref}"')
                self.record(WEB, 'deployed', sha256=self.digest()[Path('index.html')][1])
                self.compare(*codes, private=())
                self.others_match(WEB, *['page.support'] if codes else [])
                self.swap('index.html', f'href="{ref}"', 'href="/help"')

    def test_the_same_links_written_another_way(self):
        self.swap('index.html', 'href="/help"', 'href=" MAILTO:help@lantern.example?subject=Hi"')
        self.swap('index.html', 'href="/privacy"', f'href="{URL}privacy/"')
        self.swap('index.html', 'rel="icon"', 'rel="shortcut icon"')
        self.swap('index.html', 'sizes="32x32"', 'sizes="32X32"')
        self.swap('index.html', '<body>', '<body><a rel="icon" href="/help">Icons</a>')
        self.claim(WEB, lambda c: c['facts'].update(support='help@lantern.example'))
        self.head('index.html', '<base href="/de/">')
        self.record(WEB, 'deployed', sha256=self.digest()[Path('index.html')][1])
        self.compare()
        self.others_match(WEB)
        self.swap('index.html', 'href="/terms"', 'href="terms"')
        self.record(WEB, 'deployed', sha256=self.digest()[Path('index.html')][1])
        self.compare('PAGE')  # counted from the base
        self.claim(WEB, lambda c: c['facts'].update(legal=URL + 'de/terms'))
        self.compare()
        self.swap('index.html', '<base href="/de/">', '<base href="http://[">')
        self.claim(WEB, lambda c: c['facts'].update(legal=URL + 'terms'))
        self.record(WEB, 'deployed', sha256=self.digest()[Path('index.html')][1])
        self.compare('META')  # the audit reports that base, and the links count from the page
        self.assertEqual((self.state(WEB, 'page.legal')[0], self.report['counts']['differs']), ('matches', 2))

    def test_a_package_that_says_something_else(self):
        for number, file, change, name in (
                (PWA, 'app.webmanifest', {'name': 'x'}, 'package.name'), (PWA, 'app.webmanifest', {'description': None}, 'package.description'),
                (PWA, 'app.webmanifest', {'id': '/'}, 'package.item'), (PWA, 'app.webmanifest', {'lang': 'fr'}, 'package.languages'),
                (PWA, 'app.webmanifest', {'name_localized': {'fr': 'x'}}, 'package.languages'),
                (PWA, 'app.webmanifest', {'icons': []}, 'package.icons'), (PWA, 'app.webmanifest', {'icons': 7}, 'package.icons'),
                (PWA, 'app.webmanifest', {'id': None, 'start_url': 'start'}, 'package.item'),
                (CHROME, 'chrome.json', {'name': 'x'}, 'package.name'), (CHROME, 'chrome.json', {'version': '1.3'}, 'package.version'),
                (CHROME, 'chrome.json', {'description': 5}, 'package.description'), (CHROME, 'chrome.json', {'icons': {'128': 'a.png'}}, 'package.icons'),
                (CHROME, 'chrome.json', {'icons': None}, 'package.icons'), (CHROME, 'chrome.json', {'icons': 7}, 'package.icons'), (CHROME, 'chrome.json', {'default_locale': 'fr'}, 'package.languages'),
                (FIGMA, 'figma.json', {'id': '43'}, 'package.item'), (FIGMA, 'figma.json', {'id': {}}, 'package.item'), (FIGMA, 'figma.json', {'name': 'x'}, 'package.name')):
            with self.subTest(file=file, change=change):
                self.data(file, lambda d: d.update(change))
                self.record(PWA, 'deployed', sha256=self.digest()[Path('app.webmanifest')][1])
                self.compare('PACKAGE', args=['--owner'], private=())
                self.others_match(number, name)
                if 'start_url' in change:  # it counts from the address of the manifest
                    self.assertEqual(self.answer(number, name)['observed'], f'"{URL}app/start"')
                if 'description' in change:
                    self.assertEqual((self.answer(number, name)['observed'], self.state(number, name)[1]), ('nothing', 'nothing is there'))
                self.restore()

    def test_what_a_package_leaves_open(self):
        for number, file, change, name, why in (
                (CHROME, 'chrome.json', {'name': '__MSG_name__'}, 'package.name', 'a translated text, which is not looked up'),
                (CHROME, 'chrome.json', {'default_locale': None}, 'package.languages', 'nothing was found that says it'),
                (PWA, 'app.webmanifest', {'lang': None}, 'package.languages', 'nothing was found that says it')):
            with self.subTest(change):
                self.data(file, lambda d: d.update(change))
                self.record(PWA, 'deployed', sha256=self.digest()[Path('app.webmanifest')][1])
                self.compare()
                self.others_match(number, name)
                self.assertEqual(self.state(number, name), ('unknown', why))
                self.restore()
        self.claim(CHROME, lambda c: c.pop('package'))
        self.compare()
        self.others_match(CHROME, 'package.name', 'package.description', 'package.languages', 'package.icons', 'package.version')
        self.assertEqual(self.state(CHROME, 'package.version'), ('unknown', 'no built package was given'))
        self.assertEqual(self.report['claims'][CHROME]['generated'], {'file': 'none', 'sha256': 'none'})
        self.assertEqual(self.answer(CHROME, 'package.version'), {'state': 'unknown', 'why': 'no built package was given', 'expected': '"1.2"', 'observed': 'nothing',
                                                                  'evidence': 'none', 'source': 'none', 'checked': 'never'})

    def test_the_words_for_the_icons_and_languages_of_an_app(self):
        found = reconcile.packaged('pwa', {
            'lang': 'en', 'name_localized': {'de': 'a'}, 'icons_localized': {'fr': []}, 'short_name_localized': 'x', 'launch_handler': {'client_mode': 'x'},
            'icons': [{'sizes': '16x16 32X32'}, {'sizes': 'any', 'purpose': 'any maskable'}, {'purpose': 'monochrome'}, {'sizes': 7, 'purpose': 8}, 'x']}, URL + 'm', URL)
        self.assertEqual((found['languages'], found['icons']), (['en', 'de', 'fr'], ['16x16 any', '32x32 any', 'any any', 'any maskable', 'unsized monochrome', '7 8']))

    def test_the_identity_of_an_app(self):
        """The table of https://www.w3.org/TR/appmanifest/#id-member, and a start that does not count."""
        host = 'https://example.com'
        for given, start, wanted in ((None, '/my-app/start', '/my-app/start'), (None, '/my-app/#here', '/my-app/'), ('', '/my-app/start', '/my-app/start'),
                                     ('/', '/my-app/start', '/'), ('foo', '/my-app/start', '/foo'), ('foo?x=y', '/my-app/start', '/foo?x=y'),
                                     ('foo#heading', '/my-app/start', '/foo'), ('./foo', '/my-app/start', '/foo'), ('../foo', '/my-app/start', '/foo'),
                                     (host + '/foo', '/my-app/start', '/foo'), ('https://anothersite.com/foo', '/my-app/start', '/my-app/start'),
                                     (7, '/my-app/start', '/my-app/start'), ('foo', 7, '/foo'), (None, 7, '/page'), ('foo', 'https://anothersite.com/', '/foo'),
                                     (None, 'https://anothersite.com/', '/page'), (None, '', '/page'), (None, None, '/page'), (None, 'http://[', '/page')):
            with self.subTest(id=given, start=start):
                m = {k: v for k, v in (('id', given), ('start_url', start)) if v is not None}
                self.assertEqual(reconcile.installed(m, host + '/files/m.json', host + '/page'), host + wanted)
        self.assertEqual(reconcile.installed({'start_url': '../go'}, host + '/a/files/m.json', host + '/page'), host + '/a/go')  # counts from the manifest

    def test_an_app_below_a_folder_of_its_host(self):
        def move(d):
            for r in d['routes']:
                r['path'] = '/trail' + r['path']
                r.update({'alternates': {k: '/trail' + v for k, v in r['alternates'].items()}} if 'alternates' in r else {})
        self.data('routes.json', move)
        self.data('input.json', lambda d: (d.update(deployment_path='/trail/'), d.pop('robots')))
        for name in ('index.html', 'de.html', 'guide.html', 'invite.html', 'sitemap.xml', 'llms.txt', 'evidence.json', 'claims.json', 'routes.json'):
            text = (self.site / name).read_text('utf-8')
            self.write(name, text.replace(URL, URL + 'trail/').replace('href="/', 'href="/trail/'))
        self.claim(WEB, lambda c: c.update(route='/trail/'))
        self.claim(PWA, lambda c: c.update(route='/trail/'))
        for given, wanted, advice in (('/trail/hike', URL + 'trail/hike', []), ('/trail', URL + 'trail', []), ('./', URL, ['APP_ID_SHARED']),
                                      ('/trailer', URL + 'trailer', ['APP_ID_SHARED'])):
            with self.subTest(given):
                self.data('app.webmanifest', lambda d: d.update(id=given, start_url='/trail/'))
                self.claim(PWA, lambda c: c['facts'].update(item=wanted))
                self.record(WEB, 'deployed', sha256=self.digest()[Path('index.html')][1])
                self.record(PWA, 'deployed', sha256=self.digest()[Path('app.webmanifest')][1])
                self.compare()
                self.others_match(PWA)
                self.assertEqual([a['code'] for a in self.report['advice']], advice)
        self.assertIn('ADVICE claim-2 APP_ID_SHARED id: It lies outside the folder', guard.run(reconcile, self.site / 'claims.json', '--as-of', DAY)[1])


class Pictures(Claims):
    def setUp(self):
        super().setUp()
        self.exported()

    def exported(self):
        """The folder that scripts/assets.py writes, with one entry made by its own function. An SVG needs no Pillow."""
        import assets
        plan = assets.load(guard.SKILL / 'examples/pictures/plan.json')
        name = next(name for name in plan['exports'] if name.endswith('.svg'))
        data, entry = assets.export(name, plan['exports'][name], plan, assets.Folder(guard.SKILL / 'examples/pictures'))
        card = (EXAMPLE / 'card.png').read_bytes()
        out = self.site / 'pictures/public'
        out.mkdir(parents=True)
        (out / 'mark.svg').write_bytes(data)
        (out / 'card.png').write_bytes(card)
        (self.site / 'mark.svg').write_bytes(data)
        self.write('pictures/exports.json', json.dumps({'exports': {
            'mark.svg': entry, 'card.png': {'asset': {'sha256': reconcile.sha(card)}}}}))
        self.claim(WEB, lambda c: c.update(pictures={'record': 'pictures/exports.json', 'used': {'card.png': URL + 'card.png', 'mark.svg': 'mark.svg'}}))

    def test_the_export_is_what_the_product_uses(self):
        self.compare()
        self.others_match(WEB)
        self.assertEqual([self.state(WEB, 'pictures.' + name)[0] for name in ('card.png', 'mark.svg')], ['matches', 'matches'])

    def test_another_picture_is_used(self):
        self.write('mark.svg', '<svg/>')
        self.compare('PICTURES')
        self.others_match(WEB, 'pictures.mark.svg')
        self.restore()
        self.exported()
        self.data('pictures/exports.json', lambda d: d['exports']['card.png']['asset'].update(sha256=reconcile.sha(b'new')))
        (self.site / 'pictures/public/card.png').write_bytes(b'new')
        self.compare('PICTURES')
        self.others_match(WEB, 'pictures.card.png')

    def test_the_export_was_changed_since(self):
        (self.site / 'pictures/public/mark.svg').write_text('<svg/>')
        self.write('mark.svg', '<svg/>')
        self.compare('PICTURES')
        self.assertEqual(self.state(WEB, 'pictures.mark.svg'), ('differs', 'the exported file was changed since'))

    def test_a_picture_of_a_store_item(self):
        """Without an audit, and without a trace of the files in a shared report."""
        self.claim(CHROME, lambda c: c.update(pictures={'record': 'pictures/exports.json', 'used': {'mark.svg': 'mark.svg'}}))
        self.data('claims.json', lambda d: d.update(claims=[d.pop('audit') and d['claims'][CHROME]]))
        self.compare(private=('exports.json', 'chrome.json'))
        self.assertEqual((self.report['result'], self.answer(0, 'pictures.mark.svg')['source']), ('matches', 'named'))

    def test_an_address_without_a_record(self):
        self.claim(WEB, lambda c: c['pictures']['used'].update({'card.png': URL + 'other.png'}))
        self.compare()
        self.assertEqual(self.state(WEB, 'pictures.card.png'), ('unknown', 'nothing was found that says it'))

    def test_a_record_that_is_none(self):
        for text in ('[]', '{}', '{"exports": {"card.png": {"asset": {}}}}', '{"exports": {"card.png": {"asset": {"sha256": 7}}}}', '{"exports": {"card.png": 7}}'):
            self.write('pictures/exports.json', text)
            self.invalid('pictures.record: is no record of scripts/assets.py, or it lacks a picture that is used')
        (self.site / 'pictures/exports.json').unlink()
        self.invalid('pictures.record: the file is missing')


class Private(Claims):
    def test_a_private_claim_leaves_no_trace(self):
        clean = self.compare()
        secret = {'channel': 'chrome', 'audience': 'private', 'address': 'https://store.example/SENTINEL', 'package': 'SENTINEL.json', 'facts': {'name': 'SENTINEL', 'version': '9.9'}}
        self.data('claims.json', lambda d: d['claims'].insert(0, secret))
        self.assertEqual(self.compare(), clean)
        self.write('SENTINEL.json', '{"name": "Another"}')
        self.compare('PACKAGE', args=['--owner'], private=())
        self.assertEqual((len(self.report['claims']), self.answer(0, 'package.name')['observed'], self.report['owner']), (5, '"Another"', True))

    def test_what_a_shared_report_may_quote(self):
        """Whatever a record or a file holds beside the claims, a shared report only says that something is there."""
        hidden = reconcile.audit.HIDDEN
        self.record(WEB, 'preview', title='SENTINEL', description='SENTINEL')
        self.record(WEB, 'canonical', selected=URL + 'vault')
        self.record(WEB, 'indexed', at=URL + 'invite')
        self.record(CHROME, 'listing', name='SENTINEL', support=URL + 'SENTINEL', version='1.1')
        self.record(CHROME, 'store', version='7.7.7', item='SENTINEL')
        self.record(CHROME, 'store', source='/SENTINEL/mail')
        self.claim(CHROME, lambda c: c['authority'].update(source='SENTINEL'))
        self.data('chrome.json', lambda d: d.update(name='SENTINEL'))
        self.compare('PREVIEW', 'CANONICAL', 'INDEXED', 'LISTING', 'STORE', 'PACKAGE')
        for number, name in ((WEB, 'preview.title'), (WEB, 'canonical'), (WEB, 'indexed'), (CHROME, 'listing.name'), (CHROME, 'listing.support'),
                             (CHROME, 'store.version'), (CHROME, 'store.item'), (CHROME, 'package.name')):
            self.assertEqual(self.answer(number, name)['observed'], hidden, name)
        self.assertEqual(self.answer(CHROME, 'listing.version')['observed'], '"1.1"')  # everybody can see it on the public page
        self.assertEqual((self.answer(CHROME, 'store.item')['source'], self.report['claims'][CHROME]['source']), ('named', {'state': 'named', 'value': 'named'}))
        self.compare('PREVIEW', 'CANONICAL', 'INDEXED', 'LISTING', 'STORE', 'PACKAGE', args=['--owner'], private=())
        self.assertEqual((self.answer(WEB, 'canonical')['observed'], self.answer(CHROME, 'store.item')['source']), (f'"{URL}vault"', '/SENTINEL/mail'))

    def test_a_private_route_before_the_public_ones(self):
        """The rows of the audit leave it out, so they have to be matched without it."""
        self.data('routes.json', lambda d: d['routes'].insert(0, d['routes'].pop()))
        self.compare()
        self.assertEqual(self.state(WEB, 'page'), ('matches', 'the audit of route-1'))
        self.head('index.html', '<title>Pack for a night hike</title>')
        self.compare('META', 'DEPLOYED')
        self.assertEqual(self.state(WEB, 'page'), ('differs', 'the audit of route-1'))

    def test_only_public_pages_can_be_claimed(self):
        for path in ('/invite', '/vault', '/SENTINEL'):
            self.claim(WEB, lambda c: c.update(route=path))
            self.invalid('claim-1.route: must be an indexable route of the audit')


class Offline(Claims):
    def test_addresses_are_never_opened(self):
        out = 'https://outside.invalid/'
        self.claim(CHROME, lambda c: c.update(address=out))
        self.claim(PWA, lambda c: c.update(address=out + 'm'))
        self.claim(WEB, lambda c: c.update(sitemap=out + 'sitemap.xml'))
        self.compare('PAGE', private=())
        self.assertTrue(guard.opened)
        self.assertTrue(all(Path(p).is_relative_to(self.site) for p in guard.opened), guard.opened)

    def test_files_stay_below_the_folder(self):
        (self.site.parent / 'chrome.json').write_text('{}')
        (self.site / 'link.json').symlink_to(self.site / 'chrome.json')
        for name, why in (('../chrome.json', 'name a file below the folder'), (str(self.site / 'chrome.json'), 'name a file below the folder'),
                          (URL + 'chrome.json', 'name a file below the folder'), ('link.json', 'a link is not followed'), ('none.json', 'the file is missing')):
            with self.subTest(name):
                self.claim(CHROME, lambda c: c.update(package=name))
                self.invalid('package: ' + why)
        self.restore()
        (self.site.parent / 'input.json').write_text((self.site / 'input.json').read_text('utf-8'), 'utf-8')
        self.data('claims.json', lambda d: d.update(audit='../input.json'))
        self.invalid('audit: name a file below the folder')


class Input(Claims):
    def test_what_each_channel_takes(self):
        needs = {'web': 'needs route and takes route, sitemap', 'pwa': 'needs address, package, route and takes address, package, route',
                 'chrome': 'needs none and takes address, package', 'figma': 'needs none and takes address, package'}
        for number, channel, change in (
                (WEB, 'web', lambda c: c.pop('route')), (WEB, 'web', lambda c: c.update(package='chrome.json')), (WEB, 'web', lambda c: c.update(address=URL)),
                (PWA, 'pwa', lambda c: c.pop('route')), (PWA, 'pwa', lambda c: c.pop('package')), (PWA, 'pwa', lambda c: c.pop('address')),
                (PWA, 'pwa', lambda c: c.update(sitemap=URL)), (CHROME, 'chrome', lambda c: c.update(route='/')), (CHROME, 'chrome', lambda c: c.update(sitemap=URL)),
                (FIGMA, 'figma', lambda c: c.update(route='/')), (FIGMA, 'figma', lambda c: c.update(sitemap=URL))):
            with self.subTest(channel=channel):
                self.claim(number, change)
                self.invalid(f'input.claims[{number}]: a {channel} claim {needs[channel]}')
                self.restore()

    def test_wrong_claims_name_the_place(self):
        day = 'must be YYYY-MM-DD, or YYYY-MM-DDTHH:MMZ'
        for number, change, message in (
                (WEB, lambda c: c['facts'].update(version='1'), 'facts.version: does not apply to web'),
                (PWA, lambda c: c['facts'].update(support=URL), 'facts.support: does not apply to pwa'),
                (CHROME, lambda c: c['facts'].update(legal=URL), 'facts.legal: does not apply to chrome'),
                (FIGMA, lambda c: c['facts'].update(icons=['128']), 'facts.icons: does not apply to figma'),
                (WEB, lambda c: c['records'].update(listing={}), 'records.listing: is no question for web'),
                (PWA, lambda c: c['records'].update(indexed={}), 'records.indexed: is no question for pwa'),
                (CHROME, lambda c: c['records'].update(deployed={}), 'records.deployed: is no question for chrome'),
                (FIGMA, lambda c: c['records'].update(preview={}), 'records.preview: is no question for figma'),
                (WEB, lambda c: c.update(sitemap='sitemap.xml'), 'sitemap: must be a complete https address'),
                (PWA, lambda c: c.update(address='http://lantern.example/m'), 'address: must be a complete https address'),
                (WEB, lambda c: c['facts'].update(support='help'), 'support: must be a complete https address'),
                (WEB, lambda c: c['facts'].update(privacy='help@lantern.example'), 'privacy: must be a complete https address'),
                (WEB, lambda c: c['facts'].update(legal='http://[SENTINEL'), 'legal: must be a complete https address'),
                (WEB, lambda c: c['records']['deployed'].update(checked='yesterday'), f'records.deployed.checked: {day}'),
                (WEB, lambda c: c['records']['deployed'].update(checked='2026-13-01'), f'records.deployed.checked: {day}'),
                (WEB, lambda c: c['records']['deployed'].update(checked='2026-12-27T24:00Z'), f'records.deployed.checked: {day}'),
                (WEB, lambda c: c['records']['deployed'].update(validThrough='2026-12-27 SENTINEL'), f'records.deployed.validThrough: {day}'),
                (WEB, lambda c: c['records']['deployed'].update(validThrough='2026-12-26'), 'records.deployed: validThrough lies before checked')):
            with self.subTest(message):
                self.claim(number, change)
                self.invalid(f'input.claims[{number}]' + ('.' + message))
                self.restore()
        for number, channel in ((0, 'web'), (0, 'pwa')):
            self.data('claims.json', lambda d: (d.pop('audit'), d.update(claims=[c for c in d['claims'] if c['channel'] == channel])))
            self.invalid(f'input.claims[{number}]: a {channel} claim needs the audit')
            self.restore()

    def test_a_day_with_or_without_a_time(self):
        for checked in ('2026-12-27', '2026-12-27T00:00Z', '2026-12-28T23:59Z'):
            self.record(WEB, 'deployed', checked=checked)
            self.compare()
            self.assertEqual((self.answer(WEB, 'deployed')['checked'], self.state(WEB, 'deployed')[0]), (checked, 'matches'))

    def test_a_package_that_is_no_manifest(self):
        bad = 'package: not valid JSON, or one key is there twice'
        for text, message in (('[1]', 'package: must be a JSON object'), ('{', 'package: not valid JSON, or one key is there twice'),
                              ('{"name": "a", "name": "b"}', 'package: not valid JSON, or one key is there twice')):
            self.write('chrome.json', text)
            self.invalid(message)
        (self.site / 'chrome.json').write_bytes(b'{"name": "\xff"}')
        self.invalid(bad)

    def test_the_audit_must_be_readable(self):
        self.data('routes.json', lambda d: d['routes'][2].pop('title'))
        self.invalid('content.routes[2]: title is missing')


class Contract(Claims):
    """Every rule of references/reconcile.schema.json, written out here: a rule that goes from the schema must not take its case along."""
    LOOK = {'at': 'string', 'evidence': 'string', 'source': 'string', 'checked': 'string', 'validThrough': 'string', 'unavailable': 'boolean'}
    # place in the message, way to the object, required fields, optional fields
    OBJECTS = (
        ('input', (), {'version': 'integer', 'claims': 'array'}, {'audit': 'string'}),
        ('input.claims[0]', ('claims', 0), {'channel': 'string', 'audience': 'string'},
         {'authority': 'object', 'route': 'string', 'package': 'string', 'address': 'string', 'sitemap': 'string', 'facts': 'object', 'pictures': 'object', 'records': 'object'}),
        ('input.claims[0].authority', ('claims', 0, 'authority'), {}, {'source': 'string', 'revision': 'string'}),
        ('input.claims[0].facts', ('claims', 0, 'facts'), {},
         {'item': 'string', 'name': 'string', 'description': 'string', 'languages': 'array', 'icons': 'array', 'version': 'string', 'support': 'string', 'privacy': 'string', 'legal': 'string'}),
        ('input.claims[0].pictures', ('claims', 0, 'pictures'), {'record': 'string', 'used': 'object'}, {}),
        ('input.claims[0].records', ('claims', 0, 'records'), {},
         {'deployed': 'object', 'preview': 'object', 'fetched': 'object', 'processed': 'object', 'indexed': 'object', 'canonical': 'object', 'listing': 'object', 'store': 'object'}),
        ('input.claims[0].records.deployed', ('claims', 0, 'records', 'deployed'), {}, {**LOOK, 'sha256': 'string'}),
        ('input.claims[0].records.preview', ('claims', 0, 'records', 'preview'), {}, {**LOOK, 'title': 'string', 'description': 'string', 'sha256': 'string'}),
        ('input.claims[0].records.fetched', ('claims', 0, 'records', 'fetched'), {}, {**LOOK, 'fetched': 'boolean'}),
        ('input.claims[0].records.processed', ('claims', 0, 'records', 'processed'), {}, {**LOOK, 'processed': 'boolean'}),
        ('input.claims[0].records.indexed', ('claims', 0, 'records', 'indexed'), {}, {**LOOK, 'indexed': 'boolean'}),
        ('input.claims[0].records.canonical', ('claims', 0, 'records', 'canonical'), {}, {**LOOK, 'selected': 'string'}),
        ('input.claims[0].records.listing', ('claims', 0, 'records', 'listing'), {},
         {**LOOK, 'public': 'boolean', 'item': 'string', 'name': 'string', 'description': 'string', 'languages': 'array', 'version': 'string', 'support': 'string', 'privacy': 'string'}),
        ('input.claims[0].records.store', ('claims', 0, 'records', 'store'), {}, {**LOOK, 'item': 'string', 'version': 'string', 'state': 'string'}))
    KINDS = 'public-page, preview, dashboard, receipt, markup, manifest, note'
    CHOICES = (
        (('version',), 2, '1'), (('claims', 0, 'channel'), 'ios', 'web, pwa, chrome, figma'), (('claims', 0, 'channel'), 'macos', 'web, pwa, chrome, figma'),
        (('claims', 0, 'channel'), 'android', 'web, pwa, chrome, figma'), (('claims', 0, 'audience'), 'Private', 'public, private'),
        (('claims', 0, 'records', 'deployed', 'evidence'), 'rumor', KINDS), (('claims', 0, 'records', 'preview', 'evidence'), 'rumor', KINDS),
        (('claims', 0, 'records', 'fetched', 'evidence'), 'rumor', KINDS), (('claims', 0, 'records', 'processed', 'evidence'), 'rumor', KINDS),
        (('claims', 0, 'records', 'indexed', 'evidence'), 'rumor', KINDS), (('claims', 0, 'records', 'canonical', 'evidence'), 'rumor', KINDS),
        (('claims', 0, 'records', 'listing', 'evidence'), 'rumor', KINDS), (('claims', 0, 'records', 'store', 'evidence'), 'rumor', KINDS),
        (('claims', 0, 'records', 'store', 'state'), 'staged', 'draft, in-review, approved, published, rejected, taken-down'))
    NOT_EMPTY = (('claims',), ('claims', 0, 'facts', 'languages'), ('claims', 0, 'facts', 'icons'), ('claims', 0, 'records', 'listing', 'languages'))
    ITEMS = ((('claims', 0), 'object'), (('claims', 0, 'facts', 'languages', 0), 'string'), (('claims', 0, 'facts', 'icons', 0), 'string'),
             (('claims', 0, 'records', 'listing', 'languages', 0), 'string'), (('claims', 0, 'pictures', 'used', 'a.png'), 'string'))
    WRONG = {'integer': '1', 'string': 7, 'object': 'x', 'array': 'x', 'boolean': 'true'}

    @staticmethod
    def place(way):
        text = 'input' + ''.join(f'[{step}]' if isinstance(step, int) else '.' + step for step in way)
        return text.replace('.used.a.png', '.used.*')

    def refuse(self, way, change, message):
        with self.subTest(message):
            value = d = copy.deepcopy(self.full)
            for step in way:
                value = value[step]
            change(value)
            self.write('claims.json', json.dumps(d))
            self.invalid(message)

    def test_every_rule_of_the_schema(self):
        self.full = json.loads((self.site / 'claims.json').read_text('utf-8'))
        records = {question: {} for question in ('deployed', 'preview', 'fetched', 'processed', 'indexed', 'canonical', 'listing', 'store')}
        records['listing'] = {'languages': ['en']}
        self.full['claims'][0].update(authority={}, records=records, pictures={'record': 'a', 'used': {'a.png': 'a'}})
        self.full['claims'][0]['facts'].update(languages=['en'])
        self.write('claims.json', json.dumps(self.full))
        self.invalid('input.claims[0].records.listing: is no question for web')  # the schema has no objection
        for place, way, required, optional in self.OBJECTS:
            self.assertEqual(place, self.place(way))
            for field in required:
                self.refuse(way, lambda d: d.pop(field), f'{place}: {field} is missing')
            for field, kind in {**required, **optional}.items():
                self.refuse(way, lambda d: d.update({field: self.WRONG[kind]}), f'{place}.{field}: must be of type {kind}')
            self.refuse(way, lambda d: d.update(SENTINEL='x'), f'{place}: holds a field that the contract does not know')
        for way, wrong, choices in self.CHOICES:
            self.refuse(way[:-1], lambda d: d.update({way[-1]: wrong}), f'{self.place(way)}: must be one of {choices}')
        for way in self.NOT_EMPTY:
            self.refuse(way[:-1], lambda d: d.update({way[-1]: []}), f'{self.place(way)}: is empty')
        for way, kind in self.ITEMS:
            self.refuse(way[:-1], lambda d: d.__setitem__(way[-1], self.WRONG[kind]), f'{self.place(way)}: must be of type {kind}')
        self.write('claims.json', '[]')
        self.invalid('input: must be of type object')

    def test_the_schema_has_no_rule_without_a_case(self):
        objects, choices, filled, items = {}, {}, set(), {}

        def walk(spec, place):
            self.assertLessEqual(set(spec), {'$schema', 'title', 'description', 'type', 'required', 'properties', 'additionalProperties', 'enum', 'minItems', 'items'}, place)
            if 'enum' in spec:
                choices[place] = ', '.join(map(str, spec['enum']))
            if spec.get('minItems'):
                filled.add(place)
            if 'items' in spec:
                items[place + '[]'] = spec['items']['type']
                walk(spec['items'], place + '[]')
            if spec.get('additionalProperties'):
                items[place + '.*'] = spec['additionalProperties']['type']
            if 'properties' in spec:
                objects[place] = (set(spec.get('required', [])), {k: v['type'] for k, v in spec['properties'].items()})
                for key, child in spec['properties'].items():
                    walk(child, f'{place}.{key}')
        walk(reconcile.SCHEMA, 'input')

        def plain(way):
            return re.sub(r'\[\d\]', '[]', self.place(way))
        self.assertEqual(objects, {plain(way): (set(must), {**must, **may}) for _, way, must, may in self.OBJECTS})
        self.assertEqual(choices, {plain(way): values for way, _, values in self.CHOICES})
        self.assertEqual(filled, {plain(way) for way in self.NOT_EMPTY})
        self.assertEqual(items, {plain(way): kind for way, kind in self.ITEMS})


class Profiles(unittest.TestCase):
    """references/channels.json: what each channel has, with the pages behind it."""
    PROFILE = json.loads((guard.SKILL / 'references/channels.json').read_text('utf-8'))

    def test_the_channels_and_what_is_not_covered(self):
        self.assertEqual(list(self.PROFILE['channels']), ['web', 'pwa', 'chrome', 'figma'])
        self.assertEqual(self.PROFILE['not_covered'], ['ios', 'macos', 'android'])

    def test_every_page_has_its_day(self):
        for name, profile in self.PROFILE['channels'].items():
            self.assertTrue(profile['pages'] and profile['unknown'], name)
            for page in profile['pages']:
                self.assertEqual(set(page), {'url', 'read', 'takes'})
                self.assertRegex(page['url'], r'^https://(developers\.google\.com|support\.google\.com|www\.w3\.org|developer\.chrome\.com|developers\.figma\.com|help\.figma\.com)/')
                self.assertGreaterEqual(dt.date.fromisoformat(page['read']), dt.date(2026, 12, 31))

    def test_every_field_says_where_it_is_or_why_not(self):
        where = {
            'web': {'item': ['audit'], 'name': ['audit'], 'description': ['audit'], 'languages': ['audit'], 'icons': ['page'], 'version': [],
                    'support': ['page'], 'privacy': ['page'], 'legal': ['page']},
            'pwa': {'item': ['package'], 'name': ['audit', 'package'], 'description': ['package'], 'languages': ['package'], 'icons': ['package'], 'version': [],
                    'support': [], 'privacy': [], 'legal': []},
            'chrome': {'item': ['listing'], 'name': ['package', 'listing'], 'description': ['package', 'listing'], 'languages': ['package', 'listing'],
                       'icons': ['package'], 'version': ['package', 'listing'], 'support': ['listing'], 'privacy': ['listing'], 'legal': []},
            'figma': {'item': ['package', 'listing'], 'name': ['package', 'listing'], 'description': ['listing'], 'languages': [], 'icons': [], 'version': ['listing'],
                      'support': ['listing'], 'privacy': ['listing'], 'legal': []}}
        for name, fields in where.items():
            profile = self.PROFILE['channels'][name]['fields']
            self.assertEqual({k: v['in'] for k, v in profile.items()}, fields, name)
            self.assertTrue(all(v['note'] for v in profile.values()))


if __name__ == '__main__':
    unittest.main()
