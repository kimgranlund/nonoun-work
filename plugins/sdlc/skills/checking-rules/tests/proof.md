# Run from the skill folder with `python3 -B -m doctest tests/proof.md`

The procedure must decide what to do with a missing deliverable. Its example
must agree even when the verifier can rerun a test successfully.

```pycon
>>> from pathlib import Path
>>> guide = Path("SKILL.md").read_text(encoding="utf-8")
>>> procedure, example = guide.split("## Example")
>>> "If required proof is absent, fail the criterion" in procedure
True
>>> "fail as UNVERIFIED" in procedure
True
>>> failure = example.split("Good (failure)")[1].split("\n\n")[0]
>>> "proof.txt" in failure and "green rerun" in failure and "Fail." in failure
True

```
