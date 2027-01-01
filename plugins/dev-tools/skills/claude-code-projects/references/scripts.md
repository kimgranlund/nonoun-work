# Scripts that run on both macOS and the cloud VM

The cloud VM is Ubuntu Linux, running setup as root. Local work is usually macOS. A script that passes on one can fail on the other without changing a line. Provenance labels as in [gotchas.md](gotchas.md).

## Probe, then pin

- **Probe before setup.** In Bash run `uname -sm; python3 --version; node --version; npm --version; git --version; for t in uv pnpm bun deno jq rg; do command -v "$t" >/dev/null && echo "$t present" || echo "$t missing"; done`. Record versions and date without machine names or paths.
- **Pin runtimes in the repo, not on the machine.**
  - Node: `.nvmrc` or `engines` in `package.json`, plus a committed lockfile, installed with `npm ci`.
  - Python: `requires-python`, or a documented minimum; a `requirements.txt` with a lockfile or exact pins; a `.venv` created by setup.
  - If the image's version is too old, the setup script installs the pinned one. It must not silently use whatever version is there.
- **Call interpreters through the project's own environment:** `.venv/bin/python`, `npx`/`npm run`, `node_modules/.bin/...`. Don't rely on the default `python` or `python3`, because macOS and Linux point them at different versions. Wherever the entry file mentions running a script, it names the interpreter.

## Shell (bash, sh)

- **Use a portable first line.** Start scripts with `#!/usr/bin/env bash`. Declare bash features as bash, because `sh` is `dash` on Ubuntu. Use `set -uo pipefail` and handle each failure with a message. Avoid `set -e` in setup scripts, where one failed step should warn, not abort the rest.
- **Commit executable scripts.** After staging, use `git update-index --chmod=+x scripts/cloud-setup.sh` for the setup script. Also set the working copy executable with `chmod +x scripts/cloud-setup.sh`. Hooks and the entry invoke it through Bash.
- **macOS ships BSD tools and Linux ships GNU tools.** These are flag comparisons, not commands to paste:

| Breaks | macOS (BSD) | Linux (GNU) | Portable choice |
|---|---|---|---|
| In-place edit | `sed -i ''` | `sed -i` | Python or a backup suffix on a single file |
| Resolve path | no `readlink -f` (older macOS) | `readlink -f` | `cd "$(dirname ...)" && pwd`, or `realpath` from Python |
| Dates | `date -v-1d`, `date -j -f` | `date -d` | Python or Node for any date arithmetic |
| File stats | `stat -f %z` | `stat -c %s` | `wc -c <file`, or Python |
| Hashes | `shasum -a 256` | `sha256sum` | Python's hashlib, or check which exists |
| Regex | `grep -E`; no `-P` | `grep -P` available | `grep -E` only |
| Base64 | `base64 -D` (older) | `base64 -d` | `base64 --decode` |
| `xargs`, `find` | no `-r`; `find -E` | `-r`; `-regextype` | avoid flags that only exist in one of them |

- **Commands that exist only on macOS:** `open`, `pbcopy`, `say`, `osascript`, `defaults`, `brew`, `mdfind`, `sips`. On Linux the matches are `xdg-open`, `apt-get`, or nothing at all. Guard each one with `command -v`, or keep the script local-only.
- **Homebrew paths** (`/opt/homebrew/bin`, `/usr/local/Cellar`) never exist on the VM. Find tools through `PATH` (`command -v`, `shutil.which`), with an environment variable as an override.
- **Line endings and encoding:** a committed `.gitattributes` containing `* text=auto eol=lf` keeps CRLF out of the repo, which would otherwise break shebangs. Set `LC_ALL=C.UTF-8` if a script relies on sort order or byte handling.

## Python

- **Use only the standard library for checks**, or install what they need in setup. A check that imports a missing module must exit non-zero with the module's name, never pass.
- **Paths come from `Path(__file__).resolve()`, `shutil.which`, environment variables and `Path.home()`.** Never `/Users/<name>`, and never `~/.claude/...` (that folder isn't on the VM).
- **Fonts, browsers and system tools:** search a list of candidate folders covering both macOS and Linux (`~/Library/Fonts`, `/usr/share/fonts/...`), with an environment variable as an override. If nothing is found, exit with an error that names what is missing.
- **The filesystem is case-sensitive on Linux and usually not on macOS.** An import or path that only matches when case is ignored works locally and fails in the cloud. Run the case-collision check in `context:context-system`'s `check_move.py` after a rename.
- **Pick a minimum Python version and write to it.** Feature checks at runtime are better than guessing the version.

## Node (.mjs, .js, .ts)

- **Module type:** `.mjs` is always ESM; `.js` follows `"type"` in `package.json`. To run TypeScript, use a pinned dev dependency (`tsx`), not a global install.
- **Native modules** (sharp, canvas, better-sqlite3) compile per platform. A `node_modules` folder copied from macOS will not work. Use `npm ci` on the VM.
- **Check packages, not the `node_modules` folder.** An empty or half-written `node_modules` passes a folder test. Resolve each package that `package.json` requires, and check again after the repair ([templates/cloud-setup.sh](../templates/cloud-setup.sh)).
- **Playwright:**
  - The browser build has to match the pinned Playwright version. Probe it by actually launching it, not by checking a folder exists (observed 2026-12-13).
  - Downloads need `cdn.playwright.dev` and `playwright.download.prss.microsoft.com` allowed in the network settings (observed 2026-12-13).
  - Linux needs system libraries: `npx playwright install --with-deps chromium` installs them when run as root (the environment setup script); a non-root install without `--with-deps` may launch-fail on missing libraries.
  - Fonts differ between macOS and Linux, so screenshots and PDFs will not match pixel for pixel. Compare extracted text and layout checks, and keep a baseline for each platform if you compare images.
- **Don't borrow another repo's `node_modules`.** Each repo declares its own dependencies.

## Long or networked scripts

- **A single shell call may run for at most 600 s** (observed locally). Split long gates into parts, each finishing within the limit, and support resuming.
- **Network access is limited by an allowlist.** A script that downloads anything names its host in the setup warning, so the user knows what to allow.
- **Secrets go in the environment's network secrets,** which the proxy adds to requests for named hosts; the key never appears on the VM. Environment variables are readable by anyone using the environment, so keep only non-secret settings there. Scripts that need a key locally read `os.environ` / `process.env` and report a missing key plainly, without printing its value.

## Pre-flight checks to run locally

From the repository root, run these Bash checks on tracked files (stage reviewed additions first). Inspect matches locally. Exit 1 from grep means no matches, not a failed audit. Check errors separately. Quoted paths and POSIX ERE patterns work with macOS Git too.

To make a lockfile without writing to the user's npm cache: `npm install --package-lock-only --cache "$(mktemp -d)"`.

```bash
git grep -nE '/Users/|/home/|/opt/homebrew|/usr/local/Cellar|~/|\$HOME/\.claude|\.\./[^[:space:]]*node_modules' -- ':!*.md'
git grep -nE "sed -i ''|readlink -f|date -v|stat -f|shasum |grep -P|(^|[^[:alnum:]_])(open|pbcopy|osascript|brew) " -- '*.sh' '*.bash' '*.mk' 'Makefile' '.githooks/*'
git grep -nE '^#!' -- '*.sh' '*.py' '*.mjs' | grep -v 'env '
git ls-files -s -- '*.sh' | awk '$1 != "100755"'
git ls-files --eol | grep crlf
```
