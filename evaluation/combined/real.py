"""Rebuild a variant's edit boundary using only its parent archive and visible input.

No answer, private client, generated object or executable from a submission is
loaded here. The existing fr-8 parser and runner handle external observations.
"""

from argparse import Namespace
from difflib import SequenceMatcher
from functools import lru_cache
import sys

from .common import ROOT, by, check, load, mark, sha

sys.path.insert(0, str(ROOT / "evaluation/realworld"))
from rw119 import edit_core, fr7, projection
from rw119.semantic import scoring as joint
from rw119.semantic.release import PIN, fr
from runner import evaluate, provision, semantic, targets
from runner.run import version


@lru_cache(maxsize=4)
def parent(i):
    return projection.project(fr7.masks(i))


def rebase(record, original, current, rebuilt):
    """Transport line permissions with the same trimmed alignment as edit_core."""
    a, b = original.split(b"\n"), current.split(b"\n")
    check(
        sha(original) == record["visible"]
        and len(a) == record["lines"]
        and len(b) == rebuilt.count(b"\n") + 1,
        "projection shape",
    )
    writable = {n - 1 for lo, hi in record["editable"] for n in range(lo, hi + 1)}
    limit = min(len(a), len(b))
    start = end = 0
    while start < limit and a[start] == b[start]:
        start += 1
    while end < limit - start and a[-end - 1] == b[-end - 1]:
        end += 1
    old, new = a[start : len(a) - end], b[start : len(b) - end]
    moved = {j for j in writable if j < start}
    moved.update(j + len(b) - len(a) for j in writable if j >= len(a) - end)
    opcodes = SequenceMatcher(
        None, old, new, autojunk=len(old) * len(new) > 10_000_000
    ).get_opcodes()
    for op, left, right, low, high in opcodes:
        left, right, low, high = (x + start for x in (left, right, low, high))
        if op == "equal":
            moved.update(j + low - left for j in range(left, right) if j in writable)
            continue
        if op == "insert":
            check(left in writable or left - 1 in writable, "insertion outside edit scope")
        else:
            check(
                all(j in writable or not a[j].strip() for j in range(left, right)), "protected line"
            )
            check(
                any(j in writable for j in range(left, right))
                or not any(s.strip() for s in b[low:high]),
                "unanchored replacement",
            )
        moved.update(j for j in range(low, high) if b[j].strip())
    spans = []
    for j in sorted(moved):
        if spans and spans[-1][1] == j:
            spans[-1][1] += 1
        else:
            spans.append([j + 1, j + 1])
    return dict(record, original=sha(rebuilt), visible=sha(current), lines=len(b), editable=spans)


def project(data, t):
    i = data.rows[t]["parent_id"]
    boundary, base, tree, raw = parent(i)
    shown = data.inputs_for(t)
    check(
        base.keys() == shown.keys() and boundary["content"] == mark(data.trees[i]),
        "wrong parent projection",
    )
    changes, masks = {}, {}
    for k, content in shown.items():
        if content == base[k]:
            continue
        record = boundary["files"][k]
        body = edit_core.restore_edit(record, raw[k], base[k], content)
        check(body != raw[k], "identical restored input")
        masks[k] = rebase(record, base[k], content, body)
        changes[k] = body
    check(len(changes) == int(i != t), "unexpected input delta")
    return shown, changes, masks


def tree_id(tree, changes):
    return mark({**tree, **{k: sha(b) for k, b in changes.items()}})


def restore(data, t, proposed):
    """Accept complete visible files only. The edit base is the variant itself."""
    i = data.rows[t]["parent_id"]
    boundary, base, tree, raw = parent(i)
    shown, changed, masks = project(data, t)
    before = tree_id(tree, changed)
    submitted = {**shown, **proposed}
    for k, b in proposed.items():
        if b != shown[k]:
            rule = masks.get(k, boundary["files"][k])
            # Only rejected user edits are task failures. Failure to reconstruct
            # the admitted input above is a release error and must stop the run.
            try:
                changed[k] = edit_core.restore_edit(rule, changed.get(k, raw[k]), shown[k], b)
            except edit_core.InvalidEdit:
                return "invalid_edit", None, {}
    edits = {k: b for k, b in changed.items() if raw[k] != b}
    after = tree_id(tree, edits)
    # A translated display can differ in bytes from an unedited package.
    undo = i != t and (after == mark(tree) or submitted == base)
    state = (
        "unchanged"
        if before == after or submitted == shown
        else "reverted_to_parent"
        if undo
        else "delivered"
    )
    check(state != "delivered" or edits, "empty source change")
    return state, after, edits


def verify_masks(data):
    seen = {}
    for t in data.ids:
        i = data.rows[t]["parent_id"]
        _, _, tree, _ = parent(i)
        _, changes, _ = project(data, t)
        h = tree_id(tree, changes)
        check(
            seen.setdefault(h, data.rows[t]["fold"]) == data.rows[t]["fold"],
            "same package across folds",
        )
        check((h == mark(tree)) == (t == i), "invalid input delta " + t)


@lru_cache(maxsize=None)
def archive_files(i):
    """Retain only the verified path digests across waves, never edited source bytes."""
    return parent(i)[2]


class Round(joint.Round):
    """One frozen wave, with at most one derivative per parent."""

    def __init__(self, run, choices):
        super().__init__(dict(schema=fr.SCHEMA, suite=PIN, run=run, submissions=[]))
        self.changes = {}
        for i, (source, selection, edits) in sorted(choices.items()):
            check(edits and tree_id(archive_files(i), edits) == source, "source mismatch")
            self.states[i] = fr.trial(self.parents[i], "method", run, source, selection)
            self.bound[i] = joint.rebound(self.states[i], self.tasks[i])
            self.changes[i] = edits

    def changed_cases(self, request):
        check(request == self.request, "different request")
        for row in request["requests"]:
            i = row["a_id"]
            checks = []
            inherited = fr7.checks(self.parents[i])
            check(len(inherited) == len(row["requirements"]), "fr-8 route count")
            for q, old in zip(row["requirements"], inherited):
                if q["slot"] == "heldout":
                    checks.append(
                        dict(
                            q,
                            inherited=old,
                            supplements=[
                                joint.native_route(p) for p in self.held[i]["supplements"]
                            ],
                        )
                    )
                else:
                    check(all(old[k] == v for k, v in q.items()), "wrong target")
                    checks.append(old)
            edits = self.changes[i]
            route = dict(
                a_id=i,
                task=row["task"],
                trial=row["trial"],
                source=row["source"],
                request=mark(request),
                archive=fr7.masks(i)["archive"],
                checks=checks,
                changed={mark(n): sha(b) for n, b in edits.items()},
            )
            yield route, edits


def doctor(runtime):
    semantic.verify()
    targets.verify()
    return dict(runtime=provision.doctor(runtime), runner=version())


def measure(trial, out, runtime, environment, jobs, external, strict):
    path, pin = external
    opts = Namespace(
        out=out, targets=path, targets_pin=pin, semantic_only=False, jobs=jobs, strict=strict
    )
    summary = evaluate.measure(trial, opts, runtime, environment["runtime"], environment["runner"])
    return summary["pin"]


def rescore(trial, path, pin):
    check(trial.request == load(path / "request.json"), "changed Real-world request")
    full, semantic_report = evaluate.reports(trial, path / "store", pin)
    audit = load(path / "measurement.json")
    check(
        audit["evaluator"] == version()
        and audit["request"] == mark(trial.request)
        and audit["pin"] == pin
        and audit["score"] == mark(full)
        and audit["semantics"] == mark(semantic_report)
        and load(path / "score.json") == full
        and load(path / "semantics.json") == semantic_report,
        "measurement changed",
    )
    checks = by(semantic_report["results"], "a_id")
    result = {}
    for row in full["results"]:
        i = row["a_id"]
        check(i in trial.bound and row["trial"] == trial.bound[i]["id"], "unbound trial")
        credit = row["credit"]
        check(
            credit is not True
            or (
                checks[i]["outcome"] == "pass"
                and row["received"] == row["required"]
                and not row["unresolved"]
                and not row["missing"]
            ),
            "incomplete positive result",
        )
        result[i] = dict(
            status="pass" if credit is True else "failed" if credit is False else "unresolved",
            outcome=row["outcome"],
            trial=row["trial"],
            missing=row["missing"],
            pending=row["unresolved"],
            semantic=checks[i]["outcome"],
        )
    check(result.keys() == trial.bound.keys(), "missing trials")
    return result
