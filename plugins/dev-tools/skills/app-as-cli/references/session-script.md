# Recording and replaying a session

**C1. The session script**
- *Intent:* a transcript is a script: bug reports reproduce, chat runs become regression tests, and history explains itself.
- *Steps:* Record every act from every caller as its command line, in one script. Before each act, write the view lines it reads (which document, which view) when they changed, so a pasted script replays on a fresh session. Record failed acts as comments, acts that leave the app (open a file, send an export) as `# … (not replayed)`, and a chat turn between `# request:` and `# end of request`. Save the script with the document, under a header naming the format version and the op set's version.
- *Check:* replay a script mixed from every caller on a fresh session and compare state digests. Negative control: edit one line and the digests differ.
- *Where it bends:* this is not event sourcing. The script logs commands, which re-run logic, so a changed op can replay differently. That is a feature (C3) as long as the header version catches it.

**C2. Deterministic replay**
- *Intent:* a replay reproduces exactly what the live run made, including the ids it minted.
- *Steps:* Mint ids in the session, not in ops, through a mint function the script can feed. After an act that minted ids, write `# ids name=id, …` ahead of its line; on replay, reuse them unless the state already holds one. Hash the registry (each op's name, schema and aliases) into the script header; a replay under a different hash warns and names the ops that changed.
- *Check:* record a create, replay, compare ids and digest. Negative control: drop the `# ids` line and the digest differs.
- *Where it bends:* seeding ids from a counter makes them guessable and clash across branches. Record them instead.
