"""Reconcile public P1–P4 evidence without extracting archives or running cases."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import csv
import hashlib
import io
import json

P = Path(__file__).resolve().parent
EX = P.parent
DATA = EX.parent / "data"
BASE = EX.parent / "adjudication"
UNIVERSE = {f"A-{i:03}" for i in range(1, 121)}
ADAPTED = {"A-005", "A-036"}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        if p.suffix == ".csv":
            return list(csv.DictReader(f))
        if p.suffix == ".jsonl":
            return [json.loads(line) for line in f]
        return json.load(f)


def index(p, expected=None):
    rows = read(p)
    d = {r["a_id"]: r for r in rows}
    require(len(rows) == len(d), f"duplicate ID in {p.name}")
    require(expected is None or set(d) == expected, f"coverage in {p}")
    return d


def render(rows):
    s = io.StringIO(newline="")
    writer = csv.DictWriter(s, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return s.getvalue().encode("utf-8-sig")


def memberships(data):
    # Check the actual components instead of counting labels only.
    adj = {i: {i} for i in data}
    owners = {}
    for i, r in data.items():
        keys = [(k, r[k]) for k in ("source_sha256", "crate", "repository")]
        keys += [("fix", k) for k in r["fix_commits"]]
        for kind, key in keys:
            if key:
                j = owners.setdefault((kind, key), i)
                adj[i].add(j)
                adj[j].add(i)
    components = {}
    seen = set()
    for i in sorted(data):
        if i in seen:
            continue
        group = set()
        todo = [i]
        while todo:
            j = todo.pop()
            if j not in group:
                group.add(j)
                todo.extend(adj[j] - group)
        labels = {data[j]["split_group"] for j in group}
        require(len(labels) == 1, "related sources were split")
        name = labels.pop()
        require(name not in components, "unrelated sources were merged")
        components[name] = sorted(group)
        seen.update(group)
    return components


def checked_pairs(rows, expected, endpoints):
    bins = defaultdict(dict)
    for r in rows:
        i, side = r["a_id"], r["side"]
        key = (i, r.get("profile", "dev"))
        require(side in ("old", "reference") and side not in bins[key], (key, side))
        pin = endpoints[i]
        require(r.get("case_id", pin["case_id"]) == pin["case_id"], i)
        name = "source_sha256" if side == "old" else "reference_sha256"
        require(r["archive_sha256"] == pin[name], "archive " + i)
        require((r["matched"] is True if "matched" in r else r["status"] == "matched"), "result " + i)
        require(len(r["phases"]) == 3 and all(p["exit_code"] == 0 for p in r["phases"]), i)
        bins[key][side] = r["control_sha256"]
    require(set(bins) == expected, "wrong cases or configurations")
    for key, pair in bins.items():
        require(set(pair) == {"old", "reference"} and len(set(pair.values())) == 1, key)
    return Counter(i for i, _ in bins)


def build():
    data = index(DATA / "cases.jsonl", UNIVERSE)
    endpoints = index(DATA / "endpoints.csv", UNIVERSE)
    t = index(EX / "cases.csv", UNIVERSE)
    route = index(BASE / "routing.csv", UNIVERSE)
    mat = index(BASE / "material-map.csv", UNIVERSE)
    visibility = index(P / "input-audit.csv", UNIVERSE)
    require(read(DATA / "recovered/scored.csv") == [], "historical snapshot changed")
    require(len({x["case_id"] for x in data.values()}) == 120, "duplicate case_id")
    groups = memberships(data)
    by_batch = defaultdict(set)
    for i, r in t.items():
        by_batch[r["批次"]].add(i)
        d = data[i]
        for k in ("case_id", "crate", "track", "split_group"):
            require(r[k] == d[k] == route[i][k], (i, k))
        require(d["version"] == r["旧版"] == endpoints[i]["version"], i)
        require(d["source_sha256"] == endpoints[i]["source_sha256"], i)
        require(mat[i]["case_id"] == r["case_id"] and mat[i]["source_batch"] == d["snapshot_batch"], i)
        require(set(r["同组其他编号"].split()) == set(groups[d["split_group"]]) - {i}, i)
        require(d["approved_oracle"] is None and route[i]["eligible"] == "no", i)
        require(r["准入决定"] == "暂缓" and "本轮未复验" in r["目标配对复验"], i)
        require(all(r[x].strip() for x in ("下一步", "证据索引", "阻塞与恢复条件", "独立回归")), i)
        for link in r["证据索引"].split(" | "):
            path, _, anchor = link.partition("#")
            f = (EX / path).resolve()
            require(EX in f.parents and anchor == i and f.is_file() and i in f.read_text(), link)
        require(visibility[i]["release"] == "held_for_review", i)
    require(len(groups) == 110 and len(by_batch) == 20, "group/batch count")
    b = lambda lo, hi: set().union(*(by_batch[f"B{j:02}"] for j in range(lo, hi+1)))
    m_set = set().union(*(by_batch[f"M{j}"] for j in range(1,8)))
    c_set = by_batch["C"]
    priority = {"A-008", "A-042", "A-084"}
    require(priority <= m_set and len(c_set) == 4, "priority/compile")
    require({i for i,r in t.items() if r["首次排期"] == "P1"} == b(1,1), "P1")
    require(c_set == {i for i, d in data.items() if d["track"] == "compile"}, "track")
    require({i for i,r in t.items() if r["首次排期"] == "P3"} == b(2,5) | priority | c_set, "P3")
    require({i for i,r in t.items() if r["首次排期"] == "P4"} == (b(6,12) | m_set) - priority, "P4")
    m_rows = index(P / "materials/cases.csv", m_set)
    pr = index(P / "projects/cases.csv", b(6,12))
    scope = index(P / "scope/cases.csv", b(7,12))
    for i, r in {**pr, **m_rows}.items():
        require(r["batch"] == t[i]["批次"], i)
    for i, r in scope.items():
        require(r["paired_metadata"] == pr[i]["paired_metadata"] and r["batch"] == pr[i]["batch"], i)
    rt = index(EX / "p3/bindings/runtime.csv", b(2,5) | priority)
    comp = index(EX / "p3/bindings/compile.csv", c_set)
    hist = read(EX / "p3/bindings/historical.csv")
    require(sum(int(r["historical_rows_checked"]) for r in rt.values()) ==
            sum(int(r["records"]) for r in hist) == 242, "P3 history")
    for i, row in {**rt, **comp}.items():
        require(row["old_version"] == data[i]["version"] and
                row["reference_endpoint"] == endpoints[i]["reference_endpoint"], i)
    receipts = index(BASE / "controls.csv")
    baseline = {i for i,r in receipts.items() if r["result"] == "matched"}
    require(baseline == {i for i,r in t.items() if r["基线合法对照"] == "双端一致"}, "old pairs")
    require(all(route[i]["legal_pair"] == receipts.get(i,{}).get("result","not_run") for i in t), "route")
    dev = lambda ids: {(i, "dev") for i in ids}
    p1 = checked_pairs(read(EX / "p1/public.json"), dev(b(1,1)), endpoints)
    p3 = checked_pairs(read(EX / "p3/controls/receipts.jsonl"),
                       dev(b(2,5)) | {("A-117","release")}, endpoints)
    rec = read(P / "controls/receipts.json")
    p4 = checked_pairs(rec["rows"], dev({"A-029","A-076"}), endpoints)
    held = read(P / "controls/held.json")
    require(held["a_id"] == "A-089" and held["decision"] == "held" and
            len(held["individual_runs"]) == 2 and
            {x["side"]: x["matched"] for x in held["individual_runs"]} ==
            {"old":False,"reference":True}, "B06 disagreement")
    require(set(rec["not_run"]) | set(p4) | {"A-089"} == b(6,6) and len(rec["not_run"]) == 4, "B06")
    independent = index(EX / "p2/decisions.json", b(1,1))
    require(all(r["decision"] == "hold" and r["semantic_review"] == "pending"
                for r in independent.values()), "P2 decisions")
    latest = p1 + p3 + p4
    any_pair = baseline | set(latest)
    require(len(baseline)==11 and len(any_pair)==17 and ADAPTED <= set(p3)-baseline, "pair totals")
    cases = []
    for i, r in sorted(t.items()):
        if i in m_set:
            status = m_rows[i]["status"]
            level = m_rows[i]["level"]
        elif i in b(6,6):
            status = "待复核" if i in p4 else "阻塞"
            level = "public_matched" if i in p4 else rec["not_run"].get(i,"public_disagreement")
        elif i in scope:
            status = "待复核" if pr[i]["paired_metadata"] == "1" else "阻塞"
            level = "metadata_paired" if status == "待复核" else "metadata_incomplete"
        else:
            status = "阻塞" if i == "A-082" else "待复核"
            level = "compile_history" if i in comp else ("calibration" if i in p1 else "runtime_history")
        require(status == r["本轮状态"], "incorrect status " + i)
        cases.append(dict(a_id=i, batch=r["批次"], track=r["track"], split_group=r["split_group"],
                 evidence=level, baseline_pair=route[i]["legal_pair"], new_matched_profiles=latest[i],
                 any_matched=int(i in any_pair), adapted=int(i in ADAPTED),
                 input_flags=visibility[i]["flags"], target_replay="not_run",
                 regression_semantics="pending" if i in independent else "unconfirmed",
                 status=status, decision=r["准入决定"], evidence_index=r["证据索引"]))
    group_rows = []
    for key, ids in sorted(groups.items()):
        batches = sorted({t[i]["批次"] for i in ids})
        group_rows.append(dict(split_group=key, members=" ".join(ids), count=len(ids),
                 tracks=" ".join(sorted({t[i]["track"] for i in ids})), batches=" ".join(batches),
                 cross_batch=int(len(batches)>1), cases_with_pair=len(set(ids) & any_pair),
                 task_boundary="review_together" if len(ids)>1 else "single_candidate",
                 status="暂缓"))
    return cases, group_rows, summarize(data,t,mat,visibility,group_rows,comp,pr,m_rows,baseline,latest)


def summarize(data,t,mat,visibility,groups,comp,pr,m_rows,baseline,latest):
    pairs = baseline | set(latest)
    def distribution(ids):
        return dict(cases=len(ids),families=Counter(data[i]["family"] for i in ids),
                    source_batches=len({data[i]["snapshot_batch"] for i in ids}),
                    append_batch=sum(data[i]["snapshot_batch"] == "B20261125-248" for i in ids),
                    original_v1=sum(mat[i]["original_v1"] == "true" for i in ids))
    by_batch = {}
    for label in sorted({r["批次"] for r in t.values()}):
        ids = {i for i, r in t.items() if r["批次"] == label}
        by_batch[label] = dict(cases=len(ids), awaiting_review=sum(t[i]["本轮状态"]=="待复核" for i in ids),
                               blocked=sum(t[i]["本轮状态"]=="阻塞" for i in ids),with_pair=len(ids & pairs))
    history = read(EX / "p2/history/history.json")["cases"]
    unique = {(x["a_id"],r["role"],r["scenario"]) for x in history for r in x["paired_scenarios"]}
    require(sum(int(x["scenario_pairs"]) for x in comp.values()) == 7 and len(unique) == 11, "scenario units")
    require(all(int(x["old_accept"]) == int(x["reference_diagnostic_reject"]) ==
                3*int(x["scenario_pairs"]) for x in comp.values()), "compile runs")
    counts = Counter(r["本轮状态"] for r in t.values())
    require(counts == {"待复核":70,"阻塞":50}, "status counts")
    require(len(pr)==37 and len(m_rows)==67 and len(t)==120, "work coverage")
    flags = Counter(f for r in visibility.values() for f in r["flags"].split("|") if f)
    return dict(cases=len(t), crates=len({x["crate"] for x in data.values()}),
        tracks=Counter(r["track"] for r in t.values()),first_stage=Counter(r["首次排期"] for r in t.values()),
        status=counts,decisions=Counter(x["准入决定"] for x in t.values()),batches=by_batch,
        entry_available=sum(r["reconciled_entry"]=="true" for r in mat.values()),
        project_available=sum(r["reconciled_project"]=="true" for r in mat.values()),
        groups=len(groups),group_sizes=Counter(g["count"] for g in groups),
        cross_batch_groups=[g["split_group"] for g in groups if g["cross_batch"]],
        task_units=dict(approved=0,total_independent_tasks=None,target_replays=0,frozen=False),
        public_legal=dict(baseline=len(baseline),new_cases=len(latest),new_profile_pairs=sum(latest.values()),
                          newly_covered=sorted(pairs-baseline),with_any_pair=len(pairs),adapted=sorted(ADAPTED)),
        scenarios=dict(all_targets=None,approved=0,
            p2_archive_by_role=Counter(role for _,role,_ in unique),
            p2_archive_profile_pairs=sum(len(x["paired_scenarios"]) for x in history),
            compile_archive_pairs=sum(int(x["scenario_pairs"]) for x in comp.values())),
        model_input_review=dict(files=sum(int(x["files"]) for x in visibility.values()),
              case_flags=flags,flagged=sum(bool(x["flags"]) for x in visibility.values()),released=0),
        distributions=dict(full=distribution(set(t)),original_v1=distribution({i for i in t if mat[i]["original_v1"]=="true"}),
                           with_any_pair=distribution(pairs)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true",help="write only the three derived P4 reports")
    args = parser.parse_args()
    cases, groups, summary = build()
    outputs = {"dispositions.csv":render(cases),"groups.csv":render(groups),
               "summary.json":(json.dumps(summary,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()}
    for name, content in outputs.items():
        if args.write:
            (P/name).write_bytes(content)
        require((P/name).read_bytes()==content, "changed output " + name)
        print(name,hashlib.sha256(content).hexdigest())
    print("120 dispositions, 110 groups, 17 cases with a matched legal pair. No admissions.")


if __name__ == "__main__":
    main()
