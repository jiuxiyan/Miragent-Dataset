"""Offline source visibility triage. Reads only old releases and public metadata.

Only counts, neutral file ordinals and digests are exported. Never expand macros,
open an external reference, execute a test, edit a source or authorize release.
"""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
E = HERE.parents[2]
P4 = E / 'execution/p4'
EXPECTED = {'A-'+k for k in '005 007 008 019 020 029 036 042 062 065 068 073 074 076 084 117 118'.split()}
SKIP = {'tests','test','examples','benches','fixtures'}
URL = re.compile(r"""https?://[^\s<>"'\]\x60)]+""",re.I)
TEST = re.compile(r'#\s*\[\s*test\s*\]')
GATE = re.compile(r'#\s*\[\s*cfg\s*\(\s*test\s*\)\s*\]')
TEST_MODULE = re.compile(GATE.pattern+r'(?:\s*#\s*\[[^\[\]]+\])*\s*(?:pub\s+)?mod\s+\w+\s*\{')
INCLUDE = re.compile(r'\binclude(_str|_bytes)?\s*!')
STRONG_ROUTE = re.compile(r'/(?:pull|issues?|commit|commits|compare|advisories|discussions)/',re.I)
ADVISORY = re.compile(r'(?i)\b(?:RUSTSEC-\d{4}|CVE-\d{4}|GHSA-[\w-]+|MRG-CRATES-|[ABC]-\d{3}\b|B\d{8}-\d{3}\b)')
FIX = re.compile(r'(?i)\b(?:fix(?:es|ed|ing)?|patch(?:ed|es)?|repair(?:ed)?)\b')
CONCERN = re.compile(r'(?i)\b(?:unsound(?:ness)?|soundness|vulnerabilit\w*|regression|advisory)\b')
FENCE = re.compile(r'^\s*//[/!]\s*(?:\x60{3}|~{3})',re.M)

def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(b):
    return sha256(b).hexdigest()


def index(rows):
    seq = list(rows)
    data = {r['a_id']:r for r in seq}
    require(len(data)==len(seq),'duplicate identity')
    return data


def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return index(csv.DictReader(f))


def old_files(case, screen):
    prefix = case['crate']+'-'+case['version']
    aid = case['a_id']
    archive = Path('cases')/aid/'source'/(prefix+'.crate')
    require(archive.as_posix() == case['source_archive'], 'unexpected package mapping')
    blob = (E.parent/'Miragent-A120'/archive).read_bytes()
    require(digest(blob)==case['source_sha256'], 'old archive digest mismatch')
    files = {}
    with tarfile.open(fileobj=io.BytesIO(blob),mode='r:gz') as z:
        for entry in z:
            top, sep, rel = entry.name.partition('/')
            path = PurePosixPath(rel)
            if not (sep and rel.startswith('src/') and rel.endswith('.rs')):
                continue
            require(top==prefix and path.as_posix()==rel and '..' not in path.parts and
                    '\\' not in rel and entry.isfile() and rel not in files, 'invalid source member')
            if any(k.lower() in SKIP for k in path.parts):
                continue
            files[rel]=z.extractfile(entry).read()
    require(len(files)==int(screen['files']) and files,'source count drift')
    fingerprint=digest(json.dumps({n:digest(b) for n,b in files.items()},sort_keys=True).encode())
    require(fingerprint==screen['source_list_sha256'],'P4 file set drift')
    return sorted(files.items())


def url_kind(url):
    p=urlsplit(url)
    host=(p.hostname or '').lower()
    path=p.path.lower()
    if host in {'www.apache.org','apache.org','opensource.org','www.opensource.org'} and '/license' in path:
        return 'license_links'
    if host in {'rustsec.org','www.rustsec.org'} or STRONG_ROUTE.search(path) or ADVISORY.search(url):
        return 'focused_links'
    if host in {'docs.rs','doc.rust-lang.org','crates.io','www.rust-lang.org'}:
        return 'documentation_links'
    if host=='github.com' and len(path.strip('/').split('/'))<=2:
        return 'project_links'
    return 'other_links'


def mask(text):
    """Mask comments, normal/raw strings and character literals, preserving offsets.

    This is a conservative lexical aid for locating plain test modules only.
    Unrecognized attribute or macro contexts remain subject to manual review.
    """
    chars=list(text)
    i=0
    def erase(a,b):
        for j in range(a,b):
            if chars[j]!='\n':
                chars[j]=' '
    while i<len(text):
        start=i
        if text.startswith('//',i):
            i=text.find('\n',i)
            if i<0:
                i=len(text)
        elif text.startswith('/*',i):
            i+=2
            level=1
            while i<len(text) and level:
                if text.startswith('/*',i):
                    level+=1
                    i+=2
                elif text.startswith('*/',i):
                    level-=1
                    i+=2
                else:
                    i+=1
        elif text[i]=='r' and (m:=re.match(r'r(#*)"',text[i:i+260])):
            end='"'+m.group(1)
            j=text.find(end,i+len(m.group()))
            i=len(text) if j<0 else j+len(end)
        elif text[i]=='"':
            i+=1
            while i<len(text):
                if text[i]=='"':
                    i+=1
                    break
                i+=2 if text[i]=='\\' else 1
            i=min(i,len(text))
        elif text[i]=="'" and (m:=re.match(r"'(?:[^'\\\n]|\\.)'",text[i:i+4])):
            i+=len(m.group())
        else:
            i+=1
            continue
        erase(start,i)
    return ''.join(chars)


def module_spans(code):
    intervals=[]
    for m in TEST_MODULE.finditer(code):
        depth=1
        for k in range(m.end(),len(code)):
            depth += (code[k]=='{')-(code[k]=='}')
            if not depth:
                intervals.append((m.start(),k+1))
                break
    return intervals


def literal(text, value):
    return bool(value and re.search(r'(?<![\d.])'+re.escape(value)+r'(?![\d.])',text))


def screen_file(case, serial, name, blob):
    text=blob.decode('utf-8-sig')
    code=mask(text)
    urls=URL.findall(text)
    links=Counter(map(url_kind,urls))
    spans=module_spans(code)
    tests=list(TEST.finditer(code))
    not_scoped=sum(not any(lo<=m.start()<hi for lo,hi in spans) for m in tests)
    fences=len(FENCE.findall(text))
    includes=list(INCLUDE.finditer(code))
    external=sum(1 for m in includes if m.group(1))
    sensitive=sum(bool(FIX.search(line) and CONCERN.search(line)) for line in text.splitlines())
    marker=bool(ADVISORY.search(name+'\n'+text) or literal(text,case['reference_endpoint'])
                or any(h[:7] in text for h in case['fix_commits'] if h))
    if case['a_id']=='A-074':
        require(len(urls)==links['license_links']==1 and
                all(line.strip().startswith('//') for line in text.splitlines() if URL.search(line)),
                'license context changed')
    if case['a_id']=='A-062' and serial==6:
        require(len(urls)==links['documentation_links']==2 and
                sum(literal(u,case['version']) for u in urls)==1 and
                re.search(r'#\s*\[\s*cfg\s*\(\s*all\s*\(\s*doctest\b[^\]]+\]\s*#\s*\[\s*doc\s*=\s*include_str!',code),
                'documentation context changed')
    normal_links=links['documentation_links']+links['project_links']
    guard_count=len(GATE.findall(code))
    flags=[]
    if marker or sensitive or links['focused_links']:
        flags.append('review_hint')
    if len(includes)>external:
        flags.append('resolve_source_inclusion')
    if external:
        flags.append('isolate_external_text')
    if tests or guard_count:
        flags.append('separate_test_items')
    if fences:
        flags.append('review_doc_examples')
    if links['other_links']:
        flags.append('review_other_links')
    if normal_links:
        flags.append('review_doc_references')
    if links['license_links']:
        flags.append('preserve_license')
    if not flags:
        flags.append('manual_context_review')
    line=lambda pos:text.count('\n',0,pos)+1
    ranges='|'.join(f'{line(a)}-{line(b)}' for a,b in spans)
    tier=('hint' if 'review_hint' in flags else 'dependency' if includes
          else 'test_or_example' if tests or guard_count or fences
          else 'link' if urls else 'context')
    return dict(a_id=case['a_id'],file_id=f'F{serial:02}',sha256=digest(blob),tier=tier,
                focused_links=links['focused_links'],license_links=links['license_links'],
                documentation_links=links['documentation_links'],project_links=links['project_links'],
                other_links=links['other_links'],old_version_in_url=sum(literal(u,case['version']) for u in urls),
                identifier_or_endpoint=int(marker),review_comment_lines=sensitive,
                code_inclusions=len(includes)-external,text_inclusions=external,
                test_attrs=len(tests),test_cfg=guard_count,test_module_lines=ranges,
                test_attrs_outside_detected_modules=not_scoped,doc_fence_markers=fences,
                action='|'.join(flags),release='held_for_review')

# Review suggestions only. The stored source and its legal notices stay intact.
SUGGESTIONS={
    'A-062':'保留业务实现和 API 契约。单独审阅测试模块及文档示例，隔离外引文档，核对含旧版本的文档属性。',
    'A-074':'保留许可声明及其普通许可证链接。人工核对上下文及最终导出边界，不因该命中删去声明。',
    'A-008':'优先复核带修复语义的注释。保留契约信息，将可能泄露答案的措辞与文档样例分开审核。',
    'A-042':'单独审核指向具体变更或讨论的引用，区分第三方背景与本题提示。对未归入测试模块的测试属性逐项核实。',
    'A-029':'先核查生成源依赖及其启用条件，再审测试与文档。不能简单删掉包含指令。',
    'A-068':'查明外引文档的编译条件并隔离其内容。核对测试模块边界和合法契约。',
}


def case_result(c, screen, items):
    def total(key):
        return sum(x[key] for x in items)
    aid=c['a_id']
    tier=next(k for k in ('hint','dependency','test_or_example','link','context')
              if any(x['tier']==k for x in items))
    facts=[]
    for key,title in (('focused_links','具体变更或讨论链接'),('identifier_or_endpoint','标识或端点命中文件'),
                      ('review_comment_lines','修复语义待审行'),('license_links','许可链接'),
                      ('documentation_links','文档或注册表链接'),('project_links','项目主页链接'),
                      ('other_links','其他外链'),('old_version_in_url','含旧版本的链接'),
                      ('code_inclusions','代码包含指令'),('text_inclusions','外部文本包含指令'),
                      ('test_attrs','测试属性'),('test_cfg','测试条件'),('doc_fence_markers','文档围栏标记')):
        if total(key):
            facts.append(f'{title} {total(key)} 处')
    notes=[]
    if total('test_cfg') or total('test_attrs'):
        notes.append('仅将确认属于测试的项隔离，保留生产代码')
    if total('test_attrs_outside_detected_modules'):
        notes.append('单列未归入已定位模块的测试项')
    if total('doc_fence_markers'):
        notes.append('复核文档示例措辞及与控制材料的重合')
    if total('other_links') or total('project_links') or total('documentation_links'):
        notes.append('按上下文核对外链与身份信息')
    action=SUGGESTIONS.get(aid,'，'.join(notes)+'。' if notes else '抽查上下文和包边界，保留独立复核。')
    return dict(a_id=aid,priority=tier,files=len(items),finding='，'.join(facts)+'。' if facts else
                '未命中本轮规则，不代表已完成脱敏。',next_step=action,
                hint_files=sum(x['tier']=='hint' for x in items),
                inclusion_files=sum(bool(x['code_inclusions'] or x['text_inclusions']) for x in items),
                inline_files=sum(bool(x['test_attrs'] or x['test_cfg']) for x in items),
                unscoped_test_attrs=total('test_attrs_outside_detected_modules'),
                source_list_sha256=screen['source_list_sha256'],release='held_for_review')


def as_csv(data):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(data[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(data)
    return buf.getvalue().encode('utf-8-sig')


def audit():
    selection=read(P4/'dispositions.csv')
    checks=read(P4/'input-audit.csv')
    cases=index(map(json.loads,(E/'data/cases.jsonl').read_text(encoding='utf8').splitlines()))
    require({k for k,v in selection.items() if v['any_matched']=='1'}==EXPECTED,'P4 selection drift')
    evidence=[]
    result=[]
    for aid in sorted(EXPECTED):
        c=cases[aid]
        screen=checks[aid]
        require(screen['release']=='held_for_review' and
                screen['flags']==selection[aid]['input_flags'],'P4 screening drift')
        items=[screen_file(c,j,n,b) for j,(n,b) in enumerate(old_files(c,screen),1)]
        if aid=='A-062':
            require(sum(x['test_attrs'] for x in items)==46 and
                    sum(bool(x['test_module_lines']) for x in items)==7 and
                    not any(x['test_attrs_outside_detected_modules'] for x in items),
                    'review the pilot module boundaries again')
        evidence.extend(items)
        result.append(case_result(c,screen,items))
    require(all(x['release']=='held_for_review' for x in result+evidence),'no release')
    return {'cases.csv':as_csv(result),'files.csv':as_csv(evidence)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='regenerate metadata tables only')
    opts=parser.parse_args()
    data=audit()
    for name,body in data.items():
        p=HERE/name
        if opts.write:
            p.write_bytes(body)
        require(p.read_bytes()==body, 'snapshot drift: '+name)
    print('Checked',len(EXPECTED),'old packages;',len(read(HERE/'cases.csv')),
          'held for review. No source exported.')


if __name__=='__main__':
    main()

