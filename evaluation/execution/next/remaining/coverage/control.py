"""P5.4 ordinary single-threaded behavior only. Default verification executes no Rust."""
import argparse
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time

P=Path(__file__).resolve().parent
EX=P.parents[2]
E=EX.parent
ROOT=E.parent
sys.path.insert(0,str(E))
sys.dont_write_bytecode=True
from positive_pair import prepare, guard
from reference_controls import META, ENDPOINTS, ENDPOINT_SHA
from stage import tomllib

TESTS={
  "A-092":("circular-buffer","order=21,34,55 remaining=2 owners=1","ef336675d2d09900cc846936fbad337a2610243fd3233ee0cb7d2301d5d3da97"),
  "A-100":("once_cell","stored=orchard owners=1","26006e6a87f3da370df1d1e2e7e47c27e9f8f73efecc2a76c5713ba79bde4bf7"),
  "A-110":("stable-vec","elements=3 middle=26 owners=1","19e94de15d2d8224de48075ec4fbfbd439e4fddb66d2f78b8a2faa0164f5b3c8"),
  "A-112":("thin-vec","last=pine remaining=2 owners=1","c9e276fecd33bade1193c4556f48094b767adf69ff4c05e1d98110c018b98e6a"),
}
SIDES={"old":("version","source_sha256"),"reference":("reference_endpoint","reference_sha256")}
PHASES=[("metadata",META),
        ("check",["cargo","check","--locked","--offline","--quiet","--bin","paired-control"]),
        ("miri",["cargo","miri","run","--locked","--offline","--quiet","--bin","paired-control"])]
SNAPSHOT="06ca4cfc38fd911c7f9c4a994336d902a234ff83d4522852ec70da26031ddb51"


def sha(b):
    return sha256(b).hexdigest()


def compact(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def require(ok,why):
    if not ok:
        raise ValueError(why)


def source_rows():
    path=E/"data/cases.jsonl"
    require(sha(path.read_bytes())=="c04e6a48a3be5201ea14c9cd7b624f58981a687d3d9ea9036faa81f1c1412ef1" and
            sha(ENDPOINTS.read_bytes())==ENDPOINT_SHA,"unrecognized candidate snapshot")
    cases=[json.loads(x) for x in path.read_bytes().splitlines()]
    labels={x["a_id"] for x in cases if x["family"]=="析构与panic安全"}
    require(len(labels)==26 and set(TESTS)<=labels,"family mismatch")
    return {x["a_id"]:x for x in csv.DictReader(ENDPOINTS.read_text().splitlines()) if x["a_id"] in labels}


def prior_toolchain():
    raw=(EX/"p4/controls/receipts.json").read_bytes()
    require(sha(raw)=="6118205380e32fc3db2bff4fa91fadfb69941534e38f84aebf0b749d70dfcc30","bad toolchain pin")
    return json.loads(raw)["tools"]


def code(i):
    p=P/"public"/(i+".rs")
    require(not p.is_symlink() and sha(p.read_bytes())==TESTS[i][2],"changed normal client")
    return p.read_bytes()


def inspect(row,side,reference):
    v,h=SIDES[side]
    home=ROOT/"Miragent-A120/cases"/row["a_id"]/"source" if side=="old" else reference
    package=home/(row["crate"]+"-"+row[v]+".crate")
    require(not package.is_symlink() and sha(package.read_bytes())==row[h],"release mismatch")
    with tarfile.open(package,"r:gz") as tar:
        member=tar.getmember(package.stem+"/Cargo.toml")
        require(member.isfile() and member.size<2_000_000,"not a manifest")
        b=tar.extractfile(member).read()
        m=tomllib.loads(b.decode())
        pkg=m["package"]
        require((pkg["name"],pkg["version"])==(row["crate"],row[v]),"subject mismatch")
        hook=bool(pkg.get("build") or package.stem+"/build.rs" in tar.getnames() or m.get("build-dependencies")
                  or m.get("lib",{}).get("proc-macro"))
        count=sum(not isinstance(v,dict) or not v.get("optional") for v in m.get("dependencies",{}).values())
        targeted=bool(m.get("target"))
        eligible=not (hook or count or targeted)
        r=dict(a_id=row["a_id"],side=side,version=row[v],archive_sha256=row[h],manifest_sha256=sha(b),
               build_or_macro=int(hook),target_specific=int(targeted),required_direct=count,
               simple_manifest=int(eligible),tested=int(row["a_id"] in TESTS))
        return package,r


def build_workspace(tmp,reference,ep,side):
    v,h=SIDES[side]
    i=ep["a_id"]
    src,attrs=inspect(ep,side,reference)
    require(i in TESTS and TESTS[i][0]==ep["crate"] and attrs["simple_manifest"]==1,"out of scope")
    return prepare(tmp/i,side,ep[v],src,ep[h],True,code(i))


def tree(client):
    base=client.parent/"subject"
    files=[]
    for f in sorted(base.rglob("*")):
        require(not f.is_symlink(),"worktree symlink")
        if f.is_file():
            files.append((f.relative_to(base).as_posix(),sha(f.read_bytes())))
    return dict(subject_sha256=sha(compact(files)),
                manifest_sha256=sha((client/"Cargo.toml").read_bytes()),
                lock_sha256=sha((client/"Cargo.lock").read_bytes()),
                control_sha256=sha((client/"src/main.rs").read_bytes()))


def run_one(tmp,reference,ep,side,env):
    v,h=SIDES[side]
    i=ep["a_id"]
    n,expected,pin=TESTS[i]
    client=build_workspace(tmp,reference,ep,side)
    before=tree(client)
    r=dict(a_id=i,case_id=ep["case_id"],side=side,scenario_id=i+"-P54-PUBLIC",version=ep[v],
           archive_sha256=ep[h],phases=[],**before)
    for stage,cmd in PHASES:
        t=time.monotonic()
        result=subprocess.run(cmd,cwd=client,env=env,capture_output=True,text=True,timeout=180)
        elapsed=round(1000*(time.monotonic()-t))
        def norm(s):
            return s.replace(str(tmp),"<TEMP>").replace(str(Path.home()),"<HOME>")
        err=norm(result.stderr)
        r["phases"].append(dict(stage=stage,command=cmd,exit_code=result.returncode,elapsed_ms=elapsed,
                               stdout_sha256=sha(norm(result.stdout).encode()),stderr_sha256=sha(err.encode()),
                               warnings=sum(x.startswith("warning:") for x in err.splitlines())))
        require(before==tree(client),"worktree drift")
        if result.returncode:
            print(i,side,stage,result.returncode,flush=True)
            raise ValueError("stage failed")
        if stage=="metadata":
            graph=json.loads(result.stdout)
            guard(graph,client,n,ep[v])
            pkgs={p["name"]:p for p in graph["packages"]}
            nodes={p["id"]:p for p in graph["resolve"]["nodes"]}
            require(set(pkgs)=={"paired-control",n} and len(nodes)==2 and not nodes[pkgs[n]["id"]]["dependencies"]
                    and [Path(t["src_path"]) for t in pkgs[n]["targets"] if "lib" in t["kind"]]==[client.parent/"subject/src/lib.rs"]
                    and [Path(t["src_path"]) for t in pkgs["paired-control"]["targets"]]==[client/"src/main.rs"],
                    "wrong source paths or unexpected dependencies")
            r["features"]=sorted(nodes[pkgs[n]["id"]]["features"])
        if stage=="check":
            # Require the normal client's Cargo check to consume this source copy.
            lib=client.parent/"subject/src/lib.rs"
            deps=list((client/"target").rglob(n.replace("-","_")+"-*.d"))
            require(any(str(lib) in f.read_text().split() for f in deps),"dep-info missing source")
            r["lib_sha256"]=sha(lib.read_bytes())
    r["stdout"]=result.stdout
    r["matched"]=result.stdout==expected+"\n"
    require(r["matched"],"unexpected output")
    print(i,side,"matched",flush=True)
    return r


def run(reference):
    cases=source_rows()
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp).resolve()
        require(not any((d/".cargo"/f).exists() for d in [work,*work.parents] for f in ("config","config.toml")),
                "unreviewed Cargo settings")
        env={k:os.environ[k] for k in ("PATH","HOME","RUSTUP_HOME") if k in os.environ}
        env.update(TMPDIR=str(work),CARGO_HOME=str(work/"cargo"),CARGO_NET_OFFLINE="true",
                   RUSTUP_NO_UPDATE_CHECK="1",RUSTUP_TOOLCHAIN="nightly",RUSTFLAGS="",MIRIFLAGS="")
        def version(*cmd):
            return subprocess.check_output(cmd,cwd=work,env=env,text=True,timeout=60).strip()
        tools=dict(rustc=version("rustc","-vV"),cargo=version("cargo","-V"),miri=version("cargo","miri","--version"))
        require(tools==prior_toolchain(),"unexpected compiler")
        rows=[run_one(work,reference,cases[i],side,env) for i in TESTS for side in SIDES]
    return dict(role="legal_control",profile="dev",offline=True,seed="default",flags=[],
                tools=tools,rows=rows,approved=False,target_runs=0)


def encode(d):
    return (json.dumps(d,sort_keys=True,ensure_ascii=False,indent=2)+"\n").encode()

DETAILS={
    "A-092":("固定容量队列的正常读写、元素顺序和退出作用域后的持有数一致。","当前新增正常客户端与入口分开，仍需确认旧控制的角色归属并补独立回归。"),
    "A-100":("单线程单元的正常首次写入、重复读取和持有数保持符合预期。","复核原工程与构建器实际消费的源码，补足历史目标日志与独立回归。"),
    "A-110":("InlineStableVec 的正常插入、索引、顺序遍历和持有数一致。","确认历史成员归属与实际容器实现。此处只覆盖内联实现的普通使用。"),
    "A-112":("普通元素插入、弹出、剩余顺序和正常释放满足断言。","补历史参考端工程归属、两种历史场景判据和独立回归，保留原工程阻塞标记。"),
}


def verify_run(report,reference=None):
    rows=report["rows"]
    require(report["approved"] is False and report["target_runs"]==0 and report["offline"] is True and
            report["tools"]==prior_toolchain() and report["profile"]=="dev" and report["role"]=="legal_control" and
            report["flags"]==[] and report["seed"]=="default","invalid environment")
    require([(r["a_id"],r["side"]) for r in rows]==[(i,s) for i in TESTS for s in SIDES],"endpoint scope")
    candidates=source_rows()
    with tempfile.TemporaryDirectory() as tmp:
        for r in rows:
            i=r["a_id"]
            ep=candidates[i]
            side=r["side"]
            v,h=SIDES[side]
            require(r["case_id"]==ep["case_id"] and r["scenario_id"]==i+"-P54-PUBLIC" and
                    r["version"]==ep[v] and r["archive_sha256"]==ep[h] and
                    r["control_sha256"]==sha(code(i)),"identity mismatch")
            if side=="old" or reference:
                cwd=build_workspace(Path(tmp).resolve(),reference,ep,side)
                require(all(r[k]==value for k,value in tree(cwd).items()) and
                        r["lib_sha256"]==sha((cwd.parent/"subject/src/lib.rs").read_bytes()),
                        "source, lock or manifest drift")
            expected={"A-092":["alloc","default","std"],"A-110":[]}.get(i,["default","std"])
            require(r["features"]==expected and r["stdout"]==TESTS[i][1]+"\n" and r["matched"] is True,
                    "observation mismatch")
            require(len(r["phases"])==3 and r["phases"][-1]["stdout_sha256"]==sha(r["stdout"].encode()),"missing stage")
            for step,(name,cmd) in zip(r["phases"],PHASES):
                require(step["stage"]==name and step["command"]==cmd and type(step["exit_code"]) is int and
                        step["exit_code"]==0 and type(step["elapsed_ms"]) is int and step["elapsed_ms"]>=0 and
                        type(step["warnings"]) is int and step["warnings"]>=0 and
                        all(len(step[k])==64 for k in ("stdout_sha256","stderr_sha256")),"stage mismatch")


def normalized(report):
    x=json.loads(compact(report))
    for r in x["rows"]:
        for p in r["phases"]:
            del p["elapsed_ms"]
    return x


def table(rows):
    out=io.StringIO(newline="")
    w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode("utf-8-sig")


def check(two,reference=None):
    require(len(two)==2,"require two runs")
    for report in two:
        verify_run(report,reference)
    require(normalized(two[0])==normalized(two[1]) and two[0]!=two[1],"repeat mismatch")
    cases=[]
    scenarios=[]
    for i in TESTS:
        items=[r for report in two for r in report["rows"] if r["a_id"]==i]
        finding,action=DETAILS[i]
        cases.append(dict(a_id=i,decision="hold",finding=finding,next_step=action,
                          scenario_id=items[0]["scenario_id"],pairs=1,runs=2,
                          receipt_sha256=sha(compact(items))))
        scenarios.append(dict(a_id=i,scenario_id=items[0]["scenario_id"],role="legal_control",
                              configurations="dev",observations="matched",evidence="receipts.json"))
    out={"cases.csv":table(cases),"new_scenarios.csv":table(scenarios)}
    if reference:
        out["manifests.csv"]=table([inspect(ep,side,reference)[1] for ep in source_rows().values() for side in SIDES])
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference",type=Path,help="locally verified reference archives")
    parser.add_argument("--run",type=Path,help="run the four named legal clients and save one new receipt")
    args=parser.parse_args()
    raw=(P/"receipts.json").read_bytes()
    require(sha(raw)==SNAPSHOT,"published receipt mismatch")
    reports=json.loads(raw)
    for k,v in check(reports,args.reference).items():
        require((P/k).read_bytes()==v,"changed table "+k)
    if args.run:
        require(args.reference and not args.run.exists() and ROOT.resolve() not in args.run.resolve().parents,
                "use --reference and a fresh output outside the repository")
        fresh=run(args.reference)
        verify_run(fresh,args.reference)
        require(normalized(fresh)==normalized(reports[0]),"changed observations")
        with args.run.open("xb") as f:f.write(encode(fresh))
    print("4 paired public clients, two complete passes, no scoring approval.")


if __name__=="__main__":
    main()
