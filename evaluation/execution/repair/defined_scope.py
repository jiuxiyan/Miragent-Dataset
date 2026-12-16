"""Use an independently preserved, pre-existing evaluation scope when evidence spans several revisions."""

from embedded_cases import *


def by_hash(z, limit=10000000):
    return {
        sha(read(z, n)): n for n in z.index if not n.endswith("/") and 0 < z.getinfo(n).file_size <= limit
    }


def audit(i, z, ref, loc, label="technical_audit_sha256"):
    raw = read(z, loc[ref[label]])
    d = json.loads(raw)
    require(sha(raw) == ref[label] and d["case_id"] == TASKS[i]["case_id"], "incorrect audit")
    return d


def primary(i, z, ref):
    loc = by_hash(z)
    doc = audit(i, z, ref, loc)
    scope = audit(i, z, ref, loc, "technical_admission_scope_decision_sha256")
    require(
        doc["scope_decision"]["sha256"] == ref["technical_admission_scope_decision_sha256"]
        and scope["primary_target_validation_model"]
        == ref["primary_target_validation_model"]
        == "Tree Borrows"
        and scope["seed"] == doc["TB_model_three_repeats_seed"] == 0
        and scope["tb_repeat_count"] == ref["tb_repeat_count"] == 3
        and not doc["failures"]
        and doc["historical_inputs_unchanged"]
        and not doc["full_library_miri_pass"]
        and doc["TB_target_outcomes_across_repeats"] == {"exact_OOB": 6, "pass": 30}
        and doc["SB_targets"]["semantic_aliasing_UB"] == 3,
        "different validation scope",
    )
    origins = release_src(i, z)
    records = doc["runs"]
    require(
        len(records) == doc["v5_receipts"] == 69 and len(keyed(records, "receipt_sha256")) == 69,
        "missing audit run",
    )
    groups = defaultdict(lambda: defaultdict(dict))
    observed = Counter()
    for q in records:
        b = read(z, loc[q["log_sha256"]])
        raw = read(z, loc[q["receipt_sha256"]])
        r = json.loads(raw)
        require(
            q["inputs_verified"]
            and q["log_sha256"] == r["log_sha256"] == sha(b)
            and q["log_bytes"] == len(b)
            and q["exit_code"] == r["exit_code"]
            and r["inputs_unchanged"]
            and r["inputs_before"] == r["inputs_after"]
            and r["frozen_match_before"]
            and r["frozen_match_after"]
            and not r["timed_out"],
            "unfrozen process",
        )
        if q["model"] != "tree-borrows":
            continue
        require(
            q["mode"] == "miri"
            and "tree-borrows" in r["environment"]["MIRIFLAGS"]
            and r["default_features_no_overrides"]
            and r["leak_checking_not_disabled"],
            "unexpected profile",
        )
        d = r["inputs_before"]
        paths = [x for n, x in d.items() if PurePosixPath(n).stem == q["test"]]
        if not paths:
            require(r["exit_code"] == 101 and not log_class(b)["ub"], "unaccounted extra probe")
            continue
        (client,) = paths
        side = endpoint(i, {"endpoint": q["endpoint"]})
        require(side == endpoint(i, r) and side in ("old", "reference", "overlay"), "unknown release")
        if side in SIDES:
            require(
                all(d.get(n) == v for n, v in origins[side].items())
                and doc["endpoints"][q["endpoint"]]["default_manifest_semantics_preserved"],
                "source or features differ",
            )
        result = table_status(b, q["exit_code"])
        require(
            result in ("runtime_ub", "normal") and (side == "old" or result == "normal"),
            "inconsistent primary observation",
        )
        require(q["group"] not in groups[client][side], "duplicate observation")
        groups[client][side][q["group"]] = (result, q["receipt_sha256"])
        observed[result] += 1
    require(observed == {"runtime_ub": 6, "normal": 30} and len(groups) == 4, "coverage drift")
    prepared = []
    for h, arms in sorted(groups.items()):
        require(
            set(arms) == {"old", "reference", "overlay"}
            and len(arms["old"]) == 3
            and set(arms["old"]) == set(arms["reference"]) == set(arms["overlay"]),
            "incomplete rounds",
        )
        (outcome,) = {v[0] for v in arms["old"].values()}
        if outcome == "normal":
            continue
        require(h in entries(i) and sha(blob(h)) == h, "no original entry")
        prepared.append(
            proof(
                i,
                z.archive_id,
                len(prepared) + 1,
                h,
                "TB-seed0",
                3,
                "normal",
                "H81D",
                [ref["technical_audit_sha256"], ref["technical_admission_scope_decision_sha256"], arms],
            )
        )
    require(len(prepared) == 2, "unexpected number of targets")
    return prepared, dict(
        archive=z.archive_id,
        state="normal",
        observations=69,
        checks=2,
        auxiliary=57,
        details=dict(primary="TB", other_model_issues=3, whole_library=False),
    )


def explicit_handling(i, z, ref):
    loc = by_hash(z)
    d = audit(i, z, ref, loc)
    t = TASKS[i]
    h = d["target_harness"]["sha256"]
    require(
        not d["failures"]
        and d["target_harness"]["byte_identical_across_three_endpoints"]
        and d["target_harness"]["catch_unwind"]
        and h in entries(i)
        and b"catch_unwind" in blob(h)
        and b"assert" in blob(h),
        "ambiguous catch",
    )
    roles = {}
    for k, row in d["endpoint_manifest"].items():
        require(row["harness_sha256"] == h, "changed foreground test")
        if k.startswith("old"):
            roles["old"] = row
        if "published" in k and "new" in k:
            roles["reference"] = row
    for s, q in [("old", "source_sha256"), ("reference", "reference_sha256")]:
        (row,) = [v for v in d["published_package_audits"].values() if v["archive_sha256"] == t[q]]
        require(
            not row["missing_published_files"]
            and not row["changed_except_normalized_cargo_toml"]
            and sha(read(z, loc[t[q]])) == t[q],
            "inexact release",
        )
    linked = {}
    allowed = {r["sha256"] for r in original(i)["members"] if "raw_run_log" in r["roles"]}
    for name, doc in documents(z):
        for r in nested(doc):
            if not {
                "label",
                "stderr_sha256",
                "cargo_lock_sha256_before",
                "cargo_lock_sha256_after",
                "exit_code",
            } <= set(r):
                continue
            side = endpoint(i, {"arm": r["label"]})
            if side not in SIDES:
                continue
            expected = d["runtime_validation"][
                "old_release_miri" if side == "old" else "published_new_release_miri"
            ]
            require(
                r["lock_unchanged"]
                and expected["lock_unchanged"]
                and r["exit_code"] == expected["exit_code"]
                and roles[side]["cargo_lock_sha256"]
                == r["cargo_lock_sha256_before"]
                == r["cargo_lock_sha256_after"],
                "unrelated captured error",
            )
            digest = r["stderr_sha256"]
            b = read(z, loc[digest])
            require(
                digest in allowed and b"/release/" in b and log_class(b)["miri"], "unbound interpreter"
            )
            if side == "old":
                require(table_status(b, r["exit_code"]) == "runtime_ub", "wrong original")
            else:
                require(
                    expected["expected_upstream_stale_panic_caught"]
                    and r["exit_code"] == 0
                    and b"panicked at" in b
                    and not log_class(b)["ub"]
                    and not re.search(rb"(?m)^error:", b),
                    "unexpected reference exception",
                )
            require(linked.setdefault(side, fingerprint(r)) == fingerprint(r), "different run")
    require(set(linked) == set(SIDES), "missing runtime pair")
    return [
        proof(
            i, z.archive_id, 1, h, "release", 1, "normal", "H81D", [ref["technical_audit_sha256"], linked]
        )
    ], dict(
        archive=z.archive_id,
        state="normal",
        observations=2,
        checks=1,
        auxiliary=0,
        details=dict(caught_reference=True),
    )


def collect_scoped():
    h = history()
    added, rows = {}, {}
    for i, k, verify in [("A-053", 76, primary), ("A-069", 70, explicit_handling)]:
        with archive(k) as z:
            added[i], rows[i] = verify(i, z, h[i])
    return added, rows


if __name__ == "__main__":
    print(collect_scoped()[1])
