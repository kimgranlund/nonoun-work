---
id: T-1178
issue: 378
title: "bug: sdlc: preserve newer GitHub plans when closing tickets"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1178-t1178
worktree: ../nonoun-work.worktrees/T-1178-t1178
from: T-1166
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Closing a claimed ticket must preserve a newer GitHub plan or stop before writing, with a clear way to reconcile the two copies.

## Context
In #366 the plan changed on GitHub at 02:29:32 UTC on 20 December 2026, after the lane had been claimed. The [handoff comment](https://github.com/kimgranlund/nonoun-work/issues/366#issuecomment-7879026212) survived. At 03:02:12 UTC the body reverted to the original brief plus the outcome. The archived brief matches the pre-edit revision. This can lose instructions when a planner and builder work on different computers.

[cmd_close](https://github.com/kimgranlund/nonoun-work/blob/c442aa24a7347f1f20357c8206287041e79e9d29/plugins/sdlc/scripts/tickets.py#L4797-L4827) constructs the whole body from the local handoff, patches the issue and checks only the returned Outcome. The existing claim-time mirror check cannot catch edits made after claim. See [issue-store conventions](https://github.com/kimgranlund/nonoun-work/blob/c442aa24a7347f1f20357c8206287041e79e9d29/docs/specs/doc-standards/work-items.md#issue-store).

## Repro
1. Use a clean checkout of `c442aa24a` with Git and Python 3.
2. From the root run this isolated reproduction. It uses the repository’s fake `gh` and a temporary Git repository.
3. Compare the close exit code, issue state and marker after the simulated remote edit.

```sh
python3 -B - <<'PY'
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
scripts = Path("plugins/sdlc/scripts").resolve()
sys.path.insert(0, str(scripts))
from ticket_issues import FAKE_GH
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    gh = d / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(0o755)
    env = dict(os.environ, PATH=tmp+os.pathsep+os.environ["PATH"],
               FAKE_GH_DIR=tmp, SDLC_ALLOW_STALE_PLUGIN="1")
    assert shutil.which("gh",path=env["PATH"]) == str(gh)
    subprocess.run(["git","init","-q",tmp],check=True,env=env)
    root = d / ".sdlc"
    root.mkdir()
    (root/"config").write_text("ticket_root: tickets\nticket_folders: numbered\nticket_store: github\nticket_repo: o/r\n")
    def run(*args):
        return subprocess.run([sys.executable,str(scripts/"tickets.py"),"--root",str(root),*args],
                              cwd=tmp,env=env,capture_output=True,text=True)
    for args in [("new","feature","alpha","Alpha ticket"),("claim","T-0001","--by","bee")]:
        r=run(*args)
        assert r.returncode==0,(r.stdout,r.stderr)
    file = d / "issues.json"
    issues = json.loads(file.read_text())
    marker = "KEEP-REMOTE-REVISION"
    issues[0]["body"] += "\n## Implementation plan\n"+marker+"\n"
    file.write_text(json.dumps(issues))
    result = run("close","0001-alpha","--reason","controlled test")
    item = json.loads(file.read_text())[0]
    print("close",result.returncode,item["state"],"marker preserved",marker in item["body"])
    print(result.stderr[:200])
    assert marker in item["body"], "remote edit lost"
PY
```

## Expected
The marker survives. If the versions conflict, closure fails before any write and the issue remains open and claimed. A reconciled retry closes it once.

## Actual
Reproduced on `c442aa24a`. The probe prints `close 0 closed marker preserved False` and fails with `AssertionError: remote edit lost`.

## Acceptance criteria
- [ ] A newer remote plan survives close or closure refuses safely.
- [ ] Conflicting changes and preview modes produce no unintended writes. A reconciled retry closes once.
- [ ] Issue-store and file-store tests pass with the regression included.

## Implementation plan

### Step 1: Guard the issue-store close operation
level: L2

#### Do
1. Add a permanent regression in `plugins/sdlc/scripts/ticket_issues.py` using the existing fake store. Claim the issue, change only the remote implementation plan, then close from the stale checkout. Exercise a second case where both sides have edits. Assert on the preserved body, state, labels, claim ref and local files.
2. In `plugins/sdlc/scripts/tickets.py`, compare the current issue with the handoff before destructive close operations, including follow-up reservation. Normalize store-owned metadata with the existing mapping helpers. Preserve a newer remote plan on an unambiguous update. When safe reconciliation cannot be established, refuse with the ticket ID and steps for comparing and reconciling both copies. Never suggest blindly pushing the stale handoff.
3. Make dry-run and preflight surface the same conflict. Recheck the remote revision before publishing if work intervened. Verify the intended brief and exactly one outcome on read-back before finalizing. Document recovery in the issue-store contract, including the limits of any read-before-write race protection.

#### Verification
- The embedded probe preserves the marker. In a conflict, fake `gh` records no modifying calls before refusal. The issue stays open and claimed, refs are unchanged and no follow-up or archive is created. After reconciliation the retry preserves the plan, records one outcome, archives matching content and releases the claim.
- Run `python3 plugins/sdlc/scripts/ticket_issues.py selftest` and `python3 plugins/sdlc/scripts/tickets.py selftest`. Keep unchanged closes, local lane metadata, file-store behavior, intentional local edits, follow-up creation and the existing outcome-loss control covered.
- Run `git diff --check`. Post the tested SHA, before/after probe output, conflict and retry results, and the command summaries. Show that disabling the new protection reproduces the original loss.

## Constraints
Run tests only against disposable repositories and the fake GitHub service. Preserve local work and existing claim, status and archival semantics. Do not modify closed issues, historical records or live refs for the reproduction.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 010c023b14d9
- Changed: see commits
- Commits: df5be68 T-1178: tickets.py close keeps a newer GitHub plan or refuses before any write; a017c6e T-1178: record lane T-1178-t1178
- Check: 1 A newer remote plan survives close or closure refuses safely: pass
- Check: 2 Conflicting changes and preview modes produce no unintended writes; a reconciled retry closes once: pass
- Check: 3 Issue-store and file-store tests pass with the regression included: pass
- Follow-up: note: tickets claimed before this change have no publish base, so a close... -> notes.md
- Follow-up: note: the "changed while close ran" recheck at... -> notes.md
- Follow-up: note: the handoff asks to post the tested SHA and probe output to issue #378 -> notes.md
