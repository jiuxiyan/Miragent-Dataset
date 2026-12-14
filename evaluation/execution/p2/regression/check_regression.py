"""Check the public P2 snapshot and optionally the evaluator's original JSONL.

No test is executed here. Matching hashes confirm the evidence linkage.
Semantic independence and admission still require separate review.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
EVAL = HERE.parents[2]
EXPECTED = "e295a71410280d13c427e77102c742fdddc95a08483bbe511f204bf2d69d7de3"
PAIRS = {(cid, side) for cid in ("A-062", "A-074") for side in ("old", "reference")}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def keyed(rows):
    pairs = {(x["a_id"], x["side"]): x for x in rows}
    require(len(rows) == 4 and set(pairs) == PAIRS, "incomplete or duplicate endpoint")
    return pairs


def check(data):
    pairs = keyed(data["rows"])
    public = keyed(json.loads((EVAL / "execution/p1/public.json").read_bytes()))
    with (EVAL / "data/endpoints.csv").open(encoding="utf8", newline="") as stream:
        cases = {r["a_id"]:r for r in csv.DictReader(stream)}
    require(data["schema"] == 1 and data["approval"] == "pending"
            and data["role"] == "independent_legal_regression", "unexpected role")
    require(data["profile"] == "dev" and data["offline"] is True and data["flags"] == []
            and data["seed"] == "default" and data["repetitions"] == 1, "environment mismatch")
    tools = data["tools"]
    for (cid, side), row in pairs.items():
        ref = public[cid, side]
        source = "source_sha256" if side == "old" else "reference_sha256"
        require(row["archive_sha256"] == cases[cid][source] == ref["archive_sha256"], "source mismatch")
        require(row["default_features"] is ref["default_features"] and row["test_sha256"] != ref["control_sha256"],
                "configuration mismatch or public test reused")
        compiler = ref["tools"]["rustc"].splitlines()
        require("host: " + tools["host"] in compiler and "commit-hash: " + tools["rustc_commit"] in compiler
                and ref["tools"]["miri"].startswith("miri " + tools["miri"] + " (" + tools["rustc_commit"][:10])
                and ref["tools"]["cargo"].startswith("cargo " + tools["cargo"] + " (" + tools["cargo_commit"]),
                "toolchain mismatch")
        for key in ("test_sha256", "subject_sha256", "lock_sha256", "manifest_sha256", "receipt_sha256"):
            require(re.fullmatch("[0-9a-f]{64}", row[key]), "invalid digest")
        for key in ("test_sha256", "manifest_sha256", "features"):
            require(row[key] == pairs[cid, "old"][key], "different paired test or settings")
        stages = row["phases"]
        require([p["stage"] for p in stages] == ["metadata", "check", "miri"] and row["matched"] is True
                and all(type(p["exit_code"]) is int and p["exit_code"] == 0
                        and type(p["elapsed_ms"]) is int and p["elapsed_ms"] >= 0 for p in stages),
                "phase or behavior mismatch")
    require(len({r["test_sha256"] for r in pairs.values()}) == 2, "shared client")
    require(len({r["receipt_sha256"] for r in pairs.values()}) == 4, "reused receipt")


def check_original(data, original):
    lines = original.read_bytes().splitlines()
    by_digest = {digest(line): json.loads(line) for line in lines}
    require(len(lines) == len(by_digest) == 4, "wrong private receipt count")
    for row in data["rows"]:
        record = by_digest.get(row["receipt_sha256"])
        require(record is not None, "private receipt hash mismatch")
        for key in row.keys() - {"phases", "receipt_sha256"}:
            require(record[key] == row[key], "private field mismatch")
        for key in ("profile", "offline", "seed"):
            require(record[key] == data[key], "private configuration mismatch")
        phases = [dict(stage=p["stage"], elapsed_ms=p["elapsed_ms"], exit_code=p["returncode"])
                  for p in record["phases"]]
        require(phases == row["phases"], "private phase mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, help="optional evaluator receipt JSONL")
    args = parser.parse_args()
    raw = (HERE / "summary.json").read_bytes()
    require(digest(raw) == EXPECTED, "snapshot changed")
    saved = json.loads(raw)
    check(saved)
    if args.private:
        check_original(saved, args.private)
    print("4/4 P2 regression records checked. Admission pending.")
