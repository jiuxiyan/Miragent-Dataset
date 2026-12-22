"""Shared FixHistory selection and edit validation. No model, compiler or test execution."""

from dataclasses import asdict, is_dataclass
from difflib import SequenceMatcher

from . import fr_core as fr
from .fr_core import check as require, digest as sha, mark as fingerprint


def select(history):
    record = asdict(history) if is_dataclass(history) else history
    require(
        type(record) is dict
        and type(record.get("attempts")) is list
        and type(record.get("original_code")) is str
        and type(record.get("source_file")) is str
        and type(record.get("original_report")) is dict
        and type(record["original_report"].get("passed")) is bool,
        "incomplete method history",
    )
    require(not record["original_report"]["passed"], "original evaluation did not fail")
    choices = []
    for n, x in enumerate(record["attempts"], 1):
        require(
            type(x) is dict
            and type(x.get("fixed_code")) is str
            and isinstance(x.get("status"), str)
            and x["status"],
            "incomplete attempt",
        )
        if x["status"] == "miri_passed":
            choices.append((n, x))
    final = None
    position = None
    if choices:
        position, x = choices[-1]
        require(
            type(x.get("miri_report")) is dict and x["miri_report"].get("passed") is True,
            "inconsistent candidate selection",
        )
        final = x["fixed_code"]
    if is_dataclass(history):
        require(final == history.final_code, "method drift")
    return record, position, final


class InvalidEdit(ValueError):
    pass


def restore_edit(record, base, projected, b):
    """Restore protected bytes for a validated file in evaluator memory. Never execute it."""
    require(sha(base) == record["original"] and sha(projected) == record["visible"], "mismatched source")
    if not b.strip() or b"\0" in b or len(b) > max(len(base) * 3, 262144):
        raise InvalidEdit("invalid source")
    before = projected.split(b"\n")
    original = base.split(b"\n")
    after = b.split(b"\n")
    require(len(before) == len(original) == record["lines"], "inconsistent line count")
    writable = {j - 1 for x, y in record["editable"] for j in range(x, y + 1)}
    # Trim identical boundaries so common single-line edits do not require a whole-file diff.
    start = 0
    limit = min(len(before), len(after))
    while start < limit and before[start] == after[start]:
        start += 1
    if start == len(after) == len(before):
        return base
    from .projection import edit_baseline
    original = edit_baseline(record, base, projected).split(b"\n")
    end = 0
    while end < limit - start and before[-1 - end] == after[-1 - end]:
        end += 1
    left = before[start : len(before) - end]
    right = after[start : len(after) - end]
    result = original[:start]
    diff = SequenceMatcher(None, left, right, autojunk=len(left) * len(right) > 10_000_000)
    for op, a, z, x, y in diff.get_opcodes():
        a += start
        z += start
        if op == "equal":
            result.extend(original[a:z])
            continue
        if op == "insert":
            if a - 1 not in writable and a not in writable:
                raise InvalidEdit("locked insertion")
        elif any(
            j not in writable and not (before[j] == original[j] and not before[j].strip())
            for j in range(a, z)
        ):
            raise InvalidEdit("locked replacement")
        result.extend(right[x:y])
    result.extend(original[len(original) - end :])
    return b"\n".join(result)


def overlay(record, base, projected, b):
    return sha(restore_edit(record, base, projected, b))


def resolve(t, run, histories, files, bind_file, package):
    i = t["a_id"]
    require(fr.valid(run) and type(histories) is list and histories, "incomplete method result")
    docs = {}
    for history in histories:
        record, attempt, final = select(history)
        n = bind_file(i, files, record)
        require(n not in docs, "multiple results for one source file")
        docs[n] = (record, attempt, final)
    tree, src = package(i, docs)
    selection = fr.mark(
        [
            dict(
                unit=sha(n.encode()),
                base=files[n]["visible"],
                attempt=j,
                chosen=sha(b.encode()) if b is not None else None,
                history=fr.mark(r),
            )
            for n, (r, j, b) in sorted(docs.items())
        ]
    )
    updated = {}
    delivered = False
    try:
        for n, (record, attempt, b) in docs.items():
            if b is None:
                continue
            delivered = True
            data = restore_edit(files[n], src[n], record["original_code"].encode(), b.encode())
            if data != src[n]:
                updated[n] = data
                tree[n] = sha(data)
        state = (
            "no_patch" if not delivered else "unchanged" if fingerprint(tree) == t["old"] else "delivered"
        )
    except InvalidEdit:
        state = "invalid_edit"
    result = fr.trial(
        t, "method", run, fingerprint(tree) if state == "delivered" else None, selection, state
    )
    return result, updated if state == "delivered" else {}
