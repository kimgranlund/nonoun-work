// Offline. Every store, item and address here is made up.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { after, test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { day, digest, order, problems, reconcile, render } from '../scripts/reconcile.mjs'

const here = (path) => fileURLToPath(new URL(path, import.meta.url))
const load = (path) => JSON.parse(readFileSync(here(path), 'utf8'))
const SCRIPT = here('../scripts/reconcile.mjs')
const TODAY = '2026-06-10'
const ONE = '1'.repeat(64)
const TWO = '2'.repeat(64)
const at = (fields) => ({ from: 'made up', read: TODAY, ...fields })
const PUBLIC = at({ version: '1.4.0', status: 200, installable: true })
const page = (fields) => ({ what: 'The page', kind: 'link', at: 'https://clip.example/', needs: ['store'], says: 'available', status: 200, read: TODAY, ...fields })

/** A record with one channel "store". */
const store = (channel, pages = [], rest = {}) => ({ asOf: TODAY, channels: [{ id: 'store', ...channel }], pages, ...rest })
/** The judgement of a record that must be valid. */
function judge(made) {
  const record = JSON.parse(JSON.stringify(made)) // as from a file: a field set to undefined is not there
  assert.deepEqual(problems(record), [])
  const result = reconcile(record)
  return { ...result, store: result.channels[0], found: result.channels[0].found.map((f) => f.text), text: render(record, result).text }
}
const facts = (channel, rest) => judge(store(channel, [], rest)).store.rows
const verdict = (fields, channel = {}) => judge(store(channel, [page(fields)])).pages[0].verdict

test('nothing read: every row is unverified, with who and the exact step', () => {
  const { text } = judge(store({ name: 'Shop | one' }))
  assert.equal(text, `# Release reconciliation: no name, 2026-06-10

## Shop | one

Public: unknown. A source version, a receipt, a dashboard or another channel does not prove it.

| What | Value | Read at | Read on |
|---|---|---|---|
| Source revision | unverified: not read: revision | to check (maintainer): In the repository run \`git rev-parse <tag or branch>\` and note the version in the manifest of that revision. |  |
| Build inputs | unverified: not read: inputs | to check (maintainer): Note the revision, the build command and the lockfile that this artifact came from. |  |
| Artifact digest | unverified: not read: digest | to check (maintainer): Run \`shasum -a 256 <archive>\` on the kept archive. A new build is not that archive. |  |
| Submission receipt | unverified: not read: version | to check (publisher account): Find the confirmation of the submission and note its version, item, date and digest. |  |
| Signed-in status | unverified: not read: state | to check (publisher account): Sign in, open this item and note version, state, rollout and date. Change nothing. |  |
| Public installability | unverified: not read: status | to check (anyone): Open the public page in a private window and note its answer, item, version and whether it offers the install. |  |
| Site links | unverified: none recorded | to check (site owner): List what names this channel on the site, in the documentation and in the listings. |  |
| Support docs | unverified: none recorded | to check (site owner): List what names this channel on the site, in the documentation and in the listings. |  |
| Latest monitor evidence | unverified: not read: result | to check (maintainer): Open the last run of the monitor that exists and note result and date. Start no new one. |  |

Discrepancies:

- none among the facts that were read

Next safe action (anyone): Open the public page in a private window and note its answer, item, version and whether it offers the install.

## Unverified

| What | Why | Who | Step that would check it |
|---|---|---|---|
| Shop \\| one, Source revision | not read: revision | maintainer | In the repository run \`git rev-parse <tag or branch>\` and note the version in the manifest of that revision. |
| Shop \\| one, Build inputs | not read: inputs | maintainer | Note the revision, the build command and the lockfile that this artifact came from. |
| Shop \\| one, Artifact digest | not read: digest | maintainer | Run \`shasum -a 256 <archive>\` on the kept archive. A new build is not that archive. |
| Shop \\| one, Submission receipt | not read: version | publisher account | Find the confirmation of the submission and note its version, item, date and digest. |
| Shop \\| one, Signed-in status | not read: state | publisher account | Sign in, open this item and note version, state, rollout and date. Change nothing. |
| Shop \\| one, Public installability | not read: status | anyone | Open the public page in a private window and note its answer, item, version and whether it offers the install. |
| Shop \\| one, Site links | none recorded | site owner | List what names this channel on the site, in the documentation and in the listings. |
| Shop \\| one, Support docs | none recorded | site owner | List what names this channel on the site, in the documentation and in the listings. |
| Shop \\| one, Latest monitor evidence | not read: result | maintainer | Open the last run of the monitor that exists and note result and date. Start no new one. |

Discrepancies: 0. Unverified: 9.`)
})

test('everything read and in agreement: a full table, nothing to do, exit 0', () => {
  const full = {
    item: 'item-1',
    source: at({ version: '1.4.0', revision: 'aaaaaaa1' }),
    build: at({ inputs: 'npm ci\nnpm run zip' }),
    artifact: at({ version: '1.4.0', digest: ONE }),
    receipts: [at({ version: '1.4.0', item: 'item-1', digest: ONE, revision: 'aaaaaaa1', submitted: '2026-06-01' })],
    dashboard: at({ version: '1.4.0', state: 'published', rollout: 100 }),
    public: at({ version: '1.4.0', item: 'item-1', status: 200, installable: true, digest: ONE }),
    monitor: at({ result: 'green' }),
  }
  const record = store(full, [page({ from: 'the footer' }), page({ what: 'Help', kind: 'support' })], { project: 'Clip', maxAgeDays: 3 })
  const { text } = judge(record)
  for (const expected of [
    '# Release reconciliation: Clip, 2026-06-10', 'Public: 1.4.0.',
    '| Source revision | 1.4.0, aaaaaaa1 | made up | 2026-06-10 |',
    '| Build inputs | npm ci npm run zip | made up | 2026-06-10 |',
    `| Artifact digest | 1.4.0, sha256:${ONE} | made up | 2026-06-10 |`,
    `| Submission receipt | 1.4.0, item-1, submitted 2026-06-01, aaaaaaa1, sha256:${ONE} | made up | 2026-06-10 |`,
    '| Signed-in status | 1.4.0, published, rollout 100% | made up | 2026-06-10 |',
    '| Public installability | 1.4.0, item-1, answered 200, offers the install | made up | 2026-06-10 |',
    '| Site links | The page: agrees | the footer | 2026-06-10 |',
    '| Support docs | Help: agrees | https://clip.example/ | 2026-06-10 |',
    '| Latest monitor evidence | green | made up | 2026-06-10 |',
    '- none among the facts that were read', 'Next safe action (nobody): Nothing to do.',
    'Discrepancies: 0. Unverified: 0.',
  ]) assert.ok(text.split('\n').includes(expected), expected)
  assert.ok(!text.includes('| What | Why |'))
  assert.ok(!text.includes('Rollout at'))
  assert.ok(!text.includes('Depends on no channel'))
  assert.equal(run(record).status, 0)
})

test('a value without its details says so', () => {
  const rows = facts({
    source: at({ revision: 'aaaaaaa1' }), artifact: at({ digest: ONE }), receipts: [at({ version: '1.4.0' })],
    dashboard: at({ state: 'draft' }), public: at({ status: 200, installable: false }),
  })
  assert.equal(rows.source.value, 'no version, aaaaaaa1')
  assert.equal(rows.artifact.value, `no version, sha256:${ONE}`)
  assert.equal(rows.receipts[0].value, '1.4.0, no digest')
  assert.equal(rows.dashboard.value, 'no version, draft')
  assert.equal(rows.public.value, 'no version, answered 200, offers no install')
})

test('a source version never proves a publication', () => {
  const channel = {
    source: at({ version: '1.5.0', revision: 'aaaaaaa1' }), artifact: at({ version: '1.5.0', digest: ONE }),
    receipts: [at({ version: '1.5.0', digest: ONE })], dashboard: at({ version: '1.5.0', state: 'approved' }),
  }
  const { store: judged, pages, text } = judge(store(channel, [page()]))
  assert.equal(judged.live, null)
  assert.equal(judged.version, undefined)
  assert.equal(pages[0].verdict, 'blocked, store is not shown to be public')
  assert.match(text, /Public: unknown\. A source version/)
  assert.equal(judge(store({ dashboard: at({ version: '1.5.0', state: 'published' }) }, [page()])).pages[0].verdict, 'blocked, store is not shown to be public')
})

test('an approved channel never unblocks another one', () => {
  const record = { asOf: TODAY, channels: [{ id: 'store', public: PUBLIC }, { id: 'plugin' }], pages: [
    page({ what: 'own' }), page({ what: 'other', needs: ['plugin'] }), page({ what: 'both', needs: ['store', 'plugin'] }),
    page({ what: 'both later', needs: ['plugin', 'store'], says: 'coming' }),
  ] }
  const { channels, pages } = judge(record)
  assert.deepEqual(channels.map((c) => c.live), [true, null])
  assert.deepEqual(pages.map((p) => p.verdict), ['agrees', 'blocked, plugin is not shown to be public', 'blocked, plugin is not shown to be public', 'agrees'])
  assert.equal(pages[1].next, 'Read the public page of plugin first. Add no such claim before that.')
  const rows = render(record, { channels, pages }).text.split('\n').filter((l) => l.startsWith('| Site links'))
  assert.deepEqual(rows.map((l) => l.match(/links \| ([^:]+):/)[1]), ['own', 'both', 'both later', 'other', 'both', 'both later'])
  const { pages: none } = judge({ ...record, channels: [{ id: 'store' }, { id: 'plugin' }] })
  assert.equal(none[2].verdict, 'blocked, store and plugin is not shown to be public')
})

test('fixture: a stale receipt is flagged', () => {
  const { found, text } = judge(load('fixtures/stale-receipt.json'))
  assert.deepEqual(found, ['Stale receipt: it names 1.4.0, and 1.5.0 is public.'])
  assert.ok(text.includes('Next safe action (publisher account): Find the receipt of 1.5.0. Until then nothing ties the public version to an archive.'))
})

test('fixture: a confirmed listing names exactly the links and artwork to look at again', () => {
  const { pages, text } = judge(load('fixtures/listing-confirmed.json'))
  assert.deepEqual(pages.filter((p) => p.next).map((p) => `${p.page.what}: ${p.verdict}`), [
    'Line on the home page: look again, its channel is public now',
    'Cover picture: look again, its channel is public now',
    'Help section: look again, its channel is public now',
    'Listing picture of release 1: look again, it names 1 and 2 is public',
  ])
  assert.deepEqual(pages.filter((p) => !p.next).map((p) => p.verdict), ['agrees', 'agrees', 'may go live, it depends on no channel', 'may go live, it depends on no channel'])
  assert.ok(text.split('\n').includes('- Line on the home page: look again, its channel is public now. Next (site owner): Make a fresh install, then update it.'))
  assert.ok(text.includes('Next (site owner): Correct the version or the picture.'))
  assert.ok(text.includes('## Depends on no channel\n\n- Sample file: may go live, it depends on no channel.\n- Web demo: may go live, it depends on no channel.'))
})

test('the same listing in review: install claims stay blocked, the rest may go live', () => {
  const record = load('fixtures/listing-confirmed.json')
  record.channels[0] = { id: 'plugin', dashboard: at({ version: '2', state: 'in review' }) }
  const { pages, text } = judge(record)
  assert.deepEqual(pages.map((p) => p.verdict), [
    'agrees', 'agrees', 'agrees', 'blocked, plugin is not shown to be public', 'blocked, plugin is not shown to be public', 'agrees',
    'may go live, it depends on no channel', 'may go live, it depends on no channel',
  ])
  assert.ok(text.includes('In review: submit nothing, and change nothing of the item.'))
})

test('the next action: a discrepancy first, then the review, then what is unread', () => {
  const next = (channel, pages) => judge(store(channel, pages)).text.match(/Next safe action .*/)[0]
  const review = at({ version: '1.5.0', state: 'in review' })
  assert.equal(next({ dashboard: review }), 'Next safe action (the store): Wait for the review.')
  assert.equal(next({ dashboard: review }, [page({ owner: 'Marketing' })]), 'Next safe action (Marketing): Read the public page of store first. Add no such claim before that.')
  assert.equal(next({ dashboard: review }, [page()]), 'Next safe action (site owner): Read the public page of store first. Add no such claim before that.')
  assert.equal(next({ public: PUBLIC, source: at({ version: '2.0.0', revision: 'a' }) }, [page({ says: 'coming' })]), 'Next safe action (maintainer): Announce nothing but 1.4.0.')
  assert.equal(next({ public: PUBLIC }), 'Next safe action (maintainer): In the repository run `git rev-parse <tag or branch>` and note the version in the manifest of that revision.')
})

test('a fact counts only with its place and a real, past day', () => {
  const why = (fields, rest) => facts({ source: at({ revision: 'aaaaaaa1', ...fields }) }, rest).source.why
  assert.equal(why({}), undefined)
  assert.equal(facts({ source: { revision: 'a', read: TODAY } }).source.why, 'the record does not say where it was read')
  assert.equal(facts({ source: { revision: 'a', from: 'x' } }).source.why, 'the record does not say when it was read')
  assert.equal(why({ read: '10.06.2026' }), 'the record does not say when it was read')
  assert.equal(why({ read: '2026-02-30' }), 'the record does not say when it was read')
  assert.equal(why({ read: '2026-06-11' }), 'read on 2026-06-11, which is after the date of this record')
  assert.equal(why({ read: '2020-01-01' }), undefined, 'a commit does not age')
  const receipt = (submitted) => facts({ receipts: [at({ version: '1', submitted })] }).receipts[0].why
  assert.equal(receipt('2026-06-10'), undefined)
  assert.equal(receipt('2026-06-11'), 'submitted on 2026-06-11, which is no day before this record')
  assert.equal(receipt('last week'), 'submitted on last week, which is no day before this record')
})

test('old evidence: what can change by itself counts for 7 days, or as the record says', () => {
  const channel = (read) => ({ public: { ...PUBLIC, read }, dashboard: at({ state: 'published', read }), monitor: at({ result: 'green', read }) })
  const whys = (read, rest) => { const r = facts(channel(read), rest); return [r.public.why, r.dashboard.why, r.monitor.why] }
  assert.deepEqual(whys('2026-06-03'), [undefined, undefined, undefined])
  assert.deepEqual(whys('2026-06-02'), Array(3).fill('old evidence, read on 2026-06-02'))
  assert.deepEqual(whys('2026-06-02', { maxAgeDays: 8 }), [undefined, undefined, undefined])
  assert.deepEqual(whys('2026-06-09', { maxAgeDays: 0 }), Array(3).fill('old evidence, read on 2026-06-09'))
  assert.equal(judge(store({ public: { ...PUBLIC, read: '2026-06-02' } })).store.live, null)
  assert.equal(verdict({ read: '2026-06-02' }, { public: PUBLIC }), 'unverified: old evidence, read on 2026-06-02')
  const receipt = facts({ receipts: [at({ version: '1', read: '2020-01-01' })], build: at({ inputs: 'x', read: '2020-01-01' }), artifact: at({ digest: ONE, read: '2020-01-01' }) })
  assert.deepEqual([receipt.receipts[0].ok, receipt.build.ok, receipt.artifact.ok], [true, true, true])
})

test('the owner and the step of the record replace the general ones', () => {
  const own = { owner: 'Release desk', step: 'Ask for the ZIP of 1.4.0.' }
  assert.deepEqual((({ owner, step }) => ({ owner, step }))(facts({ artifact: own }).artifact), own)
  assert.deepEqual((({ owner, step }) => ({ owner, step }))(facts({ public: at({ status: 403, ...own }) }).public), own)
  const { text } = judge(store({}, [page({ status: 403, ...own }), page({ what: 'Gone', needs: [], status: 404, owner: 'Web team' })]))
  assert.ok(text.includes('| The page | it answered 403 | Release desk | Ask for the ZIP of 1.4.0. |'))
  assert.ok(text.includes('- Gone: broken, it answered 404. Next (Web team): Correct or remove the link.'))
})

test('the public page: what it answers, and for which item', () => {
  const live = (fields, item) => { const { store: s, found } = judge(store({ item, public: at({ version: '1.4.0', installable: true, ...fields }) })); return [s.live, s.rows.public.why, found] }
  assert.deepEqual(live({ status: 200 }), [true, undefined, []])
  assert.deepEqual(live({ status: 404 }), [false, undefined, []])
  assert.deepEqual(live({ status: 410 }), [false, undefined, []])
  assert.deepEqual(live({ status: 403 }), [null, 'the page answered 403, which says nothing about the release', []])
  assert.deepEqual(live({ status: 503 }), [null, 'the page answered 503, which says nothing about the release', []])
  assert.deepEqual(live({ status: 200, installable: false }), [false, undefined, []])
  assert.deepEqual(live({ status: 200, item: 'item-1' }, 'item-1'), [true, undefined, []])
  assert.deepEqual(live({ status: 200 }, 'item-1'), [null, 'the record does not say which item the page is about', []])
  assert.deepEqual(live({ status: 200, item: 'item-2' }, 'item-1'), [null, 'the page is about item-2, not item-1', ['The public page is about item-2, not item-1.']])
  const quiet = judge(store({ public: at({ version: '1.4.0', status: 200 }) }))
  assert.equal(quiet.store.live, null)
  assert.equal(quiet.store.rows.public.why, 'the record does not say whether the page offers the install')
  assert.equal(quiet.store.rows.public.owner, 'anyone')
  assert.match(quiet.store.rows.public.step, /^Open the public page/)
  assert.deepEqual(live({ status: 200, item: 'item-2' }), [true, undefined, []])
  assert.ok(judge(store({ public: at({ status: 403 }) })).text.includes('| Public installability | unverified: the page answered 403, which says nothing about the release | to check (anyone): Open'))
  assert.ok(judge(store({ public: at({ status: 404 }) })).text.includes('Public: no, the page answered 404 and offers no install.'))
  assert.ok(judge(store({ public: at({ status: 200, installable: true }) })).text.includes('Public: yes, the page names no version.'))
})

test('the dashboard against the public page', () => {
  const found = (dashboard, shown = PUBLIC) => judge(store({ dashboard: at(dashboard), public: shown })).found
  const gone = at({ status: 404 })
  assert.deepEqual(found({ version: '1.4.0', state: 'published' }), [])
  assert.deepEqual(found({ state: 'published' }), [])
  assert.deepEqual(found({ version: '1.4.0', state: 'published' }, gone), ['The dashboard says published, but the public page does not offer it.'])
  assert.deepEqual(found({ version: '1.4.0', state: 'published' }, undefined), [])
  assert.deepEqual(found({ version: '1.4.0', state: 'approved' }, gone), [])
  assert.deepEqual(found({ version: '1.5.0', state: 'published' }), ['The dashboard says 1.5.0 is published, but the public page names 1.4.0.'])
  assert.deepEqual(found({ version: '1.5.0', state: 'published', rollout: 100 }), ['The dashboard says 1.5.0 is published, but the public page names 1.4.0.'])
  assert.deepEqual(found({ version: '1.5.0', state: 'published', rollout: 10 }), [])
  assert.deepEqual(found({ version: '1.5.0', state: 'in review' }), [])
  assert.deepEqual(found({ state: 'in review' }), [])
  assert.deepEqual(found({ version: '1.4.0', state: 'in review' }), ['The dashboard says in review for 1.4.0, which is already public.'])
  assert.deepEqual(found({ version: '1.4.0', state: 'in review' }, gone), [])
  assert.deepEqual(found({ version: '1.5.0', state: 'rejected' }), ['The dashboard says rejected.'])
  assert.deepEqual(found({ version: '1.5.0', state: 'taken down' }), ['The dashboard says taken down.'])
  const { text } = judge(store({ dashboard: at({ version: '1.5.0', state: 'published', rollout: 10 }), public: PUBLIC }))
  assert.ok(text.includes('Rollout at 10%: people can have another version than the page names.'))
})

test('receipts against the public version, the source and each other', () => {
  const found = (receipts, channel = {}) => judge(store({ receipts: receipts.map(at), ...channel })).found
  const shown = { public: PUBLIC }
  assert.deepEqual(found([{ version: 'v1.4.0' }], shown), [])
  assert.deepEqual(found([{ version: '1.3.0' }, { version: '1.4.0' }], shown), [])
  assert.deepEqual(found([{ version: '1.2.0' }, { version: '1.3.0' }], shown), ['Stale receipt: it names 1.2.0, 1.3.0, and 1.4.0 is public.'])
  assert.deepEqual(found([{ version: '1.4.0-beta' }], shown), ['Stale receipt: it names 1.4.0-beta, and 1.4.0 is public.'])
  assert.deepEqual(found([{ version: '1.5.0' }], shown), ['No receipt names 1.4.0, which is public, only 1.5.0.', '1.5.0 was submitted, and 1.4.0 is still the public one.'])
  assert.deepEqual(found([{ version: '1.4.0', digest: ONE }, { version: '1.4.0', digest: `sha512:${ONE}${ONE}` }]), [], 'two kinds of digest')
  assert.deepEqual(found([{ version: '1.4.0' }, { version: '1.5.0' }], shown), ['1.5.0 was submitted, and 1.4.0 is still the public one.'])
  assert.deepEqual(found([{ version: '1.3.0' }]), [])

  assert.deepEqual(found([{ version: '1.4.0', digest: ONE }, { version: 'v1.4.0', digest: TWO }]), ['Two receipts for v1.4.0 name different digests.'])
  assert.deepEqual(found([{ version: '1.4.0', digest: ONE }, { version: '1.4.0', digest: `sha256:${ONE}` }]), [])
  assert.deepEqual(found([{ version: '1.4.0', digest: ONE }, { version: '1.5.0', digest: TWO }]), [])
  assert.deepEqual(found([{ version: '1.4.0' }, { version: '1.4.0', digest: TWO }]), [])
  assert.deepEqual(found([{ version: '1.4.0', digest: ONE }, { version: '1.4.0' }]), [])

  const source = (revision, version = '1.4.0') => ({ source: at({ version, revision }) })
  assert.deepEqual(found([{ version: '1.4.0', revision: 'aaaaaaa1' }], source('bbbbbbb2')), ['1.4.0 was released from aaaaaaa1, and the source with the same version is bbbbbbb2.'])
  assert.deepEqual(found([{ version: '1.4.0', revision: 'aaaaaaa1' }], source('aaaaaaa1ffff')), [])
  assert.deepEqual(found([{ version: '1.4.0', revision: 'aaaaaaa1ffff' }], source('aaaaaaa1')), [])
  assert.deepEqual(found([{ version: '1.3.0', revision: 'aaaaaaa1' }], source('bbbbbbb2')), [])
  assert.deepEqual(found([{ version: '1.4.0' }], source('bbbbbbb2')), [])
  assert.deepEqual(found([{ version: '1.4.0', revision: 'aaaaaaa1' }], { source: at({ revision: 'bbbbbbb2' }) }), [])

  assert.deepEqual(found([{ version: '1.4.0', item: 'item-2' }], { ...shown, public: at({ ...PUBLIC, item: 'item-1' }), item: 'item-1' }), ['The receipt of 1.4.0 is about item-2, not item-1.'])
  assert.deepEqual(found([{ version: '1.4.0', item: 'item-1' }], { item: 'item-1' }), [])
  assert.deepEqual(found([{ version: '1.4.0' }], { item: 'item-1' }), [])
  assert.deepEqual(found([{ version: '1.4.0', item: 'item-2' }]), [])
  assert.deepEqual(found([{ version: '1.3.0', read: '2026-06-11' }], shown), [], 'a receipt that does not count is not judged')
})

test('the archive against the receipt and the public file', () => {
  const found = (artifact, receipts, shown) => judge(store({ artifact: at(artifact), receipts: receipts?.map(at), public: shown })).found
  const mismatch = 'Mismatched artifact: the archive of 1.4.0 is not the one that the receipt names.'
  assert.deepEqual(found({ version: '1.4.0', digest: ONE }, [{ version: '1.4.0', digest: ONE.toUpperCase() }]), [])
  assert.deepEqual(found({ version: '1.4.0', digest: TWO }, [{ version: '1.4.0', digest: ONE }]), [mismatch])
  assert.deepEqual(found({ version: '1.4.0', digest: TWO }, [{ version: '1.4.0' }]), [])
  assert.deepEqual(found({ version: '1.4.0', digest: TWO }, [{ version: '1.3.0', digest: TWO }]), ['The archive is 1.4.0, and no receipt names that version.'])
  assert.deepEqual(found({ digest: TWO }, [{ version: '1.4.0', digest: ONE }]), [])
  assert.deepEqual(found({ version: '1.4.0', digest: TWO }), [])
  const shown = (digest) => at({ ...PUBLIC, digest })
  assert.deepEqual(found({ version: '1.4.0', digest: ONE }, undefined, shown(ONE)), [])
  assert.deepEqual(found({ version: '1.4.0', digest: TWO }, undefined, shown(ONE)), ['Mismatched artifact: the public file is not the archive.'])
  assert.deepEqual(found({ version: '1.4.0', digest: TWO }, undefined, PUBLIC), [])
  assert.deepEqual(found({ digest: TWO }, undefined, shown(ONE)), [])
  assert.deepEqual(found({ version: '1.3.0', digest: TWO }, undefined, shown(ONE)), [])
  assert.deepEqual(found({ version: '1.4.0', digest: TWO }, undefined, { ...shown(ONE), installable: false }), [])
})

test('digests of two kinds, or a receipt without one, leave the archive unverified', () => {
  const LONG = `sha512:${ONE}${ONE}`
  const run = (channel) => judge(store({ artifact: at({ version: '1.4.0', digest: ONE }), ...channel }))
  const line = (name, other) => `| ${name} | unverified: ${other} names no digest of the same kind | to check (maintainer): Hash the archive with the kind that ${other} names, or find the digest that belongs to it. |  |`
  for (const receipt of [{ version: '1.4.0', digest: LONG }, { version: '1.4.0' }]) {
    const { found, text } = run({ receipts: [at(receipt)] })
    assert.deepEqual(found, [])
    assert.ok(text.split('\n').includes(line('Archive against receipt', 'the receipt')))
    assert.match(text, /\| store, Archive against receipt \| the receipt names no digest of the same kind \| maintainer \|/)
  }
  const both = run({ receipts: [at({ version: '1.4.0', digest: LONG }), at({ version: '1.4.0', digest: ONE })] })
  assert.deepEqual([both.found, both.store.unsure], [[], []])
  const half = run({ receipts: [at({ version: '1.4.0', digest: LONG }), at({ version: '1.4.0', digest: TWO })] })
  assert.deepEqual([half.found, half.store.unsure.length], [[], 1])
  const shown = run({ public: at({ ...PUBLIC, digest: LONG }) })
  assert.deepEqual(shown.found, [])
  assert.ok(shown.text.split('\n').includes(line('Archive against public file', 'the public page')))
  assert.deepEqual(run({ public: PUBLIC }).store.unsure, [])
  assert.deepEqual(run({ public: at({ ...PUBLIC, digest: ONE }) }).store.unsure, [])
})

test('the source against the public version', () => {
  const found = (version, shown = PUBLIC) => judge(store({ source: at({ version, revision: 'aaaaaaa1' }), public: shown })).found
  assert.deepEqual(found('1.4.0'), [])
  assert.deepEqual(found('1.5.0'), ['The source says 1.5.0, and 1.4.0 is public.'])
  assert.deepEqual(found('1.3.0'), ['The source says 1.3.0, and 1.4.0 is public.'])
  assert.deepEqual(found('1.5.0', at({ status: 200, installable: true })), [])
  assert.deepEqual(found('1.5.0', { ...PUBLIC, installable: false }), [])
  assert.deepEqual(judge(store({ source: at({ version: '1.5.0', revision: 'a', read: '2027-01-01' }), public: PUBLIC })).found, [])
})

test('every discrepancy names its owner and a next step that changes nothing at the store', () => {
  const steps = (channel) => judge(store(channel)).store.found.map((f) => [f.owner, f.next])
  const shown = { public: PUBLIC }
  assert.deepEqual(steps({ item: 'item-1', public: at({ ...PUBLIC, item: 'item-2' }) }), [['site owner', 'Correct the address, then read the page again.']])
  assert.deepEqual(steps({ dashboard: at({ state: 'rejected' }) }), [['publisher account', 'Read the reason there. Submit nothing before it is understood.']])
  assert.deepEqual(steps({ dashboard: at({ state: 'published' }), public: at({ status: 404 }) }), [['publisher account', 'Compare item, visibility and regions in the dashboard. Change nothing yet.']])
  assert.deepEqual(steps({ ...shown, dashboard: at({ version: '2', state: 'published' }) }), [['publisher account', 'Read both again on the same day.']])
  assert.deepEqual(steps({ ...shown, dashboard: at({ version: '1.4.0', state: 'draft' }) }), [['publisher account', 'Read the dashboard again: one of the two is out of date.']])
  assert.deepEqual(steps({ item: 'item-1', receipts: [at({ version: '1', item: 'item-2' })] }), [['publisher account', 'Find the receipt of this item.']])
  assert.deepEqual(steps({ ...shown, receipts: [at({ version: '1.4' }), at({ version: '1.5' })] }), [['publisher account', 'Wait for the review or the release. Do not submit again.']])
  assert.deepEqual(steps({ receipts: [at({ version: '1', digest: ONE }), at({ version: '1', digest: TWO })] }), [['publisher account', 'Find out which upload the store has. Keep both archives.']])
  assert.deepEqual(steps({ source: at({ version: '1', revision: 'bbb' }), receipts: [at({ version: '1', revision: 'aaa' })] }), [['maintainer', 'Compare the build inputs: `git diff aaa bbb -- <inputs>`. If they differ, the next release needs a new version.']])
  assert.deepEqual(steps({ artifact: at({ version: '2', digest: ONE }), receipts: [at({ version: '1' })] }), [['maintainer', 'Find the archive of the submitted version. Do not rebuild it.']])
  assert.deepEqual(steps({ artifact: at({ version: '1', digest: ONE }), receipts: [at({ version: '1', digest: TWO })] }), [['maintainer', 'Keep both and find the submitted archive. Do not rebuild it.']])
  assert.deepEqual(steps({ artifact: at({ version: '1.4.0', digest: ONE }), public: at({ ...PUBLIC, digest: TWO }) }), [['maintainer', 'Download the public file again and compare both file by file.']])
})

test('links, pictures, samples and support pages', () => {
  const shown = { public: PUBLIC }
  assert.equal(verdict({}, shown), 'agrees')
  assert.equal(verdict({ status: 404 }, shown), 'broken, it answered 404')
  assert.equal(verdict({ status: 410 }, shown), 'broken, it answered 410')
  assert.equal(verdict({ status: 403 }, shown), 'unverified: it answered 403')
  for (const kind of ['link', 'support', 'artwork', 'reviewer']) {
    const opened = kind === 'artwork' || kind === 'reviewer' ? 'agrees' : 'unverified: the record does not say whether it opens'
    const { status, ...without } = page({ kind })
    assert.equal(judge(store(shown, [without])).pages[0].verdict, opened, kind)
  }
  const { at: _, ...nowhere } = page()
  assert.equal(judge(store(shown, [nowhere])).pages[0].verdict, 'unverified: not read: at')
  const { says, ...silent } = page()
  const quiet = judge(store(shown, [silent]))
  assert.equal(quiet.pages[0].verdict, 'unverified: the record does not say what it claims')
  assert.ok(quiet.text.includes('| The page | the record does not say what it claims | anyone | Note whether it calls the product available or coming. |'))
  assert.ok(judge(store(shown, [page({ status: 500 })])).text.includes('| The page | it answered 500 | anyone | Open it in a private window and note its answer, what it says and the version it names. |'))
  assert.equal(verdict({ says: 'coming' }), 'agrees')
  assert.equal(verdict({ says: 'coming' }, shown), 'look again, its channel is public now')
  assert.equal(verdict({ version: '1.3.0' }, shown), 'look again, it names 1.3.0 and 1.4.0 is public')
  assert.equal(verdict({ version: 'v1.4.0' }, shown), 'agrees')
  assert.equal(verdict({ version: '1.3.0' }, { public: at({ status: 200, installable: true }) }), 'agrees')
  assert.equal(judge(store({ public: at({ status: 404 }) }, [page()])).pages[0].next, 'Take the claim back until the public page offers the install.')
  const { text } = judge(store(shown, [page({ kind: 'artwork' }), page({ kind: 'reviewer' })]))
  assert.ok(text.includes('| Site links | The page: agrees |'))
  assert.ok(text.includes('| Support docs | The page: agrees |'))
  assert.equal(text.match(/The page: agrees/g).length, 2)
  assert.ok(judge(store(shown, [{ what: 'Bare', kind: 'link', needs: ['store'] }])).text.includes('| Site links | Bare: unverified: not read: at |  |  |'))
})

test('a record without pages or names is judged, and "none" stands only where there is none', () => {
  const none = '- none among the facts that were read'
  const bare = judge({ asOf: TODAY, channels: [{ id: 'store' }] }).text
  assert.ok(bare.includes('## store\n') && bare.includes(none))
  const lines = judge(store({ dashboard: at({ state: 'rejected' }) })).text.split('\n')
  assert.ok(lines.includes('- The dashboard says rejected. Next (publisher account): Read the reason there. Submit nothing before it is understood.'))
  assert.ok(!lines.includes(none))
  assert.ok(!judge(store({}, [page()])).text.includes(none))
})

test('a page that two channels need is one discrepancy', () => {
  const record = { asOf: TODAY, channels: [{ id: 'a' }, { id: 'b' }], pages: [page({ needs: ['a', 'b'] })] }
  assert.match(judge(record).text, /Discrepancies: 1\./)
})

test('versions: odd ones compare as equal or as unknown, never by guess', () => {
  assert.equal(order('0.6.10', '0.6.9'), 1)
  assert.equal(order('0.6.9', '0.6.10'), -1)
  assert.equal(order('v1.2.0', '1.2.0'), 0)
  assert.equal(order('V1.2.0', '1.2.0'), 0)
  assert.equal(order(' 1.2.0 ', '1.2.0'), 0)
  assert.equal(order('1.2', '1.2.0'), 0)
  assert.equal(order('1.2', '1.2.0.1'), -1)
  assert.equal(order('1.2.0.1', '1.2'), 1)
  assert.equal(order('5', '12'), -1)
  assert.equal(order('1.2.0-beta', '1.2.0'), null)
  assert.equal(order('1.2.0', '1.2.0+4'), null)
  assert.equal(order('version', 'ersion'), null)
  assert.equal(order('1.2.0-v2', '1.2.0-2'), null)
  assert.equal(order('latest', 'latest'), 0)
})

test('long build numbers compare exactly', () => {
  assert.equal(order('1.9007199254740992', '1.9007199254740993'), -1)
  assert.equal(order('1.9007199254740993', '1.9007199254740992'), 1)
  assert.equal(order('01.009007199254740993.000', '1.9007199254740993'), 0)
  assert.equal(order('1.2.0-alpha', '1.2.0-beta'), null)
})

test('check the clock and offset before taking the written day', () => {
  assert.equal(day('2026-06-10T00:01+14:00'), '2026-06-10')
  assert.equal(day('2026-06-10T23:59:59.999-07:30'), '2026-06-10')
  for (const time of ['24:00:00Z', '12:60', '12:00:60', '12:00+24:00', '12:00-01:60', '12::00', '12:00:00.']) {
    assert.equal(day(`2026-06-10T${time}`), null, time)
  }
})

test('an impossible asOf stops the command before it reports', () => {
  const bad = run(store({}, [], { asOf: '2026-06-10T99:99:99Z' }))
  assert.deepEqual([bad.status, bad.stdout], [2, ''])
  assert.match(bad.stderr, /"asOf" needs a real date/)
})

test('days and digests', () => {
  assert.equal(day('2026-06-10'), '2026-06-10')
  assert.equal(day('2026-06-10T23:59:59.5Z'), '2026-06-10')
  assert.equal(day('2026-06-10T23:59:59+02:00'), '2026-06-10')
  for (const bad of ['2026-02-30', '2026-13-01', '2026-6-1', '2026-06-10 or so', 'x2026-06-10', '', undefined]) assert.equal(day(bad), null, bad)
  assert.equal(digest(ONE), `sha256:${ONE}`)
  assert.equal(digest(`sha256:${'AB'.repeat(32)}`), `sha256:${'ab'.repeat(32)}`)
  assert.equal(digest(`sha512:${'AB'.repeat(64)}`), `sha512:${'ab'.repeat(64)}`)
  for (const bad of ['ab12', `${ONE}1`, `md5:${ONE}`, `x${ONE}`, `sha512:${ONE}`, `sha512:${ONE}${ONE}1`, 'sha512-RC9U', undefined]) assert.equal(digest(bad), null, bad)
})

test('a record that cannot be judged says why', () => {
  const wrong = (record) => problems(record)
  assert.deepEqual(wrong([]), ['record: not an object'])
  assert.deepEqual(wrong(null), ['record: not an object'])
  assert.deepEqual(wrong({ asOf: '2026-02-30', channels: [{ id: 'a' }] }), ['record: "asOf" needs a real date, such as 2026-01-31'])
  assert.deepEqual(wrong({ asOf: '2999-01-01', channels: [{ id: 'a' }] }), ['record: "asOf" is in the future'])
  assert.deepEqual(wrong({ asOf: new Date(Date.now() + 6e7).toISOString().slice(0, 10), channels: [{ id: 'a' }] }), [])
  assert.deepEqual(wrong({ asOf: TODAY }), ['record: "channels" lists no channel'])
  assert.deepEqual(wrong({ asOf: TODAY, channels: [] }), ['record: "channels" lists no channel'])
  assert.deepEqual(wrong({ asOf: TODAY, channels: 'store' }), ['record: "channels" must be a list'])
  assert.deepEqual(wrong({ asOf: TODAY, channels: ['store'] }), ['channel 1: not an object'])
  assert.deepEqual(wrong({ asOf: TODAY, channels: [{}] }), ['channel 1: no id'])
  assert.deepEqual(wrong({ asOf: TODAY, channels: [{ id: 'a' }, { id: 'a' }] }), ['channel a: the id is used twice'])
  assert.deepEqual(wrong(store({}, 'none')), ['record: "pages" must be a list'])
  assert.deepEqual(wrong(store({}, ['x'])), ['page 1: not an object'])
  assert.deepEqual(wrong(store({}, [{ needs: [] }])), ['page 1: no "what"', 'page 1: no "kind"'])
  const { needs, ...loose } = page()
  assert.deepEqual(wrong(store({}, [loose])), ['page The page: "needs" lists the channels it depends on, or is [] for none'])
  assert.deepEqual(wrong(store({}, [page({ needs: 'store' })])), ['page The page: "needs" must be a list', 'page The page: "needs" lists the channels it depends on, or is [] for none'])
  assert.deepEqual(wrong(store({}, [page({ needs: ['shop'] })])), ['page The page: it needs "shop", which is no channel here'])
  assert.deepEqual(wrong(store({}, [page({ needs: [], version: '1' })])), ['page The page: a version belongs to one channel, so "needs" names exactly one'])

  const field = (channel) => wrong(store(channel))
  assert.deepEqual(field({ public: { version: 1.1 } }), ['channel store, public: "version" must be a text in quotes, because 1.10 without them becomes 1.1'])
  assert.deepEqual(field({ source: { revision: ' ' } }), ['channel store, source: "revision" must be a text that is not empty'])
  assert.deepEqual(field({ source: { revison: 'a' } }), ['channel store, source: unknown field "revison"'])
  assert.deepEqual(field({ source: { constructor: 'a' } }), ['channel store, source: unknown field "constructor"'])
  assert.deepEqual(field({ build: { inputs: 3 } }), ['channel store, build: "inputs" must be a text that is not empty'])
  assert.deepEqual(field({ monitor: { result: '' } }), ['channel store, monitor: "result" must be a text that is not empty'])
  assert.deepEqual(field({ artifact: { digest: 'ab12' } }), ['channel store, artifact: "digest" must be a whole SHA-256 or SHA-512 in hex'])
  assert.deepEqual(field({ receipts: {} }), ['channel store: "receipts" must be a list'])
  assert.deepEqual(field({ receipts: [{ digest: 'ab12' }] }), ['channel store, receipt 1: "digest" must be a whole SHA-256 or SHA-512 in hex'])
  for (const name of ['source', 'build', 'artifact', 'dashboard', 'public', 'monitor']) assert.deepEqual(field({ [name]: 'yes' }), [`channel store: "${name}" must be an object`])
  assert.deepEqual(field({ public: { status: '200' } }), ['channel store, public: "status" must be the number that the page answered'])
  assert.deepEqual(field({ public: { installable: 'yes' } }), ['channel store, public: "installable" must be true or false'])
  assert.deepEqual(field({ dashboard: { state: 'Published' } }), ['channel store, dashboard: "state" must be one of: draft, in review, approved, published, rejected, taken down'])
  for (const rollout of [-1, 101, '50']) assert.deepEqual(field({ dashboard: { rollout } }), ['channel store, dashboard: "rollout" must be a percentage from 0 to 100'])
  for (const rollout of [0, 100]) assert.deepEqual(field({ dashboard: { rollout } }), [])
  for (const maxAgeDays of [-1, '7']) assert.deepEqual(wrong(store({}, [], { maxAgeDays })), ['record: "maxAgeDays" must be a number of days'])
  assert.deepEqual(wrong(store({}, [page({ kind: 'button' })])), ['page The page: "kind" must be one of: link, artwork, support, reviewer'])
  assert.deepEqual(wrong(store({}, [page({ says: 'soon' })])), ['page The page: "says" must be available or coming'])
})

const dir = mkdtempSync(join(tmpdir(), 'reconcile-'))
after(() => rmSync(dir, { recursive: true, force: true }))
function run(record, script = SCRIPT) {
  const file = join(dir, 'record.json')
  writeFileSync(file, typeof record === 'string' ? record : JSON.stringify(record))
  return spawnSync(process.execPath, [script, file], { encoding: 'utf8' })
}

test('the command: 0 without a discrepancy, 1 with one, 2 without a judgement', () => {
  const quiet = run(store({}))
  assert.equal(quiet.status, 0)
  assert.match(quiet.stdout, /Discrepancies: 0\. Unverified: 9\.\n$/)
  assert.equal(run(store({ public: PUBLIC }, [page({ says: 'coming' })])).status, 1)
  assert.equal(run(store({ dashboard: at({ state: 'rejected' }) })).status, 1)
  const bad = run(store({ colour: 'red', size: 'big' }))
  assert.deepEqual([bad.status, bad.stdout], [2, ''])
  assert.equal(bad.stderr, 'reconcile: the record cannot be judged:\n- channel store: unknown field "colour"\n- channel store: unknown field "size"\n')
  const broken = run('{')
  assert.equal(broken.status, 2)
  assert.match(broken.stderr, /^reconcile: .*record\.json: /)
  for (const args of [[], ['a', 'b']]) {
    const usage = spawnSync(process.execPath, [SCRIPT, ...args], { encoding: 'utf8' })
    assert.deepEqual([usage.status, usage.stderr], [2, 'reconcile: usage: node reconcile.mjs <record.json>\n'])
  }
  const imported = spawnSync(process.execPath, ['--input-type=module', '-e', `await import(${JSON.stringify(new URL('../scripts/reconcile.mjs', import.meta.url).href)})`], { encoding: 'utf8' })
  assert.deepEqual([imported.status, imported.stderr], [0, ''], 'an import runs nothing')
  const link = join(dir, 'link.mjs')
  symlinkSync(SCRIPT, link)
  assert.equal(run(store({ dashboard: at({ state: 'rejected' }) }), link).status, 1)
})

test('the example in the skill is the one its text describes', () => {
  const { text, channels, pages } = judge(load('../examples/record.json'))
  assert.deepEqual(channels.map((c) => c.live), [true, null])
  assert.deepEqual(pages.filter((p) => p.next), [])
  assert.ok(text.endsWith('Discrepancies: 1. Unverified: 4.'))
})

test('the printed command separates three sources and leaves unread listings unknown', () => {
  const guide = readFileSync(here('../SKILL.md'), 'utf8')
  const command = guide.match(/^ *node scripts\/reconcile\.mjs .+$/m)[0]
  const record = join(dir, 'trial record.json')
  const compare = (listing) => {
    writeFileSync(record, JSON.stringify(store({
      source: at({ version: '3.0', revision: 'aaaaaaa1', from: 'manifest' }),
      receipts: [at({ version: '2.0', from: 'publisher note' })],
      public: at({ from: 'listing', ...listing }),
    })))
    return spawnSync('bash', ['-c', command], {
      cwd: here('../'), env: { ...process.env, record }, encoding: 'utf8',
    })
  }
  const shown = compare({ status: 200, version: '1.0', installable: true })
  assert.equal(shown.status, 1, shown.stderr)
  assert.match(shown.stdout, /Source revision \| 3\.0, aaaaaaa1 \| manifest \| 2026-06-10/)
  assert.match(shown.stdout, /Submission receipt \| 2\.0, no digest \| publisher note \| 2026-06-10/)
  assert.match(shown.stdout, /Public installability \| 1\.0, answered 200, offers the install \| listing \| 2026-06-10/)
  for (const listing of [{ status: 403 }, { status: 200 }, {}]) {
    const unread = compare(listing)
    assert.equal(unread.status, 0, unread.stderr)
    assert.match(unread.stdout, /^Public: unknown\./m)
    assert.match(unread.stdout, /Public installability \| unverified:/)
  }
})
