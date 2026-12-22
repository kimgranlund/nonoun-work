#!/usr/bin/env bash
# PreToolUse(Bash): a read-only role (hooks/_role.sh resolves the role: SDLC_ROLE, else the
# sub-agent's agent_type; the set is SDLC_READONLY_ROLES) may remove files only under its throwaway
# prefix, the one its brief names (T-0712: the brief now says dispatch.py record removes it, so a role need not rm there).
# T-0538: the brief told a verifier to clean up there and a host permission prompt refused it, so the
# hook now says the rule in both directions. For rm (also behind sudo, command, env, a path such as
# /bin/rm) and unlink, rmdir:
#   every path operand strictly under the prefix, and the command holds only rm, cd and && ; | joins:
#     allowed explicitly (permissionDecision allow on stdout, exit 0);
#   every path operand under the prefix but the command holds anything else: no decision (exit 0);
#   any path operand outside the prefix, relative after a cd to an unknown place, holding an
#   expansion the hook cannot read (a variable other than $SDLC_TMP_WORKTREES, or that one when it is unset or empty
#   in the hook's environment, since the shell then expands it to an empty string, T-0708), or a .. segment:
#     denied (exit 2).
# The prefix is $SDLC_TMP_WORKTREES when set, else `wtroot.py root --cwd <hook cwd>` plus /tmp, the parent of every
# dispatch tmp prefix (as block-stray-worktree.sh: the sibling <main checkout>.worktrees/tmp, never a lane, T-0563, or
# under a worktree_root: line or a bare clone's <bare parent>/lanes, T-0561), plus the dispatch scratch root
# ${TMPDIR:-/tmp}/sdlc (scripts/wtroot.py). With no prefix every rm is denied.
# The builder, solo, the factory, any other agent, and a session with no role pass untouched.
# A line break outside quotes ends a command (T-1250), a backslash continuation joins lines, and comments and
# heredoc bodies are cut first, except a body whose own line names a shell or evaluator (bash <<EOF, cat <<EOF | sh)
# and the $(...) and backtick substitutions of an unquoted-delimiter body, which are judged as commands.
# Fails open when python3 is missing or the command cannot be tokenized (an unterminated quote).
# shellcheck source=_role.sh
. "$(dirname "${BASH_SOURCE[0]}")/_role.sh"
input=$(cat)
role=$(sdlc_role "$input")
[[ -n "$role" && "$SDLC_READONLY_ROLES" == *" $role "* ]] || exit 0
[[ "$(jq -r '.tool_name // ""' <<<"$input" 2>/dev/null)" == Bash ]] || exit 0
cmd=$(jq -r '.tool_input.command // ""' <<<"$input" 2>/dev/null)
# Cheap exit: no rm, unlink, or rmdir word even with quotes and backslashes removed.
pf=$(tr -d "\\\\'\"" <<<"$cmd")
re='(^|[^[:alnum:]_-])(rm|unlink|rmdir)([^[:alnum:]_-]|$)'
[[ $pf =~ $re ]] || exit 0

cwd=$(jq -r '.cwd // ""' <<<"$input" 2>/dev/null)
[[ -n $cwd ]] || cwd=$PWD
prefix=${SDLC_TMP_WORKTREES:-}
if [[ -z $prefix && -z "${SDLC_ROLE:-}" ]]; then
  # the worktree root from wtroot.py, as block-stray-worktree.sh (T-0561)
  top=$(python3 "$(dirname "${BASH_SOURCE[0]}")/../scripts/wtroot.py" root --cwd "$cwd" 2>/dev/null) || top=""
  scratch="${TMPDIR:-/tmp}"
  [[ -n $top ]] && prefix="$top/tmp"$'\n'"${scratch%/}/sdlc"
fi

read -r -d '' checker <<'PY' || true
import posixpath, re, shlex, sys

SHELL_WORD = re.compile(r'(?:^|[\s;&|(`{/])(?:bash|sh|zsh|dash|ksh|fish|eval|ssh|su|source)(?=$|[\s;&|)`}<>])')
QUOTED = re.compile(r"\$'(?:\\.|[^'\\])*'|'[^']*'", re.S)
DELIM = re.compile(r"""(?:'[^'\n]*'|"[^"\n]*"|\\.|[^\s;&|<>()'"\\])+""")
heredocs = []


def tokens(text):
    lex = shlex.shlex(text, posix=True, punctuation_chars=';&|()')
    lex.whitespace_split = True
    lex.commenters = ''
    return list(lex)


def scan(s, i, stop, out):
    """Copy s from i as shell code into out: an unquoted line break becomes ' ; ', comments and heredoc bodies
    are cut. With stop, return the index of the ) that closes a $( ."""
    n, depth, arith, line, pending, tick = len(s), 0, 0, len(out), [], False
    while i < n:
        c = s[i]
        if c == '\\':
            if s[i + 1:i + 2] != '\n':
                out.append(s[i:i + 2])
            i += 2
            continue
        if c == "'" or s.startswith("$'", i):
            m = QUOTED.match(s, i)
            out.append(m.group() if m else s[i:])
            i = m.end() if m else n
            continue
        if c == '"':
            i = dquote(s, i + 1, out)
            continue
        if c == '#' and (i == 0 or s[i - 1] in ' \t\n;&|()<>'):
            j = s.find('\n', i)
            j = n if j < 0 else j
            k = s.find('`', i, j) if tick else -1  # inside backticks a comment ends at the closing one
            i = j if k < 0 else k
            continue
        tick ^= c == '`'
        if s.startswith('<<<', i):
            out.append('<<<')
            i += 3
            continue
        if s.startswith('<<', i) and i >= arith:
            strip = s.startswith('-', i + 2)
            j = i + 2 + strip
            while j < n and s[j] in ' \t':
                j += 1
            m = DELIM.match(s, j)
            if m and not m.group()[0].isdigit():  # 1<<2 is a shift
                word = re.sub(r"""['"\\]""", '', m.group())
                pending.append((word, strip, word != m.group()))
                out.append(' ')
                i = m.end()
                continue
        if s.startswith('((', i):
            j = s.find('))', i + 2)
            if j >= 0 and '\n' not in s[i:j]:
                arith = j
        if c == '\n':
            owner = ''.join(out[line:])
            out.append(' ; ')
            i = bodies(s, i + 1, pending, owner, out)
            pending, line = [], len(out)
            continue
        if stop and c == '(':
            depth += 1
        elif stop and c == ')':
            if depth == 0:
                return i
            depth -= 1
        out.append(c)
        i += 1
    return n


def dquote(s, i, out):
    out.append('"')
    n = len(s)
    while i < n:
        c = s[i]
        if c == '\\':
            if s[i + 1:i + 2] != '\n':
                out.append(s[i:i + 2])
            i += 2
        elif s.startswith('$(', i):
            out.append('$(')
            i = scan(s, i + 2, True, out)
        else:
            out.append(c)
            i += 1
            if c == '"':
                return i
    return n


def bodies(s, i, pending, owner, out):
    """Skip each pending heredoc body and its terminator line. With no terminator the lines stay commands."""
    for word, strip, quoted in pending:
        j = i
        while j < len(s):
            end = s.find('\n', j)
            end = len(s) if end < 0 else end
            row = s[j:end]
            if (row.lstrip('\t') if strip else row) == word:
                heredocs.append(word)
                if SHELL_WORD.search(owner):
                    splice(s[i:j], out)
                elif not quoted:
                    for code in substitutions(s[i:j]):
                        splice(code, out)
                i = end + 1
                break
            j = end + 1
    return i


def substitutions(body):
    stack, found = [], []
    for m in re.finditer(r'\\.|\$\(|\(|\)|`[^`]*`', body, re.S):
        t = m.group()
        if t in ('$(', '('):
            stack.append(m.end() if t == '$(' else None)
        elif t == ')' and stack:
            start = stack.pop()
            if start is not None:
                found.append(body[start:m.start()])
        elif t.startswith('`'):
            found.append(t[1:-1])
    return found


def splice(code, out):
    """Append code that a heredoc body runs. Code that does not tokenize is left out, so it cannot open the rest."""
    part = []
    scan(code, 0, False, part)
    part = ''.join(part)
    try:
        tokens(part)
    except ValueError:
        return
    out.append(part + ' ; ')


cmd, prefix, cwd, varset = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == '1'
prefixes = [p.rstrip('/') for p in prefix.split('\n') if p.strip('/')]
prefix = prefixes[0] if prefixes else ''
try:
    parts = []
    scan(cmd, 0, False, parts)
    toks = tokens(''.join(parts))
except (ValueError, RecursionError):
    print('open')
    sys.exit(0)
SEP = {';', '&', '&&', '|', '||', '(', ')'}
WRAP = {'sudo', 'command', 'env', 'nohup', 'exec', 'time', 'nice'}
RM = {'rm', 'unlink', 'rmdir'}
cmds, cur = [], []
for t in toks:
    if t and set(t) <= set(';&|()'):
        if cur:
            cmds.append(cur)
        cur = []
    else:
        cur.append(t)
if cur:
    cmds.append(cur)
reasons, only_rm_cd, cwd_known = [], not heredocs, True
for words in cmds:
    while words and (words[0] in WRAP or ('=' in words[0] and not words[0].startswith(('/', '.', '-')))):
        words = words[1:]
    if not words:
        continue
    name = posixpath.basename(words[0])
    if name == 'cd' and len(words) == 2 and words[1].startswith('/') and '$' not in words[1]:
        cwd = posixpath.normpath(words[1])
        continue
    if name == 'cd':
        cwd_known = False
        continue
    if name not in RM:
        only_rm_cd = False
        continue
    paths, end = [], False
    for w in words[1:]:
        if not end and w == '--':
            end = True
        elif end or not w.startswith('-'):
            paths.append(w)
    for p in paths:
        # the shell expands the variable from its own environment: substitute only when it is set here too
        q = p.replace('${SDLC_TMP_WORKTREES}', prefix).replace('$SDLC_TMP_WORKTREES', prefix) if varset else p
        if not varset and '$SDLC_TMP_WORKTREES' in p.replace('${SDLC_TMP_WORKTREES}', '$SDLC_TMP_WORKTREES'):
            reasons.append(f'{p} ($SDLC_TMP_WORKTREES is unset where the shell runs it and expands to an empty string; write the literal prefix from the brief)')
        elif not prefix:
            reasons.append(f'{p} (no throwaway prefix is known)')
        elif '$' in q or q.startswith('~') or '`' in q:
            reasons.append(f'{p} (the hook cannot read the expansion)')
        elif '..' in q.split('/'):
            reasons.append(f'{p} (a .. segment)')
        elif not q.startswith('/') and not cwd_known:
            reasons.append(f'{p} (relative after a cd to a place the hook cannot read)')
        else:
            full = posixpath.normpath(q if q.startswith('/') else posixpath.join(cwd, q))
            if not any((full + '/').startswith(x + '/') and full != x for x in prefixes):
                reasons.append(f'{p} (outside the prefix)')
print('deny ' + '; '.join(reasons) if reasons else ('allow' if only_rm_cd else 'open'))
PY
if ! command -v python3 >/dev/null 2>&1; then exit 0; fi
verdict=$(python3 -c "$checker" "$cmd" "$prefix" "$cwd" "${SDLC_TMP_WORKTREES:+1}" 2>/dev/null) || exit 0
case "$verdict" in
  deny*)
    shown=${prefix//$'\n'/ or the scratch dir }
    echo "Blocked for sdlc role '$role': rm of ${verdict#deny }. A read-only role removes only scratch it wrote under its throwaway prefix (${shown:-unset}); give the full path under it${SDLC_TMP_WORKTREES:+, or \$SDLC_TMP_WORKTREES/<name>}, with no other variable, ~, or .. in it." >&2
    exit 2
    ;;
  allow)
    printf '%s\n' '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"allow","permissionDecisionReason":"rm under the role throwaway prefix"}}'
    exit 0
    ;;
esac
exit 0
