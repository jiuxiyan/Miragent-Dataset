"""Public, read-only revalidation of the two release checks and historical comparison."""
from collections import Counter
import argparse
import csv
import io
import json
from binding import BINDINGS,HERE,IDS,prior,require,digest,normalized
from history import HOST,as_csv


def read():
    h=prior.pin(HERE/"history.csv","1cef95a90999698dcc6173ef80d9a8a2880133868ed5e4066f08172254acd42c")
    v=prior.pin(BINDINGS,"b4166eacdc9db364b64bedfae60a5aa7ff33102bcd55691a3fc9788300c9c499")
    return list(csv.DictReader(io.StringIO(h.decode("utf-8-sig")))),json.loads(v)


def expected():
    # Logical test locations and historical rounds. No new primary targets.
    slots=[]
    for i in IDS:
        for arm in prior.SIDES:
            for n in ["1","2","3"]:
                slots.append((i,arm,n,"legal_archive","archive_controls","miri_test","pass","0","4"))
                for group in range(1,2 if i=="A-119" else 3):
                    result,code=("accepted","0") if arm=="old" else ("rejected","101")
                    slots.append((i,arm,n,"target",i+f"-C{group:02d}","cargo_check",result,code,"0"))
                if i=="A-119" and arm=="reference":
                    slots.append((i,arm,n,"optin",i+"-C01","cargo_check","accepted","0","0"))
    return Counter(slots)


def history_rows(archive,prior_rows):
    slots=Counter()
    hashes=set()
    links={}
    for r in archive:
        cid,arm,role=r["a_id"],r["arm"],r["role"]
        p=prior_rows[cid,arm,"legal_control"]
        graph={k:v for k,v in p["active"].items() if k!="normal-check"}
        slots[tuple(r[k] for k in ("a_id","arm","round","role","scenario_id","phase","result",
                                    "exit_code","legal_test_count"))]+=1
        require(r["host_record"]==HOST and r["defaults"]=="off" and r["profile"]=="no_release_flag" and
                r["version"]==p["version"] and r["tree_borrows"]==("yes" if role=="legal_archive" else "n/a")
                and r["seed"]==("unverified" if role=="legal_archive" else "n/a"),"archive context")
        require(r["toolchain_evidence"]==("run_env_and_bundle" if cid=="A-119" and role!="legal_archive"
                  else "bundle_only"),"archive environment")
        require((digest(graph)==r["resolved_non_client_sha256"])==(role!="optin") and
                r["feature_scope"]==("opt_in" if role=="optin" else "std" if cid=="A-075" else "none"),
                "feature class")
        key=cid,arm,role,r["scenario_id"]
        value=tuple(r[k] for k in ("metadata_sha256","lock_sha256","manifest_sha256","resolved_non_client_sha256"))
        require(links.setdefault(key,value)==value and r["receipt_sha256"] not in hashes,"historical pin")
        hashes.add(r["receipt_sha256"])
    require(slots==expected() and len(links)==len({v[0] for v in links.values()})==11,"historical coverage")


def binding_rows(v,previous,prior_rows):
    require(normalized(v[0])==normalized(v[1]) and len(v)==2,"repeat mismatch")
    for doc in v:
        require(doc["approvals"]==doc["target_runs"]==doc["model_patch_runs"]==0 and
                doc["scope"]=="release_transition_only" and doc["offline"] is True and
                doc["features_as_p52"] is True and doc["tools"]==previous["tools"] and
                doc["profile"]==previous["profile"] and doc["seed"]==previous["seed"] and
                doc["miriflags"]==previous["miriflags"],"incompatible receipt")
        keys=set()
        outputs={}
        for r in doc["rows"]:
            i,side,role=r["a_id"],r["arm"],r["role"]
            require(side in ("old","reconstructed") and r["matched"] is True,"arm")
            key=i,"old" if side=="old" else "reference",role
            require(key not in keys,"duplicate observation")
            keys.add(key)
            p=prior_rows[key]
            require(all(r[k]==p[k] for k in ("version","archive_sha256","manifest_sha256",
                                              "client_sha256","lock_sha256")) and
                    r["source_tree_sha256"]==p["trees"][prior.endpoints()[i]["crate"]]
                    and r["graph_sha256"]==digest(p["active"]),"prior identity")
            change=doc["changes"][i]
            require(change["before"]!=change["after"] and
                    change["before" if side=="old" else "after"]==r["source_tree_sha256"] and
                    change["change_sha256"]==r["change_sha256"] and
                    (change["changed_files"],change["changed_compiler_inputs"])==
                    ((5,1) if i=="A-119" else (7,2)),"release identity")
            require(r["compiler_input_count"]==({"bytemuck":6} if i=="A-119" else
                    {"conquer-once":7,"conquer-util":2}) and
                    r["scenario_id"]==i+"-P52-"+("01" if role=="legal_control" else "02"),"compiler proof")
            require(outputs.setdefault((i,role),r["behavior_sha256"])==r["behavior_sha256"],"output mismatch")
            require(digest({k:v for k,v in r.items() if k not in ("binding_sha256","phases")})==r["binding_sha256"],
                    "binding mismatch")
            require(len(r["phases"])==3 and all(p["stage"]==stage and p["exit"]==0 and p["elapsed_ms"]>=0
                    and p["command_sha256"]==digest(args+["--offline","--locked"])
                    for p,(stage,args) in zip(r["phases"],prior.COMMANDS)),"phases")
        require(keys==set(prior_rows),"missing endpoint")


def verify(archive,bindings):
    previous=prior.validate()
    idx={(r["a_id"],r["side"],r["role"]):r for r in previous["rows"]}
    history_rows(archive,idx)
    binding_rows(bindings,previous,idx)


def cases():
    return [
        dict(a_id="A-119",decision="hold",
             finding="历史 5 份 Cargo 图对应 15 个轮次记录。基线旧端和参考端的非客户端图分别与本机对应，额外特性单列。两个正常客户端在旧树及按发行差异重建的参考树均通过。",
             next_step="补原目标、拟必过正常客户端和私有回归在同一配置下的可比记录，独立审核文档、特性和变更范围，核准实际候选补丁绑定。",
             g3="历史基线 3 轮旧端接受、参考端拒绝，另启特性 3 轮接受。旧语义套件每端 3 轮共 24 次测试。9 份编译回执声明工具链，旧语义套件缺逐次声明。本机平台与工具链不同。",
             g5="真实发行变更含 5 个文件，1 个变更文件有本次编译读取证明。重建摘要与参考树一致，两次复建均核对变更、图、锁与实际输入。仅验证发行变更，不构成方法候选补丁验收。"),
        dict(a_id="A-075",decision="hold",
             finding="历史 6 份 Cargo 图对应 18 个轮次记录。两个主场景与历史合法套件都解析至相应本地依赖及相同特性。两个正常客户端在旧树和重建参考树均通过。",
             next_step="核对原始编译进程实际读取的依赖和工具链，另核拟必过检查的同环境证据、真实候选补丁绑定及独立复核。",
             g3="两个主场景各 3 轮旧端接受、参考端拒绝。历史合法套件每端 3 轮共 24 次测试。工具链仅由同包记录支持，原编译输入清单缺失。当前主机与工具链不同。",
             g5="真实发行变更含 7 个文件，2 个变更文件有本次编译读取证明。每个端点核验 7 个主体源文件和 2 个依赖文件。两次复建一致，不替代实际候选补丁验收。")]


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create",action="store_true")
    args=p.parse_args()
    verify(*read())
    target=HERE/"cases.csv"
    b=as_csv(cases())
    if args.create:
        with target.open("xb") as f:f.write(b)
    require(target.read_bytes()==b,"cases table drift")
    print("A-119/A-075: 33 historical records; release checks matched 8/8 twice; no admissions.")
