"""Reconcile archived project metadata with phase outcomes. Nothing from the archive executes."""
from collections import Counter
import csv
import io
import json
from pathlib import PurePosixPath as Posix
from zipfile import ZipFile
from binding import EX, HERE, IDS, prior, sha, require, digest, module


def as_csv(rows):
    out=io.StringIO()
    writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("utf-8-sig")


HIST=module(EX/"p5/compile/audit.py","adf12a5de44d8e989038ebeb300fc6057be6991557c31042c9d945e99d46fd96")
VERSION={"rustc":"rustc 1.90.0-nightly (adcb3d3b4 2025-07-31)",
         "cargo":"cargo 1.90.0-nightly (9b296973b 2025-07-25)",
         "miri":"miri 0.1.0 (adcb3d3b4c 2025-07-31)"}
HOST="x86_64-unknown-linux-gnu"
OLD_ENV="nightly-2025-08-01"
VOLUME="Miragent-Recovered-Evaluator-Evidence-part15.zip"
VOLUME_PIN="dfc272c07da25e130f712c8da4beb8afc2dbd932140a18964308822e688cc010"


def trace(z,cid,ep):
    # The previous checker validates subject and client source digests, diagnostic
    # locations, archived commands, control assertions, and output SHA-256s.
    HIST.audit_one(cid,z,ep)
    files=z.namelist()
    docs={}
    for p in files:
        if p.endswith(".json"):
            blob=z.read(p)
            if Posix(p).name in (*HIST.SUMMARIES,"toolchain-versions.json") or (b'"stdout_sha256"' in blob and b'"metadata"' in blob):
                docs[p]=json.loads(blob)
    versions=prior.one(d for k,d in docs.items() if Posix(k).name=="toolchain-versions.json")
    require(versions["case_id"]==ep["case_id"] and versions["versions"]==VERSION
            and versions["rustup_toolchain"]==OLD_ENV and versions["toolchain"]==OLD_ENV+"-"+HOST,"environment")
    graphs={}
    for p in files:
        if not (p.endswith(".stdout") or p.endswith("/stdout.txt")):
            continue
        content=z.read(p)
        if b'"workspace_members":[' not in content:
            continue
        graph=json.loads(content)
        wd=graph["workspace_root"]
        rec=prior.one(d for d in docs.values() if isinstance(d,dict) and d.get("stdout_sha256")==sha(content))
        require(wd==rec["cwd"] and wd not in graphs and rec["returncode"]==0 and
                not rec.get("timed_out") and not rec["native_candidate_execution"] and
                all(a in str(rec["command"]) for a in ("metadata","--offline","--locked")),"metadata receipt")
        pkgs={k["id"]:k for k in graph["packages"]}
        root=graph["resolve"]["root"]
        require(len(graph["workspace_members"])==1 and graph["workspace_members"]==[root]
                and pkgs[root]["manifest_path"]==wd+"/Cargo.toml" and
                all(k["source"] is None for k in pkgs.values()),"package root")
        simplified={}
        for node in graph["resolve"]["nodes"]:
            pkg=pkgs[node["id"]]
            children=sorted(pkgs[v]["name"] for v in node["dependencies"])
            if node["id"]==root:
                require(children==[ep["crate"]],"subject not direct")
                continue
            # Recover actual historical metadata location using 3 path components.
            # P5.2 already checks all same-release package copies byte by byte.
            key=Posix(pkg["manifest_path"])
            manifest=prior.one(k for k in files if k.endswith("/"+"/".join(key.parts[-3:])))
            package=prior.tomllib.loads(z.read(manifest).decode())["package"]
            require(package["name"]==pkg["name"] and package["version"]==pkg["version"],"package mismatch")
            simplified[pkg["name"]]=dict(version=pkg["version"],features=sorted(node["features"]),dependencies=children)
        require(len(simplified)==len(pkgs)-1 and ep["crate"] in simplified,"unexpected graph")
        graphs[wd]=(simplified,sha(content))
    require(len(graphs)==(5 if cid=="A-119" else 6),"metadata count")
    outputs=[]
    for ordinal,name in enumerate(HIST.SUMMARIES):
        if ordinal==1 and cid=="A-119":continue
        doc=prior.one(d for f,d in docs.items() if f.endswith("/"+name))
        rows=doc.get("receipts",doc.get("runs"))
        for row in rows:
            role="legal_archive" if ordinal==2 else "optin" if "optin" in row["label"] else "target"
            arm="old" if "vulnerable" in row["label"] else "reference"
            version=ep["version" if arm=="old" else "reference_endpoint"]
            wd=row["cwd"]
            reduced,graph_hash=graphs[wd]
            path=prior.one(n for n in files if n.endswith("/"+"/".join(Posix(wd).parts[-2:])+"/Cargo.toml"))
            manifest=z.read(path)
            lock=z.read(path[:-10]+"Cargo.lock")
            spec=prior.tomllib.loads(manifest.decode())["dependencies"][ep["crate"]]
            features=sorted(spec.get("features",[]))
            s=reduced[ep["crate"]]
            require(s["version"]==version and spec["default-features"] is False and s["features"]==features,
                    "manifest vs activated features")
            require((features==["std"] if cid=="A-075" else len(features)==int(role=="optin")),
                    "package feature count")
            expected=[]
            if cid=="A-075":
                expected=["conquer-util"]
                require(reduced["conquer-util"]==dict(version="0.3.0",features=["back-off"],dependencies=[]),
                        "non-subject dependency")
            require(s["dependencies"]==expected and len(reduced)==1+len(expected),"dependency graph")
            env=row.get("env",{})
            tt=env.get("RUSTUP_TOOLCHAIN")
            require(not tt or tt in {versions["toolchain"],OLD_ENV},"toolchain declaration")
            require(bool(tt)==(cid=="A-119" and role!="legal_archive"),"unexpected toolchain coverage")
            step="miri_test" if role=="legal_archive" else "cargo_check"
            scope="archive_controls" if role=="legal_archive" else cid+f"-C{ordinal+1:02d}"
            status="pass" if step=="miri_test" else "accepted" if row["returncode"]==0 else "rejected"
            outputs.append(dict(a_id=cid,scenario_id=scope,role=role,arm=arm,
                        round=row["round"],phase=step,result=status,exit_code=row["returncode"],
                        version=version,profile="no_release_flag",host_record=HOST,
                        toolchain_evidence="run_env_and_bundle" if tt else "bundle_only",
                        defaults="off",feature_scope="std" if cid=="A-075" else "opt_in" if features else "none",
                        tree_borrows="yes" if step=="miri_test" else "n/a",seed="unverified" if step=="miri_test" else "n/a",
                        legal_test_count=row.get("semantic_control_test_count",0),
                        manifest_sha256=sha(manifest),lock_sha256=sha(lock),metadata_sha256=graph_hash,
                        resolved_non_client_sha256=digest(reduced),receipt_sha256=digest(row)))
    require(Counter(x["metadata_sha256"] for x in outputs)==Counter({h:3 for unused,h in graphs.values()}),"round linkage")
    return outputs


def full():
    eps=prior.endpoints()
    prior.validate(prior.MATERIAL)
    idx=prior.pin(prior.MATERIAL/"inventory-and-report/Miragent-Recovery-Archive-Index.csv",
                  "24f083d11b8824dbfae876872dc5229a775381befa9f8d69ebf7eefd1f9e1f6a")
    inventory=list(csv.DictReader(io.StringIO(idx.decode('utf-8-sig'))))
    raw=prior.pin(prior.MATERIAL/"materials"/VOLUME,VOLUME_PIN)
    output=[]
    with ZipFile(io.BytesIO(raw)) as src:
        for cid in IDS:
            name,checksum=prior.ART[cid]
            row=prior.one(r for r in inventory if r["artifact_id"]==name)
            blob=src.read(row["delivery_member"])
            require(sha(blob)==checksum==row["sha256"],"original identity")
            with ZipFile(io.BytesIO(blob)) as z:
                output.extend(trace(z,cid,eps[cid]))
    return sorted(output,key=lambda x:(x["a_id"],x["role"],x["scenario_id"],x["arm"],x["round"]))


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create",action="store_true")
    args=p.parse_args()
    dest=HERE/"history.csv"
    raw=as_csv(full())
    if args.create:
        with dest.open("xb") as f:f.write(raw)
    require(dest.read_bytes()==raw,"changed historical matrix")
    print("33 archived records linked to 11 project graphs. No target executed.")
