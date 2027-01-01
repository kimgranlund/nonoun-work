import pathlib
import re
import steps
from steps import lane_action


def lane_answers(source):
    """Collect first values from all returns and all branches assigning a returned name."""
    import ast

    tree = ast.parse(source)
    values = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    values.setdefault(target.id, []).append(node.value)

    def answers(expr):
        if isinstance(expr, ast.Name):
            return set().union(*(answers(value) for value in values[expr.id]))
        if isinstance(expr, ast.IfExp):
            return answers(expr.body) | answers(expr.orelse)
        return {ast.literal_eval(expr)}

    lanes = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Return):
            lanes.update(answers(node.value.elts[0]))
    return lanes


def check_lane_guides(check):
    """Compare the documented first line with every return path, including rare branches."""
    import inspect

    lanes = lane_answers(inspect.getsource(lane_action))

    def claims_match(text, allowed=lanes):
        claims = re.findall(r'(?:lane script|steps\.py lane|that command)[^.\n]*?'
                            r'\b(?:prints|returns)\s+`([^`\n]+)`', text, re.I)
        return set(claims) <= allowed

    check('a conditional assignment cannot hide an extra lane',
          lane_answers("if test:\n    lane = 'extra'\nelse:\n    lane = 'solo'\nreturn lane, point")
          == {'extra', 'solo'})
    check('a separate claim cannot add a lane to a correct list',
          not claims_match('steps.py lane prints `solo`, `lean`, or `full`. The lane script sometimes prints `extra`.',
                           {'solo', 'lean', 'full'}))

    plugin = pathlib.Path(steps.__file__).resolve().parents[1]
    guides = [plugin / path for path in ('AGENTS.md', 'agents/factory.md', 'skills/fix/SKILL.md',
                                         'skills/ticket/references/procedures.md', 'scripts/onboard.py')]
    repo = plugin.parent.parent
    if plugin == repo / 'plugins/sdlc' and (repo / 'docs').is_dir():
        guides.extend(repo / path for path in ('AGENTS.md', 'docs/references/maintainer-guide.md',
                                              'docs/specs/repo-onboarding/design.md'))
    for path in guides:
        text = path.read_text(encoding='utf-8')
        if path.name == 'onboard.py':  # the 1.0.21 text for old repos is frozen, and gate_legacy_bytes holds it
            text, frozen = re.subn(r'(?ms)^ROOT_AGENTS_TEMPLATE = \"\"\".*?^\"\"\"', '', text)
            check('the frozen template is left out of the lane guides once', frozen == 1)
        lists = re.findall(r'steps\.py lane [^\n]*?prints ([^.\n]+)\.', text)
        check(f'{path.relative_to(repo)} lists {sorted(lanes)} from lane_action',
              claims_match(text) and len(lists) == 1
              and all(set(re.split(r', (?:or )?', line.replace('`', ''))) == lanes
                      for line in lists))
        check(f'{path.relative_to(repo)} reserves /fix for user requests',
              text.count('only when the user asks.') + text.count('only when the user asks for it.') >= 1)
    for path in ('skills/fix/SKILL.md', 'skills/fix/agents/openai.yaml'):
        text = (plugin / path).read_text(encoding='utf-8')
        check(f'{path} description requires a user request',
              'only when the user asks for /fix.' in text and claims_match(text))
