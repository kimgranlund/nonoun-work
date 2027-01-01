import json
import shutil
from dispatch import PLUGIN, spending_line


def register_selftest(cases, R, case, prep, put, rows, same, ticket):
    @cases(3)
    def spending_limit():
        from . import repo, sdlc
        folder = sdlc / 'spend'
        ticket(folder, 'L2')
        path = folder / 'handoff.md'
        initial = path.read_text() + '\n## Constraints\n'
        put(folder / 'step-1' / 'handoff.md', '## Step 1\n')
        for label, line, want in [
                ('absent', '', 'no paid calls'),
                ('ticket total', '- Spending limit: $2.50', '$2.50'),
                ('zero', '- Spending limit: $0.00', 'no paid calls'),
                ('indented example', '    - Spending limit: $1.00', 'no paid calls'),
                ('comment', '<!--\n- Spending limit: $5.00\n-->', 'no paid calls'),
                ('extra instructions', '- Spending limit: $2.50 or more', 'no paid calls'),
                ('ambiguous', '- Spending limit: $2.50\n- Spending limit: $3.00', 'no paid calls'),
                ('example', '```\n- Spending limit: $5.00\n```', 'no paid calls'),
                ('outside Constraints', '## Context\n- Spending limit: $5.00', 'no paid calls')]:
            put(path, initial + line + '\n')
            if label != 'ticket total':
                case('spending limit: ' + label, spending_line(folder) == 'Spending limit: ' + want)
                continue
            rc, got, _ = prep(repo, 'verifier', 'L2', '.sdlc/spend/step-1/handoff.md', '--dry-run')
            case('spending limit: ' + label, rc == 0 and ('Spending limit: ' + want) in got['prompt'].splitlines())

    @cases(85)
    def cases_1_to_3():
        from . import repo, sdlc
        # 1. Every level-table row, plain task handoff, no build or plan around.
        for role, level in rows:
            rc, got = same('row', repo, role, level, '.sdlc/t/handoff.md')
            case(f'{role} {level} defaults to no paid calls', rc == 0 and 'Spending limit: no paid calls' in got['prompt'].splitlines())

        # 2. Verifier family rule: newest build in the step dir, by runs.jsonl order.
        sw = sdlc / 't' / 'step-1'
        put(sw / 'handoff.md', '## Step 1\n')
        for lvl, mod in (('L5', 'fable'), ('L1', 'sonnet'), ('L3', 'opus')):
            put(sw / ('builder-%s.md' % lvl), '<!-- role=builder level=%s model=%s effort=x -->\n' % (lvl, mod))
        for newest in ('L5', 'L1', 'L3'):
            others = [l for l in ('L5', 'L1', 'L3') if l != newest]
            (R(sw) / 'runs.jsonl').write_text(''.join(json.dumps({'role': 'builder', 'level': l, 'file': 'builder-%s.md' % l}) + '\n' for l in others + [newest]))
            for vlevel in ('L1', 'L2', 'L3'):
                same('verifier after builder %s' % newest, repo, 'verifier', vlevel, '.sdlc/t/step-1/handoff.md')
        rc, got = same('verifier swap value', repo, 'verifier', 'L2', '.sdlc/t/step-1/handoff.md')
        case('verifier L2 after an opus build keeps sonnet', got['model'] == 'sonnet')
        (R(sw) / 'runs.jsonl').write_text(''.join(json.dumps({'role': 'builder', 'level': l, 'file': 'builder-%s.md' % l}) + '\n' for l in ('L3', 'L1')))
        rc, got = same('verifier swap value', repo, 'verifier', 'L2', '.sdlc/t/step-1/handoff.md')
        case('verifier L2 after a sonnet build moves to opus, same effort', (got['model'], got['effort']) == ('opus', 'high'))
        rc, got = same('verifier swap value', repo, 'verifier', 'L3', '.sdlc/t/step-1/handoff.md')
        case('verifier L3 after a sonnet build keeps fable', got['model'] == 'fable')
        (R(sw) / 'runs.jsonl').write_text(''.join(json.dumps({'role': 'builder', 'level': l, 'file': 'builder-%s.md' % l}) + '\n' for l in ('L1', 'L5')))
        rc, got = same('verifier swap value', repo, 'verifier', 'L3', '.sdlc/t/step-1/handoff.md')
        case('verifier L3 after a fable build moves to opus xhigh', (got['model'], got['effort']) == ('opus', 'xhigh'))
        # T-0519: verifier L1 is opus low, so an opus build moves it to sonnet at the same effort; no other row moves.
        for label, blvl, bmod, vlevel, want in (('verifier L1 after an opus builder L1 result runs sonnet low', 'L1', 'opus', 'L1', ('sonnet', 'low')),
                                                ('verifier L2 after an opus builder L3 result keeps sonnet high', 'L3', 'opus', 'L2', ('sonnet', 'high')),
                                                ('verifier L3 after an opus builder L4 result keeps fable xhigh', 'L4', 'opus', 'L3', ('fable', 'xhigh')),
                                                ('verifier L3 after an opus builder L5 result keeps fable xhigh', 'L5', 'opus', 'L3', ('fable', 'xhigh')),
                                                ('verifier L2 after a sonnet builder L2 result runs opus high', 'L2', 'sonnet', 'L2', ('opus', 'high')),
                                                ('negative control: verifier L1 after a sonnet builder L2 result keeps opus low', 'L2', 'sonnet', 'L1', ('opus', 'low'))):
            for old in sw.glob('builder-*.md'):
                old.unlink()
            put(sw / ('builder-%s.md' % blvl), '<!-- role=builder level=%s model=%s effort=x -->\n' % (blvl, bmod))
            (R(sw) / 'runs.jsonl').write_text(json.dumps({'role': 'builder', 'level': blvl, 'file': 'builder-%s.md' % blvl}) + '\n')
            rc, got = same('T-0519 %s builder %s' % (bmod, blvl), repo, 'verifier', vlevel, '.sdlc/t/step-1/handoff.md')
            case('T-0519: ' + label, rc == 0 and (got['model'], got['effort']) == want)
        shutil.rmtree(sw)

        # 2b. A solo ticket has no builder result: the newest solo record in runs.jsonl holds the family (T-0284).
        so = sdlc / 'so'
        put(so / 'handoff.md')
        for smodel, level, want in (('sonnet', 'L2', 'opus'), ('sonnet', 'L1', 'opus'), ('opus', 'L2', 'sonnet'), ('sonnet', 'L3', 'fable')):
            (R(so) / 'runs.jsonl').write_text(json.dumps({'role': 'solo', 'level': 'L2', 'model': smodel}) + '\n')
            rc, got, _ = prep(repo, 'verifier', level, '.sdlc/so/handoff.md', '--dry-run')
            case('verifier %s after a %s solo gets %s' % (level, smodel, want), rc == 0 and got['model'] == want)
        (R(so) / 'runs.jsonl').unlink()
        rc, got, _ = prep(repo, 'verifier', 'L2', '.sdlc/so/handoff.md', '--dry-run')
        case('verifier L2 with no solo record keeps sonnet', rc == 0 and got['model'] == 'sonnet')
        # T-0356: a sub-agent lane worktree holds no solo record, so fanout prep passes --solo-model
        rc, got, _ = prep(repo, 'verifier', 'L2', '.sdlc/so/handoff.md', '--dry-run', '--solo-model', 'sonnet')
        case('verifier L2 with --solo-model sonnet and no record moves to opus, same effort', rc == 0 and (got['model'], got['effort']) == ('opus', 'high'))
        rc, got, _ = prep(repo, 'verifier', 'L2', '.sdlc/so/handoff.md', '--dry-run', '--solo-model', 'opus')
        case('negative control: verifier L2 with --solo-model opus keeps sonnet', rc == 0 and got['model'] == 'sonnet')
        (R(so) / 'runs.jsonl').write_text(json.dumps({'role': 'solo', 'level': 'L3', 'model': 'opus'}) + '\n')
        rc, got, _ = prep(repo, 'verifier', 'L2', '.sdlc/so/handoff.md', '--dry-run', '--solo-model', 'sonnet')
        case('the runs.jsonl solo record wins over --solo-model: an opus record keeps verifier L2 on sonnet', rc == 0 and got['model'] == 'sonnet')
        (R(so) / 'runs.jsonl').unlink()
        # T-0516: the solo L2 row is Opus medium (the builder ladder shifted down one), so its record keeps verifier L2 on sonnet
        l2m, l2e = json.loads((PLUGIN / 'adapters' / 'claude' / 'levels.json').read_text())['solo']['L2']
        (R(so) / 'runs.jsonl').write_text(json.dumps({'role': 'solo', 'level': 'L2', 'model': l2m}) + '\n')
        rc, got, _ = prep(repo, 'verifier', 'L2', '.sdlc/so/handoff.md', '--dry-run')
        case('solo L2 is opus medium and its record keeps verifier L2 on sonnet', (l2m, l2e) == ('opus', 'medium') and rc == 0 and got['model'] == 'sonnet')
        (R(so) / 'runs.jsonl').unlink()

        # 3. Verifier at a task dir: the highest live step holds the build; superseded dirs are left out.
        td = sdlc / 'td'
        put(td / 'handoff.md')

        def build(step, lvl, mod):
            put(td / step / ('builder-%s.md' % lvl), '<!-- role=builder level=%s model=%s effort=x -->\n' % (lvl, mod))
        for label, setup in (('sonnet step build', lambda: build('step-1', 'L1', 'sonnet')),
                             ('fable step build', lambda: build('step-1', 'L5', 'fable')),
                             ('superseded opus ignored', lambda: (build('step-1', 'L1', 'sonnet'), build('step-2.superseded-1', 'L3', 'opus'))),
                             ('superseded sonnet ignored', lambda: (build('step-1', 'L3', 'opus'), build('step-2.superseded-1', 'L1', 'sonnet'))),
                             ('step-10 sonnet beats step-2 opus', lambda: (build('step-2', 'L3', 'opus'), build('step-10', 'L1', 'sonnet'))),
                             ('step-10 opus beats step-2 sonnet', lambda: (build('step-2', 'L1', 'sonnet'), build('step-10', 'L3', 'opus'))),
                             ('task dir build wins over step dirs', lambda: (put(R(td) / 'builder-L3.md', '<!-- role=builder level=L3 model=opus effort=x -->\n'), build('step-1', 'L1', 'sonnet'))),
                             ('no build anywhere', lambda: put(td / 'step-1' / 'handoff.md', '## Step 1\n'))):
            for child in list(td.iterdir()):
                if child.name != 'handoff.md':
                    shutil.rmtree(child) if child.is_dir() else child.unlink()
            setup()
            for vlevel in ('L1', 'L3'):
                same('task dir, ' + label, repo, 'verifier', vlevel, '.sdlc/td/handoff.md')
        shutil.rmtree(td)
