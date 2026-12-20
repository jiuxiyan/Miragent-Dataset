"""Verify the restricted historical summaries against the two release objects.
A text excerpt is a separate level of evidence. Even a matching location does not reconstruct a process result.
"""

from baseline import *
from pair_support import archive, history, TASKS, entries, original
from summary_matrix import pair, REPORTED
from source_records import archives
from pathlib import PurePosixPath
import tarfile


def source_checks(task, excerpt):
    points = re.findall(r"([a-zA-Z0-9_/.-]+\.rs):(\d+)", excerpt)
    check(len(points) == 2, "unexpected number of source references")
    digests = {}
    for arm, path, pin in archives(task):
        check(
            path.resolve() == path and hashlib.sha256(path.read_bytes()).hexdigest() == pin,
            "release identity",
        )
        files = {}
        with tarfile.open(path, mode="r:gz") as z:
            for m in z:
                if not m.isfile():
                    continue
                root, _, k = m.name.partition("/")
                check(
                    root == path.stem and ".." not in k.split("/") and k not in files,
                    "ambiguous archive path",
                )
                if k.startswith("src/") and k.endswith(".rs"):
                    check(m.size <= 8 * 1024**2, "oversized source")
                    files[k] = z.extractfile(m).read().decode().splitlines()
        digests[arm] = []
        for name, idx in points:
            matched = [v for k, v in files.items() if k == name or PurePosixPath(k).name == name]
            check(len(matched) <= 1, "nonunique library location")
            line = matched[0][int(idx) - 1] if matched and 0 < int(idx) <= len(matched[0]) else None
            if arm == "old":
                check(line and line.strip(), "old source location unavailable")
                tokens = lambda text: set(re.findall(r"[a-zA-Z_][a-zA-Z0-9_]{2,}", text))
                check(len(tokens(line) & tokens(excerpt)) >= 2, "excerpt needs review")
            digests[arm].append(mark([name, idx, line]) if line is not None else None)
    return len(points), sum(a != b for a, b in zip(digests["old"], digests["reference"])), mark(digests)


def build():
    records = history()
    t = frozen(88)
    summaries = data(88, "matrix.csv")
    hold = indexed(data(88, "early.csv"))
    result = []
    with archive(381) as z:
        for i in sorted(REPORTED):
            d = records[i]
            task, _, matrix, row = pair(i, z, d)
            check(
                task == t[i]
                and mark(matrix)
                == mark(
                    [
                        {
                            k: (
                                int(v)
                                if k
                                in (
                                    "configuration_count",
                                    "old_reported_status",
                                    "reference_reported_status",
                                    "process_logs_verified",
                                )
                                else v
                            )
                            for k, v in a.items()
                        }
                        for a in summaries
                        if a["a_id"] == i
                    ]
                ),
                "wrong historical matrix",
            )
            b = d["build_environment"]
            check(
                b["host"] == "x86_64-unknown-linux-gnu"
                and b["cargo_offline"] is True
                and not b["MIRIFLAGS"]
                and b["miri"] == "rustc " + b["rustc"],
                "environment differs",
            )
            e = d["miri_failure_excerpt"]
            check(
                e.count("error: Undefined Behavior") > 0
                and sum(x.get("miri_failure_excerpt") == e for x in records.values()) == 1,
                "nonunique description",
            )
            points, changed, pin = source_checks(TASKS[i], e)
            check(changed == points, "changed source relationship")
            status = d["local_miri_status"]
            names = {
                PurePosixPath(m["member"]).stem for m in original(i)["members"] if m["sha256"] in entries(i)
            }
            check(
                len(names) == len(matrix)
                and all(n in status for n in names)
                and "zero_foreign_errors_no_weakening" in status
                and "default_stacked_borrows" in status,
                "indeterminate input agreement",
            )
            check(
                hold[i]["source_pair_same_clients"] == "True"
                and hold[i]["old_raw_runtime_receipts"] == "0",
                "scope changed",
            )
            result.append(
                dict(
                    a_id=i,
                    targets=len(matrix),
                    diagnostic_headers=e.count("error: Undefined Behavior"),
                    locations_in_original=points,
                    changed_source_lines=changed,
                    original_targets_same=True,
                    paired_reference_profiles_reported=sum(
                        g["configuration_count"] for g in matrix if g["reference_reported_status"] == 0
                    ),
                    profiles_required=sum(g["configuration_count"] for g in matrix),
                    original_process_receipts=0,
                    reference_process_receipts=0,
                    environment_recorded=True,
                    interpreter_version_independent=False,
                    diagnostic_digest=mark(e),
                    summary_digest=REPORTED[i],
                    identity=mark([row, pin, b, status]),
                    admitted=False,
                )
            )
    return result


if __name__ == "__main__":
    args = settings()
    rows = build()
    publish({"P5.91/excerpts.csv": rows}, args.create)
    print(
        [
            (
                r["a_id"],
                r["locations_in_original"],
                r["paired_reference_profiles_reported"],
                r["profiles_required"],
            )
            for r in rows
        ]
    )
