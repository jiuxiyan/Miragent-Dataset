"""Render the self-contained, read-only local case explorer."""

from population import *
from release_data import ledger


def page(create=False):
    rows = ledger()
    require(serialize(rows) == (dest(89) / "cases.jsonl").read_bytes(), "stale status file")
    src = (HERE / "explorer.template.html").read_text()
    require(src.count("__CASES_JSON__") == 1, "incorrect template")
    data = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    result = src.replace("__CASES_JSON__", data).encode()
    publish(89, {"index.html": result}, create)
    return sha(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    print(page(p.parse_args().create))
