"""Reproduce the two compile pilot evidence tables using public non-target records."""
import argparse
import csv
import io
import json
import re
import importlib.util
from replay import EV, HERE, PINS, ROLES, pin, require, validate

EX=EV/"execution"
_spec=importlib.util.spec_from_file_location("p5_visibility",EX/"p5/visibility/audit.py")
_vis=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_vis)
read,old_files,screen_file,mask=_vis.read,_vis.old_files,_vis.screen_file,_vis.mask
URL,url_kind,urlsplit=_vis.URL,_vis.url_kind,_vis.urlsplit


def visibility(ids):
    cases={r["a_id"]:r for r in map(json.loads,(EV/"data/cases.jsonl").read_text().splitlines())}
    screens=read(EX/"p4/input-audit.csv")
    result=[]
    for i in sorted(ids):
        case=cases[i]
        files=old_files(case,screens[i])
        rows=[screen_file(case,j,name,b) for j,(name,b) in enumerate(files,1)]
        def total(k):
            return sum(r[k] for r in rows)
        tests=total("test_attrs")
        links=[url for name,b in files for url in URL.findall(b.decode()) if url_kind(url)=="focused_links"]
        if i=="A-075":
            require(len(files)==8 and tests==16 and rows[7]["test_attrs"]==16 and
                    files[7][0]=="src/tests.rs" and total("test_cfg")==4 and not links,"test boundary")
            require(re.search(r"#\[cfg\(test\)\]\s*#\[macro_use\]\s*mod tests;",mask(dict(files)["src/lib.rs"].decode())),
                    "test module mapping")
        else:
            require(len(files)==7 and tests==0 and len(links)==2 and all(urlsplit(u).netloc=="github.com" and
                    urlsplit(u).path.startswith("/rust-lang/rust/") for u in links),"link classification")
        result.append(dict(a_id=i,files=len(files),source_list_sha256=screens[i]["source_list_sha256"],
            test_attributes=tests,test_cfg=total("test_cfg"),focused_links=len(links),
            doc_fences=total("doc_fence_markers"),release="held_for_review"))
    return result


def paired(i):
    common="C01、C02 均为三个历史轮次，保留同一任务。" if i=="A-075" else "C01 对照配置无额外特性，另启特性的三次接受单列。"
    details=(
      ("6 个工程清单均有同一替换。恢复的依赖包 13 个文件与归档目录完全一致。新正常客户端在两端均按原依赖内容、特性与版本通过。",
       "复核历史主诊断适用的约束，独立核对模型可见范围和补充回归覆盖。另核原目标环境实际加载内容、待评工作树及审批。",
       "8 份源码中第 8 份含 16 个测试属性，已核到测试条件模块，另审 20 个文档围栏标记。暂不放行。",
       "本轮两版仅开启 std，本地依赖仅开启 back-off。历史两种场景分别有 2 与 1 条主诊断。新旧平台不同。",
       "正常初始化与读回通过，另有单线程合法回归补充观察。尚未覆盖跨线程语义，需独立审核。")
      if i=="A-075" else
      ("两版新正常客户端均禁用默认特性且无额外特性，无外部依赖。覆盖普通整数的读取、往返和切片顺序，未启用另行归档的可选配置。",
       "复核场景与接口范围、文档上下文和补充观察的独立性。另核原环境目标回执、候选绑定与审批。",
       "7 份源码无测试属性。两个具体链接均指向上游 Rust 仓库，仍需审阅上下文和文档示例。暂不放行。",
       "基线有 3 轮、每轮 5 条主诊断。可选配置不计入基线，新正常检查未覆盖历史平台。",
       "公开合法数据往返和独立编写的补充观察均通过。需另审行为覆盖与历史检查的语义重叠。"))
    return dict(a_id=i,decision="hold",finding=details[0],next_step=details[1],g1=common,g2=details[2],g3=details[3],
            g4=details[4],g5="两端客户端已核验发行包、源码树、Cargo 解析边与编译器输入。未验证真实候选补丁绑定。",
            g6="P5 目录无正式审核记录，本次只作技术复核。")


def collect():
    doc=validate()
    cases=read(EX/"p5/compile/cases.csv")
    previous=EX/"p5/compile/scenarios.csv"
    pin(previous,"ff1864563ba41370249c3d465d21ceb5da5c027e48df6cb33c7f9e1360668430")
    findings=[]
    scenarios=[]
    for i in sorted(PINS):
        require(cases[i]["decision"]=="hold" and cases[i]["g6_review"]=="no_record","review changed")
        findings.append(paired(i))
        for n,role in enumerate(ROLES,1):
            require(sum(1 for r in doc["rows"] if r["a_id"]==i and r["role"]==role and r["matched"])==2,
                    "normal pair")
            scenarios.append(dict(a_id=i,scenario_id=f"{i}-P52-{n:02d}",role=role,
                         configurations="dev tree_borrows "+("std" if i=="A-075" else "no_features"),
                         observations="matched",evidence="receipts.json"))
    return {"cases.csv":findings,"new_scenarios.csv":scenarios,"visibility.csv":visibility(PINS)}


def run(write=False):
    for name,rows in collect().items():
        s=io.StringIO(newline="")
        w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        path=HERE/name
        raw=s.getvalue().encode()
        if write:
            path.write_bytes(raw)
        require(path.read_bytes()==raw,"output drift")
    print("2 held compile pilots. 4 new normal pairs, no additional target executions.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    run(p.parse_args().write)
