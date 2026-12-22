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

# 进程内测试运行器：契约 `semantic_harness` 为 "in-crate" 的题用它代替 libtest 运行继承检查与保持项。
# libtest 在个别 Miri 参数下自身会被报告 UB（nightly-2026-03-02 上带 -Zmiri-recursive-validation 时：输出捕获用的
# 互斥量在析构时、测试线程的启动钩子里有未初始化内存），与候选代码无关，这些题的语义检查无法经 libtest 运行。
# 运行器经 -Zcrate-attr=feature(custom_test_frameworks,test) 与 -Zcrate-attr=test_runner(__miragent_harness::run) 启用，
# 行为与 libtest 的 --test-threads=1 --nocapture 一致：按测试名排序逐个运行，每个测试在 catch_unwind 里执行，
# 输出格式相同（"test <名字> ... " 换行 ok / FAILED，末尾一行汇总），有失败时退出码 101。不启动线程、不捕获输出。
# 只在契约选用时拼进源码；其余题的组装与参数不变。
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
    """Miri 解释器报告的诊断（UB、不支持的操作、泄漏、异常终止、死锁）。消息不含 `error: ` 前缀。"""
    return message.startswith(tuple(k for k, _ in MIRI_KINDS) + (
        'Interpretation was interrupted', 'Error: the evaluated program'))


def memory_available():
    stat = subprocess.check_output(['vm_stat']).decode()
    pages = {k.strip(): int(v) for k, v in re.findall(r'([^:\n]+):\s+(\d+)\.', stat)}
    total = int(subprocess.check_output(['sysctl', '-n', 'hw.memsize'])) // 16384
    return (pages['Pages free'] + pages['Pages inactive'] + pages['Pages speculative']) / total


def guard(limit=300):
    """启动前确认可用内存；持续过低超过时限则返回 False，由调用方记为环境未决。"""
    start = time.monotonic()
    while memory_available() < 0.10:
        if time.monotonic() - start > limit:
            return False
        time.sleep(2)

    return True

def parse_output(out, err):
    """解析 Miri 输出：JSON 诊断（编译错误与解释器报告都是 JSON）、文本诊断、libtest 结果与观察日志。"""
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
    # 汇总行位于 failures 段之后，始终读取；观察与测试状态在 failures 段开始后不再采集，
    # 因为那一段是失败测试输出的重放。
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
            line = m.group(2)       # --nocapture 下测试输出可以紧跟在状态位置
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
        rejects = REJECT_LINE.findall(text_err)     # 断言的 panic 信息默认写到 stderr
    panics = [[m.group(1), int(m.group(2)), int(m.group(3))] for m in PANIC_AT.finditer(text_err)]
    if not panics:
        panics = [[m.group(1), int(m.group(2)), int(m.group(3))] for m in PANIC_AT.finditer(text_out)]
    return dict(diagnostics=diagnostics, miri=miri, first_span=first_span,
                tests=tests, test_order=order, summary=summary, observations=observations, rejects=rejects, panics=panics)


def classify(parsed, code, timed_out):
    """单次运行的终止类别。Miri 诊断优先于编译错误，两者都不等于测试失败；超时单列。"""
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
    """crate 根上声明的 unstable 特性。只看代码，不看注释与字符串。"""
    _, code, _ = code_index(text)
    return sorted({name.strip() for group in FEATURE.findall(code) for name in group.split(',') if name.strip()})


def semantic_args(task, flags, rel, *, test_mode, crate_attrs=(), harness='libtest'):
    """语义运行的编译参数。crate_attrs 是为隐藏测试补上的特性声明：原件声明过而候选没有声明的
    unstable 特性。它只影响测试能否编译，不改变任何判据；目标运行使用官方参数，不做补充。
    harness 为 "in-crate" 时启用进程内测试运行器代替 libtest（见 INCRATE_RUNNER），没有传给 libtest 的运行参数。"""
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



# ---------------------------------------------------------------- Rust 源码扫描（括号、字符串、注释）

_CHAR = re.compile(r"'(?:[^'\\]|\\.|\\u\{[0-9a-fA-F]+\}|\\x[0-9a-fA-F]{2})'")
_RAW = re.compile(r'b?r(#*)"')


def code_index(text, literal=None):
    """返回 (原下标表, 仅代码字符, 各字符所在括号深度)。注释与字面量内容不参与。
    literal 给出时，每个字符串或字符字面量在结果里留一个该字符作占位符（入口守卫用它区分值与运算符）。"""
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
            i += 1                  # 生命周期或循环标签，不是字面量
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
    """返回名为 name 的函数体在原文中的 (名称下标, 体首下标, 体尾下标) 列表。签名里的数组类型 `[T; N]` 含分号，方括号内的分号不算声明结束。"""
    idx, code, deps = code_index(text)
    out = []
    for m in re.finditer(r'\bfn\s+' + re.escape(name) + r'\b', code):
        if top_only and deps[m.start()] != 0:
            continue
        j, depth = m.end(), 0
        while j < len(code):            # 签名里的数组类型 `[T; N]` 含分号：方括号内的分号不是声明的结束
            if code[j] == '[':
                depth += 1
            elif code[j] == ']':
                depth = max(depth - 1, 0)
            elif depth == 0 and code[j] in '{;':
                break
            j += 1
        if j >= len(code) or code[j] != '{':
            continue                    # 无函数体的声明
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


# ---------------------------------------------------------------- 入口守卫

# 泛型实参：不含括号，或含一层括号（`transmute::<Human, ()>`、`MaybeUninit::<(u8, u16)>`、`::<fn()>`）；更深的嵌套不认。
_GENERIC = r'[^()]*(?:\([^()]*\)[^()]*)*'
_CALL_TAIL = r'\s*!?\s*(?:::\s*<' + _GENERIC + r'>)?\s*\('          # 函数调用 f(..) 与宏调用 f!(..) 都算
INFIX_OPS = ('+', '-', '*', '/', '%', '&', '|', '^', '<<', '>>', '==', '!=', '<', '>', '<=', '>=', '&&', '||', '..', 'as')
COMPOUND = {'+', '-', '*', '/', '%', '&', '|', '^', '<<', '>>'}          # 有复合赋值形式的运算符
# `as` 是类型转换：只认转换表达式，`use a::b as c;` 的导入改名与 `<S as T>::f(..)` 的限定路径不算（见 _is_cast）
_TOKENS = sorted(('<<=', '>>=', '&&=', '||=', '..=', '->', '=>', '..', '<<', '>>', '<=', '>=', '==', '!=', '&&', '||',
                  '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^='), key=len, reverse=True)
_TOKEN = re.compile(r'\s+|[\w"]+|' + '|'.join(re.escape(t) for t in _TOKENS) + r'|.', re.S)
# 其后出现的运算符只能是一元形式或语法符号的关键字
_NOT_VALUE_END = frozenset('as break const continue else for if in let loop match move mut ref return unsafe while '
                           'where dyn impl fn static box become yield'.split())
# 不能作为表达式起始的关键字
_NOT_VALUE_START = _NOT_VALUE_END - {'unsafe', 'move', 'box', 'become', 'yield'}   # const、mut 留在集合里：`*const T` 不是解引用
_VALUE_SIGNS = ('(', '*', '&', '-', '!', '"')


def _call_pattern(segment):
    return re.compile(r'\b' + re.escape(segment) + _CALL_TAIL)


_FN_HEAD = re.compile(r'\bfn\s+$')


def _calls_only(pattern):
    """路径写法的匹配函数：函数定义（`fn f(..)`、`const fn f(..)`、`unsafe fn f(..)`）本身不算调用。

    main 或入口辅助函数体里的嵌套函数定义与登记路径同名时，原先会被当成一次调用。"""
    def search(snippet):
        return any(_FN_HEAD.search(snippet[:m.start()]) is None for m in pattern.finditer(snippet))

    return search


def _path_pattern(path):
    """接口路径 `a::b::c` 的调用写法：完整路径（前面的段后可带泛型实参，如 `Vec::<u8>::new`、`HashMap<K, V>::get`），
    以及限定路径 `<a::b>::c(..)`、`<S as a::b>::c(..)`、`<a::b::c>(..)`。"""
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
    """第 n 个记号是否是值的结尾：非关键字的名称、数字、`)`、`]` 或字面量。"""
    if n < 0:
        return False
    prev = tokens[n][0]
    return prev in (')', ']', '"') or (_is_name(prev) and prev not in _NOT_VALUE_END)


def infix_hits(code, op, type_token=None):
    """仅代码片段里中缀运算符表达式的出现次数。片段须由 code_index(text, literal='"') 产生：字面量留作 `"`。

    运算符的前一个记号须是值的结尾，后一个记号须是值的起始；因此一元负号、借用 `&`、解引用 `*`、
    闭包参数的开头竖线、`->` 与 `=>` 都不算。复合赋值 `-=` 归入 `-`。闭包参数的结尾竖线
    （如 `|x: i32| x`）由与之配对的开头竖线识别。
    `<`、`>`、`>>` 与泛型写法只靠记号分不开，另要求两侧有空白，或前一个记号是 `)`/`]`，或后一个记号是数字。
    `as` 可用 type_token 限定目标类型的第一个记号（如 `u128`、`*`、`dyn`、`_`）：原题的操作数表达式自带别的转换时
    （如 `u128::MAX as f64`），只认转换到该类型的写法，删去核心转换、只保留操作数的候选就不会命中。"""
    need(op in INFIX_OPS, 'unknown infix operator %r' % op)
    need(type_token is None or op == 'as', 'a type token can only qualify "as"')
    tokens = [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(code) if not m.group().isspace()]
    closing_bar = set()
    for n, (token, _, _) in enumerate(tokens):
        if token == '|':
            # 开头竖线：前面不是值的结尾。它之后最近的一根竖线是结尾竖线。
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
        spaced = start > prev_end and following_start > end          # 运算符两侧都有空白
        if op in ('<', '>', '>>') and not (spaced or prev in (')', ']') or _number(following)):
            continue
        if op == 'as' and not _is_cast(tokens, n):
            continue                                   # 左操作数可以是块或 if-else 表达式（以 `}` 结尾）
        if type_token is not None and following != type_token:
            continue
        count += 1
    return count


def _is_cast(tokens, n):
    """`as` 记号是否是类型转换表达式。同一语句里出现过 use 或 crate 的是导入改名（`use a::b as c;`），
    左操作数前面紧挨着 `<` 的是限定路径（`<S as T>::f(..)`），都不算转换。
    字符字面量作左操作数的转换（`'0' as u32`）记号化后不是值的结尾，不计。"""
    k = n - 1
    while k >= 0 and tokens[k][0] not in (';', '{', '}'):
        if tokens[k][0] in ('use', 'crate'):
            return False
        k -= 1
    return not (n >= 2 and tokens[n - 2][0] in ('<', '<<'))

def unary_hits(code, op):
    """仅代码片段里一元运算符表达式的出现次数（目前只开放解引用 `*`）：前一个记号不是值的结尾，后一个记号是值的起始。
    因此指针类型 `*const T`、`*mut T` 不算，乘法 `a * b` 也不算。"""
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
    """仅代码片段里"经解引用写入"的表达式次数：解引用表达式之后是赋值号（含复合赋值），如 `*p = v`、`**p += 1`、
    `*p.field = v`、`*std::ptr::addr_of_mut!(x) = v`。读取 `*p`、比较 `*p == v`、指针类型与乘法都不算。"""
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
    """仅代码片段里"经解引用读取值"的表达式次数：解引用表达式用作值，如 `let v = *p;`、`f(*p)`、`*p == v`、`(*p) + 1`。
    不算：经解引用写入 `*p = v`（含复合赋值，归 deref-store:）、取位置 `&*p`/`&mut *p`/`addr_of!(*p)`、
    对解引用结果调用方法 `(*p).m(..)`、`**p` 的内层（外层才是读取），以及指针类型与乘法。"""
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
            continue                                   # `**p`：外层解引用才是读取
        if _place_borrow(tokens, n - 1):
            continue                                   # `&*p`、`&mut *p`：借用所指位置，不读取值
        end = _skip_operand(tokens, n)
        if end is None:
            continue
        following = tokens[end][0] if end < len(tokens) else ''      # 片段末尾的尾表达式：后面没有记号，按用作值处理
        if following in _ASSIGN:
            continue                                   # 写入，归 deref-store:
        if prev == '(' and following == ')' and _place_use(tokens, n - 2, end + 1):
            continue                                   # 括号里只有这一个解引用表达式：按括号外的用法判断
        count += 1
    return count


def _place_borrow(tokens, k):
    """第 k 个记号是否一元借用 `&`/`&mut`。"""
    if k < 0:
        return False
    if tokens[k][0] == '&' and not _value_end(tokens, k - 1):
        return True
    return tokens[k][0] == 'mut' and k > 0 and tokens[k - 1][0] == '&' and not _value_end(tokens, k - 2)


def _place_use(tokens, open_n, after):
    """括号 `(..)` 里的解引用表达式是否只用来取位置：括号前是借用或宏调用（`&(*p)`、`addr_of!(*p)`），
    或括号后是赋值号与方法调用（`(*p) = v`、`(*p).m(..)`）。open_n 是左括号的位置，after 是右括号后一个位置。"""
    before = tokens[open_n][0] if open_n >= 0 else None
    if before == '!':
        # 只有取地址宏按位置使用解引用；其他宏的实参都是读取值（dbg!(*p)、assert!(*p)），2026-12-21 M-065 作者报告
        return open_n >= 1 and tokens[open_n - 1][0] in ('addr_of', 'addr_of_mut')
    if before is not None and _place_borrow(tokens, open_n):
        return True
    return after >= len(tokens) or tokens[after][0] in _ASSIGN or tokens[after][0] == '.'


def _skip_group(tokens, k):
    """跳过从第 k 个记号开始的括号组 `(…)` 或 `[…]`，返回组后一个位置；不是括号组时返回 None。"""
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
    """跳过从第 k 个记号开始的泛型实参组 `<…>`（`>>` 记作两个），返回组后一个位置；不是时返回 None。"""
    if k >= len(tokens) or tokens[k][0] not in ('<', '<<'):
        return None
    depth = 2 if tokens[k][0] == '<<' else 1
    k += 1
    while k < len(tokens) and depth > 0:
        depth += {'<<': 2, '<': 1, '>>': -2, '>': -1}.get(tokens[k][0], 0)
        k += 1
    return k if depth == 0 else None


def _skip_operand(tokens, k):
    """跳过从第 k 个记号开始的前缀表达式（`&`、`&mut`、`*`、`-`、`!` 加一个初等项）及其后缀，返回其后一个位置。"""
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
            # 路径 `::名称` 或turbofish `::<T>`（记号化后 `::` 是两个冒号）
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
    """仅代码片段里"经下标写入"的表达式次数：下标表达式的右方括号之后是赋值号（含复合赋值），如 `buf[4] = 42`、
    `rmut[3] += 1`、`(*p)[0] = 1`、`transmute::<..>(x)[4] = 42`。解构模式（`let [a, b] = xs;`、`for [a, b] in ..`、函数参数）
    与数组类型的初始化（`static X: [u8; 4] = ..`）不算：同一条语句里方括号之前出现过 let / for / fn / static / const 的是模式或类型，不是位置。"""
    tokens = [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(code) if not m.group().isspace()]
    count = 0
    for n, (token, _, _) in enumerate(tokens):
        if token != ']' or n + 1 >= len(tokens):
            continue
        following = tokens[n + 1][0]
        if not (following == '=' or (following.endswith('=') and following[:-1] in COMPOUND)):
            continue
        # 向前找到本语句开头；跳过方括号内部的记号（数组类型 `[u8; 4]` 里的分号不是语句结束）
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
_TYPE_BODY = ('struct', 'enum', 'union', 'use')          # 这几种花括号体里出现的是类型定义或导入列表
_BRACE_LEAD_STOP = _TYPE_BODY + ('impl', 'trait', 'mod', 'fn', 'let', 'match', 'if', 'else', 'unsafe', 'loop', 'while', '=')


def place_hits(code, name):
    """仅代码片段里"以名字 name 取位置"的次数：name 作为位置表达式出现——取值 `X`、取地址 `&X` / `&mut X`、
    `addr_of!(X)`、作实参、结构体字面量的字段值等。定义处（`static X`、`let X`、`fn X`、字段与变体定义）、字段访问 `s.X`、
    路径 `m::X`、类型位置（`x: X`、参数、`x as X`、泛型实参 `Vec<X>`、返回类型 `-> X`）与 use 引入的名称都不算。"""
    tokens = [m.group() for m in _TOKEN.finditer(code) if not m.group().isspace()]
    count, opened = 0, []
    for n, token in enumerate(tokens):
        if token in '([{':
            lead = False
            if token == '{':
                # 向前看这段花括号体由什么领起：struct / enum / union / use 的体是类型定义或导入列表，其中的名称不是位置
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
        if following == ':':               # 字段名（`S { X: 1 }`）或类型标注
            continue
        if prev == ':':
            # `a: X`：花括号体（非类型定义）里后面是 `,` 或 `}` 的是结构体字面量 / 变体表达式的字段值，算；
            # `let x: X`（后面是 `=`）、参数与 where 约束（括号里）是类型，不算
            if not opened or opened[-1][0] != '{' or opened[-1][1] or following not in (',', '}'):
                continue
            count += 1
            continue
        if prev in _PLACE_NOT_USE or (prev == 'mut' and before in ('static', 'let', 'ref')):
            continue
        count += 1
    return count


def index_hits(code, name):
    """仅代码片段里"对 name 按下标取一个元素"的次数：`name[..]` 的方括号里不是范围、右方括号之后也不是赋值号（`v[3]`、`v[i]`、
    `v[i] == 2`、`&v[0]` 算；`v[0..4]`、`v[..n]`、`v[0..=4]` 是取子切片，`v[0] = 1`、`v[i] += 1` 是经下标写入，都不算）。
    字段访问 `.name[..]`、路径 `m::name[..]` 与更长的标识符不算。"""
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
        # 右方括号之后是赋值号的是经下标写入（`v[i] = x`、`v[i] += 1`），由 index-store: 登记，这里不计
        following = tokens[close + 1] if close is not None and close + 1 < len(tokens) else ''
        count += not (following == '=' or (following.endswith('=') and following[:-1] in COMPOUND))
    return count


def ref_deref_hits(code, mutable):
    """仅代码片段里"由解引用建立引用"的次数：`&` 或 `&mut` 之后紧跟一元 `*`（`&*p`、`&mut *p`、`&**p`、`&(*p).f`），即经裸指针 /
    引用解引用出位置再建立引用（一次重标签：共享引用按读取访问计，可变引用按写入访问计）。`addr_of!(*p)`、类型写法
    （`&mut *mut T`、`&*const T`）与取值 `*p` 都不算；mutable 为 True 时只认 `&mut *`，否则只认 `&*`。"""
    tokens = [m.group() for m in _TOKEN.finditer(code) if not m.group().isspace()]
    count = 0
    for n, token in enumerate(tokens):
        if token != '&':
            continue
        k = n + 1
        is_mut = k < len(tokens) and tokens[k] == 'mut'
        if is_mut:
            k += 1
        while k < len(tokens) and tokens[k] == '(':          # 括号起来的解引用位置：`&(*p).0`
            k += 1
        if k + 1 < len(tokens) and tokens[k] == '*' and tokens[k + 1] not in ('mut', 'const'):
            count += is_mut == mutable
    return count


def entry_item(item):
    """入口约束的一种写法，返回 (匹配函数, 是否允许经 use 引入的末段名称)。

    写法：接口路径 `safe::f`（完整路径、限定路径 `<..>::f(..)`、经 use 引入的末段名称；函数调用与宏调用 `f!(..)` 都算）；
    `infix:<运算符>`（中缀运算符表达式）；`infix:as:<类型记号>`（只认目标类型以该记号开头的转换，如 `infix:as:u128`、`infix:as:*`）；
    `method:<名称>`（`.name(..)` 方法调用）；`index:<变量名>`（下标表达式 `name[..]` 取一个元素，范围下标与字段访问 `.name[..]` 不算）；
    `type:<类型记号>`（以该记号开头的类型写法：记号后紧跟 `<` 或 `(`，如 `MaybeUninit<..>`、函数指针类型 `fn(..)`）；
    `pattern:<变体路径>`（`match` / `let` 等处写出该变体的模式：路径后紧跟括号或花括号，如 `E::V1(_) => ..`、`E::V1 { .. }`）；
    `deref:`（解引用 `*p`）；
    `deref-store:`（经解引用写入 `*p = v`）；`deref-load:`（经解引用读取值 `*p`，不含写入与取位置）；
    `index-store:`（经下标写入 `buf[i] = v`，含复合赋值）；`place:<名字>`（以该名字取位置：`X`、`&X`、`addr_of!(X)`）；
    `deref-ref:`（由解引用建立共享引用 `&*p`）；`deref-ref-mut:`（由解引用建立可变引用 `&mut *p`）。
    函数定义（`fn f(..)`）本身不算调用；`become:<函数路径>`（尾调用 `become g(..)`、`become m::g(..)`；改成普通调用不算）。
    匹配函数接受一段"仅代码"片段。"""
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
        # 位置表达式 `X`：以该名字取值或取地址（`X`、`&X`、`&mut X`、`addr_of!(X)`、作实参等），见 place_hits。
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
        # 下标表达式 `name[..]`：变量名后紧跟方括号（可带空白），方括号里不是范围（`v[0..4]`、`v[..n]` 是取子切片，不算取一个元素）。
        # 字段访问 `.name[..]`、路径 `m::name[..]` 与更长的标识符不算。
        name = item[len('index:'):]
        need(re.fullmatch(r'\w+', name) is not None, 'variable name expected after "index:"')
        return lambda snippet: index_hits(snippet, name) > 0, False
    if item.startswith('type:'):
        # 类型记号 `name`：记号后紧跟 `<` 或 `(`（可带空白），即以该记号开头的类型写法（`MaybeUninit<..>`、函数指针类型 `fn(..)`，
        # 含路径限定 `m::MaybeUninit<..>`）。函数定义 `fn name(..)`、路径调用 `name::f(..)`、更长的标识符不算。
        name = item[len('type:'):]
        need(re.fullmatch(r'\w+', name) is not None, 'type name expected after "type:"')
        return re.compile(r'(?<![\w.])' + re.escape(name) + r'\s*[<(]').search, False
    if item.startswith('pattern:'):
        # 模式写法 `E::V1`：变体 / 构造的路径后紧跟括号或花括号（`E::V1(_) => ..`、`E::V1 { .. } => ..`、`if let E::V1(x) = ..`），
        # 即 match、let 等处写出该模式的文本形状。匹配范围与接口路径写法相同（函数定义不算），区别只在公开约束里说"模式"而不是"调用"。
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
    need(re.fullmatch(r'\w+(?:::\w+)*', item) is not None,          # 接口路径：由 :: 分隔的名称
         'unknown entry item %r: use an interface path, "infix:<operator>", "method:<name>", "index:<name>", "type:<name>", '
         '"pattern:<path>", "deref:", "index-store:", "place:<name>", "deref-ref:", '
         '"deref-store:", "deref-load:" or "become:<path>"' % item)
    return _calls_only(_path_pattern(item)), True


def _imports_name(code, path):
    """顶层是否存在把 path 的末段引入当前作用域的 use 项。use 的路径只需以 path 的前面各段结尾：
    `use std::sync::atomic::AtomicI64::load;` 与 `use AtomicI64::{load, store};` 都算引入了 `AtomicI64::load`。"""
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
    """候选的顶层 main 是否仍调用登记的核心接口。

    entry_calls 中每一项都必须被命中；entry_calls_any 中每组备选至少命中一项。每项的写法见 entry_item。
    调用可以出现在 main 的函数体里，或经登记的本地函数间接完成（辅助函数名为 drop 时，main 里的 drop_in_place(..) 也算对它的调用）。
    候选里不存在的登记本地函数（被删除或改名）不参与匹配，也不报错：该候选只能靠 main 里的直接调用命中，
    否则按入口违例拒绝；登记的本地函数必须在参考实现里有定义，由契约核对保证。
    匹配只看代码：注释里的同形文本不算；字符串与字符字面量留作占位符，不参与匹配。"""
    mains = fn_bodies(text, 'main', top_only=True)
    if len(mains) != 1:
        return dict(ok=False, reason='expected one top-level fn main with a body, found %d' % len(mains), checked=[])
    idx, code, _ = code_index(text, literal='"')

    def body_code(start, end):
        """原文区间 [start, end) 对应的仅代码片段。"""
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
            path = item[len('pattern:'):] if item.startswith('pattern:') else item     # 模式写法登记的是去掉前缀后的路径
            last = path.split('::')[-1]
            direct = _calls_only(_call_pattern(last))(body) and _imports_name(code, path)
        # 析构函数 Drop::drop 由 main 里的 drop_in_place(..)（含路径写法）触发时没有对 drop 的直接调用：登记的辅助函数名为 drop 时，
        # main 出现 drop_in_place(..) 也算调用了它。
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
