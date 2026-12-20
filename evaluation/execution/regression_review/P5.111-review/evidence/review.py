"""Independent P5.111 accounting audit. Reads local artifacts without executing test programs."""

from pathlib import Path
from collections import Counter
import argparse, csv, hashlib, io, json, re

SNAPSHOT = "e6dcc6708039c6c19682ec666bfec9977ba80a29"
BANNER = "395a924e2d900bc7b0b6d6c8d6f5f4b1f4aea01f2f6c01269e0df95092b6c901"


def check(c, msg):
    if not c:
        raise ValueError(msg)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def h(p):
    return digest(p.read_bytes())


def obj(p):
    return json.loads(p.read_bytes())


def rows(p):
    if p.suffix == ".csv":
        with p.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    return list(map(json.loads, p.read_bytes().splitlines()))


def index(data, key="a_id"):
    x = {a[key]: a for a in data}
    check(len(x) == len(data), "Duplicate " + key)
    return x


def save(p, items):
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=list(items[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(items)
    p.write_text(f.getvalue(), encoding="utf-8-sig")


def canon(d):
    return digest(json.dumps(d, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())


def run(repo, private, out):
    repo = repo.resolve()
    ex = repo / "evaluation/execution"
    rr = ex / "regression_review"
    base = ex / "feasibility/P5.95"
    d = rr / "P5.111"
    private = private.resolve()
    initial = index(rows(rr / "P5.105/configurations.csv"), "binding")
    check(
        h(base / "cases.jsonl") == "cd46881249dc97e42d555dd61e408ce680562c1559e022ae11d446a616475c6b",
        "P5.95",
    )
    check(
        h(ex / "repair/P5.88/suite.json")
        == "2a123ad7fa2e20b7e33310fd16e854ee3baeea1c8d0598c7452f708b1e520047",
        "P5.88",
    )
    cases = index(rows(base / "cases.jsonl"))
    original = index(rows(base / "admitted.jsonl"))
    suite = index(obj(ex / "repair/P5.88/suite.json")["tasks"])
    f = index(rows(d / "formal.jsonl"))
    p = index(rows(d / "pending.jsonl"))
    c = index(rows(d / "conflicts.jsonl"))
    v = index(rows(d / "candidates.jsonl"))
    req = index(rows(d / "requirements.csv"), "binding")
    frozen = index(rows(rr / "P5.108/requirements.csv"), "binding")
    meta = index(rows(rr / "P5.108/cases.jsonl"))
    ledger = index(rows(d / "ledger.zh.csv"), "编号")
    pair = index(rows(rr / "P5.106/paired.csv"), "binding")
    baseline_controls = index(rows(ex / "reference_fixes/P5.101/checks.jsonl"))
    check(
        set(original) <= set(f)
        and not f.keys() & p.keys()
        and f.keys() | p.keys() == cases.keys() == suite.keys() == meta.keys() == ledger.keys(),
        "partition",
    )
    check(
        v.keys() == cases.keys() - original.keys()
        and p.keys() == c.keys()
        and req.keys() == frozen.keys(),
        "scope",
    )
    for i, r in original.items():
        check(
            f[i] == dict(r, stage="P5.95") and r["original_ub_supported"] and r["paired_reference_pass"],
            i + " baseline",
        )

    def stats(ids):
        aa = [r for r in req.values() if r["a_id"] in ids]
        return dict(
            cases=len(ids),
            groups=len({suite[i]["group"] for i in ids}),
            goals=len({(r["a_id"], r["client"], r["selector"]) for r in aa}),
            configs=len(aa),
            results=dict(Counter(r["result"] for r in aa)),
        )

    def only(name):
        return [i for i in f if f[i]["stage"] == name]

    stage9 = set(only("P5.109"))
    stage5 = set(only("P5.110"))
    check(
        stage9 == set(index(rows(rr / "P5.109/admitted.jsonl")))
        and stage5 == set(index(rows(rr / "P5.110/admitted.jsonl"))),
        "new scope",
    )
    found = {}
    log_checked = set()
    for sub in (
        "reference-verification",
        "reference-fixes/receipts",
        "reference-fixes/superseded",
        "a110-admission",
    ):
        folder = private / sub
        for name in ("result.json", "outcome.json"):
            for file in folder.rglob(name):
                check(not file.is_symlink() and folder in file.resolve().parents, "receipt path")
                found[h(file)] = file
    newhash = index(rows(d / "receipts.jsonl"), "receipt")
    oldhash = index(rows(rr / "P5.108/receipts.jsonl"), "receipt")

    def read_receipt(hsh, i):
        check(hsh in found and (hsh in oldhash or hsh in newhash), i + " missing receipt")
        file = found[hsh]
        r = obj(file)
        check(r["a_id"] == i and newhash.get(hsh, oldhash.get(hsh))["a_id"] == i, i + " receipt join")
        logs = r["logs"] if "logs" in r else {"meta": r["metadata"], "observed": r["result"]}
        for label, ref in logs.items():
            check(re.fullmatch(r"[A-Za-z0-9_-]+", label), "untrusted log name")
            for ext in ("stdout", "stderr"):
                log = file.with_name(label + "." + ext)
                check(not log.is_symlink() and h(log) == ref[ext], i + " log hash")
                log_checked.add(log)
        return r

    for sha, z in newhash.items():
        read_receipt(sha, z["a_id"])
    count111 = len(log_checked)
    corrections = []
    flat = []
    ordinary = []
    bad_paths = []
    bad_builds = []
    missing_builds = set()
    control_notes = set()
    special = []
    seen = set()
    compared_inputs = 0
    for i, t in sorted(suite.items()):
        r = cases[i]
        group = t["group"]
        check(
            r["contract"] == t["id"]
            and r["group"] == group == ledger[i]["隔离组"]
            and r["original_tree"] == t["old"]
            and r["reference_tree"] == t["reference"],
            i + " task",
        )
        origin = repo / meta[i]["source_archive"]
        check(
            origin.parent == repo / "Miragent-A120/cases" / i / "source"
            and origin.suffix == ".crate"
            and h(origin) == r["original_archive"] == meta[i]["source_sha256"],
            i + " archive",
        )
        goals = {}
        active = {}
        m = v.get(i)
        provenance = ""
        if m:
            stage = "P5.110" if i in stage5 else "P5.108"
            stem = f"{i}-{m['revision']}"
            patch = rr / stage / "maintainer" / (stem + ".patch")
            spec = patch.with_suffix(".json")
            sm = obj(spec)
            check(
                m["patch"] == h(patch) == sm["patch"]
                and m["spec"] == h(spec)
                and r["original_tree"] == sm["before"]
                and sm["archive"] == r["original_archive"]
                and sm["after"] == m["tree"]
                and sorted(sm["files"]) == sorted(m["files"]),
                i + " edit",
            )
            provenance = patch.relative_to(repo).as_posix()
            if i in f:
                a = f[i]["candidate"]
                check(
                    a["result_tree"] == m["tree"]
                    and a["patch"] == m["patch"]
                    and a["revision"] == m["revision"]
                    and a["spec"] == m["spec"],
                    i + " candidate",
                )
                active = index(f[i]["configurations"], "binding")
                check((rr / f[i]["stage"] / a["patch_file"]).resolve() == patch, i + " stage patch path")
                if not (d / a["patch_file"]).is_file():
                    bad_paths.append(i)
                control = f[i]["ordinary"]
            else:
                check(
                    m["patch"] == p[i]["candidate"] == c[i]["candidate"]["patch"]
                    and m["revision"] == p[i]["revision"],
                    i + " pending patch",
                )
                control = c[i]["ordinary"]
            for series in ("dev", "release"):
                published = control[series]
                override = control.get("revision_checks") or {}
                correct = override.get("ordinary_" + series, published)
                cr = read_receipt(correct, i)
                check(
                    cr["patch"] == m["patch"]
                    and cr["source_tree"] == m["tree"]
                    and cr["archive"] == sm["archive"]
                    and cr["client"] == baseline_controls[i]["client"],
                    i + " ordinary revision",
                )
                check(
                    cr["native"] == "match"
                    and all(cr["logs"][key]["code"] == 0 for key in ("metadata", "check", "run"))
                    and all(t["ok"] for t in cr.get("types", []))
                    and cr["logs"]["run"]["stdout"] == cr["expected"],
                    i + " ordinary output",
                )
                if i != "A-093":
                    outb = found[correct].with_name("miri.stdout").read_bytes()
                    if digest(outb[:113]) == BANNER:
                        outb = outb[113:]
                    check(
                        cr["miri"] == "match"
                        and cr["logs"]["miri"]["code"] == 0
                        and digest(outb) == cr["expected"] == cr["logs"]["miri"]["canonical"],
                        i + " ordinary Miri",
                    )
                if published != correct:
                    check(read_receipt(published, i)["patch"] != m["patch"], i + " superseded ordinary")
                    control_notes.add(i)
                ordinary.append(
                    dict(
                        a_id=i,
                        profile=series,
                        revision=m["revision"],
                        published=published,
                        selected=correct,
                        source=cr["ordinary"],
                        native=cr["native"],
                        miri=cr["miri"],
                    )
                )
        for slot in t["requirements"]:
            if slot["kind"] != "target":
                continue
            b = slot["binding"]
            u = req[b]
            prior = frozen[b]
            check(
                b not in seen
                and u["a_id"] == i
                and u["group"] == group
                and u["contract"] == t["id"]
                and u["profile"] == slot["slot"].split("/")[-1]
                and all(
                    prior[k] == u[k]
                    for k in ("a_id", "contract", "client", "selector", "profile", "old_evidence")
                ),
                i + " configuration",
            )
            seen.add(b)
            goals[u["client"], u["selector"]] = 1
            if b in pair:
                z = read_receipt(u["old_evidence"], i)
                check(
                    z["binding"] == b
                    and z["source"]["client"] == u["client"]
                    and z["source"]["tree"] == t["old"]
                    and z["source"]["patch"] is None
                    and z["result"]["code"] == 1
                    and z["result"]["status"] == "diagnostic"
                    and b"error: Undefined Behavior"
                    in found[u["old_evidence"]].with_name("observed.stderr").read_bytes(),
                    i + " old observation",
                )
            else:
                check(
                    r["original_ub_supported"] and u["old_evidence"] == r["evidence"],
                    i + " P5.95 original",
                )
            if not m:
                check(
                    u["status"] == "baseline"
                    and u["result"] == "historical_pass"
                    and not u["candidate_evidence"],
                    i + " historic",
                )
                continue
            hobs = u["candidate_evidence"]
            q = read_receipt(hobs, i)
            o = q["result"]
            s = q["source"]
            check(
                q["contract"] == t["id"]
                and q["slot"] == slot["slot"]
                and q["binding"] == b
                and q["profile"] == u["profile"]
                and q["selector"] == u["selector"]
                and q["environment"] == u["environment"],
                i + " observed identity",
            )
            check(
                s["patch"] == m["patch"]
                and s["tree"] == m["tree"]
                and s["archive"] == sm["archive"]
                and s["client"] == u["client"]
                and (i == "A-093" or s["compiled"] == m["tree"]),
                i + " observed patch",
            )
            check(
                o["engine"] == "miri"
                and o["isolation"] == "offline"
                and o["mode"] == ("tree" if u["profile"].endswith("TB") else "default")
                and o["optimization"] == ("release" if u["profile"].startswith("release") else "dev"),
                i + " profile",
            )
            err = found[hobs].with_name("observed.stderr").read_bytes()
            observed = o["status"]
            if observed == "review" and b"error: lifetime may not live long enough" in err:
                observed = "build"
            check(observed == u["result"] and (observed == "pass") == (o["code"] == 0), i + " run")
            if b in pair:
                check(
                    q["environment"] == z["environment"]
                    and all(
                        s[k] == z["source"][k]
                        for k in ("graph", "manifest", "client_tree", "lock", "src", "client", "archive")
                    ),
                    i + " pair",
                )
            if i in stage5 or i in ("A-065", "A-090"):
                first = read_receipt(initial[b]["receipt"], i)["source"]
                compared_inputs += 1
                check(
                    {k: y for k, y in first.items() if k not in ("patch", "tree", "compiled")}
                    == {k: y for k, y in s.items() if k not in ("patch", "tree", "compiled")},
                    i + " source integrity",
                )
            if i not in f:
                continue
            rec = active[b]
            check(
                u["status"] == "admitted"
                and rec["result"] == observed == "pass"
                and str(rec["exit_code"]) == "0"
                and rec["receipt"] == hobs
                and f[i]["original_evidence"][b] == u["old_evidence"]
                and not re.search(rb"(?m)^error[:\[]|memory leaked|unsupported operation:", err),
                i + " admission",
            )
            bh = rec["build_receipt"]
            prior_build = read_receipt(bh, i)
            if bh not in newhash:
                missing_builds.add(bh)
            actual = q.get("build")
            if actual:
                alt = read_receipt(actual, i)
                check(
                    alt["status"] == "pass" and alt["logs"]["build"]["code"] == 0 and s == alt["source"],
                    i + " matching build",
                )
                if bh != actual:
                    bad_builds.append(i)
                    check(
                        prior_build["status"] == "reject"
                        and prior_build["source"]["patch"] != m["patch"],
                        i + " cross-version reference",
                    )
            else:
                check(
                    i == "A-008"
                    and q["metadata"]["code"] == 0
                    and q["config"]["miriflags"] == ""
                    and q["config"]["target"] == "x86_64-unknown-linux-gnu"
                    and canon(q["config"]) == q["environment"]
                    and prior_build["source"]["patch"] == m["patch"],
                    "compat record",
                )
                special.append(i)
            corrections.append(
                dict(
                    a_id=i,
                    revision=m["revision"],
                    profile=u["profile"],
                    binding=b,
                    patch=m["patch"],
                    run_receipt=hobs,
                    published_build=bh,
                    observed_build=actual or "",
                    observed_build_status="pass" if actual else "inline",
                    issue=(
                        "wrong_revision"
                        if actual and actual != bh
                        else "paired_compat_run" if not actual else "matched"
                    ),
                    published_in_P5111=bh in newhash,
                    patch_path=provenance,
                )
            )
        check(
            len(goals) == r["target_count"] == int(ledger[i]["目标数"])
            and int(ledger[i]["配置数"]) == r["configuration_count"],
            i + " goals",
        )
        if m:
            counts = Counter(x["result"] for x in req.values() if x["a_id"] == i)
            check(
                m["outcomes"] == counts and counts["pass"] == int(ledger[i]["配置通过"]), i + " outcomes"
            )
        flat.append(
            dict(
                a_id=i,
                package=r["package"],
                group=group,
                stage=f[i]["stage"] if i in f else "pending",
                goals=len(goals),
                configurations=r["configuration_count"],
                passes=int(ledger[i]["配置通过"]),
                revision=m["revision"] if m else "",
                candidate_path=provenance,
                category="baseline" if i in original else "additional" if i in f else p[i]["category"],
            )
        )
    check(seen == set(req), "configuration coverage")
    overall = {
        k: stats(ids)
        for k, ids in [
            ("baseline", original),
            ("P5.109", stage9),
            ("P5.110", stage5),
            ("formal", f),
            ("pending", p),
            ("static_candidates", [i for i in p if p[i]["category"] == "compile"]),
            ("all", cases),
        ]
    }
    summary = obj(d / "summary.json")
    for k, src in [("formal", "formal"), ("conflict", "pending")]:
        for field, metric in [
            ("cases", "cases"),
            ("groups", "groups"),
            ("goals", "goals"),
            ("configurations", "configs"),
        ]:
            check(overall[src][metric] == summary[k + "_" + field], "independent totals")
    overall.update(
        snapshot=SNAPSHOT,
        declared_receipts_checked=len(newhash),
        declared_output_files_checked=count111,
        missing_build_entries=len(missing_builds),
        edited_candidate_inputs_matched=compared_inputs,
        cross_revision_builds=dict(Counter(bad_builds)),
        compatibility_observations=dict(Counter(special)),
        primary_controls_superseded=sorted(control_notes),
        patch_paths_require_stage=sorted(bad_paths),
        shared_groups=sorted({suite[i]["group"] for i in f} & {suite[i]["group"] for i in p}),
    )
    if out:
        check(
            out.resolve() != repo
            and repo not in out.resolve().parents
            and out.resolve() != private
            and private not in out.resolve().parents,
            "Choose an output directory outside both evidence roots",
        )
        out.mkdir(parents=True, exist_ok=False)
        (out / "counts.json").write_text(
            json.dumps(overall, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        )
        save(out / "review-110.csv", flat)
        save(out / "build-links-33.csv", corrections)
        save(out / "controls-68.csv", ordinary)
    print(json.dumps(overall, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--controlled", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    a = parser.parse_args()
    run(a.repo, a.controlled, a.out)
