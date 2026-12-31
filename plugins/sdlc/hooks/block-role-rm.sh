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
# dispatch tmp prefix (as block-stray-worktree.sh: the sibling <main checkout>.wt/tmp, never a lane, T-0563, or
# under a worktree_root: line or a bare clone's <bare parent>/lanes, T-0561), plus the dispatch scratch root
# ${TMPDIR:-/tmp}/sdlc (scripts/wtroot.py). With no prefix every rm is denied.
# The builder, solo, the factory, any other agent, and a session with no role pass untouched.
# A line break outside quotes ends a command (T-1250), a backslash continuation joins lines, and comments and
# heredoc bodies are cut first, except a body whose own line names a shell or evaluator (bash <<EOF, cat <<EOF | sh)
# and the $(...) and backtick substitutions of an unquoted-delimiter body, which are judged as commands.
# T-1259: a command is also read after a shell keyword (if, then, elif, else, while, until, do, coproc, !), after time and
# after an opening brace, and so are the commands inside a $(...) or backticks, in double quotes too. $'...' is one word.
# A redirect and its target (2>/dev/null, > x, 2>&1, &>x, <in, <<<x) are no operand, wherever they stand; the words after
# them are. With one the command gets no explicit allow, since the target may be any file, and an rm whose target is
# missing or holds a substitution is denied.
# Text stays text: single quotes, double quotes without a substitution, comments, arguments.
# A command the hook cannot read (an unclosed quote, backtick or "$(, or the body past 8 heredocs that run inside one another) is denied when it holds rm, unlink or rmdir
# where a command could start, and passes without one. Past 128 recursive scans the hook cannot establish
# command position and denies any removal word that passed the initial filter. Fails open when python3 is missing.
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
BACKTICK = re.compile(r'`((?:\\.|[^`\\])*)`', re.S)
CASE = re.compile(r'(?:case|esac)(?![\w-])')
REDIRECT = re.compile(r'<<<|&>>?|>>|>[|&]?|<[&>]?')
TARGET = re.compile(r'(?:(?<!\d)\d+)?(?:&>|[<>])[<>&|]*[ \t]*[^\s;&|()<>`]*')  # a redirect and its target, in text no reader paired
RUNS = re.compile('\\$(?:\0|[<>]?$)')  # a redirect target that holds a $(...), backticks or a <(...)
SUB = re.compile('\\$\0([0-9]+)\0')
BEFORE = re.compile(r'(?:^|[;&|()]|(?:^|[\s;&|()])(?:then|do|else|elif|if|while|until|coproc|!|\{))\s*$')
WRAP = {'sudo', 'command', 'env', 'nohup', 'exec', 'time', 'nice'}
KEYWORD = {'if', 'then', 'elif', 'else', 'while', 'until', 'do', 'coproc', '!', '{'}
RM = {'rm', 'unlink', 'rmdir'}
heredocs, subs, rows, unread = [], [], {}, []
MAX_NESTING, nesting = 128, 0  # recursive scans below the top-level command
DEEPEST, depth = 8, 0  # heredocs that run inside one another


class Unclosed(ValueError):
    """A quote or substitution that opens at index at has no end."""

    def __init__(self, at):
        super().__init__(at)
        self.at = at


def head(words):
    """Drop the shell keywords, wrappers and assignments before a command word; return them and the rest."""
    k = 0
    while k < len(words):
        w = words[k]
        if w == 'function':
            k += 1  # and its name
        elif w == 'coproc' and words[k + 2:k + 3] and words[k + 2] in KEYWORD and posixpath.basename(words[k + 1]) not in RM:
            k += 1  # and its name, as in coproc NAME { ...; }
        elif not (w in KEYWORD or w in WRAP or (w == '-p' and k and words[k - 1] == 'time')
                  or ('=' in w and not w.startswith(('/', '.', '-')))):
            break
        k += 1
    return words[:k], words[k:]


def redirects(words):
    """Split words into the ones the command gets and the redirect targets, as scan marked them."""
    kept, targets, it = [], [], iter(words)
    for w in it:
        if w == '\0':
            targets.append(next(it, ''))
        elif w.startswith('\0>'):
            targets.append(w[2:])
        else:
            kept.append(w)
    return kept, targets


def may_run(text):
    """Whether text whose quotes cannot be paired holds rm, unlink or rmdir where a command starts."""
    text = text.replace('\\\n', '')
    for quote, space in (('\n', ' '), ('', ' '), ('\n', '_'), ('', '_')):  # an unpaired quote or an escaped space may end a word or sit inside one
        plain = re.sub('[\'"]', quote, re.sub(r'\\[ \t]', space, text).replace('\\', ''))
        for view in (plain, TARGET.sub(' ', plain)):  # a redirect may stand before the command; dropping it only adds a reading
            for part in re.split(r'[\n;&|()`]+', view):
                rest = head(part.split())[1]
                if rest and posixpath.basename(rest[0]) in RM:
                    return True
    return False


def hold(code):
    """Keep the commands of a substitution aside; the word that holds it gets a mark that still reads as $."""
    subs.append(''.join(code))
    return f'$\0{len(subs) - 1}\0'


def scan_nested(s, i, stop, out):
    """Bound both the scanner and the substitution tree that judge will visit, before Python runs out of stack."""
    global nesting
    if nesting >= MAX_NESTING:
        raise RecursionError
    nesting += 1
    try:
        return scan(s, i, stop, out)
    finally:
        nesting -= 1


def backtick(s, i, quoted):
    m = BACKTICK.match(s, i)
    if not m:
        raise Unclosed(i)
    code = []
    scan_nested(re.sub(r'\\([`$"\\])' if quoted else r'\\([`$\\])', r'\1', m.group(1)), 0, False, code)
    return hold(code), m.end()


def tokens(text):
    lex = shlex.shlex(text, posix=True, punctuation_chars=';&|()')
    lex.whitespace_split = True
    lex.commenters = ''
    return list(lex)


def scan(s, i, stop, out):
    """Copy s from i as shell code into out: an unquoted line break becomes ' ; ', comments and heredoc bodies
    are cut, and a redirect operator becomes a mark: a word \\0 before a spaced target, \\0> at the start of a
    joined one. The mark is set here because only here is a quoted > still told from an operator. With stop, return
    the index of the ) that closes a $( . Raise Unclosed, with out holding what came before it, at a quote or
    substitution that does not end."""
    n, nest, arith, line, pending = len(s), [], 0, len(out), []
    if stop and s.startswith('((', i - 1):
        arith = max(s.find('))', i), 0)
    while i < n:
        c = s[i]
        if c == '\\':
            if s[i + 1:i + 2] not in ('\n', ''):
                out.append(s[i:i + 2])
            i += 2
            continue
        if c == "'" or s.startswith("$'", i):
            m = QUOTED.match(s, i)
            if not m:
                raise Unclosed(i)
            # shlex does not know $'...': drop its escaped quotes, keep the $ so an operand stays unreadable
            out.append(m.group() if c == "'" else re.sub(r"\\(.)", lambda e: '' if e[1] == "'" else e[0], m.group(), flags=re.S))
            i = m.end()
            continue
        if c in '"`':
            mark = len(out)
            try:
                if c == '"':
                    i = dquote(s, i + 1, out)
                else:
                    word, i = backtick(s, i, False)
                    out.append(word)
            except Unclosed:
                del out[mark:]
                raise Unclosed(i) from None
            continue
        if c == '#' and (i == 0 or s[i - 1] in ' \t\n;&|()<>'):
            j = s.find('\n', i)
            i = n if j < 0 else j
            continue
        if s.startswith('<<', i) and not s.startswith('<<<', i) and i >= arith:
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
        if c in '&<>' and (m := REDIRECT.match(s, i)):
            if m.group() in ('<', '>') and s.startswith('(', m.end()):
                out.append('$' + c)  # <(...) is an expansion, not a redirect
                i += 1
                continue
            if c != '&' and out and out[-1] in tuple('0123456789') and (
                    len(out) == 1 or (out[-2][-1] in ' \t;&|()' and out[-2][0] != '\\')):
                out.pop()  # the 2 of 2>, not of x2>
            i = m.end()
            out.append(' \0 ' if s[i:i + 1] in ('', ' ', '\t', '\n') else ' \0>')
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
            nest.append(c)
        elif stop and c == ')':
            if not nest:
                return i
            if nest[-1] == '(':  # else it ends a case pattern
                nest.pop()
        elif stop and c in 'ce' and (m := CASE.match(s, i)) and BEFORE.search(''.join(out[-12:])):
            if c == 'c':
                nest.append(c)
            elif nest and nest[-1] == 'c':
                nest.pop()
        out.append(c)
        i += 1
    if stop:
        raise Unclosed(n)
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
            code = []
            i = scan_nested(s, i + 2, True, code) + 1
            out.append(hold(code))
        elif c == '`':
            word, i = backtick(s, i, True)
            out.append(word)
        else:
            out.append(c)
            i += 1
            if c == '"':
                return i
    raise Unclosed(n)


def bodies(s, i, pending, owner, out):
    """Skip each pending heredoc body and its terminator line. With no terminator the lines stay commands."""
    if pending and s not in rows:  # the last line that can end each heredoc, so a missing end costs no search
        last, j = {}, 0
        for row in s.split('\n'):
            last[False, row] = last[True, row.lstrip('\t')] = j
            j += len(row) + 1
        rows[s] = last
    runs = pending and SHELL_WORD.search(owner)  # once: a line can open many heredocs
    for word, strip, quoted in pending:
        if rows[s].get((strip, word), -1) < i:
            continue
        j = i
        while j < len(s):
            end = s.find('\n', j)
            end = len(s) if end < 0 else end
            row = s[j:end]
            if (row.lstrip('\t') if strip else row) == word:
                heredocs.append(word)
                if runs:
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
                while found and found[-1][0] > start:  # judged as part of this one
                    found.pop()
                found.append((start, body[start:m.start()]))
        elif t.startswith('`'):
            found.append((m.start(), t[1:-1]))
    return [code for _, code in found]


def splice(code, out):
    """Append code that a heredoc body runs. Code that cannot be read is left out, so it cannot open the rest."""
    global depth
    if depth == DEEPEST:  # each level reads the rest of the body again; the text around this body is still read in full
        unread.append(may_run(code))
        return
    part = []
    depth += 1
    try:
        scan_nested(code, 0, False, part)
        part = ''.join(part)
        tokens(part)
    except ValueError:
        unread.append(may_run(code))
        return
    finally:
        depth -= 1
    out.append(part + ' ; ')


cmd, prefix, cwd, varset = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == '1'
prefixes = [p.rstrip('/') for p in prefix.split('\n') if p.strip('/')]
prefix = prefixes[0] if prefixes else ''
reasons, only_rm_cd, saw_rm = [], True, False


def judge(text, cwd, known):
    """Judge each command of text, and the substitutions in its words first, from the folder it runs in."""
    global only_rm_cd, saw_rm
    cmds, cur = [], []
    for t in tokens(text):
        if t and set(t) <= set(';&|()'):
            if cur:
                cmds.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        cmds.append(cur)
    branch = unsure = False  # a cd inside a then, do or else part: after that part the folder is not sure
    for words in cmds:
        for w in words:
            for m in SUB.finditer(w):
                judge(subs[int(m.group(1))], cwd, known and not unsure)
        words, targets = redirects(words)
        lead, words = head(words)
        if targets or not KEYWORD.isdisjoint(lead):
            only_rm_cd = False
        if branch and (words[:1] in (['fi'], ['done']) or not {'else', 'elif'}.isdisjoint(lead)):
            branch, unsure = False, True
        if not words:
            continue
        name = posixpath.basename(words[0])
        if name == 'cd':
            maybe = not {'then', 'do', 'else', 'elif'}.isdisjoint(lead)
            branch |= maybe
            if len(words) == 2 and not targets and 'coproc' not in lead and words[1].startswith('/') and '$' not in words[1]:
                cwd, unsure = posixpath.normpath(words[1]), False
            else:
                known = False
            continue
        if name not in RM:
            only_rm_cd = False
            continue
        saw_rm = True
        for t in targets:
            if not t or RUNS.search(t):
                reasons.append(f'{t or "a command"} (the hook cannot read the target of a redirect)')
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
            elif not q.startswith('/') and (not known or unsure):
                reasons.append(f'{p} (relative after a cd to a place the hook cannot read)')
            else:
                full = posixpath.normpath(q if q.startswith('/') else posixpath.join(cwd, q))
                if not any((full + '/').startswith(x + '/') and full != x for x in prefixes):
                    reasons.append(f'{p} (outside the prefix)')


parts, closed = [], True
try:
    try:
        scan(cmd, 0, False, parts)
    except Unclosed as e:
        closed = False
        unread.append(may_run(cmd[e.at:]))
    judge(''.join(parts), cwd, True)
except RecursionError:
    # A depth failure anywhere, including a heredoc, leaves the whole command unread.
    print('unread')
    sys.exit(0)
except ValueError:
    closed = False
    unread.append(may_run(cmd))
if any(unread) or (not closed and saw_rm):
    print('unread')
    sys.exit(0)
only_rm_cd = only_rm_cd and closed and not heredocs
reasons = [SUB.sub('$(...)', r) for r in reasons]
print('deny ' + '; '.join(reasons) if reasons else ('allow' if only_rm_cd else 'open'))
PY
if ! command -v python3 >/dev/null 2>&1; then exit 0; fi
verdict=$(python3 -c "$checker" "$cmd" "$prefix" "$cwd" "${SDLC_TMP_WORKTREES:+1}" 2>/dev/null) || exit 0
case "$verdict" in
  unread)
    echo "Blocked for sdlc role '$role': the hook cannot read this command (a quote, backtick or \$( that is not closed, or nesting too deep) and it holds an rm, unlink or rmdir that could run. Close the quote, or run the removal as its own command." >&2
    exit 2
    ;;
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
