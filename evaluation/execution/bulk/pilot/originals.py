"""Read-only cross-check of the Q1 private object store against the recovery delivery."""
from collections import Counter, defaultdict
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "admission"))
from common import EX, E, keyed, load, compare, encoded, require, sha

IDS = ("A-119", "A-062", "A-075", "A-074", "A-007", "A-019", "A-029", "A-076")
STORE = E.parents[1] / "Miragent-A120-private"
MATERIALS = E.parent / "Miragent-Recovered-All-Materials"


def records(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from records(v)
    if isinstance(node, list):
        for v in node:
            yield from records(v)


def check_missing(documents):
    """Require source, stream and process fields before accepting any replacement."""
    rows = [r for doc in documents for r in records(doc)]
    reused = [r for r in rows if r.get("reused_existing_logs") is True and "source_sha256" in r]
    require(len(reused) == 1, "reused receipt changed")
    job = reused[0]
    require(job["engine"] == "miri-default-stacked-borrows" and job["endpoint"] == "old",
            "unexpected process attribution")
    hits = [r for r in rows if job["stderr_sha256"] in r.values()]
    complete = [r for r in hits if type(r.get("exit_code")) is int and type(r.get("timeout")) is bool]
    require(not complete and job["exit_code"] is None and job["timeout"] is None,
            "new evidence needs adjudication")
    return dict(a_id="A-076", scenario_id="A-076-H59-01", old_profile="SB",
                unique_json_files=len(documents), matching_objects=len(hits),
                complete_exit_timeout_records=len(complete), usable_as_process_evidence=False)


def recheck():
    index_file = MATERIALS / "inventory-and-report/Miragent-Recovery-Archive-Index.csv"
    require(sha(index_file.read_bytes()) == "24f083d11b8824dbfae876872dc5229a775381befa9f8d69ebf7eefd1f9e1f6a",
            "archive inventory drift")
    archives = keyed(index_file, "artifact_id")
    endpoints = keyed(E / "data/endpoints.csv")
    by_archive = defaultdict(dict)
    counts, docs, all_objects = [], {}, set()
    for aid in IDS:
        index = STORE / "cases" / aid / "index.json"
        d = load(index)
        require(all(d[k] == endpoints[aid][k] for k in ("case_id","source_sha256","reference_sha256")),
                "endpoint drift")
        objects, seen = set(), set()
        for entry in d["members"]:
            ar, member, h = [entry[k] for k in ("artifact_id", "member", "sha256")]
            require((ar,member) not in seen and re.fullmatch("[0-9a-f]{64}", h), "duplicate or bad entry")
            seen.add((ar,member))
            p = STORE / "objects" / h[:2] / h
            require(p.resolve() == p and p.is_file(), "missing or linked object")
            raw = p.read_bytes()
            require(sha(raw) == h and by_archive[ar].setdefault(member, h) == h, "object drift")
            objects.add(h)
            if aid == "A-076" and member.endswith(".json"):
                docs[h] = json.loads(raw)
        all_objects.update(objects)
        counts.append(dict(a_id=aid,index_sha256=sha(index.read_bytes()),members=len(seen),
                           distinct_objects=len(objects),archives=len({a for a,_ in seen})))
    volumes = set()
    for ar, entries in sorted(by_archive.items()):
        row = archives[ar]
        volume = row["delivery_volume"]
        volumes.add(volume)
        with ZipFile(MATERIALS / "materials" / volume) as outer:
            name = row["delivery_member"]
            require(outer.namelist().count(name) == 1 and
                    outer.getinfo(name).file_size == int(row["file_size"]), "bad nesting")
            blob = outer.read(name)
        require(sha(blob) == row["sha256"], "archive drift")
        with ZipFile(BytesIO(blob)) as inner:
            names = Counter(inner.namelist())
            for member,h in entries.items():
                require(names[member] == 1 and sha(inner.read(member)) == h, "original mismatch")
        del blob
    return dict(cases=counts, archives=len(by_archive), containing_volumes=len(volumes),
                member_references=sum(c["members"] for c in counts),
                distinct_archive_members=sum(map(len,by_archive.values())),
                distinct_objects=len(all_objects), process_review=check_missing(docs.values()))


if __name__ == "__main__":
    result = recheck()
    compare({HERE / "originals.json": encoded(result)}, create=sys.argv[1:]==["--create"])
    print(result["member_references"], "references verified. No programs from the archive were run.")
