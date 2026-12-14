"""Check the sanitized pilot review and optionally evaluator-side originals.

Reads data only. No test client is compiled or executed. Digest checks cannot
decide semantic independence or approve a candidate.
"""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EV = HERE.parents[2]
IDS = {"A-062", "A-074"}
KEYS = {(cid, side) for cid in IDS for side in ("old", "reference")}


def require(ok):
    if not ok:
        raise ValueError("pilot review evidence does not match the pinned snapshot")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, digest):
    raw = (EV / path).read_bytes()
    require(sha(raw) == digest)
    return raw


def pairs(records):
    table = {(r["a_id"], r["side"]): r for r in records}
    require(len(records) == 4 and set(table) == KEYS)
    return table


def clean_exit(stages, field):
    return all(type(x[field]) is int and x[field] == 0 for x in stages)


def snapshot():
    public = pairs(json.loads(pinned("execution/p1/public.json",
        "27855fffce573af3e345f8525243d8989a0452ad0b58b9fc72b25868ae44b6d4")))
    summary = json.loads(pinned("execution/p2/regression/summary.json",
        "e295a71410280d13c427e77102c742fdddc95a08483bbe511f204bf2d69d7de3"))
    regression = pairs(summary["rows"])
    prior = [json.loads(line) for line in pinned("results/macos-arm64/controls.jsonl",
        "beeebeff5fa5c200b1efa0e4fb9cd4c965a29ef6121f0b4affacf91f42b46d47").splitlines()]
    previous = {r["a_id"]: r for r in prior if r["a_id"] in IDS}
    require(set(previous) == IDS and summary["approval"] == "pending")
    require(summary["repetitions"] == 1 and summary["profile"] == "dev"
            and summary["offline"] is True and summary["flags"] == [])
    receipt_ids = set()
    for key in KEYS:
        cid, side = key
        pub, reg = public[key], regression[key]
        require(pub["archive_sha256"] == reg["archive_sha256"]
                and pub["default_features"] is reg["default_features"])
        require(pub["control_sha256"] == public[cid, "old"]["control_sha256"]
                and reg["test_sha256"] == regression[cid, "old"]["test_sha256"])
        require(len({previous[cid]["control_sha256"], pub["control_sha256"], reg["test_sha256"]}) == 3)
        require(pub["matched"] is True and reg["matched"] is True and pub["profile"] == "dev")
        require([s["phase"] for s in pub["phases"]] == ["metadata", "compile", "control"]
                and [s["stage"] for s in reg["phases"]] == ["metadata", "check", "miri"])
        require(all(clean_exit(x["phases"], "exit_code") for x in (pub, reg)))
        require(pub["phases"][-1]["stdout"] == pub["expected_stdout"] + "\n")
        receipt_ids.update((pub["receipt_sha256"], reg["receipt_sha256"]))
    require(len(receipt_ids) == 8)
    review = json.loads((HERE / "review.json").read_bytes())
    require(len(review) == 2 and {r["a_id"] for r in review} == IDS)
    for row in review:
        require(row["decision"] == "hold" and row["human_approved"] is False
                and row["source_duplicate"] is False and row["new_executions"] == 0
                and row["public_endpoint_records"] == row["private_endpoint_records"] == 2
                and row["semantic_relation"] == "complementary_partial_overlap"
                and row["findings"] and row["next_step"])
    return public, regression


def originals(path, saved):
    lines = path.read_bytes().splitlines()
    table = pairs([json.loads(line) for line in lines])
    for line in lines:
        r = json.loads(line)
        ref = saved[r["a_id"], r["side"]]
        require(sha(line) == ref["receipt_sha256"] and r["matched"] is True)
        require(all("--offline" in x["command"] and "--locked" in x["command"]
                    for x in r["phases"]))
    return table


def full(public, regression, args):
    pub = originals(args.public_records, public)
    reg = originals(args.regression_records, regression)
    source_ids = {sha(p.read_bytes()) for p in args.clients}
    require(len(source_ids) == 2 and source_ids == {x["test_sha256"] for x in regression.values()})
    for key in KEYS:
        cid, side = key
        pr, rr = pub[key], reg[key]
        control = EV / "adjudication" / "public-controls" / (cid + ".rs")
        require(sha(control.read_bytes()) == pr["control_sha256"] == public[key]["control_sha256"])
        require(rr["test_sha256"] == regression[key]["test_sha256"]
                and pr["archive_sha256"] == rr["archive_sha256"] == public[key]["archive_sha256"])
        require(pr["tools"] == rr["tools"] == public[key]["tools"]
                and pr["profile"] == rr["profile"] == "dev" and not pr["flags"]
                and rr["offline"] is True and rr["miriflags"] == rr["rustflags"] == "")
        require(clean_exit(pr["phases"], "exit_code") and clean_exit(rr["phases"], "returncode"))
        require(pr["phases"][-1]["stdout"] == pr["expected_stdout"] + "\n")
        require(rr["phases"][-1]["stdout"] and
                rr["phases"][-1]["stdout"] == reg[cid, "old"]["phases"][-1]["stdout"])
        for row in (pr, rr):
            require(("deprecated" in row["phases"][-1]["stderr"].lower()) == (cid == "A-074"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--public-records", type=Path)
    p.add_argument("--regression-records", type=Path)
    p.add_argument("--clients", type=Path, nargs=2)
    args = p.parse_args()
    try:
        pub, reg = snapshot()
        if any(vars(args).values()):
            require(all(vars(args).values()))
            full(pub, reg, args)
            print("Original records and client identities verified for both pairs.")
        print("8 recorded endpoints checked. Two cases held. No new runs.")
    except (ValueError, OSError, KeyError, TypeError, IndexError):
        raise SystemExit("Pilot evidence check failed. Inspect the inputs privately.") from None
