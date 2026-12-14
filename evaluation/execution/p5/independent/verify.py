"""Independent, standard-library audit of v1-candidate.1, without execution or private inputs."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from io import StringIO
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
EV = HERE.parents[2]
VERSION = "v1-candidate.1"
BASE = "execution/p5/" + VERSION + "/"
CORE = {
    "data/cases.jsonl": "c04e6a48a3be5201ea14c9cd7b624f58981a687d3d9ea9036faa81f1c1412ef1",
    "data/endpoints.csv": "3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33",
    "execution/p4/dispositions.csv": "4538e4ed29beeb4463831c75a17b25997e70105dc3be4e5d03f5fce7d377ae94",
    "execution/p4/groups.csv": "98eaab6079bce400531f053a51594212295d8dbc0f92ec7cfea60d0f05f4ddea",
}
EXPECTED = {f"A-{n:03d}" for n in range(1, 121)}
COMPILE = {"A-075", "A-078", "A-082", "A-119"}


def ensure(value, context):
    if not value:
        raise ValueError(context)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(rows, field="a_id"):
    by_id = {r[field]: r for r in rows}
    ensure(len(by_id) == len(rows) and all(by_id), "missing or repeated " + field)
    return by_id


def csv_rows(text, label, required):
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    fields = next(reader, [])
    ensure(fields and all(fields) and len(fields) == len(set(fields))
           and set(required) <= set(fields), "invalid header " + label)
    result = []
    for n, values in enumerate(reader, 2):
        ensure(len(values) == len(fields) and all("\x00" not in s for s in values),
               f"{label} malformed record {n}")
        result.append(dict(zip(fields, values)))
    return result


class Sources:
    """Only literal table names and explicitly allowed evidence tables are read."""
    def __init__(self):
        self.hashes = {}

    def read(self, name):
        path = EV / name
        ensure(not path.is_symlink() and path.resolve() == path, "indirect source " + name)
        raw = path.read_bytes()
        value = sha(raw)
        ensure(self.hashes.setdefault(name, value) == value, "input changed during audit")
        if name in CORE:
            ensure(value == CORE[name], "wrong snapshot " + name)
        return raw.decode("utf-8-sig")

    def table(self, name, required=("a_id",)):
        return csv_rows(self.read(name), name, required)

    def records(self, name):
        text = self.read(name)
        if name.endswith(".jsonl"):
            return [json.loads(line) for line in text.splitlines()]
        return json.loads(text)


def components(cases):
    """Connect cases sharing any of four provenance keys, then traverse the graph."""
    lookup = defaultdict(set)
    for cid, c in cases.items():
        repo = (c["repository"] or "").casefold().rstrip("/").removesuffix(".git")
        keys = [("crate", c["crate"]), ("repo", repo), ("archive", c["source_sha256"])]
        keys.extend(("commit", x) for x in c["fix_commits"])
        for key in keys:
            if key[1]:
                lookup[key].add(cid)
    adjacency = {cid: set() for cid in cases}
    for group in lookup.values():
        for cid in group:
            adjacency[cid].update(group)
    unseen = set(cases)
    clusters = {}
    while unseen:
        start = min(unseen)
        members = set()
        stack = [start]
        while stack:
            cid = stack.pop()
            if cid not in members:
                members.add(cid)
                stack.extend(adjacency[cid] - members)
        unseen.difference_update(members)
        clusters[start] = members
    return clusters


def identities(files):
    cases = unique(files.records("data/cases.jsonl"))
    endpoints = unique(files.table("data/endpoints.csv"))
    routing = unique(files.table("execution/p4/dispositions.csv"))
    ensure(set(cases) == set(endpoints) == set(routing) == EXPECTED, "identity coverage")
    ensure(len(unique(list(cases.values()), "case_id")) == 120, "case IDs")
    ensure(len({r["crate"] for r in cases.values()}) == 112, "crate count")
    for cid, c in cases.items():
        end, route = endpoints[cid], routing[cid]
        for column in ("case_id", "crate", "version", "source_sha256", "reference_endpoint"):
            ensure(c[column] == end[column], cid + " " + column)
        ensure(all(re.fullmatch("[a-f0-9]{64}", end[key]) for key in ("source_sha256", "reference_sha256"))
               and end["source_sha256"] != end["reference_sha256"], cid + " version pair")
        track = "compile" if cid in COMPILE else "runtime"
        ensure(c["track"] == route["track"] == track and (route["batch"] == "C") == (cid in COMPILE),
               cid + " track")
        ensure(route["decision"] == "暂缓" and route["target_replay"] == "not_run", cid + " evidence status")
    clusters = components(cases)
    saved = unique(files.table("execution/p4/groups.csv", ("split_group", "members")), "split_group")
    ensure(set(clusters) == set(saved) and Counter(map(len, clusters.values())) == {1:103, 2:4, 3:3},
           "component counts")
    for key, members in clusters.items():
        ensure(sorted(members) == sorted(saved[key]["members"].split()), key + " group membership")
        for cid in members:
            ensure(cases[cid]["split_group"] == routing[cid]["split_group"] == key, cid + " provenance")
    ensure(Counter((r["track"], r["status"]) for r in routing.values()) == {
        ("runtime", "待复核"):67, ("runtime", "阻塞"):49, ("compile", "待复核"):3, ("compile", "阻塞"):1},
        "status by track")
    return cases, endpoints, routing


def evidence(files, routing, endpoints):
    tables = {}
    for name in ("p3/bindings/compile.csv", "p3/bindings/runtime.csv", "p4/materials/cases.csv",
                 "p4/projects/cases.csv", "p4/scope/cases.csv"):
        tables[name] = unique(files.table("execution/" + name))
    for name in ("p1/public.json", "p2/decisions.json", "p3/controls/receipts.jsonl",
                 "p4/controls/receipts.json", "p4/controls/held.json"):
        obj = files.records("execution/" + name)
        if isinstance(obj, list):
            tables[name] = {r["a_id"] for r in obj}
        elif "rows" in obj:
            tables[name] = {r["a_id"] for r in obj["rows"]} | set(obj["not_run"])
        else:
            tables[name] = {obj["a_id"]}
    links = 0
    for cid, route in routing.items():
        seen = set()
        for token in route["evidence_index"].split(" | "):
            name, sep, key = token.partition("#")
            ensure(sep and key == cid and name in tables and cid in tables[name] and name not in seen,
                   cid + " evidence ownership")
            seen.add(name)
            links += 1
    ensure(set(tables["p3/bindings/compile.csv"]) == COMPILE, "compile evidence membership")
    old = files.records("results/macos-arm64/reference-controls.jsonl")
    baseline = {x["a_id"] for x in old if x["matched"] is True and x["status"] == "matched"}
    public = defaultdict(set)
    private = files.records("execution/p2/regression/summary.json")
    ensure(private["approval"] == "pending", "private status")
    groups = (("p1",files.records("execution/p1/public.json")),
              ("p2",private["rows"]),
              ("p3",files.records("execution/p3/controls/receipts.jsonl")),
              ("p4",files.records("execution/p4/controls/receipts.json")["rows"]))
    for origin, rows in groups:
        for row in rows:
            cid, side = row["a_id"], row["side"]
            key = (origin, cid, row.get("profile", "dev"))
            ensure(side in ("old","reference") and side not in public[key], cid + " repeated arm")
            h = "source_sha256" if side == "old" else "reference_sha256"
            ensure(row["archive_sha256"] == endpoints[cid][h] and cid not in COMPILE, cid + " bound release")
            ensure((row.get("status") == "matched" if origin == "p3" else row["matched"] is True)
                   and all(type(p["exit_code"]) is int and p["exit_code"] == 0 for p in row["phases"]),
                   cid + " control phase")
            public[key].add(side)
    ensure(all(s == {"old","reference"} for s in public.values()), "unpaired control")
    profiles = Counter(cid for origin,cid,_ in public if origin != "p2")
    ensure(len(baseline) == 11 and len(profiles) == 14 and sum(profiles.values()) == 15 and
           len(baseline | set(profiles)) == 17 and len(public) == 17, "paired legal controls")
    for cid, route in routing.items():
        ensure(int(route["new_matched_profiles"]) == profiles[cid] and
               int(route["any_matched"]) == int(cid in baseline or cid in profiles), cid + " control coverage")
    return links, set(public)


def expected_scenarios(files, profiles):
    """Count logical cases independently. Preserve failures and merge repeats and profiles."""
    counts = Counter()
    history = files.records("execution/p2/history/history.json")
    ensure(history["scope"] == "archived_only" and history["new_target_runs"] == 0, "historical scope")
    historical = {(case["a_id"], p["role"], p["scenario"])
                  for case in history["cases"] for p in case["paired_scenarios"]}
    counts.update((cid, "p2_history", role) for cid, role, _ in historical)
    for r in files.table("execution/p3/bindings/compile.csv"):
        counts[r["a_id"], "compile_history", "compile_target"] += int(r["scenario_pairs"])
    baseline = files.records("results/macos-arm64/reference-controls.jsonl")
    ensure(Counter(r["status"] for r in baseline) == {"matched":11, "compile_failed":2, "metadata_blocked":2},
           "baseline outcomes")
    counts.update((r["a_id"], "baseline", "legal_control") for r in baseline)
    for origin,cid in {(origin,cid) for origin,cid,_ in profiles}:
        key = ("p2_regression", "private_regression") if origin == "p2" else (origin+"_public", "legal_control")
        counts[(cid, *key)] += 1
    held = files.records("execution/p4/controls/held.json")
    ensure(held["a_id"] == "A-089" and held["decision"] == "held"
           and {x["side"]: x["matched"] for x in held["individual_runs"]} == {"old":False,"reference":True},
           "unresolved control mismatch")
    counts[held["a_id"], "p4_public", "legal_control"] += 1
    ensure(Counter(origin for _,origin,_ in counts.elements()) == {
        "p2_history":11, "compile_history":7, "baseline":15, "p1_public":2,
        "p3_public":10, "p4_public":3, "p2_regression":2}, "scenario source inventory")
    return counts


def validate_candidate(files, cases, endpoints, routing, expected):
    task_fields = ("a_id", "case_id", "track", "split_group", "source_sha256", "reference_sha256",
                   "decision", "status")
    tasks = unique(files.table(BASE + "tasks.csv", task_fields))
    held = unique(files.table(BASE + "held.csv", ("a_id", "reason", "next_step")))
    ensure(set(tasks) == set(held) == EXPECTED, "candidate and hold membership")
    for name in ("excluded.csv", "scored.csv"):
        ensure(not files.table(BASE + name, ()), name + " must be header-only")
    for cid, task in tasks.items():
        route, end = routing[cid], endpoints[cid]
        for field in ("case_id","track","split_group","source_sha256"):
            ensure(task[field] == cases[cid][field], cid + " changed " + field)
        ensure(task["reference_sha256"] == end["reference_sha256"], cid + " wrong reference")
        ensure(task["status"] == route["status"] and task["decision"] == "hold", cid + " status")
        ensure(held[cid]["reason"].strip() and held[cid]["next_step"].strip(), cid + " incomplete hold")
        for field in ("batch","evidence_index","target_replay"):
            if field in task:
                ensure(task[field] == route[field], cid + " changed " + field)
        for field in ("case_id","track","split_group","status","decision"):
            if field in held[cid]:
                ensure(held[cid][field] == task[field], cid + " held mismatch " + field)
    fields = ("a_id","scenario_id","origin","role","scoring")
    scenarios = files.table(BASE + "scenarios.csv", fields)
    seen = set()
    for s in scenarios:
        cid, key = s["a_id"], s["scenario_id"]
        ensure(cid in tasks and key.strip() and key.strip() == key and (cid,key) not in seen, "invalid scenario key")
        seen.add((cid,key))
        ensure(s["scoring"] == "no" and (s["origin"] == "compile_history") == (cid in COMPILE),
               cid + " scenario track or scoring")
        for field in ("track","case_id","split_group"):
            if field in s:
                ensure(s[field] == tasks[cid][field], cid + " scenario mismatch " + field)
    actual = Counter((s["a_id"], s["origin"], s["role"]) for s in scenarios)
    ensure(actual == expected, "scenario coverage differs by case, origin or role")
    return {
        "candidate_rows": len(tasks), "held": len(held), "excluded": 0, "scored": 0,
        "tracks": dict(Counter(r["track"] for r in tasks.values())),
        "status": dict(Counter(r["status"] for r in tasks.values())),
        "split_groups": len({r["split_group"] for r in tasks.values()}),
        "known_scenarios": len(scenarios), "cases_with_known_scenarios": len({s["a_id"] for s in scenarios}),
        "scenarios_by_origin": dict(Counter(s["origin"] for s in scenarios)),
        "scoring_scenarios": 0,
    }


def audit(files):
    cases, endpoints, routing = identities(files)
    links, profiles = evidence(files, routing, endpoints)
    expected = expected_scenarios(files, profiles)
    report = validate_candidate(files, cases, endpoints, routing, expected)
    report["evidence_links"] = links
    return {"version": VERSION, "verification": "passed", "scope": "public_metadata_only",
            "counts": report, "sha256": files.hashes, "checker_sha256": sha(Path(__file__).read_bytes())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="save or refresh this checker's receipt.json")
    args = parser.parse_args()
    result = audit(Sources())
    raw = (json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False)+"\n").encode("utf8")
    output = HERE / "receipt.json"
    ensure(not output.is_symlink(), "indirect output")
    if args.write:
        output.write_bytes(raw)
    elif output.exists():
        ensure(output.read_bytes() == raw, "saved receipt differs")
    print(json.dumps(result["counts"], sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    main()
