"""Recount the recovery delivery, evaluator indexes and byte objects without invoking any saved program."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import io
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
EX = HERE.parents[1]
E = EX.parent
ROOT = E.parent
sys.path[:0] = [str(E),str(EX/"admission")]
from common import encoded, fingerprint, keyed, load, require, sha
import recover
from reconcile import correct

STORE = ROOT.parent / "Miragent-A120-private"
MATERIALS = ROOT / "Miragent-Recovered-All-Materials"
DATA = E / "data/recovered"
INDEX = HERE.parent / "intake/checkpoint.json"
BASE = EX / "admission/v1-candidate.3/tasks.csv"
QUEUE = HERE.parent / "queue.csv"
PINS = {
    BASE: "7d0154b94fa996d7c1e4e51c7e8ed7edb4b9de86d766e8eaa917023b34e8e15f",
    QUEUE: "285ac720caa046f9eaeefc38445985f469efbe91e412c2d568a8668071693877",
    INDEX: "c17b8ad4a883bcf2768842cc391bef3e2b553be8e945ad18e13161d522914958",
    DATA/"cases.csv": "1cdd1f6379fc0661ce0ebae76262e142453c58e3ba150ec93fe74566bd836063",
    DATA/"reference-archives.csv": "3c0bf6b7101b071f909eec35a4f2254906f3b0cd95f3375cd3f3de31d68990af",
    DATA/"project-views.csv": "b4e78d971065970f96e22572b1f597c219fd956499193cfd0e2c3f63c156662f",
    DATA/"corrections.csv": "2f863ed14d85d29086ced6cb522192745e62930899f100de28a12853d85531d9",
    DATA/"volumes.csv": "7ba372a815df3df9741fea02326ecd66f5e485c55e918a0fb9214c6d2d223f7e",
    DATA/"summary.json": "c8c91ebdea5140d5f42de9ea790ddef4fb911fd022903a18c27d896af4d96d17",
}


def regular(p):
    require(p.resolve()==p and p.is_file(), "nonregular or redirected input")
    return p


def same_row(public, derived):
    require(all(public[k] == str(v) for k,v in derived.items()), "published row mismatch")


def objects_and_indexes():
    for p,d in PINS.items():
        require(sha(regular(p).read_bytes()) == d, "public input drift")
    ids = {f"A-{n:03d}" for n in range(1,121)}
    tasks = keyed(BASE,ids=ids)
    queue = keyed(QUEUE,ids=ids)
    recovery = keyed(DATA/"cases.csv",ids=ids)
    references = keyed(DATA/"reference-archives.csv",ids=ids)
    public_views = keyed(DATA/"project-views.csv","view_sha256")
    checkpoint = load(INDEX)
    submitted = keyed(checkpoint["rows"],ids=ids)
    require({p.name for p in (STORE/"cases").iterdir()} == ids, "private case set")
    indexes, docs = {}, {}
    members, refs, views, occurrences = set(),set(),set(),Counter()
    for i in sorted(ids):
        task=tasks[i]
        for name in ("track","isolation_group"):
            require(task[name] == queue[i][name] == submitted[i][name], "group or track mismatch")
        require(all(task[k]==recovery[i][k] for k in ("case_id","crate","version","track","split_group")),
                "recovery identity")
        ref=references[i]
        require(ref["case_id"]==task["case_id"] and ref["endpoint"]==task["reference_endpoint"] and
                ref["sha256"]==task["reference_sha256"], "reference identity")
        p=regular(STORE/"cases"/i/"index.json")
        indexes[i]=sha(p.read_bytes())
        doc=docs[i]=load(p)
        require(all(doc[k]==task[k] for k in ("case_id","source_sha256","reference_sha256")),
                "index endpoint mismatch")
        reference = ROOT/"reference"/(task["crate"]+"-"+task["reference_endpoint"]+".crate")
        require(sha(regular(reference).read_bytes())==ref["sha256"], "reference archive mismatch")
        refs.add(ref["sha256"])
        member_hashes={m["sha256"] for m in doc["members"]}
        require(task["source_sha256"] in member_hashes, "missing release object")
        members.update(member_hashes)
        occurrences["member_references"]+=len(doc["members"])
        occurrences["role_references"]+=sum(len(m["roles"]) for m in doc["members"])
        for view in doc["projects"]:
            key=view["view_sha256"]
            require(key not in views and view["a_id"]==i,"duplicate project")
            views.add(key)
            same_row(public_views[key],{k:v for k,v in view.items() if k!="instances"})
            same_row(public_views[key],dict(occurrences=len(view["instances"])))
    require(views==set(public_views) and fingerprint(indexes)==checkpoint["index_sha256"],
            "index or project set changed")
    expected=members|refs
    objects=STORE/"objects"
    require({p.name for p in objects.iterdir()}=={h[:2] for h in expected}, "object partitions")
    size=0
    seen=set()
    for p in objects.glob("*/*"):
        h=p.name
        require(re.fullmatch("[0-9a-f]{64}",h) and h in expected and p.parent.name==h[:2]
                and h not in seen and recover.digest(regular(p))==h, "object mismatch")
        seen.add(h)
        size+=p.stat().st_size
    require(seen==expected, "incomplete object store")
    return docs, dict(**occurrences, private_indexes=len(indexes), index_set_sha256=fingerprint(indexes),
                      project_views=len(views), distinct_member_objects=len(members),
                      additional_reference_objects=len(refs-members), distinct_reference_releases=len(refs),
                      verified_objects=len(seen), object_bytes=size, tracks=Counter(t["track"] for t in tasks.values()),
                      isolation_groups=len({t["isolation_group"] for t in tasks.values()}))


def verify():
    docs, private=objects_and_indexes()
    cases, table=recover.endpoints()
    volumes, archives, coverage, project_ids, source, audit, inventory=recover.audit_snapshot(MATERIALS,cases)
    require(set(volumes)==recover.FILES, "volume list mismatch")
    published=keyed(load(MATERIALS/"MATERIAL-VOLUME-SHA256.json"),"name",volumes.keys())
    for name,v in volumes.items():
        require(all(v[k]==published[name][k] for k in ("sha256","bytes")), "volume digest list")
        require(sorted(published[name]["artifacts"])==sorted(a for a,x in archives.items()
                if x["delivery_volume"]==name), "volume attribution")
    plan, counts, unique_roles=recover.plan(inventory,audit,archives,cases,table)
    del inventory, audit
    # Passing no store disables all materialization. Suppress the legacy progress lines.
    with redirect_stdout(io.StringIO()):
        observed, manifests, raw, evidence, records=recover.verify_payloads(
            MATERIALS,volumes,archives,plan,None)
    recover.validate_sources(manifests,source,cases,table)
    recover.verify_reported(cases,coverage,project_ids,observed,raw)
    corrections=correct(MATERIALS,archives,source,cases,table,observed,raw,None)
    reported_volumes=keyed(DATA/"volumes.csv","name",volumes.keys())
    for r in records:
        same_row(reported_volumes[r["name"]],r)
    for key,row in keyed(DATA/"corrections.csv",ids=corrections.keys()).items():
        same_row(row,corrections[key])
    for case in cases:
        i,k=case["a_id"],case["case_id"]
        h=table[k]["reference_sha256"]
        name=case["crate"]+"-"+case["reference_endpoint"]+".crate"
        rebuilt=dict(case_id=k,source_sha256=case["source_sha256"],reference_sha256=h,
                     review_status="held",reference_origin=evidence.get(h,("supplement",name)),
                     projects=recover.project_views({**case,"reference_sha256":h},observed[k],raw),
                     members=[dict(artifact_id=a,member=n,sha256=d,roles=tags,binding=method,fixed_arm=fixed)
                              for a,n,d,tags,method,fixed in sorted(observed[k])])
        require(recover.json_bytes(rebuilt)==(STORE/"cases"/i/"index.json").read_bytes()
                and fingerprint(rebuilt)==fingerprint(docs[i]), "rebuilt private index mismatch")
    summary=load(DATA/"summary.json")
    summary_checks=dict(volumes=len(records),originals=len(archives),inventory_rows=sum(counts.values()),
                        checked_members=sum(r["members"] for r in records),
                        volume_bytes=sum(r["bytes"] for r in records),
                        distinct_case_role_hashes_including_empty=unique_roles,
                        historical_coverage_corrections=len(corrections))
    require(all(summary[k]==v for k,v in summary_checks.items()), "public recovery totals")
    return dict(scope="P5.24-private-recovery-crosscheck",**summary_checks,**private,
                reconstructed_indexes_equal=len(docs),public_input_digests=fingerprint(sorted(PINS.values())),
                upstream_audit_sha256=recover.AUDIT_SHA,inventory_sha256=recover.INVENTORY_SHA,
                result="matched",target_executions=0,approvals_issued=0)


def check_release(folder):
    """Only verify public identity columns. Decision and configuration checks run separately."""
    source=keyed(BASE)
    release=keyed(regular(folder.resolve()/"tasks.csv"),ids=source.keys())
    fields=("case_id","track","split_group","isolation_group","crate","version",
            "source_sha256","reference_endpoint","reference_sha256")
    for i,row in release.items():
        require(all(row[k]==source[i][k] for k in fields),"release identity mismatch")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print-receipt",action="store_true",help="print aggregate JSON without writing")
    parser.add_argument("--release",type=Path,help="also compare the supplied release task identities")
    args=parser.parse_args()
    try:
        if args.release is not None:
            check_release(args.release)
        b=encoded(verify())
        if args.print_receipt:
            sys.stdout.buffer.write(b)
        else:
            require(b==(HERE/"receipt.json").read_bytes(),"receipt drift")
            print("Matched the delivery, all private indexes and all referenced byte objects.")
    except Exception:
        raise SystemExit("Private integrity check failed. Inspect the inputs in the controlled environment.") from None
