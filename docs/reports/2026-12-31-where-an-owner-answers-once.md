---
doc-type: report
---

# Where can an owner answer once?

[U] Keep asking in each session for now. A second session could trust a review only if every agent lost access to the owner's login.
The reader, its list of trusted identities and the action itself would also need protection from every agent.
A check in a file any agent can change gives no such guarantee.

[Issue #1238](https://github.com/kimgranlund/nonoun-work/issues/1238) assumes agents may share the owner's machine account and GitHub login.
This report compares options for that case. It changes no permissions.
A message from another agent can point to a question. Its copy of a yes never counts.

## What each choice costs the owner

[U] These are design judgments based on the linked manuals. I did not test any live service or cloud session.
For cloud use, assume the reader can reach the source and has read access.
If it cannot, the question stays open.

### GitHub comment

- Once, choose the issue and the account. Each time, write the question, version and decision in a [comment](https://docs.github.com/en/rest/issues/comments).
- Anyone with that account's comment access can write as the owner. Even the correct author ID leaves the writer in doubt.
- Cloud readers can fetch the comment, including its author and body. A shared login rules it out.

### GitHub reaction or review from a separate account

- Once, reserve the owner's account on a separate device. Give agents only [app installation access](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app-installation), attributed to the app.
  This avoids a second free personal account, which [GitHub's terms](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service) prohibit.
  The same terms allow one free machine account beside it, used only for automated work. Agents could write through that account instead of an app.
- Each time, add a [reaction](https://docs.github.com/en/rest/reactions/reactions) or submit a [pull request review](https://docs.github.com/en/rest/pulls/reviews).
  Cloud readers can fetch either. A reaction names its target but carries no copy of the question. Editing the target can change its meaning.
- A review can carry the full answer and commit ID. An agent would need the owner's access or control of the reader to pass as that account.
  If even one agent still has that access, a review fails too.

### Protected GitHub environment

- Once, make the owner the sole required reviewer. Disable [administrator bypass](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) and keep settings and workflow changes outside agent control.
  Free, Pro and Team limit required reviewers to public repositories.
- Each time, inspect the run and approve its deployment. Anyone sharing the reviewer's login with review rights can do this.
  A changed rule could also let a job run without the owner.
- Cloud readers can inspect [run review history](https://docs.github.com/en/rest/actions/workflow-runs). A successful job alone proves no decision.
  This covers a deployment, leaving other questions without a natural home.

### Commit signed with a key that requires a touch

- Once, set up [Git SSH signing and trusted signers](https://git-scm.com/docs/git-config) and a [touch-required device](https://man.openbsd.org/ssh-keygen).
- Each time, inspect the answer on a trusted device and touch to sign a separate commit naming the target commit.
  Someone with the signing device and required access could sign. A misleading request could also get a genuine touch for the wrong text.
- A cloud reader could verify the signed commit against a protected signer list. The owner could sign elsewhere.

### Signed answer file

- Once, register a public key outside agent control. Use [OpenSSH file signatures](https://man.openbsd.org/ssh-keygen) with either a passphrase-protected key or a hardware key.
- Each time, inspect the file and sign it on a trusted device. Enter the passphrase or touch the key.
  Anyone can replace the local file. Passing verification also takes signing access or control of the reader.
- A shared unlocked signer defeats separation. A touch alone still says nothing about what the owner saw.
  A cloud reader needs both file and signature plus the protected signer list.

### Host prompt

- Once, select human review for the relevant actions in [Claude Code](https://code.claude.com/docs/en/permissions) or [Codex](https://developers.openai.com/codex/agent-approvals-security/).
  Each time, inspect the action and answer the prompt.
- Assume only the owner controls the interface. Anyone who can operate that interface could answer too.
  Automatic permission is no evidence of a human decision.
- A cloud session would need its own interactive prompt. I found no proof in those guides that another session can verify the answer.

### Today's way

- [V] [Ask](../../plugins/sdlc/skills/ask/SKILL.md) gathers questions. Its [waits command](../../plugins/sdlc/scripts/task_paths.py) matches answers by question and checks the current version for versioned rows.
  [Fleet status](../../plugins/sdlc/scripts/fleet_status.py) shows work needing attention. [Messages](../../plugins/sdlc/scripts/messages.py) include forms for handovers and reviews.
- [U] No extra setup. The owner answers each session directly, including in the cloud when interactive.
  Someone controlling the user channel could answer instead. A local writer can also hide a waiting question, as shown below.

## What the trials showed

[V] Another process running as the same user wrote an answer in a disposable project.
From the repository root, this Python trial printed `True` then `False`. The question vanished without a person answering.
That tests visibility only. It grants no authority.

```python
from pathlib import Path
from subprocess import check_output, run
from tempfile import TemporaryDirectory
tool = Path("plugins/sdlc/scripts/task_paths.py").resolve()
with TemporaryDirectory() as d:
    f = Path(d, "QUESTIONS.md")
    f.write_text("- waits for you: Use blue?\n")
    def visible():
        return "Use blue?" in check_output(
            ["python3", tool, "waits", "--no-issues"], cwd=d, text=True)
    print(visible())
    run(["python3", "-c", """with open("QUESTIONS.md", "a") as f:
    print('- answer: 2026-12-31, asked "Use blue?", said "yes"', file=f)
"""], cwd=d, check=True)
    print(visible())
```

[V] In the next offline trial the owner and an agent using the same GitHub login have identical account IDs.
The first comparison printed `True`. The remaining checks passed, including refusal of a different account and a changed version.
The IDs and versions are invented. This tests what a reader can distinguish given those inputs.

```python
owner, shared_login, app = 41, 41, 72
question = ("demo", 8, "Q3", "Use blue?", "draft", "v1")
def matches(author, asked, decision):
    return author == owner and asked == question and decision == "yes"

print(matches(shared_login, question, "yes"))
assert matches(owner, question, "yes")
assert not matches(app, question, "yes")
assert not matches(owner, question, "no")
for i in range(len(question)):
    changed = question[:i] + ("different",) + question[i+1:]
    assert not matches(owner, changed, "yes")
```

[U] A live shared-login trial would require posting as the owner.
Testing the other GitHub choices would require a separate identity or changes to a workflow and its settings.
I had no isolated signing device or trusted host interface to test. A software-only signing trial would leave the question of exclusive access open.

## What one answer would cover

[U] In the example the fields mean repository, pull request, question ID, exact wording, target and version.
A real review would include all fields and an explicit yes or no. Use the full commit ID for the version.
Give a reopened question a fresh ID, even if the words repeat.

The protected reader would fetch the review directly from GitHub before acting.
Require the reserved account ID, an active approval, matching review commit and an exact match against the current question and head.
Stop on a missing, dismissed, conflicting or unreadable answer.
If the head moves, ask again. Bind the action to that checked commit so a later push cannot inherit the answer.

## Recommendation for Kim

[U] Keep direct answers until a separate owner review passes a trial outside agent control.
The smallest first step is a read-only comparison on one harmless pull request.
Check that every agent acts as the app and only the owner uses the personal account.
Compare one review with the question before and after a new commit. Give the trial no power to act.

This costs a separate device and a protected reader. It covers only questions tied to pull requests.
A shared login, a reader agents can change or a misleading question still defeats the design.

Can the owner's GitHub account stay off every agent machine? **Yes, use a separate device** or **no, keep answering each session**.
