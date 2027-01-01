#!/usr/bin/env node
import './node-version.mjs';
// The skill's own check. No dependency: node scripts/check.mjs
//
// Each check uses the scripts, the two invented voices under examples/ or the guides, and returns the faults it finds. Each
// has a control: a broken script or page on which the check must fail. A control that passes is itself a failure.
import { spawnSync } from 'node:child_process'
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import * as author from './author.mjs'
import * as voice from './voice.mjs'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), TMP = mkdtempSync(join(tmpdir(), 'authoring-voice-'))
process.on('exit', () => rmSync(TMP, { recursive: true, force: true }))
const read = (p) => readFileSync(join(ROOT, p), 'utf8'), json = (p) => JSON.parse(read(p)), copy = (v) => structuredClone(v), q = JSON.stringify
const VOICES = readdirSync(join(ROOT, 'examples')).sort(), [ODALYS, PELLWICK] = VOICES.map((v) => json(`examples/${v}/${voice.FILE}`))
const cli = (...args) => { const r = spawnSync(process.execPath, [join(ROOT, 'scripts/author.mjs'), ...args], { encoding: 'utf8', cwd: TMP }); return { status: r.status, out: r.stdout + r.stderr } }
const docs = () => Object.fromEntries(['SKILL.md', ...readdirSync(join(ROOT, 'references')).map((f) => `references/${f}`)].map((p) => [p, read(p)]))
const scripts = () => ['voice.mjs', 'author.mjs'].map((p) => read(`scripts/${p}`)).join('\n')
const edit = (m, change) => { const c = copy(m); change(c); return c }
const card = (m, id) => m.rules.find((r) => r.id === id)

// One fault each, and the field that must be named.
const MALFORMED = [
  [() => null, voice.FILE], [() => [], voice.FILE], [(m) => { delete m.name }, 'name'], [(m) => { m.name = ' ' }, 'name'], [(m) => { m.format = 2 }, 'format'], [(m) => { m.who = 'team' }, 'who'],
  [(m) => { m.surfaces = {} }, 'surfaces'], [(m) => { m.surfaces.bio.tone = 3 }, 'surfaces.bio.tone'], [(m) => { m.surfaces['Bio Page'] = { tone: 'a' } }, 'surfaces.Bio Page'],
  [(m) => { m.casing.title = 'Title' }, 'casing.title'], [(m) => { m.casing.email = 'title' }, 'casing.email'], [(m) => { m.contractions.bio = true }, 'contractions.bio'],
  [(m) => { delete m.headline }, 'headline'], [(m) => { m.headline.most = 'loud' }, 'headline.most'], [(m) => { m.headline = { least: 'vivid', most: 'plain' } }, 'headline'],
  [(m) => { delete m.rules[0].whyNot }, 'rules[0].whyNot'], [(m) => { m.rules[0].dont = [] }, 'rules[0].dont'], [(m) => { m.rules[0].surface = 'bio' }, 'rules[0].surface'], [(m) => { m.rules[1].surfaces = [] }, 'rules[1].surfaces'], [(m) => { m.rules[1].surfaces = ['advert'] }, 'rules[1].surfaces[0]'],
  [(m) => { m.rules[1].id = m.rules[0].id }, 'rules[1].id'], [(m) => { m.rules[0].check = 'banned' }, 'rules[0].check'], [(m) => { m.rules[0].check = { by: 'magic' } }, 'rules[0].check.by'], [(m) => { m.rules[0].check = { by: 'banned', of: ['nope'] } }, 'rules[0].check.of[0]'],
  [(m) => { m.rules[0].check = { by: 'pattern', pattern: '(' } }, 'rules[0].check.pattern'], [(m) => { m.rules[0].check = { by: 'pattern', pattern: 'a*' } }, 'rules[0].check.pattern'], [(m) => { m.rules[0].check = { by: 'sentence', max: 0 } }, 'rules[0].check.max'], [(m) => { m.rules[0].replaces = ['click'] }, 'rules[0].replaces[0]'], [(m) => { m.rules[0].replaces = ['vague'] }, 'rules[0].replaces[0]'],
  [(m) => { m.terms[0].write = '' }, 'terms[0].write'], [(m) => { m.terms.push(copy(m.terms[0])) }, 'terms[2].write'], [(m) => { m.banned[0].surfaces = ['bio', 'bio'] }, 'banned[0].surfaces[1]'],
  [(m) => { delete m.examples[0].source }, 'examples[0].source'], [(m) => { m.examples[0].surface = 'poem' }, 'examples[0].surface'], [(m) => { m.inferred = [{ field: 'casing.bio', because: 'a' }] }, 'inferred[0].field'], [(m) => { m.notes = 'a' }, 'notes'],
]

// A small voice for the reading rules: surface, setting, text, and what is found.
const reads = (lib, setting, text) => {
  const m = { ...copy(PELLWICK), casing: {}, contractions: {}, rules: [], banned: [], terms: [], ...setting }
  return lib.checkText(m, 'title', text).map((f) => f.found)
}
const on = ['title'], long = (n) => Array(n).fill('word').join(' '), pack = (check) => ({ rules: [{ ...copy(PELLWICK.rules[0]), surfaces: on, check }] })
const READING = [
  [{ banned: [{ phrase: 'game changing', surfaces: on }] }, 'A Game\nchanging valve, not a game changingly', ['Game\nchanging']], [{ banned: [{ phrase: "it's", surfaces: on }] }, 'It\u2019s late', ["It's"]], [{ banned: [{ phrase: 'can', surfaces: on }] }, "You can't scan a can", ['can']],
  [{ banned: [{ phrase: 'plan', surfaces: on }], terms: [{ write: 'plan B', not: [], surfaces: on }] }, 'The plan b', ['plan b']], [{ banned: [{ phrase: 'plan', surfaces: on }], terms: [{ write: 'spare plan', not: ['plan'], surfaces: on }] }, 'A spare plan', []],
  [{ terms: [{ write: 'TideBox', not: [], surfaces: on }] }, 'TideBox\u2019s lid and a Tidebox', ['Tidebox']], [{ terms: [{ write: 'plan', not: ['scheme'], surfaces: on }] }, 'Scheme and schemes', ['Scheme']],
  [{ casing: { title: 'sentence' } }, 'Why the tap froze: Part two. Then it ran', []], [{ casing: { title: 'sentence' } }, 'why The tap froze', ['why, The']], [{ casing: { title: 'sentence' } }, 'WHY THE TAP LEAKED', ['WHY, THE, TAP, LEAKED']], [{ casing: { title: 'sentence' } }, 'Save as PNG when I\u2019m out', []],
  [{ casing: { title: 'sentence' }, terms: [{ write: 'watering plan', not: [], surfaces: on }] }, 'Why your Watering Plan changed', ['Watering, Plan']], [{ casing: { title: 'title' }, terms: [{ write: 'watering plan', not: [], surfaces: on }] }, 'The Watering Plan', []],
  [{ casing: { title: 'sentence' }, terms: [{ write: 'watering plan', not: [], surfaces: on }] }, 'Why your watering plan changed', []], [{ casing: { title: 'sentence' }, terms: [{ write: 'watering plan', not: [], surfaces: on }] }, 'Watering plan', []],
  // Terms over voice: the manifest's own spelling stands under any casing, ban or pattern, and only that spelling.
  [{ casing: { title: 'sentence' }, terms: [{ write: 'tideline', not: ['Tideline'], surfaces: on }] }, 'tideline settings', []], [{ casing: { title: 'title' }, terms: [{ write: 'tideline', not: [], surfaces: on }] }, 'The tideline Map', []],
  [{ casing: { title: 'lower' }, terms: [{ write: 'Bed Three', not: [], surfaces: on }] }, 'why Bed Three froze', []], [{ ...pack({ by: 'pattern', pattern: 'plan' }), terms: [{ write: 'plan B', not: [], surfaces: on }] }, 'The plan B', []],
  // A word that a label checker would flag is still this voice's word here: the fault and its advice both stand.
  [{ terms: [{ write: 'click', not: ['choose'], surfaces: on }] }, 'Now choose it', ['choose']],
  [{ terms: [{ write: 'tideline', not: ['Tideline'], surfaces: on }] }, 'Tideline settings, TIDELINE and tideline', ['Tideline', 'TIDELINE']], [{ terms: [{ write: 'tideline', not: ['Tideline'], surfaces: on }, { write: 'Tideline Pro', not: [], surfaces: on }] }, 'Why Tideline Pro froze', []],
  [{ casing: { title: 'sentence' }, terms: [{ write: 'Bed Three', not: [], surfaces: on }] }, 'Why Bed Three stayed dry', []],
  [{ casing: { title: 'title' } }, 'The Art of a Well-kept Bed', []], [{ casing: { title: 'title' } }, 'Nine Hours With or with Him', []], [{ casing: { title: 'title' } }, 'the Art Of waiting', ['the, Of, waiting']], [{ casing: { title: 'title' } }, 'What It Is Made of', ['of']],
  [{ casing: { title: 'lower' } }, 'save as PNG on iOS, as I said', []], [{ casing: { title: 'lower' } }, 'Save the bed', ['Save']],
  [{ contractions: { title: 'avoid' } }, "We won't, it's odd, and the bed's lid", ["won't", "it's"]], [{ contractions: { title: 'use' } }, 'You cannot know what it is. We are not late.', ['cannot', 'We are']],
  [pack({ by: 'sentence', max: 5 }), `${long(5)}. ${long(5)}, e.g. ${long(1)}.`, ['word word word word word, ...']], [pack({ by: 'sentence', max: 5 }), `${long(3)}\n${long(3)}`, ['word word word word word ...']], [pack({ by: 'sentence', max: 5 }), `# ${long(4)}\n${long(4)}\n\n${long(4)}\n- ${long(4)}\n1. ${long(4)}`, []],
  [pack({ by: 'pattern', pattern: '\\p{Extended_Pictographic}' }), 'A dry bed \u{1F331}', ['\u{1F331}']],
]
const person = (reader, subject, point) => ({ reader, kind: 'person', said: 'It is about a dry bed.', subject, point }), model = (n) => ({ ...person(`m${n}`, true, true), kind: 'model' })
const titled = (...readings) => ({ title: 'Why bed three stayed dry', subject: 'a dry bed', point: 'the plan was out of date', readings })
const yes = (n) => person(`r${n}`, true, true), half = (n) => person(`r${n}`, true, false)
const HEADLINES = [
  ['pass', titled(yes(1), yes(2), yes(3))], ['pass', titled(yes(1), half(2), yes(3))], ['fail', titled(yes(1), half(2), half(3))], ['pending', titled(yes(1), yes(2))], ['pending', titled(yes(1), yes(2), model(1), model(2))], ['pending', titled()],
  ['fail', titled(yes(1), half(2), half(3), model(1), model(2))], ['refused', titled(yes(1), yes(1), yes(2))], ['refused', titled(person('A', true, true), person('a ', true, true), yes(2))], ['refused', titled(yes(1), yes(2), half(3), yes(4))], ['refused', titled({ ...yes(1), rating: 'clear' })],
]

const CHECKS = {
  malformed: (c) => MALFORMED.flatMap(([change, field]) => {
    const m = copy(PELLWICK), out = change(m), named = c.problems(out === undefined ? m : out).map((x) => x.field)
    return named.length === 1 && named[0] === field ? [] : [`${change}: names [${named.join(', ')}], not ${field}`]
  }),
  // Both voices go through the same code, agree with themselves, and hold the guide they generate.
  voices: (c) => VOICES.flatMap((v) => {
    const m = json(`examples/${v}/${voice.FILE}`), f = [...c.problems(m).map((x) => `${x.field}: ${x.say}`), ...c.testManifest(m).faults], names = [m.name, ...m.terms.map((t) => t.write)]
    if (c.guide(m) !== c.guides[v]) f.push('voice-guide.md differs from the manifest; run author.mjs guide')
    for (const n of names) if (c.scripts.includes(n)) f.push(`a script names ${n}, so another voice needs a code change`)
    return f.map((x) => `${v}: ${x}`)
  }),
  // The same words get opposite answers from the two voices.
  opposite: (c) => [['title', 'How the Tap Froze', 'How the tap froze'], ['interface', 'Open the lid', 'open the lid'], ['article', "It doesn't forgive a cold bed.", 'It does not forgive a cold bed.']].flatMap(([s, a, b], i) => {
    const got = [PELLWICK, ODALYS].map((m) => [a, b].map((t) => c.checkText({ ...m, casing: { interface: 'sentence', ...m.casing } }, s, t).length > 0).join()), want = i ? ['false,true', 'true,false'] : ['true,false', 'false,true']
    return got.join(' ') === want.join(' ') ? [] : [`${s}: ${got.join(' ')}, not ${want.join(' ')}`]
  }),
  // Only what names the surface is used: no card's Don't is a fault of its own rule on a surface the card leaves out.
  scope(c) {
    const f = [], asks = (m, s) => c.forReader(m, s).map((x) => x.rule).join()
    for (const m of [PELLWICK, ODALYS]) for (const r of m.rules) for (const s of Object.keys(m.surfaces)) if (!r.surfaces.includes(s)) {
      for (const t of r.dont) if (c.checkText(m, s, t).some((x) => x.rules.includes(r.id))) f.push(`${r.id} reaches ${s}`)
      if (asks(m, s).split(',').includes(r.id)) f.push(`${r.id} is a question for ${s}`)
    }
    for (const [m, s, want] of [[PELLWICK, 'article', 'tone,one-grower'], [PELLWICK, 'interface', 'tone'], [PELLWICK, 'title', 'tone,headline'], [ODALYS, 'instructions', 'tone,ask-the-guest']]) if (asks(m, s) !== want) f.push(`${m.name}, ${s}: a reader is asked ${asks(m, s)}, not ${want}`)
    if (c.checkText(PELLWICK, 'interface', 'Effortless control').length) f.push('a ban on articles reaches the interface')
    try { c.checkText(PELLWICK, 'advert', 'a'); f.push('an unknown surface is accepted') } catch (e) { if (!e.message.includes('advert')) f.push(`an unknown surface gives ${e.message}`) }
    return f
  },
  // A planted bad card fails, and the fault names the card.
  cards: (c) => [
    ['no Don\'t to catch', (m) => { card(m, 'no-hype').dont = ['The valve is open'] }, /^rules\[0\]\.dont\[0\] \(no-hype\): .* not caught by its own rule on (article|title|bio)$/],
    ['a Don\'t that only another rule catches', (m) => { card(m, 'one-name-for-a-plan').dont = ["The plan does not open"] }, /^rules\[1\]\.dont\[0\] \(one-name-for-a-plan\)/],
    ['a Don\'t missed on one surface', (m) => { m.banned.forEach((b) => { b.surfaces = ['article', 'title'] }) }, /^rules\[0\]\.dont\[[01]\] \(no-hype\): .* on bio$/],
    ['a Do that breaks its own rule', (m) => { card(m, 'short-steps').do = [long(100)] }, /^rules\[2\]\.do\[0\] \(short-steps\): .* breaks its own rule/],
    ['a Do that breaks another rule', (m) => { card(m, 'one-grower').do = ['Effortless.'] }, /^rules\[3\]\.do\[0\] \(one-grower\): .* breaks rules\[0\] \(no-hype\) on article/],
    ['an approved text that breaks a rule', (m) => { m.examples[0].text = 'Seamless beds' }, /^examples\[0\]: .* breaks no-hype/],
  ].flatMap(([what, change, re]) => { const { faults } = c.testManifest(edit(PELLWICK, change)); return faults.length && faults.every((x) => re.test(x)) ? [] : [`${what}: ${q(faults)}`] })
    .concat(c.testManifest(PELLWICK).reader.map((r) => r.id).join() === 'one-grower' ? [] : ['a card only a reader can judge is not listed as one']),
  conflicts(c) {
    const m = copy(PELLWICK), r = card(m, 'one-grower'), faults = () => c.testManifest(m).faults.join('\n'), f = []
    r.dont = [...r.do]
    if (!/rules\[3\]\.do\[0\].*rules\[3\]\.dont\[0\]/.test(faults())) f.push('identical reader examples passed')
    r.dont = ['Different']; r.do = ['Effortless.']; r.surfaces = ['article', 'interface']
    if (!/rules\[3\]\.do\[0\].*rules\[0\].*article/.test(faults())) f.push('a single shared surface passed')
    r.surfaces = ['interface']
    if (faults()) f.push('disjoint cards conflict')
    m.banned.push({ phrase: 'watering plan', surfaces: ['interface'] })
    if (!/terms\[1\].write.*banned\[2\].phrase.*interface/.test(faults())) f.push('a ban masked by a preferred term passed')
    return f
  },
  advice(c) {
    const m = copy(PELLWICK), f = []
    m.banned.push({ phrase: 'press', instead: 'Click here', surfaces: ['article'] })
    m.terms.push({ write: 'click', not: ['choose'], surfaces: ['article'] })
    for (const t of ['press', 'choose']) {
      const hits = c.checkWriting(m, 'article', t)
      if (!hits.some((h) => /rules disagree/.test(h.say)) || hits.some((h) => h.write || /click/i.test(h.say))) f.push('unsafe advice for ' + t)
    }
    const asks = (flag) => c.checkWriting(m, 'article', 'Do not pay twice.', flag).some((h) => h.by === 'contractions')
    if (asks(true) || !asks(false)) f.push('warning treated like ordinary prose')
    return f
  },
  fences(c) {
    const f = []
    if (c.prose('Use `<!--` here.\n~~~\nseamless\n~~~').includes('seamless')) f.push('inline code hid a fence')
    for (const sample of ['<!--\n  ~~~\n-->\nseamless', '~~~\n<!--\n~~~\nseamless']) {
      if (!c.prose(sample).endsWith('seamless')) f.push('comment and fence confused')
    }
    for (const mark of ['~', '`']) {
      const other = mark === '~' ? '`' : '~'
      for (let n = 0; n <= 3; n++) {
        const indent = ' '.repeat(n), fence = mark.repeat(4)
        const text = [indent + fence + 'js', 'seamless', other.repeat(4), mark.repeat(3),
          '    ' + fence, fence + ' text', 'seamless', indent + fence + mark + '  ', 'seamless'].join('\n')
        const lines = c.prose(text).split('\n').flatMap((line, i) => line.includes('seamless') ? [i + 1] : [])
        if (q(lines) !== '[9]') f.push(`fence ${mark} at indent ${n}: found lines ${q(lines)}`)
      }
      if (!c.prose('    ' + mark.repeat(3) + '\nseamless\n' + mark.repeat(3)).includes('seamless')) f.push('four spaces opened a fence')
    }
    return f
  },
  reading: (c) => READING.flatMap(([setting, text, want]) => { const got = reads(c, setting, text); return q(got).toLowerCase() === q(want).toLowerCase() ? [] : [`${q(text)}: found ${q(got)}, not ${q(want)}`] }),
  // Whatever nobody stated is marked, with the count that led to it. An answer nobody gave is asked for, not made up.
  propose(c) {
    const answers = json('examples/pellwick/answers.json'), f = [], run = (change = () => {}) => c.propose(edit(answers, change)), marks = (r) => r.manifest.inferred.map((x) => x.field)
    if (q(run().manifest) !== q(PELLWICK)) f.push('the example answers do not give the example manifest')
    const free = voice.choices(PELLWICK).filter((x) => !answers.heard.includes(x))
    if (marks(run()).join() !== free.join()) f.push(`marks ${marks(run()).join()}, not ${free.join()}`)
    const silent = marks(run((a) => { delete a.heard })); if (silent.length !== voice.choices(PELLWICK).length) f.push(`with nothing heard, only ${silent.length} choices are marked`)
    const mixed = run((a) => { a.examples[0].text = 'Why Bed Three Stayed Dry' }); if (mixed.manifest.casing.title || !mixed.ask.some((x) => x.startsWith('casing.title'))) f.push('a casing is inferred from titles that disagree')
    const few = run((a) => { a.examples.splice(0, 1) }); if (few.manifest.casing.title) f.push('a casing is inferred from two titles')
    for (const [change, field] of [[(a) => { delete a.headline }, 'headline'], [(a) => { delete a.surfaces.bio.tone }, 'surfaces.bio.tone'], [(a) => { delete a.rules[0].source }, 'rules[0].source'], [(a) => { a.heard.push('casing.bio') }, 'heard[11]']]) if (run(change).bad.map((x) => x.field).join() !== field) f.push(`${field} is not asked for: ${q(run(change).bad)}`)
    return f
  },
  interview(c) {
    const sample = /```json\n([\s\S]*?)\n```/.exec(c.docs['references/propose.md'])
    if (!sample) return ['missing interview example']
    const { manifest: m, bad } = c.propose(JSON.parse(sample[1]))
    if (bad.length) return [q(bad)]
    const f = []
    if (m.inferred.map((x) => x.field).join() !== 'surfaces.article') f.push('only the tone should be inferred')
    if (c.checkText(m, 'article', 'Rye comes out at noon.').length) f.push('plain rye flagged')
    const hits = c.checkText(m, 'article', 'Premium rye comes out at noon.')
    if (hits.length !== 1 || hits[0].found !== 'Premium rye' || hits[0].inferred) f.push('missed stated ban')
    return f
  },
  headline: (c) => HEADLINES.flatMap(([want, record]) => { const got = c.headline(record); return got.verdict === want ? [] : [`${record.readings.map((r) => `${r.reader} ${r.subject && r.point}`).join(', ') || 'no reader'}: ${got.verdict}, not ${want}`] }),
  // The commands, by exit code and what they say.
  commands(c) {
    const f = [], at = (n) => join(TMP, n), M = at(voice.FILE), G = at('voice-guide.md'), run = (want, says, ...args) => { const r = c.cli(...args); if (r.status !== want || !r.out.includes(says)) f.push(`${args.join(' ').replaceAll(TMP, '')}: exit ${r.status}, ${q(r.out.replaceAll(TMP, '').slice(0, 160))}, not exit ${want} and ${q(says)}`) }
    for (const n of readdirSync(TMP)) rmSync(at(n), { recursive: true })
    run(2, 'usage:'); run(2, 'usage:', 'check', 'title'); run(2, `no ${voice.FILE}`, 'test')
    writeFileSync(M, q(PELLWICK)); run(0, 'agrees with itself; 3 cards tested, 1 left to a reader', 'test')
    run(0, 'no fault a script can find', 'check', 'article', '--warning', '--text', 'Do not pay twice.')
    run(1, 'use the contraction', 'check', 'article', '--text', 'Do not pay twice.')
    writeFileSync(at('fenced.md'), '  ~~~js\nseamless\n  ~~~\nseamless\n')
    const fenced = c.cli('check', 'article', at('fenced.md'))
    if (fenced.status !== 1 || !fenced.out.includes('fault line 4: no-hype: "seamless"') || fenced.out.includes('fault line 2:')) f.push('wrong fenced example line')
    writeFileSync(at('bad.json'), q(edit(PELLWICK, (m) => { card(m, 'no-hype').dont = ['The valve is open'] }))); run(1, 'fault rules[0].dont[0] (no-hype)', 'test', at('bad.json'))
    writeFileSync(at('a.md'), '---\nx: seamless\n---\n\nIt is `seamless`.\n\nA seamless bed.\n')
    run(1, 'fault line 7: no-hype: "seamless"', 'check', 'article', at('a.md')); run(0, 'no fault a script can find; 1 question', 'check', 'interface', '--text', 'Edit watering plan'); run(2, 'surfaces: article, title', 'check', 'advert', '--text', 'a')
    for (const [n, t] of [['front.md', '---\nx: a\n---\n'], ['front-end.md', '---\nx: a\n---'], ['crlf.md', '---\r\nx: a\r\n---\r\n'], ['code.md', '```js\nlet a\n```\n'], ['mark.md', '# `a`\n\n- <!-- b -->\n'], ['blank.txt', ' \n']]) { writeFileSync(at(n), t); run(2, 'holds nothing to judge', 'check', 'article', at(n)) }
    for (const [s, t] of [['title', 'Why Bed Three froze'], ['article', 'You do not need a wetter bed.'], ['instructions', card(PELLWICK, 'short-steps').dont[0]]]) run(1, '(inferred rule, not confirmed)', 'check', s, '--text', t)
    const stated = c.cli('check', 'interface', '--text', 'Edit irrigation schedule'); if (stated.status !== 1 || stated.out.includes('not confirmed')) f.push('a stated choice is marked as inferred')
    run(1, 'is missing', 'guide', '--check'); run(0, 'wrote', 'guide'); run(0, 'ok:', 'guide', '--check')
    writeFileSync(G, readFileSync(G, 'utf8').replace('Do: Edit', 'Do: Change')); run(1, 'drift:', 'guide', '--check'); run(0, 'wrote', 'guide')
    writeFileSync(M, q({ ...PELLWICK, name: 'Other' })); run(1, 'drift:', 'guide', '--check')
    writeFileSync(G, '# Our own guide\n'); run(2, 'was not generated', 'guide')
    writeFileSync(M, q({ ...PELLWICK, who: 'team' })); run(2, 'who: must be one of person, product', 'test')
    writeFileSync(at('r.json'), q(titled(yes(1), yes(2), model(1)))); run(1, 'pending: 2 of 2 people gave the subject and the point; 1 more to ask; 1 model reading not counted', 'headline', at('r.json'))
    run(2, 'a proposal never replaces a manifest', 'propose', join(ROOT, 'examples/pellwick/answers.json'), '--out', M)
    return f
  },
  // The pages: front matter, links, and every field and command of the scripts described once where a reader looks.
  pages(c) {
    const f = [], d = c.docs, front = /^---\nname: authoring-voice\ndescription: (.*)\n---\n/.exec(d['SKILL.md'])
    if (!front || front[1].length > 1024 || /: | #/.test(front[1])) f.push('SKILL.md: front matter a strict host cannot read')
    if (d['SKILL.md'].split('\n').length > 80) f.push('SKILL.md is over 80 lines; move detail into a guide')
    for (const p of Object.keys(d)) if (p !== 'SKILL.md' && !d['SKILL.md'].includes(`](${p})`)) f.push(`SKILL.md does not route to ${p}`)
    for (const [p, t] of Object.entries(d)) for (const [, to] of t.matchAll(/\]\(([^)#]+)[^)]*\)/g)) if (!/^https?:/.test(to) && !existsSync(join(ROOT, dirname(p), to))) f.push(`${p}: link ${to} does not resolve`)
    const fields = d['references/manifest.md'], { properties } = voice.SCHEMA
    for (const k of [...Object.keys(properties), ...['rules', 'terms', 'banned', 'examples', 'inferred'].flatMap((x) => Object.keys(properties[x].items.properties)), ...properties.rules.items.properties.check.oneOf.map((x) => x.properties.by.const), ...voice.CASINGS, ...voice.HEADLINES, ...voice.REPLACEABLE]) if (!fields.includes(`\`${k}\``)) f.push(`references/manifest.md does not explain \`${k}\``)
    for (const k of ['propose', 'test', 'check', 'guide', 'headline', 'schema']) if (!Object.values(d).some((t) => t.includes(`author.mjs ${k}`))) f.push(`no page names the command ${k}`)
    return f
  },
}

const using = (more) => (c) => ({ ...c, ...more }), page = (p, from, to) => (c) => { if (!c.docs[p].includes(from)) throw new Error(`control: ${p} no longer holds ${q(from)}`); return { ...c, docs: { ...c.docs, [p]: c.docs[p].replace(from, to) } } }
const CONTROLS = {
  malformed: [[using({ problems: (m) => voice.against(voice.SCHEMA, m) }), /not rules\[1\]\.id/], [using({ problems: () => [] }), /names \[\]/]],
  voices: [[using({ guide: (m) => author.guide({ ...m, terms: [] }) }), /voice-guide.md differs/], [using({ scripts: "if (m.name === 'Pellwick')" }), /pellwick: a script names Pellwick/], [using({ testManifest: (m) => author.testManifest(edit(m, (x) => { x.casing.title = 'lower' })) }), /breaks/]],
  opposite: [[using({ checkText: () => [] }), /title: false,false/]],
  scope: [[using({ checkText: (m, s, t) => voice.checkText(edit(m, (x) => x.rules.concat(x.banned).forEach((r) => { r.surfaces = Object.keys(m.surfaces) })), s, t) }), /reaches interface/], [using({ forReader: (m) => voice.forReader(m, 'article') }), /one-grower is a question for interface/]],
  cards: [[using({ testManifest: (m) => ({ ...author.testManifest(m), faults: [] }) }), /no Don't to catch: \[\]/], [using({ testManifest: (m) => ({ ...author.testManifest(m), reader: [] }) }), /not listed as one/]],
  conflicts: [[using({ testManifest: () => ({ faults: [] }) }), /identical reader examples passed/]],
  advice: [[using({ checkWriting: voice.checkText }), /unsafe advice/], [using({ checkWriting: (m, s, t) => author.checkWriting(m, s, t) }), /warning treated/]],
  fences: [[using({ prose: (t) => t }), /fence ~ at indent 2/], [using({ prose: () => '' }), /four spaces/]],
  reading: [[using({ checkText: (m, s, t) => voice.checkText(m, s, t).filter((x) => x.write !== 'click') }), /^"Now choose it"/], [using({ checkText: (m, s, t) => voice.checkText({ ...m, terms: m.terms.map((x) => ({ ...x, not: x.not.filter((n) => n.toLowerCase() !== x.write.toLowerCase()) })) }, s, t) }), /Tideline settings, TIDELINE/], [using({ checkText: (m, s, t) => voice.checkText({ ...m, terms: m.terms.filter((x) => /\p{Lu}/u.test(x.write)) }, s, t) }), /^"tideline settings"/], [using({ checkText: (m, s, t) => voice.checkText({ ...m, terms: [] }, s, t) }), /spare plan/], [using({ checkText: (m, s, t) => voice.checkText(m, s, t.replace(/\n/g, '\n\n')) }), /word word word\\nword/]],
  propose: [[using({ propose: (a) => author.propose({ ...a, heard: voice.choices(PELLWICK) }) }), /marks , not/], [using({ propose: (a) => { const r = author.propose(a); return { ...r, manifest: { ...r.manifest, casing: { title: 'sentence' } } } } }), /from two titles/]],
  headline: [[using({ headline: (r) => author.headline({ ...r, readings: r.readings.map((x) => ({ ...x, kind: 'person' })) }) }), /m1 true/], [using({ headline: (r) => { const x = author.headline(r); return { verdict: x.verdict === 'pending' && x.right >= 2 ? 'pass' : x.verdict } } }), /pass, not pending/]],
  interview: [[using({ propose: (a) => author.propose({ ...a, heard: [...a.heard, 'surfaces.article'], inferred: [] }) }), /only the tone/],
    [using({ checkText: () => [] }), /missed stated ban/]],
  commands: [[using({ cli: (...a) => cli(...a.filter((x) => x !== '--check')) }), /^guide --check: exit 0/]],
  pages: [[page('SKILL.md', '](references/headline.md)', '](references/check.md)'), /does not route/], [page('references/manifest.md', '`whyNot`', 'the reason'), /explain `whyNot`/], [page('references/check.md', '](manifest.md', '](manifests.md'), /does not resolve/]],
}

const base = { ...voice, ...author, cli, docs: docs(), scripts: scripts(), guides: Object.fromEntries(VOICES.map((v) => [v, read(`examples/${v}/voice-guide.md`)])) }
let failed = 0, missed = 0, bit = 0
for (const [name, check] of Object.entries(CHECKS)) {
  const out = check(base)
  if (out.length) failed++
  console.log([`${out.length ? 'FAIL' : 'ok  '} ${name}`, ...out.map((x) => `     ${x}`)].join('\n'))
  if (!CONTROLS[name]) { missed++; console.log(`FAIL ${name} has no control`) }
  for (const [n, [change, re]] of (CONTROLS[name] ?? []).entries()) {
    const seen = check(change(base)).find((x) => re.test(x))
    if (seen) bit++; else missed++
    console.log(`${seen ? 'ok  ' : 'FAIL'} control ${name} (${n + 1}) ${seen ? 'fails as it must' : `did not fail with ${re}`}`)
  }
}
console.log(`authoring-voice check ${failed || missed ? 'FAILED' : 'passed'}: ${Object.keys(CHECKS).length - failed} checks passed, ${failed} failed; ${bit} controls bit, ${missed} did not`)
process.exitCode = failed || missed ? 1 : 0
