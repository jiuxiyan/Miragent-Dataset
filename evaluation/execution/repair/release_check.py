"""Reconstruct every appended candidate binding and compare every frozen denominator."""

from population import *
from check_suite import validate_suite
import score as sc
from fr_tests import TEST_RUN
from calibration import registered


def verify(version, create=False):
    if version == "fr-6":
        from full_evaluation import verify_all

        return verify_all(create)
    if version == "fr-5":
        from candidate_suite import verify_expanded

        return verify_expanded(create)
    stop, pin = sc.RELEASES[version]
    tasks = sc.suite(version)
    index = keyed(tasks)
    checkfiles = {}
    if stop > 80:
        for n in sorted(sc.EXPANSIONS):
            if n > stop:
                continue
            checks = validate_suite(get(n, "contracts.json"), get(n, "goals.json"), sc.expanded_map(n))
            require(
                len(checks) == get(n, "summary.json")["added"]
                and get(n, "summary.json")["goal_map"] == sc.EXPANSIONS[n],
                "wrong batch",
            )
            checkfiles[n] = table(checks)
    obj = encoded(dict(schema=sc.fr.SCHEMA, suite=pin, tasks=tasks))
    env = dict(schema=sc.fr.SCHEMA, suite=pin, run=TEST_RUN, submissions=[])
    missing = sc.score(tasks, env)
    require(
        missing["rate"] is missing["group_macro_rate"] is None
        and missing["unresolved"] == sorted(index)
        and missing["denominator"] == len(tasks),
        "missing histories must not be graded",
    )
    if stop == 80:
        publish(80, {"suite.json": obj}, False)
    else:
        publish(stop, {"suite.json": obj, "checked.csv": checkfiles[stop]}, create)
        for n, b in checkfiles.items():
            if n < stop:
                publish(n, {"checked.csv": b}, False)
    return dict(
        release=version,
        suite=pin,
        tasks=len(index),
        groups=missing["group_count"],
        targets=sum(
            len({v["slot"].split("/")[0] for v in t["requirements"] if v["kind"] == "target"})
            for t in tasks
        ),
        profiles=sum(len(t["requirements"]) - 1 for t in tasks),
        pending=len(RUNTIME - set(index)),
        method_results=0,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--release", choices=tuple(sc.RELEASES), default=sc.ACTIVE)
    p.add_argument("--create", action="store_true")
    a = p.parse_args()
    print(verify(a.release, a.create))
