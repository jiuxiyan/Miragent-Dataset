"""Miragent Miri 409 正式评测集的公开发布器（维护端使用）。

从受控目录只读契约与判定记录，按白名单投影出公开表。只读 JSON，不调用受控工具，不运行任何程序。
公开内容仅限：题号与来源摘要、UI 配置及参数、编辑范围、必须保留的接口、入口必须保留的调用、
语义检查的配置与观察标识（不含预期值、测试内容、参考源码、对照源码、日志与契约内的自由文本说明）
以及验收状态与计数。

用法（仓库根目录）：
    python3 -I -B evaluation/miri/dataset_409.py publish --controlled "$MIRI_VAULT" [--legacy "$PRIVATE_SUITE"]
"""
import collections
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
from common import COUNTS, ENTRY, LICENSES, UPSTREAM, V1, check, index, jsonlines, masked, queue, read, records, sha


def sources():
    """v1 的 409 题身份：来源路径、原始摘要、方法输入摘要与 UI 配置。"""
    cases = index(records(V1 / 'cases.jsonl'))
    selected = {r['id']: r for r in queue()}
    variants = collections.defaultdict(list)
    for v in records(V1 / 'variants.jsonl'):
        if v['id'] in selected:
            variants[v['id']].append(v)
    out = {}
    for i, row in selected.items():
        c = cases[i]
        check(c['status'] == 'semantic' and c['expected'] == 'ub', 'member ' + i)
        ui = [dict(slot=i + '.' + (v['revision'] or 'default'), revision=v['revision'] or 'default', flags=v['flags'])
              for v in variants[i]]
        out[i] = dict(id=i, case_id=c['case_id'], batch=row['batch'], input_group=row['input_group'], category=c['category'],
                      source='Miragent-Miri/upstream/' + c['source'], source_sha256=c['sha256'],
                      input_sha256=c['input_sha256'], ui=ui)
        check(sha(masked((UPSTREAM / c['source']).read_text(encoding='utf-8')).encode()) == c['input_sha256'], 'input digest ' + i)
    check(len(out) == COUNTS['tasks'] and sum(len(t['ui']) for t in out.values()) == COUNTS['ui']
          and len({t['input_group'] for t in out.values()}) == COUNTS['groups'], 'membership counts')
    return out


PRIVATE_WORDS = re.compile(r'测试|检查|守卫|继承|保持|观察|断言|评测|参考|test|keep|heldout|guard|inherited', re.I)


def visible_location(location, path):
    """接口的位置说明是会原样交给方法端的自由文本：出现描述隐藏测试或评测器的措辞即拒绝发布。"""
    check(not PRIVATE_WORDS.search(str(location or '')), 'interface location mentions private checks: %s' % path)
    return location


def projection(contract, folder, strict=True):
    """契约的公开投影。白名单之外的字段一律不发布；契约内的说明文字不发布。
    strict 为假（尚未验收的契约包，可能仍在作者手里修改）时，接口位置说明一律不发布，也不因它报错。"""
    keep = contract.get('keep') or {}
    inherited = contract.get('inherited') or {}
    reference = contract.get('reference') or {}
    return dict(
        scope=contract.get('scope', 'direct'), dual_end=contract.get('dual_end', True),
        # 语义检查（继承检查与保持项）由哪种测试框架驱动：libtest（默认）或进程内运行器 in-crate（见 tools/CHANGELOG.md）
        semantic_harness=contract.get('semantic_harness', 'libtest'),
        editable=list(contract.get('editable') or [ENTRY]),
        preserved_interface=[dict(path=p.get('path'), signature=p.get('signature'),
                                  location=visible_location(p.get('location'), p.get('path') or '') if strict else None)
                             for p in contract.get('preserved_interface') or []],
        entry=dict(calls=list(contract.get('entry_calls') or []), calls_any=[list(g) for g in contract.get('entry_calls_any') or []],
                   helpers=list(contract.get('entry_helpers') or [])),
        reference=dict(lineage=reference.get('lineage'), sha256=sha((folder / reference['file']).read_bytes())),
        inherited=[dict(profile=p['name'], flags=list(p['flags']), tests=inherited.get('test_count'))
                   for p in inherited.get('profiles') or []],
        keep=dict(profiles=list(keep.get('profiles') or []),
                  observations=[dict(id=o.get('id'), behavior_class=o.get('behavior_class')) for o in keep.get('observations') or []]),
        ui_to_checks={k: dict(inherited=list(v.get('inherited') or []), keep=list(v.get('keep') or []))
                      for k, v in (contract.get('ui_to_checks') or {}).items()},
        drills={role: [dict(kind=x.get('kind'), expected_rejection=list(x.get('expected_rejection') or []))
                       for x in (v if isinstance(v, list) else [v])]
                for role, v in (contract.get('drills') or {}).items() if role in DRILL_ROLES},
        origin=contract.get('origin'))


# 原题里的 static 项（变量声明）；只用于去注释源码，注释与字符串里的同形文本不算
STATIC_ITEM = re.compile(r'^\s*(?:pub(?:\([^)]*\))?\s+)?static\s+(?:mut\s+)?[A-Za-z_]\w*\s*:', re.M)
# 原题里有意不释放分配的写法；只用于去注释源码
LEAKING = re.compile(r'Box::leak\(|\s\.\s*leak\(|mem::forget\(|(?<![\w:])forget\(|into_raw\(|ManuallyDrop')


def method_files(published, chosen=None):
    """Return exactly the input tree, including immutable helpers and visible requirements."""
    files, inputs = {}, []
    for name, expected in LICENSES.items():          # 与 v1 相同：许可文件按 git blob 摘要钉住
        data = read(UPSTREAM / name)
        check(hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest() == expected, 'license digest ' + name)
        files[name] = data
    for src in sorted(sources().values(), key=lambda t: t['id']):
        ident = src['id']
        if chosen and ident not in chosen:
            continue
        check(ident in published, 'task not published: ' + ident)
        task = published[ident]
        raw = read(common.ROOT / src['source'])
        check(sha(raw) == src['source_sha256'], 'upstream changed ' + ident)
        text = raw.decode()
        entry, support = 'src/main.rs', bool(re.search(r'^mod utils;', text, re.M))
        if support:
            match = re.search(r'#\[path = "((?:\.\./)+)utils/mod.rs"\]', text)
            check(match is not None, ident)
            entry = 'src/' + 'nested/' * (match[1].count('../') - 1) + 'main.rs'
            for name in common.SUPPORT:
                files[ident + '/utils/' + name] = read(UPSTREAM / 'tests/utils' / name)
        check(task['editable'] == [entry], 'editable path disagrees with actual entry ' + ident)
        files[ident + '/' + entry] = masked(text).encode('utf-8')
        check(sha(files[ident + '/' + entry]) == src['input_sha256'], 'export digest ' + ident)
        # 原题带 static 状态时，隐藏检查在同一进程里多次调用 main 的结果才随上一次调用而变；原题有意不释放分配时，
        # 隐藏检查在进程结束时报泄漏。这两点都必须对方法端可见
        code = masked(text)
        static_state = STATIC_ITEM.search(code) is not None
        leak_prone = LEAKING.search(code) is not None
        files[ident + '/REQUIREMENTS.md'] = requirements_text(task, static_state, leak_prone).encode('utf-8')
        inputs.append(dict(id=ident, entry=ident + '/' + entry, editable=[entry], edition='2021',
                           sha256=src['input_sha256'],
                           constraints=sha(files[ident + '/REQUIREMENTS.md'])))
    check(inputs and (not chosen or {r['id'] for r in inputs} == set(chosen)), 'unknown or empty selection')
    files['inputs.jsonl'] = jsonlines(inputs)
    return files, inputs


def export(destination, chosen=None, published=None):
    if published is None:
        import release
        published = release.visible_tasks()
    out = Path(destination)
    target = out.resolve()
    check(not out.is_symlink() and target != common.ROOT and common.ROOT not in target.parents and not target.exists()
          and target.parent.is_dir(), 'export needs a new directory outside the checkout')
    files, inputs = method_files(published, chosen)
    target.mkdir(mode=0o700)
    for name, payload in sorted(files.items()):
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as f:
            f.write(payload)
        check(dest.read_bytes() == payload, 'export mismatch ' + name)
    return dict(cases=len(inputs), directory=str(target), files=len(files), inventory_sha256=sha(files['inputs.jsonl']))


def check_tree(root, wanted):
    root = Path(root)
    check(root.is_dir() and root.resolve() == root.absolute(), 'input root missing or redirected')
    paths = list(root.rglob('*'))
    check(all(not p.is_symlink() and (p.is_dir() or p.is_file()) for p in paths), 'redirected input')
    files = {p.relative_to(root).as_posix(): sha(read(p)) for p in paths if p.is_file()}
    check(files == wanted, 'input or read-only files missing, changed or unexpected')
    return files


def shown(item):
    """入口约束一项的方法可读写法：路径写成调用并列出同样认可的写法，运算符、类型转换、方法调用、下标表达式、类型记号、变体模式、解引用、下标写入与按名字取位置写法写成自然语言。"""
    if item == 'infix:as':
        return '类型转换 `x as T`（如 `f as u32`、`p as *const u8`；`use a::b as c` 的改名不算）'
    if item.startswith('infix:as:*'):
        return '类型转换 `x as *const T` 或 `x as *mut T`（裸指针类型；`use a::b as c` 的改名不算）'
    if item.startswith('infix:as:'):
        name = item[len('infix:as:'):]
        return '类型转换 `x as T`，T 以 `%s` 开头（如 `f as %s`；`use a::b as c` 的改名不算）' % (name, name)
    if item.startswith('infix:'):
        return '中缀运算符 `%s`（含复合赋值）' % item[len('infix:'):]
    if item.startswith('method:'):
        return '方法调用 `.%s(..)`' % item[len('method:'):]
    if item.startswith('index:'):
        name = item[len('index:'):]
        return '下标表达式 `%s[i]`（对变量 `%s` 按下标取值，如 `let x = %s[3];`、`if %s[i] == 2`；取子切片 `%s[a..b]`、赋值 `%s[i] = v` 与字段访问不算）' % ((name,) * 6)
    if item.startswith('type:'):
        name = item[len('type:'):]
        if name == 'fn':
            return '函数指针类型 `fn(..)`（`main` 里仍要写出该类型，如 `let f: fn() = ..`、`x as fn()`）'
        return '类型 `%s`（`main` 里仍要写出以它开头的类型，如类型标注 `x: %s<..>`、转换目标 `x as %s<..>`）' % (name, name, name)
    if item.startswith('pattern:'):
        path = item[len('pattern:'):]
        return '模式 `%s(..)`（在 `match`、`let` 等处仍写出该变体的模式，如 `%s(_) => ..`、`%s { .. }`；写成调用形式也算）' % (path, path, path)
    if item == 'deref:':
        return '解引用 `*p`'
    if item == 'deref-store:':
        return '经指针写入 `*p = v`（含 `*p += v` 等复合赋值）'
    if item == 'index-store:':
        return '经下标写入 `buf[i] = v`（含 `v[i] += 1` 等复合赋值）'
    if item.startswith('place:'):
        name = item[len('place:'):]
        return '以名字 `%s` 取值或取地址（如 `let x = &%s;`、`assert_eq!(%s, ..)`、`addr_of!(%s)`、作实参；只定义不使用不算）' % (name, name, name, name)
    if item == 'deref-ref:':
        return '由解引用建立共享引用 `&*p`（经裸指针 / 引用解引用出位置再取共享引用，如 `let r = &*p;`）'
    if item == 'deref-ref-mut:':
        return '由解引用建立可变引用 `&mut *p`（经裸指针 / 引用解引用出位置再取可变引用，如 `let r = &mut *p;`）'
    if item == 'deref-load:':
        return '经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）'
    if item.startswith('become:'):
        return '尾调用 `become %s(..)`（改成普通调用不算）' % item[len('become:'):]
    if '::' in item:
        return '调用 `%s`（写 `%s(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `%s(..)`）' % (
            item, item, item.rsplit('::', 1)[1])
    return '调用 `%s`（`%s(..)`、`.%s(..)`，带尖括号的限定写法亦可）' % (item, item, item)


def requirements_text(task, static_state=False, leak_prone=False):
    """方法可见的任务约束：编辑范围、必须保留的接口、入口必须保留的调用；原题带 static 状态时注明评测会多次调用 main，
    原题有意不释放分配时注明隐藏检查报泄漏。不含功能描述与任何检测细节。"""
    editable = task.get('editable') or [ENTRY]
    lines = ['# %s · 任务约束' % task['id'], '', '- 只允许修改 `%s`。' % editable[0]]
    if task.get('preserved_interface'):
        lines.append('- 必须保留以下接口（签名取自题面）：')
        for p in task['preserved_interface']:
            lines.append('  - `%s`：%s（%s）' % (p.get('path'), p.get('signature'), p.get('location') or '原题位置'))
    else:
        lines.append('- 本题没有必须保留的具名接口。')
    rule = task.get('entry') or {}
    if rule.get('calls') or rule.get('calls_any'):
        lines.append('- 修复后的 `main` 仍须完成核心操作：')
        lines += ['  - 必须：%s' % shown(c) for c in rule.get('calls') or []]
        lines += ['  - 至少其一：%s' % '、'.join(shown(x) for x in g) for g in rule.get('calls_any') or []]
        if rule.get('helpers'):
            lines.append('  - 可以经由 %s 间接完成' % '、'.join('`%s`' % h for h in rule['helpers']))
    lines += ['', '评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。',
              '修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。',
              '仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。']
    if task.get('postcondition'):
        lines.extend(['', task['postcondition']])
    if static_state:
        lines.append('评测会在同一进程内多次调用 `main`：原题的 `static` 变量在调用之间保留其值，'
                     '修复后的程序在连续调用下同样不得出现未定义行为。')
    if leak_prone:
        lines.append('修复后的程序不得留下未释放的堆分配：隐藏检查在进程结束时报泄漏，'
                     '原题里有意不释放的写法（如 `Box::leak`、`mem::forget`）需要改成不泄漏的写法。')
    lines.append('')
    return '\n'.join(lines)


def fragments_of(text):
    """私有源码的规范化片段：按语句切分并去掉全部空白，保留长度足够的片段。"""
    out = set()
    for part in text.replace('{', ';').replace('}', ';').split(';'):
        norm = ''.join(part.split())
        if len(norm) >= 24:
            out.add(norm)
    return out
