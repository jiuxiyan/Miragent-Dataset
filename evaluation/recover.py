"""Verify A120 recovery material, without running builds or opening historical URLs.

Pinned Git LFS objects are read as data. No archive-controlled name is used as
an output path. The optional private store contains hashed, inert byte objects.
"""
import argparse
import csv
import io
import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
from parent_manifest import (endpoints, unique, digest, link, PARENT_SHA256, read_csv)
from project_audit import inspect_project
from stage import HERE, DATA, require, sha, put
from extra_controls import verify as verify_extra, SAVED

MATERIAL_COMMIT = "4cf91206a12f29b53aa310c979d95941fc4ae1e3"
AUDIT = "Miragent-Recovery-Inventory-and-Audit.zip"
AUDIT_SHA = "8de5a79e9df373980872b542a628ee65bdaca1f200b27acd669f93ab293e7155"
INVENTORY_SHA = "5954b8e67fb00b12a3877879c93645f4821992d7becf793b87ddc658041ce206"
APPEND_SHA = "473f3278fd746faa51cc9d8e8aeb04e11ad4f50915b923c6744b27e37fb18387"
PARENT, APPEND = "ART-0334", "ART-0357"
EMPTY = sha(b"")
FILES = {"Miragent-Recovered-" + s + ".zip" for s in (
    "Checkpoints-part01", "Checkpoints-part02", "Manifests", "Repair-Inputs",
    *(f"Evaluator-Evidence-part{n:02}" for n in range(1,16)))}
RESULT = DATA / "recovered"
COLUMNS = ["harness_entry", "functional_test", "miri_ub_report", "raw_run_log",
           "reference_fix_patch", "reference_fixed_source_archive", "reference_fix_source",
           "fixed_arm_raw_evidence", "environment"]


def checked_file(path, expected, size=None):
    require(path.is_file() and not path.is_symlink(), "missing regular file: " + path.name)
    if path.stat().st_size < 256:
        require(not path.read_bytes().startswith(b"version https://git-lfs.github.com/spec/v1"),
                "fetch the LFS object: " + path.name)
    require(size is None or path.stat().st_size == size, "size mismatch: " + path.name)
    require(digest(path) == expected, "digest mismatch: " + path.name)


def locate(root, name):
    return root / name if (root/name).is_file() else root / (
        "inventory-and-report" if name == AUDIT else "materials") / name


def csv_in(z, name):
    return list(csv.DictReader(io.StringIO(z.read("recovery/Miragent-Recovery-"+name+".csv")
                                         .decode("utf-8-sig"), newline="")))


def audit_snapshot(root, cases):
    path = locate(root, AUDIT)
    checked_file(path, AUDIT_SHA)
    with ZipFile(path) as z:
        require(z.testzip() is None, "audit CRC")
        volumes = unique(json.loads(z.read("audit/delivery-final-integrity.json")), "name")
        volume_csv = unique(csv_in(z, "Volume-Coverage"), "name")
        artifacts = unique(csv_in(z, "Archive-Index"), "artifact_id")
        coverage = unique(csv_in(z, "Case-Coverage"), "case_id")
        missing = csv_in(z, "Missing")
        projects = set(json.loads(z.read("audit/original-cargo-project-cases.json")))
        audit = json.loads(z.read("audit/case-material-coverage.json"))
        source = unique([json.loads(x) for x in z.read("historical-source/original-a120.jsonl")
                         .splitlines()], "case_id")
        inventory = z.read("recovery/Miragent-Recovery-Inventory.csv")
    require(sha(inventory) == INVENTORY_SHA, "inventory LFS hash")
    require(len(volumes) == 19 and len(artifacts) == 431 and set(volumes)==set(volume_csv),
            "archive inventory")
    require(len({r["sha256"] for r in artifacts.values()}) == 431, "duplicate original")
    for name, vol in volumes.items():
        item = volume_csv[name]
        ids = {k for k,a in artifacts.items() if a["delivery_volume"] == name}
        bound = {x for k in ids for x in artifacts[k]["case_ids"].split("|") if x}
        require(ids == set(item["artifacts"].split("|")) and vol["sha256"] == item["sha256"]
                and vol["bytes"] == int(item["bytes"]) and len(bound) == int(item["case_count"])
                and bound == set(filter(None,item["case_ids"].split("|"))), "volume: "+name)
    by_id = unique(cases,"case_id")
    require(set(source)==set(coverage)==set(audit)==set(by_id), "A120 membership")
    for k, c in by_id.items():
        item = coverage[k]
        require((item["catalog_id"],item["crate_name"],item["snapshot_batch"]) ==
                (c["a_id"],c["crate"],c["snapshot_batch"]), "case mismatch: "+k)
        for name, target in (("vulnerable_version","version"),("fixed_version","fixed_version")):
            require(item[name] == (c[target] or "未记录") or
                    (item[name] == "未记录" and not c["fixed_version"]), "version: "+k)
    require(len(missing)==290 and {(r["case_id"],r["artifact_type"]) for r in missing} ==
            {(k,t) for k,r in coverage.items() for t in COLUMNS+["original_cargo_project"]
             if t!="reference_fix_source" and r[t]=="False"}, "inconsistent missing audit")
    return volumes,artifacts,coverage,projects,source,audit,inventory


def member_name(name):
    require(name and "\\" not in name and not name.startswith("/") and
            all(p not in ("",".","..") for p in name.split("/")), "noncanonical member")
    return name


def plan(inventory, audit, artifacts, cases, table):
    # Match roles as a multiset so a repeated historical version cannot mask a missing one.
    expected = Counter((cid, role, e["artifact_id"], e["member"], e["sha256"], e["binding"])
                       for cid, roles in audit.items() for role, entries in roles.items() for e in entries)
    require(sum(expected.values())==87699, "member-role count")
    labels = {c["case_id"]:c["a_id"] for c in cases}
    wanted = {t["reference_sha256"] for t in table.values()}
    by_art = defaultdict(dict)
    all_roles, selected = set(), set()
    counts = Counter()
    for row in csv.DictReader(io.TextIOWrapper(io.BytesIO(inventory),encoding="utf-8-sig",newline="")):
        state = row["recovery_status"]
        counts[state]+=1
        bound = state=="recovered_case_bound"
        h = row["sha256"]
        # Content-address ONLY the release archive, never transfer test/log ownership.
        archive = h in wanted and "source_archive" in row["artifact_type"].split("|")
        if not bound and not archive:
            continue
        vol, path, name = row["recovered_path"].split("::")
        aid = row["artifact_id"]
        a = artifacts[aid]
        require((vol,path)==(a["delivery_volume"],a["delivery_member"]), "wrong archive")
        member_name(name)
        cid = row["case_id"]
        roles = tuple(filter(None,row["artifact_type"].split("|"))) if bound else ()
        if bound:
            require(labels[cid]==row["catalog_id"],"case mismatch")
        for role in roles:
            key=(cid,role,aid,name,h,row["binding_method"])
            require(expected[key]>0, "unexpected member or role")
            expected[key]-=1
            all_roles.add((cid,role,h))
            if vol in FILES:
                selected.add((cid,role,h))
        if vol not in FILES or not (roles or archive):
            continue
        entry = by_art[aid].setdefault(name,dict(size=int(row["file_size"]),sha256=h,links=set()))
        require((entry["sha256"],entry["size"])==(h,int(row["file_size"])), "conflicting member")
        if roles:
            entry["links"].add((cid,roles,row["binding_method"],json.loads(row["notes"])["fixed_arm"]))
    require(sum(counts.values())==213716 and not any(expected.values()), "inventory incomplete")
    require(selected==all_roles,"selected volumes omit distinct case/role/content records")
    return by_art,counts,len(selected)


def read_member(z, name, size, expected):
    info = z.getinfo(name)
    require(info.file_size==size and size<=650_000_000, "member size")
    data = z.read(info)
    require(sha(data)==expected, "member digest mismatch")
    return data


def verify_payloads(root, volumes, artifacts, by_art, store):
    observed = defaultdict(list)
    blobs, manifests, raw, evidence = set(), {}, {}, {}
    records = []
    for name in sorted(FILES):
        meta = volumes[name]
        path = locate(root,name)
        checked_file(path,meta["sha256"],meta["bytes"])
        items = [a for a in artifacts.values() if a["delivery_volume"]==name]
        members = 0
        with ZipFile(path) as outer:
            require(len(outer.namelist())==len(set(outer.namelist())), "duplicate volume member")
            for a in items:
                aid = a["artifact_id"]
                block = read_member(outer,a["delivery_member"],int(a["file_size"]),a["sha256"])
                if aid in (PARENT,APPEND):
                    manifests[aid]=block
                if aid not in by_art:
                    continue
                with ZipFile(io.BytesIO(block)) as inner:
                    names=Counter(inner.namelist())
                    for filename, spec in sorted(by_art[aid].items()):
                        require(names[filename]==1, "missing or repeated member: "+aid)
                        h=spec["sha256"]
                        b=read_member(inner,filename,spec["size"],h)
                        members+=1
                        if not b:
                            continue
                        if store and h not in blobs:
                            put(store/"objects"/h[:2]/h,b)
                        blobs.add(h)
                        if filename.rsplit("/",1)[-1] in ("Cargo.toml","Cargo.lock"):
                            raw[h]=b
                        if filename.endswith(".crate") or any("source_archive" in t for _,t,_,_ in spec["links"]):
                            evidence.setdefault(h,(aid,filename))
                        for cid,roles,binding,fixed in sorted(spec["links"]):
                            observed[cid].append((aid,filename,h,roles,binding,fixed))
        records.append(dict(name=name,bytes=meta["bytes"],sha256=meta["sha256"],
                            originals=len(items),members=members))
        print(name, len(items), members, flush=True)
    return observed, manifests, raw, evidence, records


def validate_sources(manifests, source, cases, table):
    originals={}
    for name,h,tiers in [(PARENT,PARENT_SHA256,{"A":89,"B":16,"C":21}),
                          (APPEND,APPEND_SHA,{"A":31})]:
        require(sha(manifests[name])==h, "wrong historical snapshot")
        records=[json.loads(s) for s in manifests[name].splitlines()]
        require(Counter(r["evidence_tier"] for r in records)==tiers, "tier counts")
        for k,r in unique(records,"case_id").items():
            require(k not in originals, "duplicate case in parent and append")
            originals[k]=r
    require({k:r for k,r in originals.items() if r["evidence_tier"]=="A"}==source,
            "historical snapshots diverge")
    for c in cases:
        k=c["case_id"]
        link(c,source[k],None,table[k])


def project_views(case, records, raw):
    """Locate the nearest ancestor manifest within the very same case AND archive."""
    paths = {(a,n):h for a,n,h,_,_,_ in records}
    projects = defaultdict(set)
    for aid,name,h,roles,_,_ in records:
        if "harness_entry" not in roles:
            continue
        for parent in PurePosixPath(name).parents:
            if (aid,str(parent/"Cargo.toml")) in paths:
                projects[aid,parent].add((str(PurePosixPath(name).relative_to(parent)),h))
                break
    output={}
    for (aid,parent),members in sorted(projects.items()):
        manifest=paths[aid,str(parent/"Cargo.toml")]
        lock=paths.get((aid,str(parent/"Cargo.lock")))
        info=inspect_project(case,raw[manifest],raw.get(lock),str(parent))
        key=sha(json.dumps([manifest,lock,sorted(members),info],sort_keys=True).encode())
        view=output.setdefault(key,dict(a_id=case["a_id"],view_sha256=key,manifest_sha256=manifest,
                                       lock_sha256=lock or "",entry_files=len(members),**info,instances=[]))
        view["instances"].append({"artifact_id":aid,"root":str(parent)})
    return [output[k] for k in sorted(output)]


def roles_of(records):
    roles=defaultdict(set)
    for _,_,h,types,_,_ in records:
        for t in types:
            if h!=EMPTY:
                roles[t].add(h)
    return roles


def pins_for(record):
    from parent_manifest import hashes
    return set().union(*(hashes(record.get(k)) for k in
                         ("repair_input_trigger_sha256","sanitized_trigger_sha256","harness_hashes")))


def decision(c, entry, views, differences, report, fixed, control):
    if not entry:
        return "locate_entry"
    if not views:
        return "locate_original_manifest"
    if not c["harness_projects"] and not any(v["binding"]=="old" for v in views):
        return "review_version_binding"
    if c["track"]=="compile":
        return "review_compile_pair"
    if not c["harness_projects"]:
        return "stage_recovered_project"
    if control!="matched":
        return differences
    if not report:
        return "review_original_diagnostic"
    if not fixed:
        return "review_reference_evidence"
    return "review_pair_and_controls"


def csv_bytes(rows, fields=None):
    stream=io.StringIO()
    w=csv.DictWriter(stream,fieldnames=fields or list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return stream.getvalue().encode()


def json_bytes(data):
    return (json.dumps(data,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()


def summarize(cases,table,source,coverage,project_ids,observed,raw,evidence,records,
              status,unique_roles,reference,store=None,corrections=None):
    corrections=corrections or {}
    from recovered_binding import bind
    from stage import sums
    from reference_controls import verify as verify_reference
    index=sums()
    paired={r["a_id"]:r["status"] for r in verify_reference()}
    require(len(paired)==15, "incomplete control comparison")
    base=unique(read_csv(DATA/"readiness.csv"),"a_id")
    extra={r["a_id"] for r in verify_extra(SAVED)}
    results,views_table,refs=[],[],[]
    missing=unique(read_csv(DATA/"recovery.csv"),"a_id")
    split={}
    for c in cases:
        k=c["case_id"]
        label=c["a_id"]
        t=table[k]
        r=roles_of(observed[k])
        require(c["source_sha256"] in r["source_archive"],"source missing: "+label)
        h=t["reference_sha256"]
        # A matched binary release has no case-specific behavior attached to it.
        ref_name=f'{c["crate"]}-{c["reference_endpoint"]}.crate'
        origin="supplement"
        if h in evidence:
            origin="same_case_label" if h in r["reference_fixed_source_archive"] else (
                    "same_case_digest" if h in r["source_archive"] else "release_digest")
        if (reference/ref_name).exists() or origin=="supplement":
            checked_file(reference/ref_name,h)
        if origin=="supplement":
            if store and not (store/"objects"/h[:2]/h).exists():
                put(store/"objects"/h[:2]/h,(reference/ref_name).read_bytes())
        refs.append(dict(a_id=label,case_id=k,crate=c["crate"],endpoint=c["reference_endpoint"],
                         fixed_version=c["fixed_version"] or "",origin=origin,
                         artifact_id=evidence[h][0] if h in evidence else "",sha256=h))
        entries=r["harness_entry"]
        projects=project_views({**c,"reference_sha256":h},observed[k],raw)
        require(bool(projects)==(k in project_ids or label in corrections and label!="A-045"),"missing recovered project")
        require(bool(c["harness_projects"])==(label not in missing), "v1 set")
        require(not c["harness_projects"] or projects, "v1 regression")
        pins=pins_for(source[k])
        require(pins<=entries,"historical entry digest mismatch: "+label)
        for col in ("harness_entry","functional_test","reference_fix_patch"):
            for key in r[col]:
                require(split.setdefault((col,key),c["split_group"])==c["split_group"],
                        "cross-group evidence: "+label)
        row=base[label]
        ctrl="matched" if label in extra else row["legal_control"]
        queue=decision(c,entries,projects,row["next_step"],r["miri_ub_report"],
                       r["fixed_arm_raw_evidence"],ctrl)
        kind="v1" if c["harness_projects"] else (
              "project" if projects else "entry_only" if entries else "missing")
        if label=="A-045" and label in corrections:
            require(kind=="entry_only", "unexpected builder project")
            kind="builder_record"
            queue="review_builder_record"
        bound=[]
        for view in projects:
            meta={"state":"not_applicable","manifest_sha256":""}
            if kind=="project" and view["binding"]=="old" and view["layout"]=="direct":
                meta=bind(c,view,raw,store/"bindings"/label if store else None,index)
                bound.append(meta["state"])
            views_table.append({**{key:v for key,v in view.items() if key!="instances"},
                                "occurrences":len(view["instances"]),"relocation":meta["state"],
                                "relocated_sha256":meta["manifest_sha256"]})
        if kind=="project" and not bound and any(v["layout"]=="inline" for v in projects):
            queue="review_inline_tests"
        if kind=="project" and label=="A-081":
            queue="review_local_patch"
        if bound:
            if "metadata_bound" in bound:
                queue="review_compile_pair" if c["track"]=="compile" else "check_recovered_layout"
            else:
                queue="review_supplemental_deps"
        refctrl=paired.get(label,"not_run")
        require((ctrl=="matched")==bool(label in paired), "missing control status")
        if refctrl=="metadata_blocked":
            queue="resolve_reference_deps"
        elif refctrl=="compile_failed":
            queue="review_legal_api_change"
        # Empty files, diagnostic role labels and shared bytes are never approvals.
        distinct=r["functional_test"]-entries
        results.append(dict(a_id=label,case_id=k,crate=c["crate"],version=c["version"],
            track=c["track"],split_group=c["split_group"],v1_priority=missing.get(label,{}).get("priority",""),
            reported_project=coverage[k]["original_cargo_project"],reported_entry=coverage[k]["harness_entry"],
            evidence_basis=corrections.get(label,{}).get("basis","inventory"),recovery=kind,entry_hashes=len(entries),historical_pins=len(pins),project_views=len(projects),
            old_views=sum(v["binding"]=="old" for v in projects),
            reference_views=sum(v["binding"]=="reference" for v in projects),
            direct_checks="|".join(sorted(set(bound))),ub_log_hashes=len(r["miri_ub_report"]),
            functional_hashes=len(r["functional_test"]),distinct_from_entries=len(distinct),
            overlaps_entry=len(entries&r["functional_test"]),fixed_arm_hashes=len(r["fixed_arm_raw_evidence"]),
            reference_archive=origin,old_legal_control=ctrl,reference_legal_control=refctrl,
            target_pair_replay="not_run",eligible="no",next_step=queue))
        if store:
            detail=dict(case_id=k,source_sha256=c["source_sha256"],reference_sha256=h,
                        projects=projects,review_status="held",
                        reference_origin=evidence.get(h,("supplement",ref_name)),members=[
                            dict(artifact_id=a,member=n,sha256=d,roles=tags,binding=method,fixed_arm=fixed)
                            for a,n,d,tags,method,fixed in sorted(observed[k])])
            put(store/"cases"/label/"index.json",json_bytes(detail))
    require(len(results)==120 and len(records)==19 and sum(x["originals"] for x in records)==431,
            "incomplete snapshot")
    primary=[r for r in results if r["track"]=="runtime" and r["project_views"] and
             r["ub_log_hashes"] and r["distinct_from_entries"] and r["fixed_arm_hashes"]]
    summary=dict(material_commit=MATERIAL_COMMIT,inventory_sha256=INVENTORY_SHA,
        audit_sha256=AUDIT_SHA,inventory_rows=sum(status.values()),inventory_status=status,
        distinct_case_role_hashes_including_empty=unique_roles,
        checked_members=sum(x["members"] for x in records),volumes=len(records),
        volume_bytes=sum(x["bytes"] for x in records),originals=sum(x["originals"] for x in records),
        release_pairs=len(results),distinct_reference_releases=len({x["sha256"] for x in refs}),
        reference_sources=Counter(r["origin"] for r in refs),
        recovery=Counter(r["recovery"] for r in results),
        corrections=Counter(r["basis"] for r in corrections.values()),
        reported_projects=len(project_ids),reported_entries=sum(r["harness_entry"]=="True" for r in coverage.values()),
        reported_ub_logs=sum(r["miri_ub_report"]=="True" for r in coverage.values()),
        tracks=Counter(r["track"] for r in results),binding=Counter(v["binding"] for v in views_table),
        split_groups=len({r["split_group"] for r in results}),
        cases_with_entry=sum(bool(r["entry_hashes"]) for r in results),
        cases_with_project=sum(bool(r["project_views"]) for r in results),
        material_review_groups=len({r["split_group"] for r in primary}),
        historical_coverage_corrections=len(corrections),
        cases_with_builder_record=sum(r["recovery"]=="builder_record" for r in results),
        historical_pins=sum(r["historical_pins"] for r in results),
        cases_with_ub_log=sum(bool(r["ub_log_hashes"]) for r in results),
        cases_with_functional=sum(bool(r["functional_hashes"]) for r in results),
        cases_with_entry_test_overlap=sum(bool(r["overlaps_entry"]) for r in results),
        cases_with_distinct_functional=sum(bool(r["distinct_from_entries"]) for r in results),
        cases_with_fixed_arm=sum(bool(r["fixed_arm_hashes"]) for r in results),
        old_legal_controls=sum(r["old_legal_control"]=="matched" for r in results),
        reference_legal_controls=Counter(paired.values()),
        relocated_new_views=Counter(v["relocation"] for v in views_table),
        relocated_new_cases=sum("metadata_bound" in r["direct_checks"] for r in results),
        material_review_candidates=len(primary),next_steps=Counter(r["next_step"] for r in results),
        eligible=0)
    audit_fields=["a_id","case_id","track","split_group","source_sha256","reviewer"]
    return {"summary.json":json_bytes(summary),"cases.csv":csv_bytes(results),
            "project-views.csv":csv_bytes(views_table),"reference-archives.csv":csv_bytes(refs),
            "volumes.csv":csv_bytes(records),"review-queue.csv":csv_bytes(primary,list(results[0])),
            "corrections.csv":csv_bytes([corrections[k] for k in sorted(corrections)],
               ["a_id","artifact_id","basis","checked_members","member_set_sha256"]),
            "scored.csv":csv_bytes([],audit_fields)}


def verify_reported(cases,coverage,project_ids,observed,raw):
    for c in cases:
        k=c["case_id"]
        r=roles_of(observed[k])
        projects=project_views(c,observed[k],raw)
        require(bool(projects)==(k in project_ids)==(coverage[k]["original_cargo_project"]=="True"),
                "project count differs: "+c["a_id"])
        for col in COLUMNS:
            require(bool(r[col])==(coverage[k][col]=="True"),"coverage differs: "+c["a_id"]+" "+col)


def build(root,reference,store):
    from verify import validate
    validate()
    cases,table=endpoints()
    v,a,coverage,project_ids,source,audit,inventory=audit_snapshot(root,cases)
    require(set(v)==FILES,"unexpected volume list")
    work,state,count=plan(inventory,audit,a,cases,table)
    observed,manifests,raw,evidence,records=verify_payloads(root,v,a,work,store)
    validate_sources(manifests,source,cases,table)
    verify_reported(cases,coverage,project_ids,observed,raw)
    from reconcile import correct
    corrections=correct(root,a,source,cases,table,observed,raw,store)
    return summarize(cases,table,source,coverage,project_ids,observed,raw,evidence,
                     records,state,count,reference,store,corrections)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("materials",type=Path)
    parser.add_argument("reference",type=Path,help="additional registry archives")
    parser.add_argument("--private-out",type=Path,help="new evaluator-only store outside this checkout")
    parser.add_argument("--write",action="store_true",help="regenerate derived public metadata")
    args=parser.parse_args()
    dest=args.private_out.resolve() if args.private_out else None
    if dest:
        require(not dest.exists() and dest!=HERE.parent and HERE.parent not in dest.parents,
                "choose a fresh external directory")
        dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent if dest else None) as tmp:
        private=Path(tmp)/"store" if dest else None
        reports=build(args.materials,args.reference,private)
        if args.write:
            RESULT.mkdir(exist_ok=True)
        for name,b in reports.items():
            if args.write:
                (RESULT/name).write_bytes(b)
            else:
                require((RESULT/name).read_bytes()==b,"outdated snapshot: "+name)
        if dest:
            put(private/".gitignore", b"*\n")
            private.chmod(0o700)
            require(not dest.exists(),"destination changed")
            private.rename(dest)
    print(reports["summary.json"].decode())


if __name__=="__main__":
    main()
