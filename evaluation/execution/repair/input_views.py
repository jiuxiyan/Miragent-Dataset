"""Rebuild local method views from the original package. Never send, build or execute a projection."""

from population import *
from source_records import CONTROL, PREVIEWS, PINS
from pathlib import PurePosixPath
import supplemental_views as sv
from supplemental_views import rm, policy, PREV, LICENSE, COMMENTS, PARSER, nodes, pv, gate
from functools import lru_cache

ROOT = SEALED / "inputs"
OLD_ROOTS = [
    PRIVATE / "withheld",
    PRIVATE / "supplemental-review",
    STORE / "accession" / "review",
    STORE / "accession" / "review-extensions",
    CONTROL / "review",
    STORE / "p57-visibility",
]
UNFINISHED = {(v["a_id"], int(v["file_number"])): v for v in view(60, "remaining.csv")}
OLD_FILES = {(v["a_id"], int(v["file_number"])): v for v in view(56, "files.csv")}


@lru_cache(maxsize=1)
def details():
    return load(CONTROL / "view-details.json")


def fingerprint_files(files):
    return fingerprint({k: sha(v) for k, v in files.items()})


def prior(i):
    q = PREVIEWS[i]
    require(
        DATA[i]["visibility_digest"] == q["review_digest"] and q["release"] == "withheld",
        "preview mismatch",
    )
    for root in OLD_ROOTS:
        d = root / i
        if not d.exists():
            continue
        require(d.resolve() == d, "redirected path")
        paths = [p for p in d.rglob("*.rs")]
        require(all(p.resolve() == p for p in paths), "redirected member")
        files = {p.relative_to(d).as_posix(): original_bytes(p) for p in paths}
        if fingerprint_files(files) == q["review_digest"]:
            require(len(files) == int(q["files"]), "incomplete source list")
            return files
    raise ValueError("no exact snapshot " + i)


def blanks(b):
    return re.sub(rb"[^\r\n]", b" ", b)


def opaque(i, c, n, b, k, tool):
    """Protect non-code material without modifying the compiler input or using a projected file as a crate."""
    if k == "empty_original":
        require(not b, "nonempty file")
        return b, "empty_locked"
    root = PARSER.parse(b).root_node
    require(pv.lexical(tool, b, b, []) == "parsed", "unrecognized grammar")
    if k == "macro_scope" and (
        root.has_error or (i == "A-072" and pv.screen(c, n, b) == "tests_or_examples")
    ):
        return blanks(b), "locked_macro"
    require(not root.has_error, "ambiguous syntax")
    spans = sv.ranges(root, False, [])
    for t in nodes(root):
        if t.type in COMMENTS:
            spans.append(rm.interval(t))
        if t.type in ("attribute_item", "inner_attribute_item"):
            if pv.screen(c, "src/x.rs", t.text):
                spans.append(rm.interval(t))
        if t.type in ("string_literal", "raw_string_literal", "identifier") and (
            gate.review.LEAK.search(t.text.decode()) or policy.URL.search(t.text.decode())
        ):
            spans.append(rm.interval(t))
        for rule in (rm.metadata, rm.macro_document, rm.guarded, rm.macro_test):
            rule_result = rule(t)
            if rule_result:
                spans.append(rule_result[0])
    body = bytearray(b)
    for x, y in spans:
        body[x:y] = blanks(b[x:y])
    raw = bytes(body)

    # Include directives, literal links, and advisory-like program tokens remain outside the editable projection.
    def locked(line):
        s = line.decode()
        return (
            gate.review.LEAK.search(s)
            or policy.INCLUDE.search(s)
            or policy.URL.search(s)
            or pv.DOCVAL.search(s)
            or sv.marker(s, c)
        )

    result = b"".join(blanks(line) if locked(line) else line for line in raw.splitlines(keepends=True))
    require(result.strip() and not pv.screen(c, n, result), "unchecked projected context " + i + " " + k)
    return result, "protected_ranges"


def complete(i, c, files, tool):
    records = details()[i]
    require(
        fingerprint(records) == rm.REVIEW[i]["detail_digest"]
        and len(records) == len(files) == int(rm.REVIEW[i]["total"]),
        "source scope changed",
    )
    current = {}
    actions = {}
    for j, (n, h, tag, old) in enumerate(records, 1):
        b = files[n]
        require(h == sha(b), "source mismatch")
        if (i, j) in UNFINISHED:
            q = UNFINISHED[i, j]
            require(
                not old and tag == q["prior"] and sv.classify(i, n, tag, b) == q["remaining"],
                "hold mismatch",
            )
            rendered, how = opaque(i, c, n, b, q["remaining"], tool)
            current[n] = rendered
            actions[n] = dict(
                a_id=i,
                file_number=j,
                origin=q["remaining"],
                effect=how,
                original=h,
                projection=sha(rendered),
            )
        elif old:
            current[n] = rm.reconstitute(c, n, b, old, tool)
            if i == "A-003" and j in (60, 64, 65, 66):
                body = current[n]
                spans = [
                    rm.interval(t)
                    for t in nodes(PARSER.parse(body).root_node)
                    if t.type == "attribute_item" and pv.DOCVAL.match(t.text.decode())
                ]
                require(len(spans) == {60: 137, 64: 62, 65: 1119, 66: 200}[j], "unverified attribute")
                masked = bytearray(body)
                for x, y in spans:
                    masked[x:y] = blanks(body[x:y])
                current[n] = bytes(masked)
                require(pv.lexical(tool, body, current[n], spans) == "parsed", "document changed syntax")
                actions[n] = dict(
                    a_id=i,
                    file_number=j,
                    origin="additional_docs",
                    effect="protected_ranges",
                    original=h,
                    projection=sha(current[n]),
                )
        else:
            item = OLD_FILES[i, j]
            require(item["outcome"] == "syntax_verified", "unexpected file status")
            current[n], _, _ = rm.mask(c, n, b, tool)
            require(current[n] and sha(current[n]) == item["new_digest"], "other extension drift")
    require(set(current) == set(files), "unfinished projection")
    return current, actions


def ranges(ns):
    prev = 0
    out = []
    for n in ns:
        if prev and n == prev + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
        prev = n
    return out


def check_projection(i, n, b, a, c, action):
    path = PurePosixPath(n)
    require(
        path.parts[0] == "src"
        and path.suffix == ".rs"
        and ".." not in path.parts
        and path.as_posix() == n
        and "\\" not in n
        and len(b) == len(a)
        and (a == b or all(x == y or (y == 32 and x not in (10, 13)) for x, y in zip(a, b))),
        "view changes more than whitespace",
    )
    if b.strip():
        gate.review.check_visibility(c, n + "\n" + b.decode())
        require(not pv.screen(c, n, b) or sv.no_extra_flags(c, n, b), "residual issue " + i)
    else:
        require(action and action["effect"] in ("empty_locked", "locked_macro"), "missing source")
    before = a.split(b"\n")
    after = b.split(b"\n")
    require(len(before) == len(after), "line count changed")
    # Whole lines are immutable if any original code, comment or byte on them was hidden.
    writable = ranges(j for j, (x, y) in enumerate(zip(before, after), 1) if x == y and x.strip())
    return dict(original=sha(a), visible=sha(b), lines=len(before), editable=writable)


def assemble(i, tool):
    c = rm.SOURCES[i]
    files = dict(policy.old_files(c, PREV[i]))
    if i in PREVIEWS:
        current = prior(i)
        actions = {}
    else:
        current, actions = complete(i, c, files, tool)
    layout = {
        n: check_projection(i, n, body, files[n], c, actions.get(n))
        for n, body in sorted(current.items())
    }
    manifest = dict(
        scope=SCOPE,
        a_id=i,
        source=TASKS[i]["source_sha256"],
        source_tree=PINS[i, "old"]["source_tree"],
        content=fingerprint_files(current),
        files=layout,
    )
    result = dict(
        a_id=i,
        previous=i in PREVIEWS,
        files=len(layout),
        with_edits=sum(bool(q["editable"]) for q in layout.values()),
        editable_lines=sum(y - x + 1 for q in layout.values() for x, y in q["editable"]),
        route=fingerprint(manifest),
        projection=manifest["content"],
        source=manifest["source_tree"],
    )
    require(result["editable_lines"] > 0, "empty edit range")
    base = SEALED / "compile-inputs" if i in SCORES else ROOT
    packed = {base / i / n: b for n, b in current.items()}
    packed[base / i / "boundary.json"] = encoded(manifest)
    return packed, result, list(actions.values())


def generate(tool, create=False):
    require(tool.resolve() == tool and tool.is_file(), "trusted lexical verifier required")
    outputs = {}
    actions = []
    records = []
    for i in runtime_ids():
        pack, q, a = assemble(i, tool)
        require(not set(pack) & set(outputs), "overlap")
        records.append(q)
        actions.extend(a)
        outputs.update(pack)
    require(
        len(actions) == 19 and all(p.resolve() == p and ROOT in p.parents for p in outputs),
        "wrong private output set",
    )
    compare(outputs, create)
    require(
        set(p for p in ROOT.rglob("*") if p.is_file() or p.is_symlink()) == set(outputs),
        "unexpected input",
    )
    return records, actions


if __name__ == "__main__":
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tool", required=True, type=Path)
    p.add_argument("--create", action="store_true")
    a = p.parse_args()
    records, actions = generate(a.tool, a.create)
    print(len(records), sum(q["files"] for q in records), Counter(q["effect"] for q in actions))
