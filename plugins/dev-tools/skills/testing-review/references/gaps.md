# What no check looks at

For step 4. Contents: [Start from mistakes](#start-from-mistakes) · [Green checks](#green-checks) · [Tests that nothing starts](#tests-that-nothing-starts) · [Types, compiler options and lint](#types-compiler-options-and-lint) · [A clean first result](#a-clean-first-result) · [Not known](#not-known)

## Start from mistakes

Collect mistakes that reached the main branch, a release or a user while the checks were green: reverts, fixes soon after a merge, issues, release notes. For each one ask:

1. Which check could have seen it? None, one that did not run, or one that ran and did not notice?
2. Is this one mistake or a kind of mistake?
3. What is the cheapest place that sees the kind: a type, a compiler option, a lint rule, a small script, a test, a review?

A mistake that was found before it left the release candidate did not get through. If you cannot tell whether the checks were green at the time, write "Unknown". In one project conflict markers and two menus with one name were on the main branch with green checks. A small script finds both.

## Green checks

**What does each check need from outside the repository, and who notices if it goes missing?** In one project a required script disappeared and the self-test stayed green. Follow each command from step 2 through the tool it checks. Trace paths, environment settings and setup steps to the files or programs they supply. In an isolated copy, point each required path in turn at a missing file without touching the original. Confirm the tool cannot run for that reason. Which check turns red for it? Restore the path and verify both pass. If another check catches it, name it.

**Does each self-test start the real tool or only prepare its input?** In one project the tool passed on invented data and failed on the first real records. Follow the calls past any mock or dry run. Find the actual invocation and the assertion on its result. If in doubt, make the tool return an error in the copy and see whether the test notices. For invented inputs, ask for one run of the real tool on real records and compare the result with what those records should produce. Report the outcome without copying private records.

Apply the skill's run rules to every trial. Read the command first, use a copy outside the repository for changes and ask before any uncertain or consequential run. If you cannot safely try it, record "Unknown" and the missing proof. A test of input alone can be useful. Report a gap only after checking what the other checks cover.

## Tests that nothing starts

Compare the test files in git with what the commands from step 2 start; [the selection](selection.md#tracked-tests-and-the-listing) says how to use the listing of the test runner for it. A test that runs only when somebody remembers it protects little, and nobody sees when it turns red. Tests in another folder, language or package are often left out. Read what each one does and run it once under the rules of the skill: ask first when you cannot tell what it changes. Report how many there are, how long they take and whether they are green. If they are quick, adding them is often the best entry of the review.

## Types, compiler options and lint

They close gaps. No project that answered our questions reported a test that it could drop because of a stricter type, compiler option or lint rule. So do not promise fewer tests for them, and do not put them first by habit.

- **Compiler options**: which strict options are off, and for which folders? Name a mistake from the list above that an option would have found.
- **Types**: where does data come in unchecked, such as JSON, a form, a query or a model answer? A type says nothing about a value nobody checked at run time.
- **Lint**: which files does it really read? Which rules are switched off or suppressed, and why? In one project a test host was outside the lint scope.
- **A test that a type could replace** is one that only passes a wrong type and expects an error, on an entry point that no untyped caller reaches. Treat it like every other removal: name the check that stays and prove it both ways.

## A clean first result

"0 errors" from a new tool, rule or folder counts only after the tool found a planted mistake. In one project a new tool said "0 errors" because it had checked no files.

1. In a copy, plant one mistake of the kind the tool is for, in a file it should read.
2. Run it with the same command and settings the project will use. It must name that file.
3. Take the mistake out and run it again. Only this clean result counts.

## Not known

The advice in this skill comes from four projects: a user interface with offline exports, a component library, a static website and a command line tool. No project with a server and a database answered. Where a mistake can damage stored data, be slower to remove or skip a check, and say in the report that this case is not covered.
