# Fresh reviewer handoff

Run `python3 -m doctest tests/handoff.md` from this skill's folder.
Follow the assignment's link to the shared rubric and each stage's own reference.
A reviewer who receives only a stage reference lacks the finding fields and exit choices.

    >>> from pathlib import Path
    >>> import re
    >>> guide = Path("SKILL.md").read_text(encoding="utf-8")
    >>> assignment = re.search(r"^> Review .*", guide, re.M)[0]
    >>> anchors = re.findall(r"\]\(#([a-z-]+)\)", assignment)
    >>> assert "common-rubric-and-finding-format" in anchors, "assignment omits shared rubric"
    >>> sections = {title.lower().replace(" ", "-"): body for title, body in re.findall(r"^## (.+)\n([\s\S]*?)(?=^## |\Z)", guide, re.M)}
    >>> rubric = sections["common-rubric-and-finding-format"]
    >>> assert len(re.findall(r"^\d+\. ", rubric, re.M)) == 6 and "upstream issue to resolve" in rubric
    >>> paths = re.findall(r"\]\((references/[^)]+)\)", guide)
    >>> assert len(paths) == 4
    >>> for stage, path in enumerate(paths, 1):
    ...     text = Path(path).read_text(encoding="utf-8")
    ...     assert text.startswith(f"# Stage {stage} ") and "## Evaluate" in text and "## Exit" in text, path
