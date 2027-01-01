# Reference integrity — the move-safety gate

Restructure's walk test proves the *result* is navigable. It does not prove the *move* was safe. Before proposing a move, enumerate what points at the file. Apparent disuse is not proof.

## What to search

1. **In-vault** — other files in this workspace that name the path.
2. **Relative paths** can break when either endpoint moves. Record both endpoints, including outgoing links to files that stay put.
3. **Symlink** — a moved target orphans the link; a moved link disappears.
4. **External** — other repos, deploy scripts, cron, issue trackers, agent configs that hardcode a path in. Nothing in the tree names these, so the walk test cannot see them. Ask the owner. Record what they name on the migration map.

A file with a live referrer is **held**, or moved only if every referrer is updated in the same change. It is not Dead until this comes back clean.

## Destination collision

Compare each planned destination, including new entries and contracts, with existing and planned paths ignoring case. On a case-insensitive volume, writing `CONTEXT.md` can overwrite `context.md`. Agree on a distinct name or an explicit merge before approval. If anything changes after approval, stop and resubmit the affected rows.

## Copy, verify, then remove

1. Copy the entire approved batch to free destinations. Keep the originals intact.
2. Compare file count and each content hash with the source before editing any copy. A copy must match byte for byte, including archives. Stop on any difference.
3. Apply the approved edits. Resolve relative links from their new locations and check every referrer against the intended target, discounting paths due for removal. If a check fails, keep the originals and repair or roll back the edits.
4. Remove the originals only after all checks pass. Leave approved pointers where needed and repeat the walk after removal.

## Durability

Before approval, confirm a recoverable copy of all affected files, including untracked and ignored files.
