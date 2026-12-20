"""Join a private, pinned parent manifest to A120 without executing its contents."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
PARENT_SHA256 = "3904f7a9c432a00ca504463e9d51a97bd00596e946a74ffdcbc19c057939b14f"
INDEX_COMMIT = "33fe58e159f5800ef66f6908d7fb9608fde48121"
HEX = re.compile(r"[0-9a-f]{64}")
ZIP_NAME = re.compile(r"[\w.-]+\.zip\b", re.I)
ARCHIVE_FIELDS = ("package_releases", "published_archive_checks")


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def unique(rows, key):
    records = {x[key]: x for x in rows}
    ensure(len(records) == len(rows) and all(records), "missing or duplicate " + key)
    return records


def endpoints():
    cases = [json.loads(s) for s in (DATA / "cases.jsonl").read_text(encoding="utf8").splitlines()]
    table = unique(read_csv(DATA / "endpoints.csv"), "case_id")
    ensure(len(unique(cases, "case_id")) == len(table) == 120, "case count")
    by_release = {}
    for c in cases:
        t = table[c["case_id"]]
        for k in ("a_id", "crate", "version", "source_sha256", "reference_endpoint", "fixed_version"):
            ensure((c[k] or "") == t[k], c["a_id"] + " inconsistent " + k)
        for k, field in (("version", "source_sha256"), ("reference_endpoint", "reference_sha256")):
            key = (c["crate"], c[k])
            ensure(HEX.fullmatch(t[field]) and by_release.setdefault(key, t[field]) == t[field],
                   "invalid or conflicting archive SHA-256")
    return cases, table


def release_checks(row, version):
    found = []
    for key in ARCHIVE_FIELDS:
        container = row.get(key)
        if not container:
            continue
        if isinstance(container, list):
            candidates = [v for v in container if v.get("version") == version]
        else:
            candidates = [container[version]] if version in container else []
        for x in candidates:
            ensure(x.get("version", version) == version, "release key mismatch")
            for field in ("sha256", "archive_sha256"):
                if x.get(field):
                    found.append((key + "." + field, x[field]))
    ensure(found and len({x[1] for x in found}) == 1 and HEX.fullmatch(found[0][1]),
           "absent, ambiguous or conflicting archive hashes")
    return found


def pointer(value):
    # Treat historical locations as text, never as paths to read or execute.
    if not isinstance(value, str):
        return None
    if "/output/miragent/" in value:
        value = value.split("/output/miragent/", 1)[-1]
    if value.startswith("/"):
        match = re.search(r"/(batch-(?:\d{8}-)?\d{3}/.+)$", value)
        value = match.group(1) if match else value.rsplit("/",1)[-1]
    return value or None


def hashes(obj):
    if isinstance(obj, dict):
        return set().union(*(hashes(v) for v in obj.values()))
    if isinstance(obj, list):
        return set().union(*(hashes(v) for v in obj))
    return {obj} if isinstance(obj, str) and HEX.fullmatch(obj) else set()


def link(c, record, line, expected):
    cid = c["a_id"]
    ensure(c["case_id"] == record["case_id"] and c["crate"] == record["crate_name"], cid+" identity")
    ensure(c["snapshot_batch"] == record["snapshot_batch"], cid+" snapshot")
    ensure(c["fixed_version"] == record.get("fixed_version"), cid+" fixed version")
    for field, primary, alternate, h in (
        ("version","vulnerable_version","vulnerable_validation_version","source_sha256"),
        ("reference_endpoint","fixed_version","fixed_validation_version","reference_sha256"),
    ):
        values = {record.get(k) for k in [primary,alternate] if record.get(k)}
        ensure(values == {c[field]}, cid+" endpoint")
        ensure(release_checks(record,c[field])[0][1] == expected[h], cid+" "+h)
    ensure(record.get("main_set_frozen") is False, cid+" historical freeze flag changed")
    deliv = record.get("repair_input_delivery_status") or ""
    cumulative = re.search(r"B\d{3}(?!\d)",deliv) if "cumulative" in deliv.lower() else None
    diagnostic = next((k for k in ("miri_failure_excerpt","old_diagnostic") if record.get(k)),None)
    pins = {k:sorted(hashes(record.get(k))) for k in (
        "repair_input_trigger_sha256","sanitized_trigger_sha256","harness_hashes",
        "input_binding_sha256","input_bindings","semantic_test_sha256",
        "technical_audit_sha256","selected_jobs_sha256")}
    pointer_fields = ("poc_path","semantic_test_path","artifact_poc_path",
                      "artifact_semantic_test_path","evidence_directory","artifact_evidence_directory",
                      "test_visibility_manifest","build_consumer_contract",
                      "technical_audit_file","selected_jobs_file","evaluator_evidence_package")
    paths = {k:pointer(record.get(k)) for k in pointer_fields if record.get(k)}
    return {"a_id":cid,"case_id":c["case_id"],"parent_line":line,"crate":c["crate"],
            "version":c["version"],"reference_endpoint":c["reference_endpoint"],
            "fixed_version":c["fixed_version"],"source_sha256":expected["source_sha256"],
            "reference_sha256":expected["reference_sha256"],"track":c["track"],
            "snapshot_batch":c["snapshot_batch"],"last_validation_batch":record.get("last_validation_batch"),
            "historical_input_included":record.get("repair_input_included"),
            "historical_input_staged":record.get("repair_input_staged"),
            "cumulative_hint":cumulative.group(0) if cumulative else None,
            "historical_package_mentions":sorted(set(ZIP_NAME.findall(json.dumps(record)))),
            "original_projects_in_snapshot":c["harness_projects"],"locations":paths,
            "role_separated_digests":{k:v for k,v in pins.items() if v},
            "historical_diagnostic_field":diagnostic,
            "historical_excerpt":record.get(diagnostic) if diagnostic else None,
            "full_diagnostic_recovered":False,"new_harness_recovered":False}


def join(path,cases,table):
    ensure(digest(path) == PARENT_SHA256, "unexpected parent snapshot")
    source=[json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    counts=Counter(r["evidence_tier"] for r in source)
    ensure(counts == {"A":89,"B":16,"C":21}, "tier counts")
    unique(source,"case_id")
    selected={r["case_id"]:(i,r) for i,r in enumerate(source,1) if r["evidence_tier"]=="A"}
    ensure(set(selected) == {c["case_id"] for c in cases if c["snapshot_batch"]!="B20261125-248"},
           "parent subset mismatch")
    output=[]
    for c in cases:
        k=c["case_id"]
        if k in selected:
            line,r=selected[k]
            output.append(link(c,r,line,table[k]))
    return output


def recovery(records):
    base = read_csv(DATA / "recovery.csv")
    missing = unique([r for r in records if not r["original_projects_in_snapshot"]],"case_id")
    ensure(len(base)==len(missing)==69 and set(unique(base,"case_id"))==set(missing),"missing set")
    rows=[]
    for x in base:
        r=missing[x["case_id"]]
        loc=r["locations"]
        pins=r["role_separated_digests"]
        directory=loc.get("evidence_directory") or loc.get("artifact_evidence_directory")
        original=loc.get("poc_path")
        hint=x["historical_harness_hint"]
        prefix=re.match(r"^batch-((?:\d{8}-)?\d{3})/",original or "")
        traced=("B"+prefix.group(1)) if prefix else x["evidence_batch_hint"]
        ensure(x["a_id"] == r["a_id"] and (hint==(original or "") or
               (prefix and hint and original[prefix.end():]==hint)), "entry mismatch: "+r["a_id"])
        ensure(original or directory,"no location clue")
        included=r["historical_input_included"]
        ensure({True:"是",False:"否",None:"未记录"}[included]==x["historical_input_included"],"inclusion")
        staged=r["historical_input_staged"]
        rows.append({"a_id":r["a_id"],"case_id":r["case_id"],"crate":r["crate"],
            "version":r["version"],"priority":x["priority"],"track":r["track"],"parent_line":r["parent_line"],
            "snapshot_batch":r["snapshot_batch"],"entry_batch":traced,"catalog_entry_batch":x["evidence_batch_hint"],
            "last_validation_batch":r["last_validation_batch"],"cumulative_hint":r["cumulative_hint"],
            "historical_included":x["historical_input_included"],"historical_staged":{True:"是",False:"否",None:"未记录"}[staged],
            "location_type":"file_hint" if original else "directory_only",
            "evidence_dir":directory,"entry_hint":original,"semantic_hint":loc.get("semantic_test_path"),
            "evaluator_package":loc.get("evaluator_evidence_package"),"visibility_manifest":loc.get("test_visibility_manifest"),
            "diagnostic_field":r["historical_diagnostic_field"],
            "digest_roles":" | ".join(k for k in pins if k in {"repair_input_trigger_sha256","sanitized_trigger_sha256","harness_hashes"}),
            "new_harness_recovered":"no"})
    return rows


def references(folder, cases, table):
    output=[]
    for c in cases:
        expected=table[c["case_id"]]["reference_sha256"]
        file=c["crate"]+"-"+c["reference_endpoint"]+".crate"
        ensure(re.fullmatch(r"[A-Za-z0-9_+.-]+\.crate",file), "invalid archive name")
        p=folder/file
        if not p.is_file():
            continue
        ensure(not p.is_symlink() and digest(p)==expected, "reference digest mismatch: "+file)
        output.append({"a_id":c["a_id"],"case_id":c["case_id"],"file":file,"sha256":expected,
                       "bytes":p.stat().st_size,"runtime":"not_run"})
    return output


def summary(records, gaps):
    return {"parent_sha256":PARENT_SHA256,"registry_commit":INDEX_COMMIT,
            "parent_records":126,"parent_A":len(records),"parent_B":16,"parent_C":21,
            "matched_archive_pairs":len(records),"distinct_parent_reference_archives":len({r["reference_sha256"] for r in records}),
            "reference_endpoint_only":sum(not r["fixed_version"] for r in records),
            "missing_original":len(gaps),"file_hint":sum(g["location_type"]=="file_hint" for g in gaps),
            "directory_only":sum(g["location_type"]=="directory_only" for g in gaps),
            "semantic_path_hint":sum(bool(g["semantic_hint"]) for g in gaps),
            "extra_batch_hints":sum(bool(g["entry_batch"]) and not g["catalog_entry_batch"] for g in gaps),
            "diagnostic_excerpt":sum(bool(g["diagnostic_field"]) for g in gaps),
            "trigger_or_harness_hash_hint":sum(bool(g["digest_roles"]) for g in gaps),
            "historical_included":sum(g["historical_included"]=="是" for g in gaps),
            "historical_staged_among_included":dict(Counter(g["historical_staged"] for g in gaps if g["historical_included"]=="是")),
            "named_evaluator_package":sum(bool(g["evaluator_package"]) for g in gaps),
            "cumulative_batch_hint":sum(bool(g["cumulative_hint"]) for g in gaps),
            "new_harness_recovered":0,"new_target_replay":0,"new_scored":0}


def write_csv(path, rows):
    with path.open("x",encoding="utf-8-sig",newline="") as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader()
        for row in rows:
            out.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")) else v)
                          for k,v in row.items()})


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("parent",type=Path)
    ap.add_argument("--private-out",type=Path, help="new directory outside the Git checkout")
    ap.add_argument("--reference-dir",type=Path,help="flat directory of unmodified .crate files")
    args=ap.parse_args()
    cases,table=endpoints()
    records=join(args.parent,cases,table)
    gaps=recovery(records)
    result=summary(records,gaps)
    refs=[]
    if args.reference_dir:
        ensure(args.reference_dir.is_dir(),"reference directory not found")
        refs=references(args.reference_dir,cases,table)
        result.update(reference_cases_found=len(refs),reference_files_found=len({r["file"] for r in refs}))
    if args.private_out:
        out=args.private_out.resolve()
        ensure(out!=HERE.parent and HERE.parent not in out.parents,"do not publish private evidence")
        out.mkdir(mode=0o700,parents=True,exist_ok=False)
        write_csv(out/"recovery-69.csv",gaps)
        if refs:
            write_csv(out/"reference-receipts.csv",refs)
        with (out/"parent-89.jsonl").open("x",encoding="utf8") as f:
            for row in records:
                f.write(json.dumps(row,ensure_ascii=False)+"\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
