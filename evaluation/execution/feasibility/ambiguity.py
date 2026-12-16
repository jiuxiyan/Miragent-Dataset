"""Resolve the five additional document hits on the three early entries without sharing the text."""

from baseline import *
from pair_support import history, AUDIT, MATERIAL, TASKS, entries, original, archives_index, sha
from pathlib import PurePosixPath
import zipfile


def confirm():
    table = archives_index()
    early = {"A-008", "A-016", "A-046"}
    docs = []
    with zipfile.ZipFile(AUDIT / "Miragent-Recovery-Inventory-and-Audit.zip") as z:
        body = z.read("historical-source/final-normalized-a120.json")
        groups = indexed(json.loads(body), "case_id")
        check(len(groups) == 120 and b"error: Undefined Behavior" in body, "different catalog")
        for i in sorted(early):
            doc = groups[TASKS[i]["case_id"]]
            check(
                "error: Undefined Behavior" not in str(doc) and doc["crate"] == TASKS[i]["crate"],
                "nested diagnostics",
            )
            docs.append(dict(a_id=i, scope="normalized_120", record_class="other_row", source=sha(body)))
    i = "A-046"
    names = {PurePosixPath(v["member"]).stem for v in original(i)["members"] if v["sha256"] in entries(i)}
    for k in ["ART-0358", "ART-0359"]:
        q = table[k]
        with zipfile.ZipFile(MATERIAL / "materials" / q["delivery_volume"]) as z:
            body = z.read(q["delivery_member"])
        check(sha(body) == q["sha256"] and q["category"] == "manifest", "manifest identity")
        (r,) = [json.loads(l) for l in body.splitlines() if any(n in l.decode() for n in names)]
        check(
            r["case_id"] != TASKS[i]["case_id"]
            and r["crate_name"] != TASKS[i]["crate"]
            and "error: Undefined Behavior" in r["miri_failure_excerpt"],
            "not a label collision",
        )
        docs.append(dict(a_id=i, scope=k, record_class="different_case_and_package", source=sha(body)))
    scan = indexed(read_csv(HERE / "P5.91/sources.csv"))
    check(
        all(
            int(scan[i]["other_diagnostic_document"]) == sum(r["a_id"] == i for r in docs)
            and int(scan[i]["diagnostic"]) == 0
            and int(scan[i]["target_stream"]) == 0
            for i in early
        ),
        "more leads",
    )
    return docs


if __name__ == "__main__":
    args = settings()
    docs = confirm()
    publish({"P5.91/collisions.csv": docs}, args.create)
    print(len(docs), "excluded document hits")
