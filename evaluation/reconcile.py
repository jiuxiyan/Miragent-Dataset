"""Reconcile missing ownership metadata from pinned archives. No program execution."""
import io
import json
from collections import Counter,defaultdict
from pathlib import PurePosixPath
from zipfile import ZipFile

from project_audit import inspect_project
from stage import HERE, require, sha, put


def names_by_hash(archive):
    names=archive.namelist()
    index={sha(n.encode()):n for n in names}
    require(len(index)==len(names), "ambiguous original member")
    return index


def nearest(archive, file):
    for p in PurePosixPath(file).parents:
        if str(p/"Cargo.toml") in archive.NameToInfo:
            return p
    raise ValueError("entry outside a Cargo project")


def claim(archive, case, file, endpoint):
    folder=nearest(archive,file)
    names=[str(folder/n) for n in ("Cargo.toml","Cargo.lock")]
    manifest,lock=(archive.read(n) for n in names)
    desc=inspect_project(case,manifest,lock,str(folder))
    require(desc["binding"]==endpoint and desc["lock_state"]=="linked" and
            desc["layout"]=="direct", "old/reference lock discrepancy: "+case["a_id"])
    return names


def historical_jobs(archive, source, case):
    """The run list is pinned both as a JSON artifact and as a canonical jobs array."""
    root="xxhash-preflight-v1/"
    audit=archive.read(root+"review/independent-technical-audit-v2.json")
    jobs=archive.read(source["selected_jobs_file"])
    require(sha(audit)==source["technical_audit_sha256"] and
            sha(jobs)==source["selected_jobs_sha256"],"historical manifest mismatch")
    doc=json.loads(audit)
    pairs=json.loads(jobs)["jobs"]
    require(doc["case_id"]==case["case_id"] and doc["one_root"] is True and
            doc["endpoints"]["old"]==case["crate"]+" "+case["version"] and
            doc["endpoints"]["new"]==case["crate"]+" "+case["reference_endpoint"],
            "historical endpoints")
    require(sha(json.dumps(pairs,sort_keys=True).encode())==doc["selected_jobs_sha256"]
            and len({r["name"] for r in pairs})==len(pairs)==72, "invalid job list")
    b1,b2=(archive.read(root+f"review/input-binding-v{n}.json") for n in (1,2))
    require(json.loads(b2)["source_binding_v1_sha256"]==sha(b1), "binding chain")
    bindings={sha(b):json.loads(b)["files"] for b in (b1,b2)}
    counts=Counter()
    additions={}
    keys=("name","endpoint","mode","binary","engine","seed","kind","returncode","log_sha256")
    for job in pairs:
        name=root+"processes/"+job["name"]
        log=archive.read(name)
        receipt=archive.read(name+".receipt.json")
        require(sha(log)==job["log_sha256"] and sha(receipt)==job["receipt_sha256"],"receipt digest")
        r=json.loads(receipt)
        require(all(r[k]==job[k] for k in keys) and r["timeout"] is False and
                r["matches_expected"] is True and r["input_binding_before"] is True and
                r["input_binding_after"] is True and r["input_binding_sha256"] in bindings,
                "job receipt mismatch")
        if (r["endpoint"],r["mode"],r["kind"])==("old","miri","old_ub"):
            counts[r["binary"]]+=1
            require(b"Undefined Behavior" in log,"missing diagnostic marker")
            additions[name]=("miri_ub_report","raw_run_log")
    require(len(counts)==2 and set(counts.values())=={6},"expected two historical scenarios")
    for side, endpoint in (("old","old"),("new","reference")):
        for binary in counts:
            name=root+"inputs/harnesses-v1/"+side+"/src/bin/"+binary+".rs"
            files=claim(archive,case,name,endpoint)
            for n in [name,*files]:
                require(all(binding[n[len(root):]]==sha(archive.read(n)) for binding in bindings.values()),
                        "bound member digest mismatch")
            additions[name]=("harness_entry",)
    return additions


def builder_history(archive, case, owners):
    """Bind the historical builder outputs, keeping them separate from original projects."""
    require(case["a_id"]=="A-045" and case["crate"]=="rustdx","builder identity")
    base="batch-evidence/"+case["snapshot_batch"]+"/integration-v1/jobs/"
    records={}
    for side,role in (("old","old"),("new","reference")):
        for engine in ("sb","tb"):
            job=base+side+"-"+engine+"/"
            path=job+"result/"
            receipt=json.loads(archive.read(path+"builder-receipt.json"))
            digest=case["source_sha256" if side=="old" else "reference_sha256"]
            version=case["version" if side=="old" else "reference_endpoint"]
            require(receipt["endpoint"]==side and receipt["engine"]==engine and
                    receipt["rustdx_version"]==version and receipt["source_archive_sha256"]==digest
                    and receipt["inputs_unchanged"] is True and
                    receipt["package_source_unchanged_after_overlay"] is True, "builder metadata")
            overlay={} if side=="old" else {"new.crate":digest}
            require(receipt["evaluation_overlay_sha256"]==overlay, "unexpected reference overlay")
            inputs=receipt["input_sha256"]
            require(inputs["package.crate"]==case["source_sha256"] and
                    owners[inputs["trigger.rs"]]=={case["case_id"]} and
                    all(sha(archive.read(job+"inputs/"+n))==inputs[n]
                        for n in ("trigger.rs","package.crate","input.json")), "builder inputs")
            post=json.loads(archive.read(path+"source-post.json"))
            require(receipt["completed"] is True and
                    receipt["actual_Miragent_consumer_tested"] is False and
                    post["generated_trigger_sha256"]==inputs["trigger.rs"] and
                    post["generated_manifest_sha256"]==sha(archive.read(path+"generated-Cargo.toml")) and
                    post["generated_lock_sha256"]==sha(archive.read(path+"generated-Cargo.lock")),
                    "builder post-checks")
            if side=="new":
                require(sha(archive.read(job+"evaluation/new.crate"))==digest, "reference bytes")
            records[path+"source-post.json"]=("audit_or_receipt",)
            desc=inspect_project(case,archive.read(path+"generated-Cargo.toml"),
                                 archive.read(path+"generated-Cargo.lock"),path)
            require(desc["binding"]==role and desc["lock_state"]=="linked","builder lock")
            for n in ("generated-Cargo.toml","generated-Cargo.lock","builder-receipt.json"):
                records[path+n]=("builder_record",)
            run=path+"miri-run/"
            run_meta=json.loads(archive.read(run+"receipt.json"))
            log=archive.read(run+"stderr")
            require(run_meta["stderr_sha256"]==sha(log) and not run_meta["timed_out"]
                    and run_meta["exit_code"]==receipt["miri_exit_code"],"builder output")
            records[run+"receipt.json"]=("audit_or_receipt",)
            if side=="old":
                require(receipt["expected_old_ub_confirmed"] is True and
                        b"Undefined Behavior" in log,"incomplete original diagnostic")
                records[run+"stderr"]=("miri_ub_report","raw_run_log")
            else:
                records[run+"receipt.json"]=("audit_or_receipt","fixed_arm_raw_evidence")
            records[job+"inputs/trigger.rs"]=("harness_entry",)
    return records


def correct(root, artifacts, source, cases, table, observed, raw, store):
    """Case membership cannot follow a filename, dependency name or a shared release alone."""
    pairs=json.loads((HERE/"recovery_pairs.json").read_bytes())
    by_label={c["a_id"]:dict(c,reference_sha256=table[c["case_id"]]["reference_sha256"]) for c in cases}
    owners=defaultdict(set)
    for cid,entries in observed.items():
        for _,_,h,roles,_,_ in entries:
            if "harness_entry" in roles:
                owners[h].add(cid)
    groups=defaultdict(list)
    for label,spec in pairs.items():
        groups[spec[0]].append(label)
    groups["ART-0129"].append("A-006")
    groups["ART-0069"].append("A-054")
    groups["ART-0053"].append("A-045")
    receipts={}
    for aid,labels in groups.items():
        art=artifacts[aid]
        path=root/art["delivery_volume"]
        if not path.exists():
            path=root/"materials"/art["delivery_volume"]
        with ZipFile(path) as outer:
            block=outer.read(art["delivery_member"])
        require(sha(block)==art["sha256"],"archive changed")
        with ZipFile(io.BytesIO(block)) as archive:
            names=names_by_hash(archive)
            for label in labels:
                case=by_label[label]
                cid=case["case_id"]
                provenance=source[cid]
                additions={}
                if label=="A-045":
                    reason="builder_receipts"
                    additions=builder_history(archive,case,owners)
                elif label=="A-054":
                    reason="pinned_jobs"
                    additions=historical_jobs(archive,provenance,case)
                else:
                    if label=="A-006":
                        reason="parent_paths"
                        old,control=provenance["poc_path"],provenance["semantic_test_path"]
                        # The original and sanitized programs differ. The reference
                        # file is a semantic control, not an identical paired input.
                        require(sha(archive.read(old)) not in owners, "unexpected neutral alias")
                        new=str(PurePosixPath(control).with_name(PurePosixPath(old).name))
                        other=str(PurePosixPath(old).with_name(PurePosixPath(control).name))
                        require(archive.read(new)==archive.read(old) and
                                archive.read(control)==archive.read(other) and
                                archive.read(control)!=archive.read(old), "parent role mismatch")
                        additions[control]=additions[other]=("functional_test",)
                        additions[new]=("harness_entry",)
                    else:
                        reason="paired_digest"
                        old,new=[names[h] for h in pairs[label][1:]]
                        same=sha(archive.read(old))
                        require(same!=sha(b"") and same==sha(archive.read(new)) and
                                owners[same]=={cid}, "ambiguous or mismatched entry digest")
                        additions[new]=("harness_entry",)
                    require(old!=new, "missing second endpoint")
                    additions[old]=("harness_entry",)
                    for file,side in ((old,"old"),(new,"reference")):
                        for n in claim(archive,case,file,side):
                            additions[n]=("environment",)
                digests=[]
                for name,roles in sorted(additions.items()):
                    b=archive.read(name)
                    require(bool(b), "empty supplement")
                    h=sha(b)
                    if store and not (store/"objects"/h[:2]/h).exists():
                        put(store/"objects"/h[:2]/h,b)
                    if "environment" in roles:
                        raw[h]=b
                    existing=[x for x in observed[cid] if x[:2]==(aid,name)]
                    require(all(x[2]==h for x in existing),"conflicting original")
                    if not existing or not set(roles).issubset(existing[0][3]):
                        observed[cid].append((aid,name,h,roles,reason,
                            "/new/" in name or "/jobs/new-" in name or
                            (label not in ("A-045","A-054") and nearest(archive,name)==nearest(archive,new))))
                    digests.append([sha(name.encode()),h,roles])
                receipts[label]=dict(a_id=label,artifact_id=aid,basis=reason,
                    checked_members=len(additions),member_set_sha256=sha(json.dumps(digests).encode()))
    return receipts
