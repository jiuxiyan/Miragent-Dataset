"""Read-only reconstruction of historical metadata. Never run or extract archive content."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
import csv
import json
import re

HERE = Path(__file__).resolve().parent
EX = HERE.parents[1]
E = EX.parent
ROOT = E.parent
RAW = ROOT.parent / "Miragent-A120-private"
M = ROOT / "Miragent-Recovered-All-Materials"
from importlib.util import module_from_spec, spec_from_file_location

_spec = spec_from_file_location("p3_audit", EX / "p3/bindings/audit.py")
p3 = module_from_spec(_spec)
_spec.loader.exec_module(p3)


def require(test, message="evidence mismatch"):
    if not test:
        raise ValueError(message)


def digest(b):
    return sha256(b).hexdigest()


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, strict=True))


def unique(rows, field="a_id"):
    m = {r[field]: r for r in rows}
    require(len(m) == len(rows), "duplicate " + field)
    return m


def encode(rows, fields=None):
    s = StringIO(newline="")
    w = csv.DictWriter(s, fieldnames=fields or list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return s.getvalue().encode("utf-8-sig")


def save_or_check(folder, data, write):
    for name, payload in data.items():
        path = folder / name
        if write:
            path.write_bytes(payload)
        else:
            require(path.read_bytes() == payload, "changed: " + name)


def single(items):
    (found,) = items
    return found


@lru_cache(maxsize=1)
def archives():
    path = M / "inventory-and-report/Miragent-Recovery-Archive-Index.csv"
    p3.read_pinned(path, p3.ARCHIVE_HASH)
    return unique(table(path), "artifact_id")


@lru_cache(maxsize=2)
def archive(k):
    row = archives()[k]
    with ZipFile(M / "materials" / row["delivery_volume"]) as outer:
        data = outer.read(row["delivery_member"])
    require(digest(data) == row["sha256"], "archive digest mismatch")
    z = ZipFile(BytesIO(data))
    require(len(set(z.namelist())) == len(z.infolist()), "duplicate entry")
    return z


def logged(z, row):
    name = PurePosixPath(row["log"]).name
    h = row.get("log_sha256", row.get("sha256"))
    return single(n for n in z.namelist() if n.endswith("/" + name) and digest(z.read(n)) == h)


def evidence(ep):
    i = ep["a_id"]
    doc, objects = p3.private_index(RAW, ep)
    manifest = digest((RAW / "cases" / i / "index.json").read_bytes())
    views = {v["view_sha256"]: v for v in table(E / "data/recovered/project-views.csv") if v["a_id"] == i}
    require(len(doc["projects"]) == len(views))
    for p in doc["projects"]:
        v = views[p["view_sha256"]]
        for key in ("a_id","binding","manifest_sha256","lock_sha256","layout","entry_files","lock_state"):
            require(str(p[key] or "") == v[key], "view mismatch")
        require(int(v["occurrences"]) == len(p["instances"]))
        require(p["manifest_sha256"] in objects and (not p["lock_sha256"] or p["lock_sha256"] in objects))
    return doc, objects, manifest


def legacy(ep, doc, raw, facts):
    i = ep["a_id"]
    src = archive("ART-0381")
    key = {"A-065": "0373", "A-118": "0370"}.get(i, "0377")
    logs = archive("ART-" + key)
    projects = [p for p in p3.lines(E / "data/projects.jsonl") if p["a_id"] == i]
    ref = unique(p3.lines(E / "results/macos-arm64/reference-controls.jsonl"))[i]
    pair = p3.legacy_pairs(src, ep, projects, ref)
    require(pair == tuple(int(facts[k]) for k in ("original_project_pairs","pairs_with_both_original_locks","identical_source_sets")))
    require(p3.incident_rows(ep, doc, raw, logs, key) == prior(i))
    entries = {m["sha256"] for m in doc["members"] if "harness_entry" in m["roles"]}
    controls = {m["sha256"] for m in doc["members"] if "functional_test" in m["roles"]}
    files = {}
    for p in projects:
        a = "harness/" + p["original_package"]
        b = a[:-3] + "new"
        for f in p["src_files"]:
            t = p["original_package"].split("-",1)[1] + "-" + PurePosixPath(f).stem
            require(t not in files)
            files[t] = (digest(src.read(a+"/"+f)), digest(src.read(b+"/"+f)))
    cells = defaultdict(dict)
    for r in doc["members"]:
        if r["artifact_id"] != "ART-"+key or "raw_run_log" not in r["roles"]:
            continue
        path = PurePosixPath(r["member"])
        name, profile = re.split(r"__|--", path.stem)
        side = "new" if r["fixed_arm"] else "old"
        identity = name.replace("-new-", "-old-")
        require(identity in files and profile in ("debug", "release"))
        key2 = (str(path.parent), profile, side)
        require(key2 not in cells[identity])
        code = int(logs.read(str(path.with_suffix(".rc"))).decode().strip().removeprefix("rc="))
        kind = "normal" if not code else "flag" if "miri_ub_report" in r["roles"] else (
            "reject" if re.search(br"error\[E[0-9]+\]", raw[r["sha256"]]) else "diagnostic")
        cells[identity][key2] = kind
    repetitions = 2 if i in ("A-065","A-118") else 1
    out, extra = [], 0
    if i == "A-118":
        audit = single(v for v in (json.loads(raw[m["sha256"]]) for m in doc["members"]
                        if "audit_or_receipt" in m["roles"] and m["member"].endswith(".json")) if "per_cell" in v)
        require(audit["checks_failed"] == 0 and audit["crate"] == ep["crate"])
        allow = set(audit["evaluated_matrix"]["scored_bins"])
    for name, group in cells.items():
        require(len(group) == 4*repetitions)
        for stream, prof, arm in group:
            require((stream, prof, "new" if arm=="old" else "old") in group)
        if "flag" not in group.values():
            continue
        require(files[name][0] == files[name][1] and files[name][0] in entries-controls)
        if i=="A-118" and name.split("-old-")[1] not in allow:
            extra += 1
            continue
        old = [v for k,v in group.items() if k[2]=="old"]
        new = [v for k,v in group.items() if k[2]=="new"]
        require(len(set(new)) == 1 and new[0] in ("normal","reject","diagnostic"))
        require(old.count("flag") == (1 if i=="A-117" else 2*repetitions))
        if not pair[1]:
            continue
        out.append((files[name][0],"debug release",len(old),new[0],len(new)))
    require(extra == int(i=="A-118"))
    return out, sum(map(len,cells.values())), "ART-0381 ART-"+key


def prior(i):
    return Counter({(r["configuration"], r["side"], r["result"]):int(r["records"])
                    for r in table(EX/"p3/bindings/historical.csv") if r["a_id"]==i})


def matrix(ep, doc):
    i = ep["a_id"]
    key = "ART-0183" if i=="A-042" else "ART-0313"
    z = archive(key)
    ref = unique(p3.lines(E / "results/macos-arm64/reference-controls.jsonl"))[i]
    require(p3.extra_matrix(ep,doc,z,ref)==prior(i))
    if i=="A-042":
        rows=[json.loads(z.read(n)) for n in z.namelist() if n.endswith("/result.json") and "/formal-matrix/miri/" in n]
        grouped = defaultdict(Counter)
        for r in rows:
            kind, v = r["project"].rsplit("-",1)
            if kind=="safe-decode":
                require(r["returncode"]==0)
                continue
            require(r["returncode"]==int(v==ep["version"]))
            grouped[r["bin"]][v,r["round"]] += 1
        require(len(grouped)==2)
        for runs in grouped.values():
            require(runs==Counter((v,n) for v in (ep["version"],ep["reference_endpoint"]) for n in (1,2,3)))
        return [(b,"feature_off",3,"normal",3) for b in grouped], len(rows), key
    data=json.loads(z.read(single(n for n in z.namelist() if n.endswith("-formal-miri-matrix.json"))))
    rows=data["results"]
    require(len({logged(z,r) for r in rows})==len(rows)==16)
    b=single({r["binary"] for r in rows if r["exit_code"]})
    require(all(not r["native_candidate_execution"] and r["borrow_model"]=="default-stacked-borrows" for r in rows))
    require(Counter((r["version"],r["repetition"]) for r in rows if r["binary"]==b)==
            Counter((v,n) for v in (ep["version"],ep["reference_endpoint"]) for n in range(1,6)))
    return [(b,"SB",5,"normal",5)], len(rows), key


def queue_archive(ep):
    key="ART-0073"
    z=archive(key)
    audit=json.loads(z.read(single(n for n in z.namelist() if n.endswith("technical-audit-b096-v2.json"))))
    require(audit["case_id"]==ep["case_id"])
    for ver,sha in (("version","source_sha256"),("reference_endpoint","reference_sha256")):
        require(audit["published_archives"][ep[ver]]["sha256"]==ep[sha])
    m=json.loads(z.read(single(n for n in z.namelist() if n.endswith("v2-matrix-summary.json"))))
    rows=unique(m["rows"], "name")
    require(not m["problem_count"] and len(rows)==66)
    paths=set()
    for r in rows.values():
        path=single(n for n in z.namelist() if n.endswith("/v2/"+r["receipt"]))
        raw=json.loads(z.read(path))
        require(all(raw[k]==r[k] for k in ("name","endpoint","mode","classification","exit_code","log_sha256","log","timed_out")))
        require(not raw["timed_out"] and raw["inputs_unchanged"] and raw["all_frozen_inputs_match_before"] and raw["all_frozen_inputs_match_after"])
        n=single(n for n in z.namelist() if n.endswith("/v2/logs/"+PurePosixPath(r["log"]).name))
        require(digest(z.read(n))==r["log_sha256"] and n not in paths)
        paths.add(n)
    out=[]
    for r in rows.values():
        if r["classification"]!="MIRI_UNDEFINED_BEHAVIOR":
            continue
        require(r["mode"]=="miri" and r["endpoint_key"]=="old" and r["exit_code"]==1)
        ref=rows[r["name"].replace("old__","new__",1)]
        require(ref["mode"]=="miri" and ref["endpoint_key"]=="new" and ref["classification"]=="TEST_PASS" and ref["exit_code"]==0)
        out.append((r["name"],"miri",1,"normal",1))
    require(len(out)==8)
    return out,len(rows),key


def builder(ep,doc):
    key="ART-0055"
    z=archive(key)
    names=[n for n in z.namelist() if n.endswith("/builder-receipt.json")]
    receipts={r["receipt_sha256"] for r in table(EX/"p4/materials/receipts.csv") if r["a_id"]==ep["a_id"]}
    require({digest(z.read(n)) for n in names}==receipts)
    triggers=set()
    pairs=Counter()
    for n in names:
        d=json.loads(z.read(n))
        require(d["completed"] and d["inputs_unchanged"] and d["toolchain_unchanged"])
        is_ref=d["endpoint"]=="new"
        require(d["source_archive_sha256"]==ep["reference_sha256" if is_ref else "source_sha256"])
        require(d["once_cell_version"]==ep["reference_endpoint" if is_ref else "version"])
        require(d["expected_old_ub_confirmed"] if d["endpoint"]=="old" else d["fixed_endpoint_passed"])
        step=d["steps"][-1]
        require(step["label"]=="miri-run" and not step["timed_out"] and step["exit_code"]==d["miri_exit_code"]==int(d["endpoint"]=="old"))
        for stream in ("stdout","stderr"):
            body=z.read(str(PurePosixPath(n).parent/"miri-run"/stream))
            require(digest(body)==step[stream+"_sha256"] and len(body)==step[stream+"_bytes"])
        triggers.add(d["input_sha256"]["trigger.rs"])
        pairs[d["endpoint"],d["engine"]]+=1
    require(single(triggers) in {m["sha256"] for m in doc["members"] if "harness_entry" in m["roles"]})
    require(pairs==Counter((k,v) for k in ("old","new","rootfix") for v in ("sb","tb")))
    return [("single","SB TB",2,"normal",2)],len(names),key


def last_batch(ep,doc):
    key="ART-0129"
    z=archive(key)
    roots={q["root"].split("/isolated/")[0] for v in doc["projects"] for q in v["instances"] if q["artifact_id"]==key}
    root=single(roots)
    base=root+"/runtime-reports/"
    data=json.loads(z.read(base+"stablevec-miri-results.json"))
    rows=unique(data["jobs"],"name")
    require(len(rows)==data["logical_interpreter_executions"]==84)
    paths=set()
    for name,r in rows.items():
        require(r["expected_matched"] and r["interpreter_started_verified"])
        n=single(n for n in z.namelist() if n.startswith(root+"/") and n.endswith("/"+PurePosixPath(r["log"]).name)
                 and digest(z.read(n))==r["log_sha256"])
        require(n not in paths)
        paths.add(n)
        if r["endpoint"] not in ("old","new"):
            continue
        ver=ep["version" if r["endpoint"]=="old" else "reference_endpoint"]
        require(r["package"]==ep["crate"]+"-"+ver)
        for f,h in r["source_hashes"].items():
            require(digest(z.read(root+"/isolated/"+f))==h)
    originals=[json.loads(z.read(n)) for n in z.namelist() if n.startswith(base+"run-") and n.endswith(".json")]
    require(len(originals)==len(rows))
    require(set(unique(originals,"name"))==set(rows))
    for rec in originals:
        require(all(rows[rec["name"]][k]==v for k,v in rec.items()))
    groups=defaultdict(list)
    for r in rows.values():
        if r["endpoint"]!="old" or r["outcome"]!="miri_ub":
            continue
        ref=single(t for t in rows.values() if t["endpoint"]=="new" and all(t[k]==r[k] for k in
                   ("mode","program","arg","repetition","profile")))
        require(r["exit_code"]==1 and ref["outcome"]=="pass" and ref["exit_code"]==0)
        groups[(r["program"],str(r["arg"]))].append((r["profile"],r["mode"]))
    require(len(groups)==3 and sum(map(len,groups.values()))==16)
    return [(k," ".join(sorted({p+"-"+m.upper() for p,m in values})),len(values),"normal",len(values))
            for k,values in groups.items()],len(rows),key


def report(i,details,stage):
    require(len(set(v[0] for v in details))==len(details))
    records=[]
    for n,(_,config,old,ref,new) in enumerate(sorted(details),1):
        ref={"reject":"compile_rejection", "diagnostic":"diagnostic_unresolved"}.get(ref,ref)
        records.append(dict(a_id=i,scenario_id=f"{i}-H{stage}-{n:02}",role="target",configurations=config,
                      observations="archived old_runtime_flag / reference_"+ref,evidence="history.csv",
                      old_target_observations=old,reference_observations=new,origin="archived_only",decision="hold",scoring="no"))
    return records


def data_files(evidence_rows,history,conflicts):
    fields="a_id scenario_id role configurations observations evidence".split()
    return {"checks.csv":encode(evidence_rows),"history.csv":encode(history),
            "new_scenarios.csv":encode([{k:r[k] for k in fields} for r in history],fields),
            "conflicts.csv":encode(conflicts,["a_id","reason","next_step"])}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    work=[r["a_id"] for r in table(EX/"bulk/queue.csv") if r["stage"]=="P5.16"]
    require(len(set(work))==len(work)==12)
    facts=unique(table(EX/"p3/bindings/runtime.csv"))
    eps=unique(table(E/"data/endpoints.csv"))
    evidence_rows,history=[],[]
    for i in work:
        ep=eps[i]
        doc,raw,pin=evidence(ep)
        if i in facts:
            require(pin==facts[i]["index_sha256"])
        if i in ("A-042","A-084"):
            entries,count,sources=matrix(ep,doc)
        elif i=="A-092":
            entries,count,sources=queue_archive(ep)
        elif i=="A-100":
            entries,count,sources=builder(ep,doc)
        elif i=="A-110":
            entries,count,sources=last_batch(ep,doc)
        else:
            entries,count,sources=legacy(ep,doc,raw,facts[i])
        if i in facts:
            require(count==int(facts[i]["historical_rows_checked"]))
        history.extend(report(i,entries,516))
        evidence_rows.append(dict(a_id=i,old=ep["version"],reference=ep["reference_endpoint"],index_sha256=pin,
                             verified_objects=len(raw),archives=sources,records_checked=count,
                             archived_targets=len(entries)))
    conflicts=[]
    save_or_check(HERE,data_files(evidence_rows,history,conflicts),args.write)
    print(len(work),"cases,",sum(x["records_checked"] for x in evidence_rows),"records,",len(history),"historical targets, no approvals.")


if __name__=="__main__":
    main()
