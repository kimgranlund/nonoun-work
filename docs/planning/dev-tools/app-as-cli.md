---
status: accepted
owner: maintainer
---
# app-as-cli: the next version, from two answers

Plan of 2026-12-25 for T-1332 ([#705](https://github.com/kimgranlund/nonoun-work/issues/705)). The maintainer closed the input round after two answers and accepted this plan the same day. The work starts after release 1.0.89.

Contents: [Who answered](#who-answered) · [Answers](#answers) · [Where the answers differ](#where-the-answers-differ) · [Decisions](#decisions) · [Proposal](#proposal) · [Left out](#left-out) · [Tickets](#tickets) · [Not known](#not-known)

## Who answered

| | Project |
|---|---|
| P | creative tool in the browser, one document; also a shell, an agent protocol (MCP), a chat, a browser agent and scripts; 96 commands |
| H | design editor in the browser, one document; also a command line program, an agent protocol server and a chat; 107 operations, 66 commands |

Both are kind K1, an editor that holds one document. Nobody answered for K2 (server and several users), K3 (command line tool), K4 (library) or K5 (desktop or mobile app). H says that it has followed this skill from early on and has fed lessons back to it. Most of today's skill also comes from two browser editors. So the answers can confirm or sharpen what the skill says about editors, and they say nothing about other apps.

"Seen" below means that a project says it saw something. We did not check it in their code.

## Answers

| Question | Answer | Rests on |
|---|---|---|
| Q1 two ways in | One way in lacked a rule or a command that another had. Found by an audit by hand (P) and by a request of the maintainer (H), never by a test | P, H; seen |
| | The same act done differently outside an edit: reporting problems, saving | H; seen |
| | Two commands read the same words differently: one counts "section 3" from 1, the other from 0. A comparison of the ways in does not find this | P; seen |
| Q2 parts | Fully there in both: A1, A2, D3. In part in both: B4 (a dry run for every write) and D1 (what each way in can do) | P, H; seen |
| | No part was tried and given up | P; H names none |
| Q3 places | The document has one common path. Other stored state does not: 19 direct writes to browser storage in 8 files (P); files with several writers (H) | P, H; seen |
| Q4 undo | Undo covers the document. It does not cover saved items, files, links to hardware, exports and paid requests | P, H; seen |
| | A save that stops halfway can leave a list that names a file which was never written | H; seen in a test |
| Q5 agent rule | One table in code, a row per caller and a column per kind of act. It failed both times on something that was not an edit of the document, or that did the same by another route: replacing notes was refused, clearing them first was not (P); a saved text sample could be replaced from outside (H) | P, H; seen |
| Q6 language | Plain JavaScript. No library does any part of the core | P, H; seen |
| Q7 need | P2, the checker. First of all: which commands are missing from which way in | P, H |
| | P3, the copied core, is not needed where a core exists. H would copy the tests rather than the code; P thinks it would have saved the first weeks | P, H; assumed |
| | P4 is needed by editors too: acts that cannot be undone, and a write that stops halfway | P, H; assumed |
| | Nobody asked for P1, the small core | P, H |

## Where the answers differ

| Point | P | H | What to do |
|---|---|---|---|
| Finding commands without an undo | List commands without a declared inverse that no rule mentions | Would be 84 false alarms in 107 operations | Run the command, undo it and compare the document. H's way finds what P asks for |
| Running a command line from a chat | Not mentioned | The chat has one tool that runs any command line | The skill forbids this, because a typed line runs as the person. Keep the rule. Add the one safe form: the line runs under the caller of that way in. Whether H does so is not known |
| Number of tools for a model | One per command, 96, on purpose | 24 | Nobody measured which works better. The advice stays and is marked as not measured |

## Decisions

| Question | Decision |
|---|---|
| More answers | None. The round closes on these two |
| What starts now | The plan, then both tickets after release 1.0.89 |

## Proposal

### 1. A checker (P2)

A program in the skill, run against a project. It cannot read an unknown app, so the project gives it three things:

- **The commands:** name, arguments, effect, one example, and whether undo covers it. Most apps that follow A2 can print this.
- **The ways in:** for each one, the commands it reaches, and a written reason for each one it leaves out.
- **A runner:** a command that starts a fresh session, runs given lines and prints a digest of the document after each.

| Check | Fails when | Asked for by |
|---|---|---|
| Reach | A command is missing from a way in and no reason is written | P, H |
| Undo | The example changes nothing, or undo does not bring the digest back. A command that undo does not cover must say what protects the user instead: ask, refuse or keep a copy | P, H |
| Direct writes | A write call that the project names (browser storage, files) stands outside the places it allows, each with a reason | P |
| Same words | The same argument name has another type or another stated meaning in two commands. This is a list for a person and does not fail | P |

Rules for the checker itself, from three checks in P that passed and proved nothing:

- A refused call, an empty list or an empty digest is a failure, never a pass.
- Each check comes with a planted fault that must turn it red. The project can run it on its own app with one command.
- It says what it did not check. A pass is no statement about the parts it cannot see.

### 2. Acts that last (P4, for every app)

One new page in `references/`, and one line in `SKILL.md`, which is 101 characters below its size limit:

- **A write that stops halfway.** Today's page covers one file: write a temporary file, then rename it. New: several files and a list of them. The list is written last, a stop leaves the old state readable, and the next try finishes or starts again.
- **State beside the document.** Settings, saved items, links to devices and side files get a command and a row in the permission table like everything else, or a written reason why not.
- **Permission by effect.** The table looks at what a call would remove or replace now, also inside a batch and in a call that runs later. The command name alone is too coarse.
- **Acts that cannot be undone or repeated.** For each: ask, refuse, keep a copy, or an id that makes the second run harmless.

The page says that its examples come from editors.

### 3. Tests to copy instead of a core (P3, cut)

Two small tests that a project copies: *fail at write 1, 2, 3 and so on, then read everything again*, and *run, undo, compare*. The second is the checker's undo check. The first ships with the new page. No core as code.

### 4. The small core (P1, waits)

Neither answer helps to choose it, since both projects have nearly every part. It waits until an app that is no editor has used the skill or answered.

## Left out

- A core as code, a framework or a package.
- Rules for servers, databases and several users. Nobody who runs one has answered, and a guess would read like experience.
- Reading an unknown app's source to find its commands.
- A new number of tools per model.

## Tickets

| Order | Ticket | Level |
|---|---|---|
| 1 | T-1333: the checker with its four checks, two example apps (one sound, one with a fault per check) and its row in the audit | L2 |
| 2 | T-1334: the page on acts that last, with the test that stops a save at each write, and the corrections from [Where the answers differ](#where-the-answers-differ) | L2 |

Both change `SKILL.md`, so they are built one after the other. The checker goes first because both projects asked for it.

## Not known

- Whether any of this fits an app with a server and several users, a command line tool, a library, or a desktop or mobile app.
- Whether projects can print their commands and ways in as easily as assumed. The first real run of the checker shows it.
- Under whose rights a command line runs in H's chat.
- How well a model chooses among 24 or 96 tools.
