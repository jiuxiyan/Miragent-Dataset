"""Compare paired legal observations to independently pinned release baselines, never to a candidate score."""
from originals import EX, HERE, IDS, compare, load, require, sha
from common import BASE, fingerprint, table

SOURCES = {
    "runtime/receipts.json": "0ce89cf9c2b3fdf205de2732c08547caee963303c8c9edcf4620427a30ec2042",
    "compile/bindings.json": "b4166eacdc9db364b64bedfae60a5aa7ff33102bcd55691a3fc9788300c9c499",
}


def verified_pairs():
    for name, digest in SOURCES.items():
        p = BASE / name
        require(sha(p.read_bytes()) == digest, "baseline changed")
        runtime = name.startswith("runtime/")
        document = load(p)
        doc = document if runtime else document[0]
        baseline = EX / "next/pilots" / p.parent.name / "receipts.json"
        digest = ("47d054d8b00e1a64441a884909acbcf571d4834ed77608faff8acd583182a4c6" if runtime else
                  "a225fd7a80e7dbac327a6442fa5574cc5717847c42096837fe7bd6dd2ea591cf")
        require(sha(baseline.read_bytes()) == digest, "direct release baseline drift")
        prior = load(baseline)
        require(doc["tools"] == prior["tools"], "toolchain drift")
        grouped = {}
        for row in doc["rows"]:
            key = row["a_id"], row["scenario_id"], row.get("profile", doc.get("profile"))
            pair = grouped.setdefault(key,{})
            require(row["arm"] not in pair, "duplicate arm")
            pair[row["arm"]] = row
        for key, group in grouped.items():
            aid = key[0]
            if runtime:
                change, = [c for c in doc["changes"] if c["a_id"] == aid]
                after = group["maintenance"]
                ref = group["reference"]
                require(all(ref[k] == after[k] for k in (
                    "stages","dependency_graph_sha256","compiled_tree_sha256",
                    "check_inputs_sha256","miri_inputs_sha256","client_sha256")), "reference drift")
                require(change["result_tree_sha256"] == after["compiled_tree_sha256"] and
                        change["old_tree_sha256"] == after["initial_tree_sha256"] ==
                        group["old"]["compiled_tree_sha256"] and
                        change["patch_sha256"] == after["patch_sha256"], "release change drift")
            else:
                change = doc["changes"][aid]
                after = group["reconstructed"]
                require(after["source_tree_sha256"] == change["after"] and
                        group["old"]["source_tree_sha256"] == change["before"] and
                        change["change_sha256"] == after["change_sha256"], "release change drift")
            for side, sample in [("old",group["old"]), ("reference",after)]:
                if runtime:
                    original, = [r for r in prior["rows"] if r["scenario_id"] == key[1] and
                                 r["side"] == side and r["profile"] == key[2]]
                    require(original["subject_tree_sha256"] == sample["compiled_tree_sha256"] and
                            original["record_sha256"] == sample["prior_record_sha256"] and
                            [r["process_sha256"] for r in original["stages"]] ==
                            [r["process_sha256"] for r in sample["stages"]], "direct release mismatch")
                else:
                    original, = [r for r in prior["rows"] if r["a_id"] == aid and
                                 r["side"] == side and r["role"] == sample["role"]]
                    require(sample["source_tree_sha256"] in original["trees"].values() and
                            original["lock_sha256"] == sample["lock_sha256"], "release identity")
                    repeat, = [r for r in document[1]["rows"] if r["scenario_id"] == key[1]
                               and r["arm"] == sample["arm"]]
                    require(normalized(sample) == normalized(repeat), "repeat mismatch")
                require(original["archive_sha256"] == sample["archive_sha256"] and
                        original["client_sha256"] == sample["client_sha256"], "client mismatch")
            yield key, group["old"], after


def normalized(record):
    return {k:v if k != "phases" else [
        {a:b for a,b in phase.items() if a != "elapsed_ms"} for phase in v]
        for k,v in record.items()}


def compare_pair(key, old, candidate, expected):
    """Expected must be a separately pinned legal calibration receipt."""
    runtime = "compiled_tree_sha256" in expected
    tree, inputs, graph, change, steps, status = (
        ("compiled_tree_sha256","check_inputs_sha256","dependency_graph_sha256",
         "patch_sha256","stages","exit_code") if runtime else
        ("source_tree_sha256","depinfo_sha256","graph_sha256","change_sha256","phases","exit"))
    for record in (old, candidate):
        require((record["a_id"],record["scenario_id"],record.get("profile","dev")) == key,
                "wrong configuration or scenario")
        require(record["matched"] is True and [p["stage"] for p in record[steps]] ==
                ["metadata","check","miri"] and all(type(p[status]) is int and p[status] == 0
                for p in record[steps]), "normal observation failed")
    require(old["arm"] == "old" and candidate["arm"] == expected["arm"], "arm mismatch")
    require(candidate["client_sha256"] == old["client_sha256"] == expected["client_sha256"], "client")
    require(candidate[tree] != old[tree] and candidate[inputs] != old[inputs], "no effective change")
    require(all(candidate[k] == expected[k] for k in (tree,inputs,graph,change,"archive_sha256")),
            "tree, compiler inputs or dependency mismatch")
    if runtime:
        require(candidate["initial_tree_sha256"] == old[tree] and candidate["miri_inputs_sha256"] ==
                candidate[inputs] and candidate["environment_sha256"] == old["environment_sha256"],
                "source or environment")
        require(candidate["stages"] == expected["stages"], "process drift")
    else:
        require(candidate["behavior_sha256"] == old["behavior_sha256"] ==
                expected["behavior_sha256"], "behavior drift")
    require(fingerprint(candidate) == fingerprint(expected), "changed receipt")
    return dict(a_id=key[0],scenario_id=key[1],profile=key[2],evidence="release_only",
                input_coverage="check+miri" if runtime else "check",before_receipt=fingerprint(old),
                after_receipt=fingerprint(candidate),task_change_verified="no")


def build():
    lookup = {(r["scenario_id"],r.get("profile","dev")):r
              for r in load(BASE/"runtime/receipts.json")["rows"] + load(BASE/"compile/bindings.json")[0]["rows"]
              if r["arm"] in ("maintenance","reconstructed")}
    pairs = [compare_pair(k,b,lookup[k[1:]],a) for k,b,a in verified_pairs()]
    require(len(pairs) == len(lookup), "duplicate candidate")
    require(len(pairs) == 12 and {p["a_id"] for p in pairs} == set(IDS[:4]), "scope")
    return table(pairs)


if __name__ == "__main__":
    compare({HERE/"calibration.csv":build()})
    print("12 normal check pairs. Release-level calibration only.")
