"""Offline integrity checks. --private additionally reads local archival objects, no builds or model runs."""

from baseline import *
import subprocess
import importlib.util


def reader_at(root):
    spec = importlib.util.spec_from_file_location("a110_reader", root / "reader.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private", action="store_true")
    p.add_argument("--deep", action="store_true")
    a = p.parse_args()
    check(not a.deep or a.private, "complete archive required")

    def call(name, *argv):
        print(name, flush=True)
        proc = subprocess.run([sys.executable, "-B", str(name), *argv], cwd=EX, capture_output=True)
        if proc.returncode:
            sys.stderr.buffer.write(proc.stderr)
            raise ValueError("check failed: " + str(name))

    if a.private:
        call("repair/historical.py", "--private", *(["--deep"] if a.deep else []))
        for n in [77, 78]:
            call("repair/cohort.py", str(n), "--private")
        for n in [81, 82, 83]:
            call("repair/expand.py", str(n))
        call("repair/scope84.py", *(["--deep"] if a.deep else []))
        call("repair/summary_matrix.py")
        call("repair/maintenance_check.py")
        for version in ("fr-4", "fr-6"):
            call("repair/release_check.py", "--release", version)
        if a.deep:
            for script in ("corpus", "coverage"):
                call("feasibility/" + script + ".py")
        for script in (
            "excerpts",
            "ambiguity",
            "compiler",
            "comparability",
            "source_pairs",
            "observations",
        ):
            call("feasibility/" + script + ".py")
    for script in ("baseline", "dataset", "view", "test_release"):
        call("feasibility/" + script + ".py")
    r = reader_at(HERE / "P5.95")
    parts = r.verify()
    print(
        json.dumps(
            dict(
                mode="deep" if a.deep else "private" if a.private else "public",
                counts={k: len(v) for k, v in parts.items()},
                verified=True,
            )
        )
    )


if __name__ == "__main__":
    main()
