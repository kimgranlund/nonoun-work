#!/usr/bin/env python3
"""Marketplace context review harness (docs/planning/marketplace-context-review.md, T-1052).

Subcommands:
  inventory --out FILE   static inventory of skills, agents and plugin hooks files (method step 1)
  selftest               fixture checks, including a negative control for the A-G2 description cap
  probe                  run routing and false-fire probes with `claude -p` (method step 2); --samples N
                         runs each probe N times with ids suffixed #s1..#sN
  project                project the cost of both arms from a pilot (cold probe plus warm mean)
  score                  summarise probes.jsonl into routing and false-fire tables

Standard library only. The probe runner never edits the tree: each probe runs from an empty
scratch dir with built-in tools limited to Skill and one turn.
"""
import argparse
import concurrent.futures
import fnmatch
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parent.parent
PROBES_FILE = Path(__file__).resolve().parent / 'context_review_probes.json'
# The same two patterns the acceptance criterion passes to find(1); fnmatch's * crosses '/' as find -path does.
ITEM_PATTERNS = ('*/skills/*/SKILL.md', 'plugins/*/agents/*.md')
DESCRIPTION_CAP = 1536          # A-G2: description plus when_to_use, per the skills docs
COMPACTION_TOKENS = 5000        # A4: re-attach cap per skill body
AGENT_LISTING_TOKENS = 15000    # A5: host warning threshold for agent descriptions
EMPHASIS_WORDS = ('NEVER', 'MUST', 'ALWAYS', 'IMPORTANT', 'CRITICAL', 'REQUIRED', 'SHALL', 'ONLY', 'NOT')
# All-caps tokens that are names, not emphasis.
ACRONYMS = set('''API APIS JSON JSONL YAML HTML CSS DOM URL URLS HTTP HTTPS MCP SDK CLI README AGENTS CLAUDE
SKILL SKILLS CONTEXT INDEX ROADMAP NOTES CHANGELOG CONTRIBUTING TODO FIXME LICENSE MIT ARIA WCAG APCA OKLCH
SRGB RGB HSL HCT UTF ASCII SVG PNG JPEG PDF GPU CPU RAM SSH TLS JWT OAUTH UUID CRUD REST HEAD PATH HOME
TMPDIR NODE NPM CSV SQL XML RAG KPI KPIS ADR ADRS ICM KOS CNL OWL RDF LLM LLMS PR PRS CI UI UX IDE LSP TTL
USD EOF ARGUMENTS PROMPT INSTRUCTIONS DESIGN BRAND GOAL GOALS TICKET OPEN PASS FAIL PENDING NONE WIP'''.split())
MODEL_RE = re.compile(r'\bclaude-(?:opus|sonnet|haiku|fable)-[0-9][\w.-]*|\b(?:opus|sonnet|haiku|fable)(?:[ -]?[0-9](?:\.[0-9x])?)?\b'
                      r'|\bgpt-[0-9][\w.-]*', re.I)
OVERRIDE_RE = re.compile(r'\b(instead of|rather than|override|overrides|ignore the|do not use|never use|'
                         r'regardless of|even if|even when|in place of)\b', re.I)
CONTRACT_RE = re.compile(r'`[^`]+`|\]\([^)]+\)|\b\w+\.(?:py|sh|md|json|jsonl|yml|yaml|toml|js|ts)\b|'
                         r'--[a-z][\w-]+|\$\{?[A-Z_]+|\b[0-9][0-9,.]*\b')


def front_matter(text):
    """Top-level front matter keys as a YAML parser reads them, standard library only:
    plain, quoted, folded (>) and literal (|) scalars. Nested maps and lists are kept raw."""
    front = re.match(r'---\n(.*?)\n---', text, flags=re.S)
    if not front:
        return {}, text
    lines = front.group(1).split('\n')
    body = text[front.end():].lstrip('\n')
    out = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r'([A-Za-z_][\w-]*):(.*)$', line)
        if not m:
            i += 1
            continue
        key, head = m.group(1), m.group(2).strip()
        block = []
        j = i + 1
        while j < len(lines) and (not lines[j].strip() or lines[j][0].isspace()):
            block.append(lines[j])
            j += 1
        while block and not block[-1].strip():
            block.pop()
        if head[:1] in ('>', '|'):
            indent = min((len(b) - len(b.lstrip()) for b in block if b.strip()), default=0)
            raw = [b[indent:] for b in block]
            if head[0] == '|':
                value = '\n'.join(raw)
            else:
                value = re.sub(r'(?<!\n)\n(?!\n)', ' ', '\n'.join(raw)).replace('\n\n', '\n')
        else:
            joined = ' '.join([head] + [b.strip() for b in block if b.strip()])
            if joined.startswith('"'):
                try:
                    value = json.loads(joined)
                except ValueError:
                    value = joined.strip('"')
            elif joined.startswith("'"):
                value = joined[1:-1].replace("''", "'")
            else:
                value = joined
        out[key] = value
        i = j
    return out, body


def truthy(value):
    return str(value).strip().lower() in ('true', 'yes', 'on')


def prose_lines(body):
    """Body lines outside fenced code blocks, without blank lines and table separators."""
    out, fenced = [], False
    for line in body.split('\n'):
        if line.lstrip().startswith(('```', '~~~')):
            fenced = not fenced
            continue
        if fenced or not line.strip() or re.match(r'\s*\|?[\s:|-]+\|[\s:|-]*$', line):
            continue
        out.append(line)
    return out


def emphasis(lines):
    words = caps = hit_lines = hard = hard_lines = 0
    for line in lines:
        clean = re.sub(r'`[^`]*`|\]\([^)]*\)|https?://\S+', '', line)
        w = len(re.findall(r'\b(?:%s)\b' % '|'.join(EMPHASIS_WORDS), clean))
        c = sum(1 for tok in re.findall(r'\b[A-Z][A-Z]{3,}\b', clean)
                if tok not in ACRONYMS and tok not in EMPHASIS_WORDS)
        h = len(re.findall(r'\b(?:NEVER|MUST)\b', clean))
        hard += h
        hard_lines += 1 if h else 0
        words += w
        caps += c
        hit_lines += 1 if (w or c) else 0
    return {'emphasis_words': words, 'caps_words': caps, 'emphasis_count': words + caps,
            'emphasis_lines': hit_lines, 'emphasis_line_pct': round(100.0 * hit_lines / len(lines), 1) if lines else 0.0,
            'never_must': hard, 'never_must_lines': hard_lines}


def instruction_labels(lines):
    """Heuristic Contract / Coaching / Override split of instruction lines (list items and paragraph lines,
    not headings). A heuristic, so rubric B2 rows built on it are [U]."""
    counts = {'contract': 0, 'coaching': 0, 'override': 0}
    for line in lines:
        s = line.strip()
        if s.startswith('#') or s.startswith('|'):
            continue
        if OVERRIDE_RE.search(s):
            counts['override'] += 1
        elif CONTRACT_RE.search(s):
            counts['contract'] += 1
        else:
            counts['coaching'] += 1
    return counts


def models_named(text):
    found = sorted({m.group(0).lower().replace(' ', '-').rstrip('.-') for m in MODEL_RE.finditer(text)})
    return found


def plugins_named(text, plugin, names, skill_names=None):
    """Other marketplace plugins a text depends on: by plugin name, by a namespaced id (`design:ui-colors`), or by
    a distinctive (hyphenated) skill or agent name that only the other plugin ships."""
    out = []
    for other in names:
        if other == plugin:
            continue
        if other in ('design', 'context'):
            pat = (r'(?<![\w-])%s:[a-z][\w-]*|plugins/%s\b|`%s`(?:\s+plugin)|\b%s plugin\b'
                   % (other, other, other, other))
        else:
            pat = r'(?<![\w/-])%s(?![\w-])' % re.escape(other)
        hit = re.search(pat, text)
        if not hit and skill_names:
            own = skill_names.get(plugin, set())
            for name in sorted(skill_names.get(other, ())):
                if '-' in name and name not in own and re.search(r'(?<![\w/:-])%s(?![\w-])' % re.escape(name), text):
                    hit = True
                    break
        if hit:
            out.append(other)
    return out


NAMESPACE_RE = re.compile(r'(?<![\w/.-])`?([a-z][a-z0-9-]{2,}):([a-z][a-z0-9-]{2,})`?')
NOT_NAMESPACES = {'http', 'https', 'mailto', 'file', 'data', 'git', 'ssh', 'node', 'npm', 'kind', 'mode', 'type',
                  'status', 'size', 'priority', 'level', 'role', 'name', 'model', 'effort', 'description', 'tools',
                  'layout', 'source', 'verify', 'router', 'issue', 'depends', 'title', 'arm', 'set', 'lane', 'cap',
                  'verifier', 'outcome', 'work', 'root', 'when', 'phase', 'stage', 'step', 'tier', 'host'}


def outside_namespaces(text, names):
    """Namespaced skill ids that point outside the marketplace (`teamwork:fleet-rules`, `harness:make-agent`)."""
    found = set()
    for m in NAMESPACE_RE.finditer(text):
        ns = m.group(1)
        if ns in names or ns in NOT_NAMESPACES or not m.group(0).startswith('`'):
            continue
        found.add('%s:%s' % (ns, m.group(2)))
    return sorted(found)


def hooks_files(root):
    """Each plugin's Claude hooks file: the one its manifest names, else hooks/hooks.json."""
    out = []
    for plugin in sorted((root / 'plugins').iterdir()):
        manifest = plugin / '.claude-plugin' / 'plugin.json'
        named = None
        if manifest.is_file():
            named = json.loads(manifest.read_text()).get('hooks')
        path = (plugin / named) if isinstance(named, str) else plugin / 'hooks' / 'hooks.json'
        if path.is_file():
            out.append(path)
    return out


def hook_item(root, path, names):
    data = json.loads(path.read_text())
    events = {}
    commands = []
    for event, groups in (data.get('hooks') or {}).items():
        for group in groups:
            for hook in group.get('hooks', []):
                events[event] = events.get(event, 0) + 1
                commands.append({'event': event, 'matcher': group.get('matcher', ''), 'command': hook.get('command', '')})
    plugin = path.relative_to(root).parts[1]
    text = path.read_text()
    scripts_chars = 0
    for c in commands:
        for rel in re.findall(r'\$\{CLAUDE_PLUGIN_ROOT\}/([^"\s]+)', c['command']):
            target = root / 'plugins' / plugin / rel
            if target.is_file():
                scripts_chars += len(target.read_text(errors='replace'))
    return {'path': str(path.relative_to(root)), 'plugin': plugin, 'kind': 'hooks', 'name': path.name,
            'surface': 'hooks: on events', 'characters': len(text), 'script_characters': scripts_chars,
            'model_invocable': False, 'description_characters': 0, 'events': events, 'hook_count': len(commands),
            'commands': commands, 'emphasis_count': 0, 'models_named': [], 'plugins_named': plugins_named(text, plugin, names),
            'outside_namespaces': []}


def item(root, path, names, skill_names=None):
    rel = str(path.relative_to(root))
    parts = Path(rel).parts
    plugin = parts[1]
    kind = 'skill' if path.name == 'SKILL.md' else 'agent'
    text = path.read_text(errors='replace')
    fm, body = front_matter(text)
    description = str(fm.get('description', ''))
    when = str(fm.get('when_to_use', ''))
    lines = prose_lines(body)
    if kind == 'skill':
        model_invocable = not truthy(fm.get('disable-model-invocation', 'false'))
        user_invocable = not (str(fm.get('user-invocable', 'true')).strip().lower() == 'false')
        surface = 'skill listing (always) + body on invocation'
    else:
        model_invocable = True
        user_invocable = False
        surface = 'agent listing (always) + body per spawn'
    body_tokens = round(len(body) / 4)
    # Emphasis lines that sit past the compaction re-attach cap (approximate: 4 characters per token).
    late = 0
    offset = 0
    for line in body.split('\n'):
        if offset / 4 > COMPACTION_TOKENS and re.search(r'\b(?:NEVER|MUST)\b', line):
            late += 1
        offset += len(line) + 1
    record = {
        'path': rel, 'plugin': plugin, 'kind': kind, 'name': str(fm.get('name', path.parent.name if kind == 'skill' else path.stem)),
        'surface': surface, 'characters': len(text), 'body_characters': len(body), 'body_tokens_est': body_tokens,
        'lines': len(lines), 'model_invocable': model_invocable, 'user_invocable': user_invocable,
        'description': description, 'description_characters': len(description) + len(when),
        'has_not_clause': bool(re.search(r'\bNOT\b', description)),
        'model': str(fm.get('model', '')), 'effort': str(fm.get('effort', '')),
        'models_named': models_named(text), 'plugins_named': plugins_named(text, plugin, names, skill_names),
        'outside_namespaces': outside_namespaces(text, names),
        'late_hard_gates': late, 'instructions': instruction_labels(lines),
    }
    record.update(emphasis(lines))
    return record


def collect(root):
    root = Path(root)
    names = sorted(p.name for p in (root / 'plugins').iterdir() if p.is_dir())
    paths = []
    for dirpath, dirnames, filenames in os.walk(root / 'plugins'):
        dirnames.sort()
        for f in sorted(filenames):
            rel = str((Path(dirpath) / f).relative_to(root))
            if any(fnmatch.fnmatch(rel, pat) for pat in ITEM_PATTERNS):
                paths.append(root / rel)
    skill_names = {}
    for p in paths:
        rel = p.relative_to(root).parts
        skill_names.setdefault(rel[1], set()).add(p.parent.name if p.name == 'SKILL.md' else p.stem)
    items = [item(root, p, names, skill_names) for p in paths]
    items += [hook_item(root, p, names) for p in hooks_files(root)]
    return items


def check_description_cap(items):
    """A-G2: no description plus when_to_use over the cap. Returns the failing items."""
    return [i for i in items if i['kind'] == 'skill' and i['description_characters'] > DESCRIPTION_CAP]


def summarise(items):
    plugins = {}
    for i in items:
        p = plugins.setdefault(i['plugin'], {'skills': 0, 'model_invocable_skills': 0, 'agents': 0, 'hooks_files': 0,
                                            'hook_commands': 0, 'skill_description_characters': 0,
                                            'agent_description_characters': 0, 'body_characters': 0,
                                            'emphasis_lines': 0, 'prose_lines': 0, 'contract': 0, 'coaching': 0,
                                            'override': 0, 'never_must_lines': 0, 'models_named': set(),
                                            'plugins_named': set(), 'outside_namespaces': set()})
        if i['kind'] == 'skill':
            p['skills'] += 1
            if i['model_invocable']:
                p['model_invocable_skills'] += 1
                p['skill_description_characters'] += i['description_characters']
        elif i['kind'] == 'agent':
            p['agents'] += 1
            p['agent_description_characters'] += i['description_characters']
        else:
            p['hooks_files'] += 1
            p['hook_commands'] += i['hook_count']
        if i['kind'] != 'hooks':
            p['body_characters'] += i['body_characters']
            p['emphasis_lines'] += i['emphasis_lines']
            p['never_must_lines'] += i['never_must_lines']
            p['outside_namespaces'].update(i['outside_namespaces'])
            p['prose_lines'] += i['lines']
            for k in ('contract', 'coaching', 'override'):
                p[k] += i['instructions'][k]
        p['models_named'].update(i['models_named'])
        p['plugins_named'].update(i['plugins_named'])
    for p in plugins.values():
        p['models_named'] = sorted(p['models_named'])
        p['plugins_named'] = sorted(p['plugins_named'])
        p['outside_namespaces'] = sorted(p['outside_namespaces'])
        p['never_must_line_pct'] = round(100.0 * p['never_must_lines'] / p['prose_lines'], 1) if p['prose_lines'] else 0.0
        total = p['contract'] + p['coaching'] + p['override']
        p['contract_pct'] = round(100.0 * p['contract'] / total, 1) if total else 0.0
        p['emphasis_line_pct'] = round(100.0 * p['emphasis_lines'] / p['prose_lines'], 1) if p['prose_lines'] else 0.0
    totals = {
        'items': len(items),
        'skills': sum(1 for i in items if i['kind'] == 'skill'),
        'model_invocable_skills': sum(1 for i in items if i['kind'] == 'skill' and i['model_invocable']),
        'agents': sum(1 for i in items if i['kind'] == 'agent'),
        'hooks_files': sum(1 for i in items if i['kind'] == 'hooks'),
        'skill_description_characters': sum(i['description_characters'] for i in items if i['kind'] == 'skill' and i['model_invocable']),
        'agent_description_characters': sum(i['description_characters'] for i in items if i['kind'] == 'agent'),
        'description_cap_failures': [i['path'] for i in check_description_cap(items)],
        'max_description_characters': max((i['description_characters'] for i in items if i['kind'] == 'skill'), default=0),
    }
    totals['agent_description_tokens_est'] = round(totals['agent_description_characters'] / 4)
    return totals, plugins


def cmd_inventory(args):
    root = Path(args.root).resolve()
    items = collect(root)
    totals, plugins = summarise(items)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'root': str(root), 'totals': totals, 'plugins': plugins, 'items': items}, indent=1) + '\n')
    print('inventory: %d items (%d skills, %d agents, %d hooks files) -> %s'
          % (totals['items'], totals['skills'], totals['agents'], totals['hooks_files'], out))
    return 0


def probe_gaps(items, data):
    """Model-invocable skill ids without exactly 2 positive and 1 near-miss probe. check-packaging.py and
    selftest both use this, so the rule has one home. A disable-model-invocation skill needs no probe."""
    per = {}
    for p in data['probes']:
        if p['set'] != 'negative':
            per.setdefault(p['skill'], []).append(p['set'])
    invocable = {'%s:%s' % (i['plugin'], i['name']) for i in items if i['kind'] == 'skill' and i['model_invocable']}
    return sorted(k for k in invocable if sorted(per.get(k, [])) != ['near-miss', 'positive', 'positive'])


def selftest(_args=None):
    failures = []

    def expect(ok, what):
        print(('ok   ' if ok else 'FAIL ') + what)
        if not ok:
            failures.append(what)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / 'plugins/alpha/.claude-plugin').mkdir(parents=True)
        (root / 'plugins/alpha/.claude-plugin/plugin.json').write_text(json.dumps({'name': 'alpha', 'hooks': './adapters/claude/hooks.json'}))
        (root / 'plugins/alpha/adapters/claude').mkdir(parents=True)
        (root / 'plugins/alpha/hooks').mkdir()
        (root / 'plugins/alpha/hooks/guard.sh').write_text('#!/bin/sh\nexit 0\n')
        (root / 'plugins/alpha/adapters/claude/hooks.json').write_text(json.dumps({'hooks': {'PreToolUse': [
            {'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': '"${CLAUDE_PLUGIN_ROOT}/hooks/guard.sh"'}]}]}}))
        (root / 'plugins/beta').mkdir()
        long_desc = 'Use this fixture skill when a check needs a long description. ' * 30
        long_desc = long_desc[:1600]
        skills = {
            'plugins/alpha/skills/short/SKILL.md': '---\nname: short\ndescription: "Short skill. NOT for beta:long."\n---\nRun `tool.py` first.\nYou MUST NEVER skip it.\nThink carefully.\n',
            'plugins/alpha/skills/long/SKILL.md': '---\nname: long\ndescription: >\n  %s\n---\nBody.\n' % long_desc,
            'plugins/beta/skills/quiet/SKILL.md': '---\nname: quiet\ndescription: Quiet skill for the sdlc and alpha plugin, on claude-opus-5-5.\ndisable-model-invocation: true\n---\nUse sonnet here instead of the default.\n',
            'plugins/beta/skills/nested/references/deep/SKILL.md': '---\nname: deep\ndescription: nested copy\n---\nx\n',
            'plugins/alpha/agents/role.md': '---\nname: role\ndescription: "role at level L1: sonnet high. Same role as the role agent."\nmodel: sonnet\n---\nYou are a role.\n',
        }
        for rel, text in skills.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text)
        (root / 'plugins/alpha/skills/short/notes.md').write_text('not an item\n')
        items = collect(root)
        by = {i['path']: i for i in items}
        expect(len(items) == 6, 'item count is 5 matched files plus 1 hooks file (got %d)' % len(items))
        expect('plugins/beta/skills/nested/references/deep/SKILL.md' in by, 'a nested SKILL.md matches */skills/*/SKILL.md as find -path does')
        failing = [i['path'] for i in check_description_cap(items)]
        expect(failing == ['plugins/alpha/skills/long/SKILL.md'],
               'negative control: a 1,600-character description fails A-G2 (failing: %s)' % failing)
        expect(by['plugins/alpha/skills/long/SKILL.md']['description_characters'] == 1600, 'folded description parses to 1,600 characters')
        short = by['plugins/alpha/skills/short/SKILL.md']
        expect(short['emphasis_words'] == 2, 'MUST and NEVER count as emphasis words (got %d)' % short['emphasis_words'])
        expect(short['has_not_clause'], 'a NOT clause is detected in a description')
        expect(short['plugins_named'] == ['beta'], 'a namespaced beta:long counts as naming beta (got %s)' % short['plugins_named'])
        quiet = by['plugins/beta/skills/quiet/SKILL.md']
        expect(quiet['model_invocable'] is False, 'disable-model-invocation: true marks a skill user-only')
        expect('claude-opus-5-5' in quiet['models_named'] and 'sonnet' in quiet['models_named'], 'model ids are found (got %s)' % quiet['models_named'])
        expect(quiet['plugins_named'] == ['alpha', 'sdlc'] or quiet['plugins_named'] == ['alpha'],
               'other plugins are found by name (got %s)' % quiet['plugins_named'])
        expect(quiet['instructions']['override'] == 1, 'an "instead of" line counts as an Override')
        hooks = [i for i in items if i['kind'] == 'hooks']
        expect(len(hooks) == 1 and hooks[0]['events'] == {'PreToolUse': 1}, 'the manifest-named hooks file is one item with its events')
        full = {'probes': [{'skill': s, 'set': kind} for s in ('alpha:short', 'alpha:long', 'beta:deep')
                           for kind in ('positive', 'positive', 'near-miss')]}
        expect(probe_gaps(items, full) == [], 'a full probe set has no gaps; disabled beta:quiet needs none')
        expect(probe_gaps(items, {'probes': full['probes'][1:]}) == ['alpha:short'],
               'negative control: one probe removed names that skill')
        totals, _ = summarise(items)
        expect(totals['description_cap_failures'] == ['plugins/alpha/skills/long/SKILL.md'], 'totals name the A-G2 failure')
    # Stream parsing: a Skill tool_use is the route; a plain answer routes to none; a broken stream is invalid.
    stream = [
        {'type': 'system', 'subtype': 'init', 'model': 'claude-sonnet-5-5', 'skills': ['a:b'], 'plugins': [], 'permissionMode': 'default'},
        {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': 'Skill', 'input': {'skill': 'alpha:short'}},
                                                      {'type': 'tool_use', 'name': 'Skill', 'input': {'skill': 'alpha:long'}}]}},
        {'type': 'user', 'message': {'content': [{'type': 'text', 'text': 'Base directory for this skill: /x/alpha/skills/short\n\n# short'}]}},
        {'type': 'result', 'subtype': 'error_max_turns', 'total_cost_usd': 0.02, 'is_error': True},
    ]
    parsed = parse_stream('\n'.join(json.dumps(s) for s in stream))
    expect(parsed['routed'] == 'alpha:short' and parsed['cost_usd'] == 0.02 and parsed['valid'],
           'a Skill tool_use is the route and cost comes from the result line')
    expect(parsed['skills_called'] == ['alpha:short', 'alpha:long'] and parsed['base_dirs'] == ['/x/alpha/skills/short'],
           'every Skill call in the turn and the loaded base directory are kept')
    parsed = parse_stream('\n'.join(json.dumps(s) for s in [stream[0], {'type': 'result', 'subtype': 'success', 'total_cost_usd': 0.01}]))
    expect(parsed['routed'] == 'none' and parsed['valid'], 'no Skill call routes to none')
    expect(not parse_stream('')['valid'], 'an empty stream is invalid, not a route to none')
    expect(not parse_stream(json.dumps({'type': 'result', 'subtype': 'error_during_execution'}))['valid'],
           'a stream with no init line and an error result is invalid')
    market = {'alpha'}
    expect(classify({'expected': ['alpha:short'], 'set': 'positive'}, 'alpha:short', market) == 'hit', 'expected route scores hit')
    expect(classify({'expected': ['none'], 'set': 'negative'}, 'alpha:short', market) == 'false-fire', 'a marketplace skill on a negative probe is a false fire')
    expect(classify({'expected': ['none'], 'set': 'negative'}, 'simplify', market) == 'other-skill', 'a host skill on a negative probe is not a marketplace false fire')
    expect(classify({'expected': ['alpha:short'], 'set': 'positive'}, 'short', market, {'short'}) == 'shadow-hit',
           'a bare personal copy of the expected skill scores as a shadow')
    expect(classify({'expected': ['alpha:long'], 'set': 'near-miss', 'skill': 'alpha:short'}, 'alpha:short', market) == 'excluded-fire',
           'a near miss that routes to the excluding skill is an excluded fire')
    # Samples: N copies with suffixed ids; rates count each sample once, per base probe.
    two = [{'id': 'neg.01', 'set': 'negative', 'expected': ['none']}, {'id': 'neg.02', 'set': 'negative', 'expected': ['none']}]
    sampled = expand_samples(two, 3)
    expect([p['id'] for p in sampled] == ['neg.01#s1', 'neg.01#s2', 'neg.01#s3', 'neg.02#s1', 'neg.02#s2', 'neg.02#s3']
           and {p['base_id'] for p in sampled} == {'neg.01', 'neg.02'}, '--samples 3 gives 3 suffixed ids per probe')
    expect([p['id'] for p in expand_samples(two, 1)] == ['neg.01', 'neg.02'], '--samples 1 keeps the plain ids')
    recs = [dict(p, outcome='hit', routed='none') for p in sampled]
    recs[0].update(outcome='false-fire', routed='alpha:short')
    recs[1].update(outcome='false-fire', routed='alpha:short')
    recs[3].update(outcome='other-skill', routed='simplify')
    rates = false_fire_rates(recs)
    expect(rates['neg.01'] == {'samples': 3, 'fires': 2, 'rate': 0.667, 'skills': {'alpha:short': 2}},
           'a skill firing in 2 of 3 samples is a 2/3 false-fire rate (got %s)' % rates.get('neg.01'))
    expect(rates['neg.02']['fires'] == 0 and rates['neg.02']['samples'] == 3,
           'negative control: a host skill on every sample is not a marketplace false fire (got %s)' % rates.get('neg.02'))
    expect(false_fire_rates([{'id': 'neg.03', 'set': 'negative', 'outcome': 'false-fire', 'routed': 'a:b'}])['neg.03']['samples'] == 1,
           'an unsuffixed record without base_id is its own base probe')
    data = json.loads(PROBES_FILE.read_text()) if PROBES_FILE.is_file() else None
    expect(data is not None, 'the probe set exists next to the harness')
    if data is not None:
        live = [i for i in collect(ROOT) if i['kind'] == 'skill']
        invocable = {'%s:%s' % (i['plugin'], i['name']) for i in live if i['model_invocable']}
        ids = [p['id'] for p in data['probes']]
        expect(len(ids) == len(set(ids)), 'probe ids are unique')
        expect(sum(1 for p in data['probes'] if p['set'] == 'negative') == 30, 'the negative set has 30 probes')
        wrong = probe_gaps(live, data)
        expect(not wrong, 'each model-invocable skill has 2 positive and 1 near-miss probe (wrong: %s)' % wrong[:5])
        extra = sorted({p['skill'] for p in data['probes'] if p['set'] != 'negative'} - invocable)
        expect(not extra, 'no probe targets a skill that is not model-invocable (extra: %s)' % extra)
        bad = sorted({e for p in data['probes'] for e in p['expected'] if e != 'none' and e not in invocable and e not in HOST_SKILLS})
        expect(not bad, 'every expected route is a model-invocable skill id, a host built-in, or none (bad: %s)' % bad)
    print('selftest: %d failure(s)' % len(failures))
    return 1 if failures else 0


# ---------------------------------------------------------------- probes

# Host built-in skills a near-miss or negative probe may accept (they are not marketplace skills).
HOST_SKILLS = {'doctor', 'loop', 'schedule', 'code-review', 'plugin-authoring'}
# Every MCP server seen on this machine; probes deny their tools so a probe cannot act through one.
MCP_DENY = ['mcp__cmux-cua', 'mcp__pencil', 'mcp__plugin_brand-design_brand-corpus', 'mcp__plugin_figma_figma',
            'mcp__claude_ai_Claude_Docs', 'mcp__claude_ai_Linear', 'mcp__claude_ai_Cloudflare_Developer_Platform',
            'mcp__claude_ai_Figma', 'mcp__easel']
VALID_RESULTS = ('success', 'error_max_turns')


def parse_stream(text):
    skills, base_dirs, other, cost, init, subtype = [], [], [], None, None, None
    for line in text.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get('type') == 'system' and d.get('subtype') == 'init':
            init = d
        elif d.get('type') == 'assistant':
            for block in (d.get('message') or {}).get('content') or []:
                if block.get('type') == 'tool_use':
                    if block.get('name') == 'Skill':
                        skills.append((block.get('input') or {}).get('skill') or '?')
                    else:
                        other.append(block.get('name'))
        elif d.get('type') == 'user':
            content = (d.get('message') or {}).get('content')
            for block in content if isinstance(content, list) else []:
                text_ = block.get('text') if isinstance(block, dict) else None
                m = re.match(r'Base directory for this skill: (\S+)', text_ or '')
                if m:
                    base_dirs.append(m.group(1))
        elif d.get('type') == 'result':
            cost = d.get('total_cost_usd')
            subtype = d.get('subtype')
    init = init or {}
    return {'routed': skills[0] if skills else 'none', 'skills_called': skills, 'base_dirs': base_dirs,
            'other_tools': other, 'cost_usd': cost, 'result': subtype, 'init': bool(init),
            'valid': bool(init) and subtype in VALID_RESULTS,
            'model': init.get('model'), 'permission_mode': init.get('permissionMode'),
            'skills_loaded': len(init.get('skills') or []),
            'plugins': [(p.get('name'), p.get('version'), p.get('source')) for p in init.get('plugins') or []]}


def marketplace_plugins(root=ROOT):
    return {p.name for p in (Path(root) / 'plugins').iterdir() if p.is_dir()}


def bare(name):
    return name.split(':', 1)[-1]


def classify(probe, routed, market, market_names=()):
    """Score one route. A route with no plugin prefix whose name matches a marketplace skill is a personal or
    project copy shadowing the plugin skill (as-installed arm)."""
    expected = probe['expected']
    if routed in expected:
        return 'hit'
    is_market = ':' in routed and routed.split(':', 1)[0] in market
    is_shadow = ':' not in routed and routed != 'none' and (
        routed in market_names or any(bare(e) == routed for e in expected if e != 'none'))
    if probe['set'] == 'negative':
        if is_market:
            return 'false-fire'
        if is_shadow:
            return 'shadow-fire'
        return 'other-skill' if routed != 'none' else 'hit'
    if routed == 'none':
        return 'miss'
    if probe['set'] == 'near-miss' and probe.get('skill') and bare(routed) == bare(probe['skill']):
        return 'excluded-fire' if is_market else 'shadow-excluded-fire'
    if is_shadow and any(bare(e) == routed for e in expected):
        return 'shadow-hit'
    if is_shadow:
        return 'shadow-wrong'
    return 'wrong-route' if is_market else 'other-skill'


def probe_cmd(arm, request, root):
    cmd = ['claude', '-p', '--model', 'sonnet', '--tools', 'Skill', '--max-turns', '1',
           '--output-format', 'stream-json', '--verbose', '--no-session-persistence', '--max-budget-usd', '1',
           '--disallowedTools', ','.join(MCP_DENY)]
    if arm == 'clean':
        # dontAsk denies a skill that would prompt (one with allowed-tools) at once instead of after a long wait;
        # the route is the Skill call itself, made before the permission decision.
        cmd += ['--setting-sources', 'project', '--permission-mode', 'dontAsk']
        for p in sorted((Path(root) / 'plugins').iterdir()):
            if (p / '.claude-plugin' / 'plugin.json').is_file():
                cmd += ['--plugin-dir', str(p)]
    cmd += ['--', request]
    return cmd


SAMPLE_SEP = '#s'


def expand_samples(probes, n):
    """One probe per sample: n > 1 suffixes each id with #s1..#sN and keeps the probe's own id as base_id."""
    if n <= 1:
        return [dict(p, base_id=p['id']) for p in probes]
    return [dict(p, id='%s%s%d' % (p['id'], SAMPLE_SEP, k), base_id=p['id']) for p in probes for k in range(1, n + 1)]


def base_id(record):
    return record.get('base_id') or record['id'].split(SAMPLE_SEP, 1)[0]


def false_fire_rates(records):
    """Per negative probe: samples run, false fires, rate, and each skill fired with its count."""
    out = {}
    for r in records:
        if r['set'] != 'negative':
            continue
        row = out.setdefault(base_id(r), {'samples': 0, 'fires': 0, 'rate': 0.0, 'skills': {}})
        row['samples'] += 1
        if r['outcome'] in ('false-fire', 'shadow-fire'):
            row['fires'] += 1
            row['skills'][r['routed']] = row['skills'].get(r['routed'], 0) + 1
    for row in out.values():
        row['rate'] = round(row['fires'] / row['samples'], 3) if row['samples'] else 0.0
    return dict(sorted(out.items()))


def load_records(path):
    if not Path(path).is_file():
        return []
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def cmd_probe(args):
    data = json.loads(Path(args.set_file).read_text())
    probes = data['probes']
    if args.only_set:
        probes = [p for p in probes if p['set'] in args.only_set.split(',')]
    if args.ids:
        order = args.ids.split(',')
        by_id = {p['id']: p for p in probes}
        probes = [by_id[i] for i in order if i in by_id]
    probes = expand_samples(probes, args.samples)
    records = Path(args.records)
    records.mkdir(parents=True, exist_ok=True)
    out = records / 'probes.jsonl'
    done = {(r['arm'], r['id']) for r in load_records(out) if r['outcome'] != 'error'}
    todo = [p for p in probes if (args.arm, p['id']) not in done]
    if args.limit:
        todo = todo[:args.limit]
    scratch = Path(args.scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    if any(scratch.iterdir()):
        print('probe: scratch dir %s is not empty' % scratch, file=sys.stderr)
        return 2
    raw = records / 'raw'
    raw.mkdir(exist_ok=True)
    market = marketplace_plugins(args.root)
    market_names = {i['name'] for i in collect(args.root) if i['kind'] == 'skill'}
    lock = threading.Lock()
    # in_flight and max_cost reserve budget for probes already running, so a parallel run stays under --budget.
    state = {'spent': 0.0, 'errors_in_row': 0, 'stop': '', 'in_flight': 0, 'max_cost': 0.0}
    deadline = time.time() + args.seconds if args.seconds else None

    def run(p):
        if state['stop'] or (deadline and time.time() > deadline):
            return None
        with lock:
            if args.budget and state['spent'] + (state['in_flight'] + 1) * state['max_cost'] > args.budget:
                state['stop'] = state['stop'] or 'budget'
                return None
            state['in_flight'] += 1
        start = time.time()
        try:
            proc = subprocess.run(probe_cmd(args.arm, p['request'], args.root), cwd=scratch, capture_output=True,
                                  text=True, timeout=300, stdin=subprocess.DEVNULL)
            stdout, code = proc.stdout, proc.returncode
        except subprocess.TimeoutExpired as exc:
            stdout, code = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or ''), 'timeout'
        parsed = parse_stream(stdout)
        (raw / ('%s-%s.jsonl' % (args.arm, p['id']))).write_text(stdout)
        outcome = classify(p, parsed['routed'], market, market_names) if parsed['valid'] else 'error'
        rec = {'arm': args.arm, 'id': p['id'], 'base_id': p['base_id'], 'set': p['set'], 'skill': p.get('skill'), 'request': p['request'],
               'expected': p['expected'], 'routed': parsed['routed'], 'outcome': outcome,
               'skills_called': parsed['skills_called'], 'base_dirs': parsed['base_dirs'],
               'other_tools': parsed['other_tools'], 'cost_usd': parsed['cost_usd'], 'result': parsed['result'],
               'model': parsed['model'], 'permission_mode': parsed['permission_mode'],
               'skills_loaded': parsed['skills_loaded'], 'exit': code, 'seconds': round(time.time() - start, 1)}
        with lock:
            state['spent'] += parsed['cost_usd'] or 0.0
            state['max_cost'] = max(state['max_cost'], parsed['cost_usd'] or 0.0)
            state['in_flight'] -= 1
            state['errors_in_row'] = state['errors_in_row'] + 1 if outcome == 'error' else 0
            if state['errors_in_row'] >= 3:
                state['stop'] = 'three errors in a row'
            with out.open('a') as f:
                f.write(json.dumps(rec) + '\n')
        flag = ' VIOLATION %s' % rec['other_tools'] if rec['other_tools'] else ''
        print('%s %-48s %-14s -> %-40s $%s%s' % (args.arm, p['id'], outcome, rec['routed'], rec['cost_usd'], flag), flush=True)
        return rec

    results = []
    # The first probe runs alone so the rest read its prompt cache.
    if todo:
        results.append(run(todo[0]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results += list(pool.map(run, todo[1:]))
    ran = [r for r in results if r]
    costs = [r['cost_usd'] for r in ran if r['cost_usd'] is not None]
    print('probe: ran %d, left %d, cost %.4f USD%s' % (len(ran), len(todo) - len(ran), sum(costs),
                                                       ('; stopped: ' + state['stop']) if state['stop'] else ''))
    return 1 if state['stop'] == 'three errors in a row' else 0


def projection(records, total_per_arm):
    """Cold first probe plus the warm mean times the rest, per arm."""
    out = {}
    for arm in sorted({r['arm'] for r in records}):
        rs = [r for r in records if r['arm'] == arm and r['cost_usd'] is not None]
        if not rs:
            continue
        cold = rs[0]['cost_usd']
        warm = [r['cost_usd'] for r in rs[1:]]
        warm_mean = sum(warm) / len(warm) if warm else cold
        out[arm] = {'probes_run': len(rs), 'cold_usd': round(cold, 4), 'warm_mean_usd': round(warm_mean, 4),
                    'projected_usd': round(cold + warm_mean * (total_per_arm - 1), 2)}
    return out


def cmd_project(args):
    records = load_records(Path(args.records, 'probes.jsonl'))
    total = len(json.loads(Path(args.set_file).read_text())['probes'])
    proj = projection([r for r in records if r['outcome'] != 'error'], total)
    both = sum(v['projected_usd'] for v in proj.values())
    result = {'probes_per_arm': total, 'arms': proj, 'projected_total_usd': round(both, 2), 'ceiling_usd': args.ceiling,
              'over_ceiling': both > args.ceiling}
    Path(args.records, 'projection.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))
    return 3 if both > args.ceiling else 0


def cmd_score(args):
    records = [r for r in load_records(Path(args.records, 'probes.jsonl')) if r['outcome'] != 'error']
    data = json.loads(Path(args.set_file).read_text())
    total = len(data['probes'])
    out = {}
    for arm in sorted({r['arm'] for r in records}):
        latest = {}
        for r in records:
            if r['arm'] == arm:
                latest[r['id']] = r
        rs = list(latest.values())
        costs = [r['cost_usd'] for r in rs if r['cost_usd'] is not None]
        by_set, per_plugin, confusions, excluded = {}, {}, {}, []
        for r in rs:
            s = by_set.setdefault(r['set'], {})
            s[r['outcome']] = s.get(r['outcome'], 0) + 1
            plugin = r['skill'].split(':', 1)[0] if r['skill'] else 'negative'
            pp = per_plugin.setdefault(plugin, {})
            pp[r['outcome']] = pp.get(r['outcome'], 0) + 1
            if r['set'] != 'negative' and r['outcome'] not in ('hit', 'miss'):
                key = '%s -> %s' % (r['expected'][0], r['routed'])
                confusions[key] = confusions.get(key, 0) + 1
            if r['outcome'] in ('excluded-fire', 'shadow-excluded-fire'):
                excluded.append(r['id'])
        multi = [(r['id'], r['skills_called']) for r in rs if len(r.get('skills_called') or []) > 1]
        out[arm] = {'probes': len(rs), 'of': total, 'cost_usd': round(sum(costs), 4),
                    'mean_cost_usd': round(sum(costs) / len(costs), 4) if costs else None,
                    'by_set': by_set, 'per_plugin': per_plugin,
                    'false_fires': [(r['id'], r['routed']) for r in rs if r['outcome'] in ('false-fire', 'shadow-fire')],
                    'false_fire_rate': false_fire_rates(rs),
                    'excluded_fires': excluded, 'multi_skill_turns': multi,
                    'violations': [(r['id'], r['other_tools']) for r in rs if r.get('other_tools')],
                    'shadows': sorted({(r['routed'], (r.get('base_dirs') or [''])[0]) for r in rs if r['outcome'].startswith('shadow')}),
                    'confusions': dict(sorted(confusions.items(), key=lambda kv: -kv[1]))}
    text = json.dumps(out, indent=1)
    if args.out:
        Path(args.out).write_text(text + '\n')
    print(text)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    inv = sub.add_parser('inventory')
    inv.add_argument('--out', required=True)
    inv.add_argument('--root', default=str(ROOT))
    sub.add_parser('selftest')
    pr = sub.add_parser('probe')
    pr.add_argument('--arm', choices=['clean', 'as-installed'], required=True)
    pr.add_argument('--records', required=True, help='records dir; probes.jsonl and raw/ go here')
    pr.add_argument('--scratch', required=True, help='an empty dir outside any repo to run each probe from')
    pr.add_argument('--set-file', default=str(PROBES_FILE))
    pr.add_argument('--root', default=str(ROOT))
    pr.add_argument('--only-set', default='')
    pr.add_argument('--ids', default='')
    pr.add_argument('--limit', type=int, default=0)
    pr.add_argument('--jobs', type=int, default=4)
    pr.add_argument('--seconds', type=int, default=0, help='stop starting probes after this many seconds; rerun to resume')
    pr.add_argument('--budget', type=float, default=0.0,
                    help='stop starting probes once this run spent, or its running probes may spend, this many USD')
    pr.add_argument('--samples', type=int, default=1, help='run each probe this many times; ids get #s1..#sN')
    pj = sub.add_parser('project')
    pj.add_argument('--records', required=True)
    pj.add_argument('--set-file', default=str(PROBES_FILE))
    pj.add_argument('--ceiling', type=float, default=40.0)
    sc = sub.add_parser('score')
    sc.add_argument('--records', required=True)
    sc.add_argument('--set-file', default=str(PROBES_FILE))
    sc.add_argument('--out', default='')
    args = ap.parse_args(argv)
    return {'inventory': cmd_inventory, 'selftest': selftest, 'probe': cmd_probe, 'project': cmd_project,
            'score': cmd_score}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
