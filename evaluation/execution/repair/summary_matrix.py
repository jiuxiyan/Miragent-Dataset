"""Bind three historical status summaries to the original releases without inferring individual logs."""

from sidecars import legacy, PROJECTS, entries, archive, blob, history, compare_projects, archives_index
from population import *
from calibration import endpoints, visibility
from source_records import PINS
from pathlib import PurePosixPath
from cohort import bound_source
import fr_core as fr
import semantic as sem

REPORTED = {
    "A-008": "fae79a0f22a0c4175018e4972ad4098011dca9c61c6368e89fe6019c8e87ea6f",
    "A-016": "f749c1e3b9041b15199d13dfefa3de7bf35d4f771fa80abecf8d2acc5a9de957",
    "A-046": "53a13c6be6c953a9c898520d11adc9c862898d96daeed088de57ec5479b4bffb",
}


def pair(i, z, doc):
    t = TASKS[i]
    require(
        i in REPORTED
        and doc["case_id"] == t["case_id"]
        and doc["evidence_tier"] == "A"
        and doc["provisional"] is False
        and doc["crate_name"] == t["crate"]
        and doc["vulnerable_version"] == doc["vulnerable_validation_version"] == t["version"]
        and doc["fixed_version"] == t["reference_endpoint"]
        and "miri" in doc["poc_command"].lower()
        and "runtime_verified" in doc["version_pair_status"].lower()
        and "default stacked borrows across debug and release" in doc["technical_evidence_scope"].lower(),
        "unconfirmed historical scope",
    )
    for s, label, k in [
        ("old", "version", "source_sha256"),
        ("reference", "reference_endpoint", "reference_sha256"),
    ]:
        require(
            doc["package_releases"][t[label]]["sha256"] == t[k] == PINS[i, s]["archive_sha256"],
            "wrong historical release",
        )
    summary = doc["repetition_result"]
    require(
        fingerprint(summary) == REPORTED[i] and summary.startswith("vulnerable_" + t["version"] + "_"),
        "unrecognized summary",
    )
    before, after = summary.split("_fixed_" + t["reference_endpoint"] + "_")
    ref, legal = after.split("_legal_control_")
    require("rc0" in legal and legal.endswith("both_profiles"), "missing both legal comparisons")
    project = legacy(i, z)
    names = {}
    for m in original(i)["members"]:
        if m["sha256"] not in entries(i) or "harness_entry" not in m["roles"]:
            continue
        name = PurePosixPath(m["member"]).stem
        require(names.setdefault(m["sha256"], name) == name, "nonunique input name")
    require(
        len(names) == len(project) == (1 if i == "A-008" else 2)
        and len(set(names.values())) == len(names)
        and sum(n == PurePosixPath(doc["poc_path"]).stem for n in names.values()) == 1,
        "wrong original input count",
    )
    (control,) = {m["sha256"] for m in original(i)["members"] if "functional_test" in m["roles"]}
    covered = set()
    bindings = []
    for p in PROJECTS[i]:
        old = "harness/" + p["original_package"]
        files, both = compare_projects(i, z, {"old": old, "reference": old[:-3] + "new"})
        require(
            both["old"]["manifest"] == p["original_manifest_sha256"]
            and both["old"]["pin"] == p["lock_sha256"]
            and both["reference"]["pin"]
            and both["old"]["content"] == both["reference"]["content"]
            and both["old"]["features"] == both["reference"]["features"]
            and both["old"]["defaults"] == both["reference"]["defaults"],
            "changed project",
        )
        covered.update(files.values())
        bindings.append(both)
    require(
        covered == set(names) | {control} and all(sha(blob(h)) == h and h != EMPTY for h in covered),
        "unmatched client",
    )
    roles = sorted(names, key=lambda h: before.index(names[h]))
    require(
        len(re.findall(r"_rc1(?:_|$)", before)) == len(roles)
        and all(before.count(names[h] + "_rc1_") == 1 for h in roles),
        "not an explicit per-entry status",
    )
    if i == "A-008":
        require(
            before.endswith("_rc1_debug_and_release") and "_rc0_debug_and_release" in ref,
            "unclear profile count",
        )
        reference = [0]
    elif i == "A-016":
        require(
            before.count("_rc1_both_profiles") == 2
            and ref.startswith("all_")
            and ref.endswith("_cells_rc0"),
            "unconfirmed grouped result",
        )
        reference = [0, 0]
    else:
        require(
            before.count("_rc1_both_profiles") == 2
            and names[roles[0]] + "_rc101_safe_panic_both_profiles" in ref
            and names[roles[1]].split("_")[0] + "_rc0_both_profiles" in ref,
            "unclear reference outcome",
        )
        reference = [101, 0]
    count = (len(roles) + 1) * 2 * 2
    require(count == doc["repetitions"], "unaccounted observations")
    exposure = visibility()[i]
    for side in SIDES:
        e = endpoints()[i, side]
        cfg = sem.config(e["revision"])[i]
        actual = sem.verify_arm(i, side, e["revision"], cfg)
        require(
            e["receipt"] == actual["receipt"]
            and cfg["client"] not in covered
            and e["outcome"] == "match"
            and e["source_tree"] == PINS[i, side]["source_tree"],
            "different private control",
        )
    provenance = fingerprint([doc, bindings, project, archives_index()[z.archive_id]["sha256"]])
    req = []
    targets = []
    rows = []
    for j, (client, status) in enumerate(zip(roles, reference), 1):
        g = f"{i}-H88-{j:02}"
        for cfg in ("debug-SB", "release-SB"):
            slot = g + "/" + cfg
            binding = fr.mark(["recorded_summary", provenance, slot, client])
            req.append(dict(slot=slot, kind="target", binding=binding))
            targets.append(
                dict(
                    client=client,
                    profile=cfg,
                    slot=slot,
                    binding=binding,
                    a_id=i,
                    route="H88",
                    selector=fr.mark([g, names[client], provenance]),
                    index_role=True,
                )
            )
        rows.append(
            dict(
                a_id=i,
                goal=g,
                configuration_count=2,
                configurations="debug-SB release-SB",
                source="archived_case_summary",
                old_reported_status=1,
                reference_reported_status=status,
                process_logs_verified=0,
                summary=REPORTED[i],
                evidence=provenance,
            )
        )
    e = endpoints()[i, "old"]
    req.append(
        dict(
            slot="heldout",
            kind="semantic",
            binding=fr.mark(
                ["behavior", i, exposure["semantic"], e["environment"], e["profile"], e["lock"]]
            ),
        )
    )
    task = fr.seal(
        dict(
            schema=fr.SCHEMA,
            a_id=i,
            group=t["isolation_group"],
            old=PINS[i, "old"]["source_tree"],
            reference=PINS[i, "reference"]["source_tree"],
            input=exposure["route"],
            requirements=req,
        )
    )
    fr.validate(task)
    bound_source(i, task)
    return (
        task,
        [dict(q, task=task["id"]) for q in targets],
        rows,
        dict(
            a_id=i,
            group=task["group"],
            targets=len(roles),
            reported_target_configurations=len(targets),
            reported_matrix_size=count,
            reported_nonzero_reference=sum(v != 0 for v in reference) * 2,
            source_pair_same_clients=True,
            old_raw_runtime_receipts=0,
            independent_semantic_receipts=2,
            contract=task["id"],
        ),
    )


def build(create=False):
    os.umask(0o077)
    cases = []
    tasks = []
    entries = []
    checks = []
    archive_data = history()
    require(set(REPORTED) == set(get(85, "summary.json")["remaining"]), "unrecognized early problems")
    with archive(381) as z:
        for i in sorted(REPORTED):
            t, targets, rows, record = pair(i, z, archive_data[i])
            tasks.append(t)
            entries.extend(targets)
            checks.extend(rows)
            cases.append(record)
    registry = encoded(entries)
    f = SEALED / "checks" / "batch-88.json"
    compare({f: registry}, create and not f.exists())
    result = dict(
        cases=len(cases),
        goal_map=sha(registry),
        targets=len(checks),
        profiles=len(entries),
        reported_matrix_cells=sum(v["reported_matrix_size"] for v in cases),
        original_processes_reverified=0,
        method_results=0,
        rate=None,
    )
    publish(
        88,
        {
            "contracts.json": encoded(tasks),
            "matrix.csv": table(checks),
            "early.csv": table(cases),
            "matrix.json": encoded(result),
        },
        create,
    )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    print(build(p.parse_args().create))
