"""Classify build-vs-execution results by reviewing stored compiler diagnostics and prior contracts."""

from baseline import *
from checkpoints import records, archive, endpoint
from pair_support import TASKS, original, blob, sha, AUDIT, history
from collections import Counter
import zipfile

# Same diagnostics can occur on a secondary test. Their frequency is not used as a score.
CODES = {
    "A-013": "E0133",
    "A-019": "E0133",
    "A-020": "E0599",
    "A-029": "E0451",
    "A-036": "E0432",
    "A-057": "E0599",
    "A-059": "E0515",
    "A-060": "E0061 E0599",
    "A-065": "E0614",
    "A-068": "E0308",
    "A-073": "E0277",
    "A-074": "E0277",
    "A-076": "E0277",
    "A-079": "E0277",
    "A-080": "E0277",
    "A-081": "E0277",
    "A-086": "E0277 E0614",
    "A-090": "E0599",
}
FAMILIES = {
    "E0133": "安全调用约束变化",
    "E0451": "可见性约束变化",
    "E0599": "方法或关联项不可用",
    "E0432": "导入项不可用",
    "E0515": "借用期限不满足",
    "E0277": "类型约束不满足",
    "E0614": "类型不支持原解引用",
    "E0061 E0599": "方法或实参不兼容",
    "E0277 E0614": "类型约束与解引用不兼容",
    "E0308": "类型不匹配，另有未决诊断",
}
MAINT = {"A-029": 113, "A-076": 110, "A-079": 109, "A-081": 116}


def audits(i):
    if i not in MAINT:
        return "not_confirmed", None
    q = history()[i]["runtime_evidence"]
    check(
        "specific" in q["fixed_negative_result"] and "not_" in q["fixed_negative_result"],
        "wrong recorded comparison",
    )
    with archive(MAINT[i]) as z:
        if i in ("A-029", "A-079"):
            field = "compile_outcomes" if i == "A-029" else "compile_binary_outcomes"
            (doc,) = [r for r in records(z, {field}) if type(r[field]) is list]
            rows = [r for r in doc[field] if r.get("crate", TASKS[i]["crate"]) == TASKS[i]["crate"]]
            good, bad = (
                ("accepted", "specific_E0451_not_runtime_pass")
                if i == "A-029"
                else ("compile_accepted", "specific_E0277_trait_rejection")
            )
            check(
                Counter((endpoint(i, v), v["verdict"]) for v in rows)
                == {("old", good): 2, ("reference", bad): 2, ("overlay", bad): 2},
                "unexpected compiler review",
            )
        elif i == "A-076":
            rows = records(z, {"specific_trait_diagnostic", "expected_trait_rejection"})
            check(
                len(rows) == 12
                and not any(v["runtime_executed"] for v in rows)
                and Counter(
                    (endpoint(i, v), v["exit_code"]) for v in rows if v["specific_trait_diagnostic"]
                )
                == {("reference", 101): 3, ("overlay", 101): 3},
                "paired compiler records",
            )
        else:
            # A signed negative finding is independent of any ordinary passing control.
            check(
                q["fixed_negative_result"] == "specific_E0277_compile_rejection_not_runtime_pass",
                "ambiguous reference result",
            )
            return "reference_rejected", mark(q)
    return "both_rejected", mark([q, rows])


def review():
    scope = indexed(data(84, "cases.csv"))
    check(
        set(CODES)
        == {
            i
            for i, v in scope.items()
            if v["reference_issue"]
            in ("compile_rejection", "reference_build_rejection", "missing_process", "mixed_diagnostic")
        },
        "review scope",
    )
    with zipfile.ZipFile(AUDIT / "Miragent-Recovery-Inventory-and-Audit.zip") as z:
        ref = indexed(json.loads(z.read("historical-source/final-normalized-a120.json")), "case_id")
    results = []
    for i, codes in CODES.items():
        v = scope[i]
        task = TASKS[i]
        normalized = ref[task["case_id"]]
        check(
            normalized["crate"] == task["crate"]
            and v["old_target_verified"] == "True"
            and v["positive_calibration"] == "False",
            "identity",
        )
        normalized_codes = set(re.findall(r"\bE[0-9]{4}\b", normalized["新臂结果"]))
        observed = {}
        for m in original(i)["members"]:
            if "raw_run_log" not in m["roles"]:
                continue
            h = m["sha256"]
            b = blob(h)
            check(sha(b) == h, "raw evidence changed")
            if not m["fixed_arm"]:
                label = any(
                    (task["crate"] + sep + task["reference_endpoint"]).encode() in b for sep in ("-", " v")
                )
                if not (i == "A-057" and label or i == "A-079" and m["artifact_id"] == "ART-0109"):
                    continue
            c = sorted(set(t.decode() for t in re.findall(rb"\bE[0-9]{4}\b", b)))
            if c:
                observed[h] = c
        check(
            observed and {code for l in observed.values() for code in l} == set(codes.split()),
            "unverified diagnostic " + i,
        )
        extra, proof = audits(i)
        if i == "A-079":
            check(extra == "both_rejected", "no matching independent historical review")
        results.append(
            dict(
                a_id=i,
                category=v["reference_issue"],
                compiler_codes=codes,
                reason=FAMILIES[codes],
                related_outputs=len(observed),
                historical_report_overlap=" ".join(sorted(normalized_codes & set(codes.split()))),
                archive_check=extra,
                reference_pass=False,
                prior_contract=v["contract"],
                evidence=mark([observed, normalized, proof]),
            )
        )
    return results


if __name__ == "__main__":
    a = settings()
    rows = review()
    summary = dict(
        cases=len(rows),
        prior_reasons=dict(Counter(r["category"] for r in rows)),
        families=dict(Counter(r["reason"] for r in rows)),
        extra_reviews=dict(Counter(r["archive_check"] for r in rows)),
        newly_admitted=sum(r["reference_pass"] for r in rows),
    )
    publish({"P5.92/rejections.csv": rows, "P5.92/summary.json": summary}, a.create)
    print(summary)
