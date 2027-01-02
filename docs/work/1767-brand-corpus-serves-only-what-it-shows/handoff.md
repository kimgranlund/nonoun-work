---
id: T-1767
issue: 1543
title: "brand-design: a shared brand corpus contains only the approved pages"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
Who shares the exported brand corpus gives away only the pages that were meant for it.

## Intent
- Do: Let the guide of `file-brand-corpus` lead to a clean folder with the approved pages before anything is served or handed over, and let the export name what stays out.
- Non-goals: Hosting; accounts; deleting a file of the source corpus; a new viewer.
- Done when: the criteria below hold.

## Context
The review of T-1749 (#1502, report in #1539) found that serving the root of the corpus, as the guide reads, also opens raw sources and hidden files to everyone who has the address. The reviewer had to copy the approved pages into a clean folder first. Use an invented brand in a temporary folder. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining.

## Acceptance criteria
- [ ] 1. With the guide as written, a local server shows the approved pages, and a request for a raw source, a hidden file and a draft gets no content. The PR shows the requests.
- [ ] 2. The guide says before the first serve command which folder is safe to share.
- [ ] 3. Before the folder is handed over, a list names what was left out and why.
- [ ] 4. A test with one raw source, one hidden file and one unapproved page is red when any of them reaches the shared folder.

## Constraints
- Files: `plugins/brand-design/skills/file-brand-corpus/**`
- Shared: `changelog.d/**`
