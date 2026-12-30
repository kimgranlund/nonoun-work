---
doc-type: report
date: 2026-12-30
---
# Ten reproducible plugin faults for the next tickets

Start with the four commands that replaced their inputs and the finder that could prompt a duplicate reply. [V] All five reproduced at `3d961426e` in separate skills. They have disjoint code and test files, with no build dependency between proposals. The repository's writer limit still applies.

## Order and review

[U] Rank reflects the likely cost to a user, from lost work through misleading decisions to unusual input cases. It does not estimate frequency. An independent reviewer can replay the Python block below with Python 3, PyYAML and Node, then check each proposed regression in its listed test file. Proposal 8 uses the validator's built-in selftest.

| Rank | Fault | Reviewer | Other proposal editing the same files |
|---|---|---|---|
| 1 | Keep classification logs intact when exporting a report | Context maintainer | None |
| 2 | Keep a question set from replacing its vocabulary | Context maintainer | None |
| 3 | Preserve wireframe sources when building a draft | Design maintainer | None |
| 4 | Keep digest HTML out of the release data file | Design maintainer | None |
| 5 | Distinguish unavailable comments from an unanswered request | Dev Tools maintainer | None |
| 6 | Prevent an incomplete export from closing a consultation | Dev Tools maintainer | None |
| 7 | Reject impossible observation times in release records | Dev Tools maintainer | 10 |
| 8 | Catch invalid version types shared by both plugin manifests | Dev Tools maintainer | None |
| 9 | Keep indented Markdown examples out of voice advice | Brand Design maintainer | None |
| 10 | Keep distinct numeric build versions in order | Dev Tools maintainer | 7 |

## Search for existing work

[V] I searched the tracked ticket directory names with `git ls-files 'docs/work/*/handoff.md'` and reviewed open GitHub issue titles. I also searched open and closed issues using `repo:kimgranlund/nonoun-work is:issue in:title,body` with the following terms. I found no matching repair.

| Ranks | Search terms (each group is a separate query) | Closest work and distinction |
|---|---|---|
| 1–2 | `"unclassified_report.py"`, `"compile_questions.py"`, `"classify-and-resolve" "overwrite"`, `"decision-questions" "overwrite"` | T-0835 and T-0839 introduced the skills. No issue matched those queries. |
| 3–4 | `"wireframe-review" "overwrite"`, `"ship-digest" "overwrite"` | Existing cases concern saved comments and decisions in the browser. These failures occur during file generation. |
| 5–6 | `"find-input-requests"`, `"input-request" "comments"` | T-1391 and T-1324 cover finding and collecting replies. These cases distinguish omitted data from an empty export. |
| 7, 10 | `"release-reconciliation"`, `"reconcile.mjs"` | T-1366 introduced the comparison. These cases isolate timestamp validity and numeric rounding. |
| 8 | `"validate_cross_harness.py" "version"`, `"manifest" "version" "cross-harness"` | T-1217 covers invocation policy and agent discovery. Here equal fields have an invalid type. |
| 9 | `"authoring-voice" "code"`, `"authoring-voice" "fence"` | T-1463 addressed contradictory examples and replacement advice. This case concerns which lines reach those checks. |

## Proposed tickets

The [filing command](https://github.com/kimgranlund/nonoun-work/issues/1020) was absent at this revision. This JSON uses the ticket fields described there. The final field names remain unverified. Each context records observed output [V]. The criteria describe future behavior [U]. Shared file lists are empty because no common file needs editing. Each ticket can add its own changelog fragment.

```json
[
  {
    "type": "bug",
    "slug": "protect-classification-log",
    "title": "classify-and-resolve: Keep classification logs intact when exporting a report",
    "size": "L1",
    "owner": "codex",
    "goal": "Preserve the original events needed to audit a classification.",
    "do": "Before writing Markdown, compare the destination against every log, the pipeline and the optional vocabulary.",
    "non_goals": "Change grouping, scoring or log format.",
    "context": "With sample-log.jsonl copied to scratch and also used as --out, unclassified_report.py exited 0 and replaced events with a Markdown report beginning “# Unclassified report”.",
    "criteria": [
      "The reproduced collision and a hard link to the same input both fail before writing. Input bytes stay unchanged.",
      "A second log used as the destination also fails.",
      "A separate report matches stdout."
    ],
    "files": [
      "plugins/context/skills/classify-and-resolve/scripts/unclassified_report.py",
      "plugins/context/skills/classify-and-resolve/tests/test_classify_and_resolve.py"
    ],
    "shared": []
  },
  {
    "type": "bug",
    "slug": "protect-question-inputs",
    "title": "decision-questions: Keep a question set from replacing its vocabulary",
    "size": "L1",
    "owner": "codex",
    "goal": "Retain concept definitions when compiling a new question set.",
    "do": "Check --out against the vocabulary, template and optional run before opening the destination.",
    "non_goals": "Change option selection or require a new output suffix.",
    "context": "compile_questions.py --shape single-choice --allow-none with --out pointing to the input copy of support.vocabulary.yaml exited 0. The file changed to question YAML beginning “id: support-team”.",
    "criteria": [
      "The reproduced collision and a hard link to the same input both fail before writing. Input bytes stay unchanged.",
      "A template used as output also fails.",
      "A distinct output still matches stdout."
    ],
    "files": [
      "plugins/context/skills/decision-questions/scripts/compile_questions.py",
      "plugins/context/skills/decision-questions/tests/test_decision_questions.py"
    ],
    "shared": []
  },
  {
    "type": "bug",
    "slug": "protect-wireframe-inputs",
    "title": "wireframe-review: Preserve wireframe sources when building a draft",
    "size": "L2",
    "owner": "codex",
    "goal": "Let designers rebuild a draft from the original decisions.",
    "do": "Check the destination against the manifest, optional review and optional controller before writing the draft.",
    "non_goals": "Change the rendering kit or delivery checks.",
    "context": "build.mjs with the same scratch copy of minimal.manifest.json in both positions exited 0. The file now started with <!doctype html>.",
    "criteria": [
      "The reproduced collision and a hard link to the same input both fail before writing. Input bytes stay unchanged.",
      "An output pointing at supplied feedback also fails.",
      "A distinct destination still produces HTML."
    ],
    "files": [
      "plugins/design/skills/wireframe-review/scripts/build.mjs",
      "plugins/design/skills/wireframe-review/scripts/selftest.mjs"
    ],
    "shared": []
  },
  {
    "type": "bug",
    "slug": "protect-digest-source",
    "title": "ship-digest: Keep digest HTML out of the release data file",
    "size": "L1",
    "owner": "codex",
    "goal": "Keep the collected release data reusable across page builds.",
    "do": "Detect when the HTML destination and digest input refer to the same file before the write.",
    "non_goals": "Change the collector, digest schema or valid page refreshes.",
    "context": "build.mjs with the same scratch copy of one-release.digest.json in both positions exited 0 and replaced the JSON with <!doctype html>.",
    "criteria": [
      "The reproduced collision and a hard link to the same input both fail before writing. Input bytes stay unchanged.",
      "A distinct page can still be built and refreshed twice from the unchanged JSON."
    ],
    "files": [
      "plugins/design/skills/ship-digest/scripts/build.mjs",
      "plugins/design/skills/ship-digest/scripts/check.mjs"
    ],
    "shared": []
  },
  {
    "type": "bug",
    "slug": "distinguish-missing-comments",
    "title": "find-input-requests: Distinguish unavailable comments from an unanswered request",
    "size": "L1",
    "owner": "codex",
    "goal": "Avoid asking a project to reply twice after an incomplete export.",
    "do": "For saved requests, report unavailable comment data explicitly when comments is absent or null. Keep listing other requests.",
    "non_goals": "Fetch comments online or require them for non-requests.",
    "context": "find_requests.py --from with a form but no comments field and --label A printed “your answer: none yet” and exited 0.",
    "criteria": [
      "With missing data, show no zero count or negative answer claim.",
      "With [] show none yet.",
      "A second, fully populated request still links the matching answer."
    ],
    "files": [
      "plugins/dev-tools/skills/find-input-requests/scripts/find_requests.py",
      "plugins/dev-tools/skills/find-input-requests/scripts/test_find_requests.py"
    ],
    "shared": []
  },
  {
    "type": "bug",
    "slug": "refuse-incomplete-collection",
    "title": "input-request: Prevent an incomplete export from closing a consultation",
    "size": "L1",
    "owner": "codex",
    "goal": "Base the unanswered list on comments that were actually exported.",
    "do": "Validate the saved comment list before summarizing responses. Name the field in the error.",
    "non_goals": "Change live retrieval or form parsing.",
    "context": "input_request.py collect --from on a saved form without comments exited 0 and printed “Q1 need: nobody answered”.",
    "criteria": [
      "Missing, null and non-list comments exit 2 with no verdict.",
      "An empty list still shows nobody answered.",
      "A real answer still counts."
    ],
    "files": [
      "plugins/dev-tools/skills/input-request/scripts/input_request.py",
      "plugins/dev-tools/skills/input-request/scripts/test_input_request.py"
    ],
    "shared": []
  },
  {
    "type": "bug",
    "slug": "reject-impossible-clock",
    "title": "release-reconciliation: Reject impossible observation times in release records",
    "size": "L2",
    "owner": "codex",
    "goal": "Keep invalid evidence dates out of freshness decisions.",
    "do": "Validate a supplied time and offset before extracting its calendar date. Preserve the written day.",
    "non_goals": "Convert to UTC or change age limits.",
    "context": "day(\"2026-12-30T99:99:99Z\") returned \"2026-12-30\".",
    "criteria": [
      "Impossible hours, minutes and offsets return null.",
      "A date alone and a valid offset timestamp retain their written day.",
      "A record with asOf set to 2026-12-30T99:99:99Z exits 2."
    ],
    "files": [
      "plugins/dev-tools/skills/release-reconciliation/scripts/reconcile.mjs",
      "plugins/dev-tools/skills/release-reconciliation/tests/reconcile.test.mjs"
    ],
    "shared": []
  },
  {
    "type": "bug",
    "slug": "check-version-type",
    "title": "author-cross-harness-plugins: Catch invalid version types shared by both plugin manifests",
    "size": "L1",
    "owner": "codex",
    "goal": "Give plugin authors an actionable error before handing a build to another host.",
    "do": "Validate the type of each supplied version separately from equality across hosts.",
    "non_goals": "Require a version where optional or enforce a new numbering convention.",
    "context": "validate_cross_harness.py exited 0 on a demo plugin whose two manifests both set version to [].",
    "criteria": [
      "Two arrays fail with a version diagnostic.",
      "A nonempty matching string passes.",
      "Two unequal strings still fail the parity check."
    ],
    "files": [
      "plugins/dev-tools/skills/author-cross-harness-plugins/scripts/validate_cross_harness.py"
    ],
    "shared": []
  },
  {
    "type": "bug",
    "slug": "skip-indented-code",
    "title": "authoring-voice: Keep indented Markdown examples out of voice advice",
    "size": "L2",
    "owner": "codex",
    "goal": "Prevent a reviewer from treating example code as customer copy.",
    "do": "Recognize fenced blocks indented by up to three spaces and preserve line positions.",
    "non_goals": "Replace the Markdown parser or change voice rules.",
    "context": "prose() retained “sample” inside a tilde fence indented by two spaces. The same text could trigger a writing rule.",
    "criteria": [
      "Check both fence characters with zero through three spaces.",
      "A banned phrase inside is ignored and an occurrence after the block keeps its original line number."
    ],
    "files": [
      "plugins/brand-design/skills/authoring-voice/scripts/author.mjs",
      "plugins/brand-design/skills/authoring-voice/scripts/check.mjs"
    ],
    "shared": []
  },
  {
    "type": "bug",
    "slug": "compare-large-versions",
    "title": "release-reconciliation: Keep distinct numeric build versions in order",
    "size": "L1",
    "owner": "codex",
    "goal": "Report a newer build even when a numeric component exceeds JavaScript integer precision.",
    "do": "Compare digit sequences exactly after normalizing leading zeroes.",
    "non_goals": "Define prerelease precedence or change nonnumeric handling.",
    "context": "order(\"1.9007199254740992\", \"1.9007199254740993\") returned 0.",
    "criteria": [
      "The example returns -1 and reversing it returns 1.",
      "Trailing zero components remain equal.",
      "Different prerelease labels still return null."
    ],
    "files": [
      "plugins/dev-tools/skills/release-reconciliation/scripts/reconcile.mjs",
      "plugins/dev-tools/skills/release-reconciliation/tests/reconcile.test.mjs"
    ],
    "shared": []
  }
]
```

## Reproduction on disposable inputs

[V] I ran this block from the repository root with `python3 -B`. It writes only to a temporary directory. The first four probes deliberately use each copied input as the destination. The final three lines test the exported functions in rank order 10, 7, 9. No live host, browser or publishing step was tested.

```python
import json, subprocess, tempfile
from pathlib import Path

def run(*args):
    p = subprocess.run(args, text=True, capture_output=True, timeout=15)
    if p.returncode:
        raise RuntimeError(p.stderr)
    return p.stdout.strip()

with tempfile.TemporaryDirectory() as scratch:
    tmp = Path(scratch)
    def overwrite(skill, fixture, program, *extra):
        folder = Path('plugins') / skill
        src = tmp / Path(fixture).name
        original = (folder / fixture).read_bytes()
        src.write_bytes(original)
        js = program.endswith('.mjs')
        run('node' if js else 'python3', folder / 'scripts' / program,
            src, *extra, *([] if js else ['--out']), src)
        print(skill, 'exit 0, changed', src.read_bytes() != original,
              'first line', src.read_text().splitlines()[0][:28])

    overwrite('context/skills/classify-and-resolve', 'fixtures/sample-log.jsonl',
              'unclassified_report.py', '--pipeline',
              'plugins/context/skills/classify-and-resolve/fixtures/sample-pipeline.yaml')
    overwrite('context/skills/decision-questions', 'fixtures/support.vocabulary.yaml',
              'compile_questions.py', '--template',
              'plugins/context/skills/decision-questions/templates/question-set.yaml',
              '--shape', 'single-choice', '--allow-none')
    overwrite('design/skills/wireframe-review', 'assets/minimal.manifest.json', 'build.mjs')
    overwrite('design/skills/ship-digest', 'assets/one-release.digest.json', 'build.mjs')

    issue = dict(number=1, title='Input', state='OPEN', url='https://example.org',
                 body='~~~\nProject label:\nQ1 need:\n~~~')
    saved = tmp / 'saved.json'
    for skill, script, data, phrase in [
        ('find-input-requests', 'find_requests.py', [issue], 'your answer'),
        ('input-request', 'input_request.py collect', issue, 'nobody answered')]:
        saved.write_text(json.dumps(data))
        result = run('python3', *f'plugins/dev-tools/skills/{skill}/scripts/{script}'.split(),
                     '--from', saved, *(['--label', 'A'] if isinstance(data, list) else []))
        print(skill, next(line.strip() for line in result.splitlines() if phrase in line))

    root = tmp / 'demo'
    for host in ['claude', 'codex']:
        directory = root / f'.{host}-plugin'
        directory.mkdir(parents=True)
        (directory / 'plugin.json').write_text(json.dumps(dict(name='demo', version=[],
            description='Demo plugin', skills='./skills/')))
    skill = root / 'skills/demo-skill'
    (skill / 'agents').mkdir(parents=True)
    (skill / 'SKILL.md').write_text('---\nname: demo-skill\ndescription: Handles demo requests when asked.\n---\n\nDo the demo task.\n')
    (skill / 'agents/openai.yaml').write_text('interface:\n  display_name: "Demo Skill"\n')
    run('python3', 'plugins/dev-tools/skills/author-cross-harness-plugins/scripts/validate_cross_harness.py', root)
    print('version=[] in both manifests, exit 0')

print(run('node', '--input-type=module', '-e', """
import {order, day} from './plugins/dev-tools/skills/release-reconciliation/scripts/reconcile.mjs'
import {prose} from './plugins/brand-design/skills/authoring-voice/scripts/author.mjs'
console.log(order('1.9007199254740992', '1.9007199254740993'))
console.log(day('2026-12-30T99:99:99Z'))
console.log(prose('  ~~~js\\n  sample\\n  ~~~').includes('sample'))
"""))
```
