"""Compilation arguments, stream parser, source scanner and mandatory network sandbox."""
import base64
import bisect
import json
import os
import re
import subprocess
import time
from pathlib import Path
from toolchain import SANDBOX, RUSTUP, TC
from common import check as need, sha

VERSION = 'miragent-miri-executor/1'
SYSROOT = 'SYSROOT'  # Used only to compare normalized arguments before setup.
TARGET_TIMEOUT = 120

KEEP_PRELUDE = '''    fn __miragent_mode() -> ::std::option::Option<::std::string::String> {
        ::std::env::var("MIRAGENT_MUTATE").ok()
    }
    fn __miragent_observe<T: ::std::fmt::Debug + ::std::cmp::PartialEq>(id: &str, observed: T, expected: T, wrong: T) {
        ::std::assert_ne!(wrong, expected, "__miragent_degenerate {}: substitute equals expectation", id);
        let point = if __miragent_mode().as_deref() == ::std::option::Option::Some(id) { wrong } else { observed };
        ::std::println!("__miragent_obs {} = {:?}", id, point);
        ::std::assert!(point == expected, "__miragent_reject {}: observed {:?} expected {:?}", id, point, expected);
    }
'''
INHERITED_WRAP = '\n#[cfg(test)]\nmod __miragent_heldout_semantics {{\n    use super::*;\n{}\n{}}}\n'
KEEP_WRAP = '\n#[cfg(test)]\nmod __miragent_heldout_keep {{\n    use super::*;\n{}\n{}}}\n'
HARNESSES = ('libtest', 'in-crate')

# Use the in-crate harness only where selected for inherited and preservation tests.
# With recursive validation on nightly-2026-03-02, Miri can diagnose libtest itself
# during output-capture mutex destruction and thread startup, independently of the candidate.
# The custom_test_frameworks and test features select __miragent_harness::run.
# As with --test-threads=1 --nocapture, run tests in name order inside catch_unwind.
# Emit matching status and summary lines and exit with code 101 on failure.
# Avoid threads and output capture. Other cases retain their usual harness.
INCRATE_RUNNER = '''
#[cfg(test)]
mod __miragent_harness {
    extern crate test;

    pub fn run(tests: &[&test::TestDescAndFn]) {
        let mut ordered = tests.to_vec();
        ordered.sort_by(|a, b| a.desc.name.to_string().cmp(&b.desc.name.to_string()));
        let total = ordered.len();
        let mut failed = 0usize;
        for t in ordered {
            print!("test {} ... ", t.desc.name.to_string());
            ::std::io::Write::flush(&mut ::std::io::stdout()).unwrap();
            let result = ::std::panic::catch_unwind(::std::panic::AssertUnwindSafe(|| match &t.testfn {
                test::TestFn::StaticTestFn(f) => f(),
                _ => ::std::result::Result::Ok(()),
            }));
            let ok = matches!(result, ::std::result::Result::Ok(::std::result::Result::Ok(())));
            println!("{}", if ok { "ok" } else { "FAILED" });
            failed += usize::from(!ok);
        }
        println!("test result: {}. {} passed; {} failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s",
                 if failed == 0 { "ok" } else { "FAILED" }, total - failed, failed);
        if failed != 0 {
            ::std::process::exit(101);
        }
    }
}
'''
ANNOT_TAIL = re.compile(r'\s*//~(?:\[[^\]]+\])?[\^|]*.*$')
TEST_HEAD = re.compile(r'^test (\S+) \.\.\. ?(.*)$')
TEST_SUMMARY = re.compile(r'^test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored; (\d+) measured; (\d+) filtered out')
OBS_LINE = re.compile(r'__miragent_obs (\S+) = (.*)$', re.M)
REJECT_LINE = re.compile(r'^__miragent_reject (\S+): ', re.M)
PANIC_AT = re.compile(r"^thread '[^']*' \([^)]*\) panicked at ([^\s:]+):(\d+):(\d+):$", re.M)
MIRI_ERROR = re.compile(r'^error: (Undefined Behavior:|unsupported operation:|memory leaked:|abnormal termination:'
                        r'|the evaluated program deadlocked|Interpretation was interrupted|Error: the evaluated program)')
MIRI_SPAN = re.compile(r'^\s*--> ([^\s:]+):(\d+):(\d+)', re.M)
MIRI_KINDS = [('Undefined Behavior', 'ub'), ('unsupported operation', 'unsupported'), ('memory leaked', 'leak'),
              ('abnormal termination', 'abort'), ('the evaluated program deadlocked', 'deadlock')]


def is_miri(message):
    """Identify Miri diagnostics for undefined behavior, unsupported operations, leaks, abnormal termination and deadlocks. The caller strips the error prefix."""
    return message.startswith(tuple(k for k, _ in MIRI_KINDS) + (
        'Interpretation was interrupted', 'Error: the evaluated program'))


def memory_available():
    stat = subprocess.check_output(['vm_stat']).decode()
    pages = {k.strip(): int(v) for k, v in re.findall(r'([^:\n]+):\s+(\d+)\.', stat)}
    total = int(subprocess.check_output(['sysctl', '-n', 'hw.memsize'])) // 16384
    return (pages['Pages free'] + pages['Pages inactive'] + pages['Pages speculative']) / total


def guard(limit=300):
    """Wait for available memory before starting. A timeout leaves the environment unresolved."""
    start = time.monotonic()
    while memory_available() < 0.10:
        if time.monotonic() - start > limit:
            return False
        time.sleep(2)

    return True

def parse_output(out, err):
    """Parse Miri diagnostics in JSON and text, libtest results and observation logs."""
    text_out, text_err = out.decode('utf-8', 'replace'), err.decode('utf-8', 'replace')
    diagnostics, miri = [], []
    for line in text_err.splitlines():
        if line.startswith('{"'):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get('$message_type') == 'diagnostic':
                entry = dict(level=d['level'], message=d['message'], code=(d.get('code') or {}).get('code'),
                             primary=[[s['line_start'], s['column_start']] for s in d['spans'] if s['is_primary']])
                diagnostics.append(entry)
                if entry['level'] == 'error' and is_miri(entry['message']):
                    miri.append(entry['message'])
            continue
        m = MIRI_ERROR.match(line)
        if m:
            miri.append(line[len('error: '):])
    first_span = None
    if miri:
        reported = next((d for d in diagnostics if d['level'] == 'error' and is_miri(d['message'])), None)
        if reported and reported['primary']:
            first_span = reported['primary'][0]
        else:
            span = MIRI_SPAN.search(text_err)
            first_span = [int(span.group(2)), int(span.group(3))] if span else None
    tests, order, current = {}, [], None
    observations, rejects, stopped = [], [], False
    # Always read the summary after the failures section. Ignore observations and
    # test status in that section because libtest repeats the output of failed tests.
    summary = None
    for line in text_out.splitlines():
        m = TEST_SUMMARY.match(line)
        if m:
            summary = list(map(int, m.groups()[1:]))
            continue
        if stopped:
            continue
        if line.strip() == 'failures:':
            stopped = True
            continue
        m = TEST_HEAD.match(line)
        if m:
            current = m.group(1)
            order.append(current)
            line = m.group(2)       # With --nocapture output can follow the status immediately.
            if line.strip() in ('ok', 'FAILED', 'ignored'):
                tests[current], current = line.strip(), None
                continue
        m = OBS_LINE.search(line)
        if m:
            observations.append([m.group(1), m.group(2).strip()])
            continue
        m = REJECT_LINE.search(line)
        if m:
            rejects.append(m.group(1))
            continue
        if current is not None and line.strip() in ('ok', 'FAILED', 'ignored'):
            tests[current], current = line.strip(), None
    if not rejects:
        rejects = REJECT_LINE.findall(text_err)     # Assertion panic messages normally go to stderr.
    panics = [[m.group(1), int(m.group(2)), int(m.group(3))] for m in PANIC_AT.finditer(text_err)]
    if not panics:
        panics = [[m.group(1), int(m.group(2)), int(m.group(3))] for m in PANIC_AT.finditer(text_out)]
    return dict(diagnostics=diagnostics, miri=miri, first_span=first_span,
                tests=tests, test_order=order, summary=summary, observations=observations, rejects=rejects, panics=panics)


def classify(parsed, code, timed_out):
    """Classify a single execution. Interpreter diagnostics take precedence over compiler errors. Test failures and timeouts have separate outcomes."""
    if timed_out:
        return 'timeout'
    if parsed['miri']:
        first = parsed['miri'][0]
        for key, label in MIRI_KINDS:
            if first.startswith(key):
                return 'miri:' + label
        return 'miri:other'
    if any(d['level'] == 'error' for d in parsed['diagnostics']):
        return 'compile_error'
    if code == 0:
        return 'ok'
    if parsed['summary'] and parsed['summary'][1]:
        return 'test_fail'
    return 'exit:' + str(code)


def run_miri(args, cwd, *, timeout, observer):
    """Run a trusted fixture only. Prevent network access and strip caller environment."""
    cmd = SANDBOX + (observer or [RUSTUP, 'run', TC, 'miri']) + list(args)
    env = {k: os.environ[k] for k in ('HOME', 'PATH', 'TMPDIR', 'RUSTUP_HOME') if k in os.environ}
    env.update(CARGO_NET_OFFLINE='true', MIRI_ENV_VAR_TEST='0', RUST_BACKTRACE='1', MIRI_TEMP=str(cwd))
    ready = guard()
    start, timed_out = time.time_ns(), False
    if ready:
        try:
            p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, timeout=timeout)
            code, out, err = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as exc:
            timed_out, code = True, None
            out, err = exc.stdout or b'', exc.stderr or b''
    else:
        code, out, err = None, b'', b''
    end = time.time_ns()
    parsed = parse_output(out, err)
    return dict(tool=VERSION, stdout_b64=base64.b64encode(out).decode(), stderr_b64=base64.b64encode(err).decode(), cmd=cmd, cwd=str(cwd), sandbox=True, mode=None, timeout_s=timeout,
                code=code, start_ns=start, end_ns=end, duration_ns=end - start,
                timed_out=timed_out, memory_waited=not ready, outcome=classify(parsed, code, timed_out),
                stdout=out.decode('utf-8', 'replace'), stderr=err.decode('utf-8', 'replace'),
                stdout_sha256=sha(out), stderr_sha256=sha(err), **parsed)


FEATURE = re.compile(r'#!\[feature\(([^)]*)\)\]')


def crate_features(text):
    """Read unstable crate features from code, excluding comments and strings."""
    _, code, _ = code_index(text)
    return sorted({name.strip() for group in FEATURE.findall(code) for name in group.split(',') if name.strip()})


def semantic_args(task, flags, rel, *, test_mode, crate_attrs=(), harness='libtest'):
    """Build arguments for semantic checks. The harness may need crate features present only in the original source."""
    args = ['--sysroot=' + str(SYSROOT), '--edition', '2021', '--error-format=json', '-A', 'warnings']
    args += ['-Zcrate-attr=feature(%s)' % name for name in crate_attrs]
    args += task.semantic_target() + list(flags)
    if harness == 'in-crate':
        args += ['-Zcrate-attr=feature(custom_test_frameworks,test)', '-Zcrate-attr=test_runner(__miragent_harness::run)']
        if test_mode:
            args += ['-Zmiri-env-forward=MIRAGENT_MUTATE']
        return args + ['--test', rel]
    if test_mode:
        args += ['-Zmiri-env-forward=MIRAGENT_MUTATE', '--test', rel, '--', '--test-threads=1', '--nocapture']
    else:
        args += ['--test', rel, '--', '--test-threads=1']
    return args



# Rust source scanner for delimiters, strings and comments

_CHAR = re.compile(r"'(?:[^'\\]|\\.|\\u\{[0-9a-fA-F]+\}|\\x[0-9a-fA-F]{2})'")
_RAW = re.compile(r'b?r(#*)"')


def code_index(text, literal=None):
    """Map code characters to original offsets and delimiter depths, excluding comments and literal contents."""
    idx, chars, deps = [], [], []

    def placeholder(at):
        if literal is not None:
            idx.append(at)
            chars.append(literal)
            deps.append(depth)
    i, n, depth = 0, len(text), 0
    while i < n:
        c = text[i]
        if text.startswith('//', i):
            j = text.find('\n', i)
            i = n if j < 0 else j
            continue
        if text.startswith('/*', i):
            level = 1
            i += 2
            while i < n and level:
                if text.startswith('/*', i):
                    level, i = level + 1, i + 2
                elif text.startswith('*/', i):
                    level, i = level - 1, i + 2
                else:
                    i += 1
            continue
        m = _RAW.match(text, i)
        if m:
            placeholder(i)
            close = '"' + m.group(1)
            end = text.find(close, m.end())
            i = n if end < 0 else end + len(close)
            continue
        if c == 'b' and i + 1 < n and text[i + 1] in '"\'':
            i += 1
            continue
        m = _CHAR.match(text, i)
        if m:
            placeholder(i)
            i = m.end()
            continue
        if c == "'":
            i += 1                  # Lifetime or loop label
            continue
        if c == '"':
            placeholder(i)
            i += 1
            while i < n and text[i] != c:
                i += 2 if text[i] == '\\' else 1
            i += 1
            continue
        idx.append(i)
        chars.append(c)
        deps.append(depth)
        if c in '{([':
            depth += 1
        elif c in '})]':
            depth = max(depth - 1, 0)
        i += 1
    return idx, ''.join(chars), deps


def fn_bodies(text, name, top_only=True):
    """Return the name, body start and body end offsets of each matching function. Ignore semicolons in array types within signatures."""
    idx, code, deps = code_index(text)
    out = []
    for m in re.finditer(r'\bfn\s+' + re.escape(name) + r'\b', code):
        if top_only and deps[m.start()] != 0:
            continue
        j, depth = m.end(), 0
        while j < len(code):            # Ignore semicolons inside array types in a signature.
            if code[j] == '[':
                depth += 1
            elif code[j] == ']':
                depth = max(depth - 1, 0)
            elif depth == 0 and code[j] in '{;':
                break
            j += 1
        if j >= len(code) or code[j] != '{':
            continue                    # Declaration without a body
        start, level, k = j, 0, j
        while k < len(code):
            if code[k] == '{':
                level += 1
            elif code[k] == '}':
                level -= 1
                if level == 0:
                    break
            k += 1
        if level == 0:
            out.append((idx[m.start()], idx[start + 1], idx[k]))
    return out


# Entry checks

# Match generic arguments with at most one nested level of parentheses.
_GENERIC = r'[^()]*(?:\([^()]*\)[^()]*)*'
_CALL_TAIL = r'\s*!?\s*(?:::\s*<' + _GENERIC + r'>)?\s*\('          # Match both function and macro calls.
INFIX_OPS = ('+', '-', '*', '/', '%', '&', '|', '^', '<<', '>>', '==', '!=', '<', '>', '<=', '>=', '&&', '||', '..', 'as')
COMPOUND = {'+', '-', '*', '/', '%', '&', '|', '^', '<<', '>>'}          # Operators with compound assignment forms
# Exclude import aliases and qualified trait paths from casts. See _is_cast.
_TOKENS = sorted(('<<=', '>>=', '&&=', '||=', '..=', '->', '=>', '..', '<<', '>>', '<=', '>=', '==', '!=', '&&', '||',
                  '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^='), key=len, reverse=True)
_TOKEN = re.compile(r'\s+|[\w"]+|' + '|'.join(re.escape(t) for t in _TOKENS) + r'|.', re.S)
# Operators after these keywords can only be unary or serve as syntax.
_NOT_VALUE_END = frozenset('as break const continue else for if in let loop match move mut ref return unsafe while '
                           'where dyn impl fn static box become yield'.split())
# Keywords that cannot start an expression
_NOT_VALUE_START = _NOT_VALUE_END - {'unsafe', 'move', 'box', 'become', 'yield'}   # Keep const and mut here to exclude raw pointer types.
_VALUE_SIGNS = ('(', '*', '&', '-', '!', '"')


def _call_pattern(segment):
    return re.compile(r'\b' + re.escape(segment) + _CALL_TAIL)


_FN_HEAD = re.compile(r'\bfn\s+$')


def _calls_only(pattern):
    """Match path calls and exclude function declarations, including const and unsafe functions."""
    def search(snippet):
        return any(_FN_HEAD.search(snippet[:m.start()]) is None for m in pattern.finditer(snippet))

    return search


def _path_pattern(path):
    """Match qualified calls, including generic arguments in preceding path segments."""
    parts = path.split('::')
    lead = r'\s*::\s*'.join(re.escape(p) + r'\b(?:\s*(?:::\s*)?<' + _GENERIC + r'>)?' for p in parts[:-1])
    last = re.escape(parts[-1])
    forms = [r'\b' + (lead + r'\s*::\s*' if lead else '') + last + _CALL_TAIL]
    if lead:
        forms.append(r'<[^()]*?' + lead + r'[^()]*?>\s*::\s*' + last + _CALL_TAIL)
    forms.append(r'<\s*' + r'\s*::\s*'.join(re.escape(p) for p in parts) + r'\s*>' + _CALL_TAIL)
    return re.compile('|'.join('(?:%s)' % form for form in forms))


def _is_name(token):
    return re.fullmatch(r'\w+', token) is not None


def _number(token):
    return re.fullmatch(r'\d\w*(\.\w*)?', token) is not None


def _value_end(tokens, n):
    """Check whether a token can end a value, including a name, number, closing delimiter or literal."""
    if n < 0:
        return False
    prev = tokens[n][0]
    return prev in (')', ']', '"') or (_is_name(prev) and prev not in _NOT_VALUE_END)


def infix_hits(code, op, type_token=None):
    """Count infix operations in code from code_index with double quotes as literal placeholders."""
    need(op in INFIX_OPS, 'unknown infix operator %r' % op)
    need(type_token is None or op == 'as', 'a type token can only qualify "as"')
    tokens = [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(code) if not m.group().isspace()]
    closing_bar = set()
    for n, (token, _, _) in enumerate(tokens):
        if token == '|':
            # This bar starts a closure. The next matching bar closes the parameter list.
            if not _value_end(tokens, n - 1):
                closing_bar.add(next((k for k in range(n + 1, len(tokens)) if tokens[k][0] == '|'), len(tokens)))
    count = 0
    for n, (token, start, end) in enumerate(tokens):
        if (token[:-1] if token.endswith('=') and token[:-1] in COMPOUND else token) != op:
            continue
        if n == 0 or n + 1 >= len(tokens) or n in closing_bar:
            continue
        prev, _, prev_end = tokens[n - 1]
        following, following_start, _ = tokens[n + 1]
        starts = following in _VALUE_SIGNS or (_is_name(following) and following not in _NOT_VALUE_START)
        if not ((_value_end(tokens, n - 1) or (op == 'as' and prev == '}')) and starts):
            continue
        spaced = start > prev_end and following_start > end          # The operator has whitespace on both sides.
        if op in ('<', '>', '>>') and not (spaced or prev in (')', ']') or _number(following)):
            continue
        if op == 'as' and not _is_cast(tokens, n):
            continue                                   # Blocks and if expressions can be left operands.
        if type_token is not None and following != type_token:
            continue
        count += 1
    return count


def _is_cast(tokens, n):
    """Distinguish a cast from an import alias or a qualified trait path."""
    k = n - 1
    while k >= 0 and tokens[k][0] not in (';', '{', '}'):
        if tokens[k][0] in ('use', 'crate'):
            return False
        k -= 1
    return not (n >= 2 and tokens[n - 2][0] in ('<', '<<'))

def unary_hits(code, op):
    """Count unary expressions, currently dereferences, where a value can start after the operator."""
    need(op in ('*',), 'unary operator must be *')
    tokens = [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(code) if not m.group().isspace()]
    count = 0
    for n, (token, _, _) in enumerate(tokens):
        if token != op or n + 1 >= len(tokens) or _value_end(tokens, n - 1):
            continue
        following = tokens[n + 1][0]
        if following in _VALUE_SIGNS or (_is_name(following) and following not in _NOT_VALUE_START):
            count += 1
    return count


def store_hits(code):
    """Count assignments through a dereference, including compound assignments."""
    tokens = [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(code) if not m.group().isspace()]
    count = 0
    for n, (token, _, _) in enumerate(tokens):
        if token != '*' or _value_end(tokens, n - 1):
            continue
        end = _skip_operand(tokens, n)
        if end is not None and end < len(tokens) and tokens[end][0] in _ASSIGN:
            count += 1
    return count


_ASSIGN = {'=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '<<=', '>>='}


def load_hits(code):
    """Count dereferences used as values in expressions such as assignments, calls and comparisons."""
    tokens = [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(code) if not m.group().isspace()]
    count = 0
    for n, (token, _, _) in enumerate(tokens):
        if token != '*' or n + 1 >= len(tokens) or _value_end(tokens, n - 1):
            continue
        following0 = tokens[n + 1][0]
        if not (following0 in _VALUE_SIGNS or (_is_name(following0) and following0 not in _NOT_VALUE_START)):
            continue
        prev = tokens[n - 1][0] if n else ''
        if prev == '*' and not _value_end(tokens, n - 2):
            continue                                   # Only the outer dereference reads the final value in **p.
        if _place_borrow(tokens, n - 1):
            continue                                   # A borrow uses a place.
        end = _skip_operand(tokens, n)
        if end is None:
            continue
        following = tokens[end][0] if end < len(tokens) else ''      # A trailing expression at the end of the fragment supplies a value.
        if following in _ASSIGN:
            continue                                   # Handle assignments in deref-store.
        if prev == '(' and following == ')' and _place_use(tokens, n - 2, end + 1):
            continue                                   # Inspect the use of the enclosing parentheses.
        count += 1
    return count


def _place_borrow(tokens, k):
    """Check whether the token starts a shared or mutable borrow."""
    if k < 0:
        return False
    if tokens[k][0] == '&' and not _value_end(tokens, k - 1):
        return True
    return tokens[k][0] == 'mut' and k > 0 and tokens[k - 1][0] == '&' and not _value_end(tokens, k - 2)


def _place_use(tokens, open_n, after):
    """Check whether a parenthesized dereference supplies a place to a borrow or address macro."""
    before = tokens[open_n][0] if open_n >= 0 else None
    if before == '!':
        # Address macros take a place. Other macros such as dbg! and assert! read values.
        return open_n >= 1 and tokens[open_n - 1][0] in ('addr_of', 'addr_of_mut')
    if before is not None and _place_borrow(tokens, open_n):
        return True
    return after >= len(tokens) or tokens[after][0] in _ASSIGN or tokens[after][0] == '.'


def _skip_group(tokens, k):
    """Return the index after a parenthesized or bracketed group, or None if no group starts here."""
    if k >= len(tokens) or tokens[k][0] not in ('(', '['):
        return None
    depth, k = 0, k
    while k < len(tokens):
        if tokens[k][0] in ('(', '['):
            depth += 1
        elif tokens[k][0] in (')', ']'):
            depth -= 1
            if depth == 0:
                return k + 1
        k += 1
    return len(tokens)


def _skip_angles(tokens, k):
    """Return the index after generic arguments, treating >> as two closers. Return None for a missing group."""
    if k >= len(tokens) or tokens[k][0] not in ('<', '<<'):
        return None
    depth = 2 if tokens[k][0] == '<<' else 1
    k += 1
    while k < len(tokens) and depth > 0:
        depth += {'<<': 2, '<': 1, '>>': -2, '>': -1}.get(tokens[k][0], 0)
        k += 1
    return k if depth == 0 else None


def _skip_operand(tokens, k):
    """Skip prefix operators, a primary expression and its suffixes. Return the next token index."""
    while k < len(tokens):
        token = tokens[k][0]
        if token == '&':
            k += 2 if k + 1 < len(tokens) and tokens[k + 1][0] == 'mut' else 1
        elif token in ('-', '!'):
            k += 1
        elif token == '*' and not _value_end(tokens, k - 1):
            k += 1
        else:
            break
    if k >= len(tokens):
        return None
    if _is_name(tokens[k][0]) and tokens[k][0] not in _NOT_VALUE_START or _number(tokens[k][0]) or tokens[k][0] == '"':
        k += 1
    else:
        after = _skip_group(tokens, k)
        if after is None:
            return None
        k = after
    while k < len(tokens):
        token = tokens[k][0]
        if token == ':' and k + 1 < len(tokens) and tokens[k + 1][0] == ':':
            # A path component or turbofish starts with two colon tokens.
            if k + 2 < len(tokens) and _is_name(tokens[k + 2][0]):
                k += 3
            elif k + 2 < len(tokens) and tokens[k + 2][0] in ('<', '<<'):
                k += 2
            else:
                break
        elif token == '!' and k + 1 < len(tokens) and tokens[k + 1][0] == '(':
            k += 1
        elif token == '.' and k + 1 < len(tokens):
            k += 2
        elif token in ('<', '<<'):
            after = _skip_angles(tokens, k)
            if after is None:
                break
            k = after
        elif token in ('(', '['):
            k = _skip_group(tokens, k)
        else:
            break
    return k


def index_store_hits(code):
    """Count assignments through indexing, including compound assignments. Exclude patterns and array type declarations."""
    tokens = [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(code) if not m.group().isspace()]
    count = 0
    for n, (token, _, _) in enumerate(tokens):
        if token != ']' or n + 1 >= len(tokens):
            continue
        following = tokens[n + 1][0]
        if not (following == '=' or (following.endswith('=') and following[:-1] in COMPOUND)):
            continue
        # Skip brackets while finding the start of the statement to ignore semicolons in array types.
        k, depth, pattern_or_type = n - 1, 1, False
        while k >= 0:
            t = tokens[k][0]
            if t == ']':
                depth += 1
            elif t == '[':
                depth -= 1
            elif depth == 0 and t in (';', '{', '}'):
                break
            elif depth == 0 and t in ('let', 'for', 'fn', 'static', 'const'):
                pattern_or_type = True
            k -= 1
        if not pattern_or_type:
            count += 1
    return count


_PLACE_NOT_USE = frozenset(['.', '::', "'", '!', '#', 'as', ':', '<', '->', 'let', 'static', 'const', 'fn', 'struct', 'enum',
                            'union', 'trait', 'type', 'impl', 'mod', 'extern', 'use', 'crate', 'self', 'super', 'where', 'dyn', 'ref',
                            'for'])
_TYPE_BODY = ('struct', 'enum', 'union', 'use')          # These braced bodies define types or list imports.
_BRACE_LEAD_STOP = _TYPE_BODY + ('impl', 'trait', 'mod', 'fn', 'let', 'match', 'if', 'else', 'unsafe', 'loop', 'while', '=')


def place_hits(code, name):
    """Count reads and borrows of a named place. Exclude qualified paths, type positions and imports."""
    tokens = [m.group() for m in _TOKEN.finditer(code) if not m.group().isspace()]
    count, opened = 0, []
    for n, token in enumerate(tokens):
        if token in '([{':
            lead = False
            if token == '{':
                # Exclude names in type definitions and import lists.
                for t in reversed(tokens[max(0, n - 40):n]):
                    if t in _TYPE_BODY:
                        lead = True
                        break
                    if t in _BRACE_LEAD_STOP or t in '{;}':
                        break
            opened.append((token, lead))
            continue
        if token in ')]}':
            if opened:
                opened.pop()
            continue
        if token != name or any(lead for _, lead in opened):
            continue
        prev = tokens[n - 1] if n else ''
        before = tokens[n - 2] if n > 1 else ''
        following = tokens[n + 1] if n + 1 < len(tokens) else ''
        if following == ':':               # Field name or type annotation
            continue
        if prev == ':':
            # Count field values in struct literals and variants when followed by a comma or closing brace.
            # Exclude type annotations, parameter types and where clauses.
            if not opened or opened[-1][0] != '{' or opened[-1][1] or following not in (',', '}'):
                continue
            count += 1
            continue
        if prev in _PLACE_NOT_USE or (prev == 'mut' and before in ('static', 'let', 'ref')):
            continue
        count += 1
    return count


def index_hits(code, name):
    """Count reads of a single indexed element. Exclude slices, assignments, fields, paths and longer identifiers."""
    tokens = [m.group() for m in _TOKEN.finditer(code) if not m.group().isspace()]
    count = 0
    for n, token in enumerate(tokens):
        if token != name or n + 1 >= len(tokens) or tokens[n + 1] != '[' or (n and tokens[n - 1] in ('.', '::', ':')):
            continue
        depth, is_range, close = 0, False, None
        for m, t in enumerate(tokens[n + 2:], n + 2):
            if t == '[':
                depth += 1
            elif t == ']':
                if depth == 0:
                    close = m
                    break
                depth -= 1
            elif depth == 0 and t in ('..', '..='):
                is_range = True
        if is_range:
            continue
        # Assignments following the bracket belong to index-store.
        following = tokens[close + 1] if close is not None and close + 1 < len(tokens) else ''
        count += not (following == '=' or (following.endswith('=') and following[:-1] in COMPOUND))
    return count


def ref_deref_hits(code, mutable):
    """Count shared or mutable borrows of a dereferenced raw pointer or reference. Exclude pointer types and value loads."""
    tokens = [m.group() for m in _TOKEN.finditer(code) if not m.group().isspace()]
    count = 0
    for n, token in enumerate(tokens):
        if token != '&':
            continue
        k = n + 1
        is_mut = k < len(tokens) and tokens[k] == 'mut'
        if is_mut:
            k += 1
        while k < len(tokens) and tokens[k] == '(':          # A parenthesized dereference can supply a place, as in &(*p).0.
            k += 1
        if k + 1 < len(tokens) and tokens[k] == '*' and tokens[k + 1] not in ('mut', 'const'):
            count += is_mut == mutable
    return count


def entry_item(item):
    """Return a code matcher and whether the final component of an imported path may be used alone."""
    need(isinstance(item, str) and item.strip(), 'entry item must be a non-empty string')
    if item == 'deref:':
        return lambda snippet: unary_hits(snippet, '*') > 0, False
    if item == 'deref-store:':
        return lambda snippet: store_hits(snippet) > 0, False
    if item == 'deref-load:':
        return lambda snippet: load_hits(snippet) > 0, False
    if item == 'deref-ref:':
        return lambda snippet: ref_deref_hits(snippet, False) > 0, False
    if item == 'deref-ref-mut:':
        return lambda snippet: ref_deref_hits(snippet, True) > 0, False
    if item == 'index-store:':
        return lambda snippet: index_store_hits(snippet) > 0, False
    if item.startswith('place:'):
        # Read or borrow a named place directly, via an address macro or as an argument.
        name = item[len('place:'):]
        need(re.fullmatch(r'\w+', name) is not None, 'name expected after "place:"')
        return lambda snippet: place_hits(snippet, name) > 0, False
    if item.startswith('infix:'):
        op, bar, type_token = item[len('infix:'):].partition(':')
        need(not bar or (op == 'as' and re.fullmatch(r'\w+|\*', type_token)),
             'expected a type name or "*" after "infix:as:"')
        infix_hits('', op, type_token if bar else None)
        return lambda snippet: infix_hits(snippet, op, type_token if bar else None) > 0, False
    if item.startswith('index:'):
        # Index one element of the named variable. Ranges select subslices.
        # Exclude fields, paths and longer identifiers.
        name = item[len('index:'):]
        need(re.fullmatch(r'\w+', name) is not None, 'variable name expected after "index:"')
        return lambda snippet: index_hits(snippet, name) > 0, False
    if item.startswith('type:'):
        # Match a type name followed by a generic argument list or function parameter list.
        # Allow qualification. Exclude function definitions, associated calls and longer names.
        name = item[len('type:'):]
        need(re.fullmatch(r'\w+', name) is not None, 'type name expected after "type:"')
        return re.compile(r'(?<![\w.])' + re.escape(name) + r'\s*[<(]').search, False
    if item.startswith('pattern:'):
        # Match variant patterns with parentheses or braces in match arms and let bindings.
        # As with path calls, exclude definitions.
        path = item[len('pattern:'):]
        need(re.fullmatch(r'\w+(?:::\w+)*', path) is not None, 'variant path expected after "pattern:"')
        call = _calls_only(_path_pattern(path))
        brace = re.compile(r'\b' + r'\s*::\s*'.join(re.escape(p) + r'\b' for p in path.split('::')) + r'\s*\{[^{}]*\}')
        return lambda snippet: bool(call(snippet) or brace.search(snippet)), True
    if item.startswith('method:'):
        name = item[len('method:'):]
        need(re.fullmatch(r'\w+', name) is not None, 'method name expected after "method:"')
        return re.compile(r'\.\s*' + re.escape(name) + _CALL_TAIL).search, False
    if item.startswith('become:'):
        name = item[len('become:'):]
        need(re.fullmatch(r'\w+(?:::\w+)*', name) is not None, 'function path expected after "become:"')
        return re.compile(r'\bbecome\s+(?:[\w:]+::\s*)?' + re.escape(name.split('::')[-1]) + r'\b' + _CALL_TAIL).search, False
    need(re.fullmatch(r'\w+(?:::\w+)*', item) is not None,          # Interface paths consist of names separated by double colons.
         'unknown entry item %r: use an interface path, "infix:<operator>", "method:<name>", "index:<name>", "type:<name>", '
         '"pattern:<path>", "deref:", "index-store:", "place:<name>", "deref-ref:", '
         '"deref-store:", "deref-load:" or "become:<path>"' % item)
    return _calls_only(_path_pattern(item)), True


def _imports_name(code, path):
    """Check for a top-level import of the final path component, allowing module prefixes and grouped imports."""
    parts = path.split('::')
    last = parts[-1]
    chain = '::'.join(parts[:-1]) + '::' if len(parts) > 1 else ''
    for m in re.finditer(r'\buse\s+([\w\s:*{},]+);', code):
        item = re.sub(r'\s+', '', m.group(1))
        if not chain:
            continue
        head, bar, rest = item.rpartition('{')
        if bar:
            names = rest.rstrip('}').split(',') if rest.endswith('}') else []
            if head.endswith(chain) and (last in names or '*' in names):
                return True
            continue
        if item.endswith(chain + last) or item.endswith(chain + '*'):
            return True
    return False


def entry_guard(text, entry_calls, entry_helpers, entry_calls_any=None):
    """Check the core operations of top-level main. Exclude comments and mask string and character literals."""
    mains = fn_bodies(text, 'main', top_only=True)
    if len(mains) != 1:
        return dict(ok=False, reason='expected one top-level fn main with a body, found %d' % len(mains), checked=[])
    idx, code, _ = code_index(text, literal='"')

    def body_code(start, end):
        """Extract code for the half-open source interval [start, end)."""
        return code[bisect.bisect_left(idx, start):bisect.bisect_left(idx, end)]

    body = body_code(mains[0][1], mains[0][2])
    helpers = {}
    for name in entry_helpers or []:
        found = fn_bodies(text, name, top_only=False)
        if not found:
            continue
        helpers[name] = body_code(found[0][1], found[0][2])

    def hits(item):
        match, imported = entry_item(item)
        direct = bool(match(body))
        if not direct and imported:
            path = item[len('pattern:'):] if item.startswith('pattern:') else item     # Strip the pattern prefix to obtain the registered path.
            last = path.split('::')[-1]
            direct = _calls_only(_call_pattern(last))(body) and _imports_name(code, path)
        # A call to drop_in_place in main can invoke Drop::drop indirectly.
        # Count it when drop is a registered helper.
        in_place = re.search(r'\bdrop_in_place\s*\(', body) is not None
        via = [h for h, hbody in helpers.items() if match(hbody)
               and (_calls_only(_call_pattern(h))(body) or (h == 'drop' and in_place))]
        return dict(path=item, direct=direct, via_helper=via), direct or bool(via)

    checked, ok = [], True
    for item in entry_calls or []:
        info, hit = hits(item)
        ok = ok and hit
        checked.append(info)
    for group in entry_calls_any or []:
        infos = [hits(item) for item in group]
        hit = any(h for _, h in infos)
        ok = ok and hit
        checked.append(dict(any_of=[dict(path=i['path'], direct=i['direct'], via_helper=i['via_helper']) for i, _ in infos], hit=hit))
    hit_any = ok and bool(checked)
    return dict(ok=hit_any, reason='' if hit_any else 'entry no longer performs a registered core operation', checked=checked)
