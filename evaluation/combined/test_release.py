"""Offline regression tests. No reference solutions, external clients or toolchains are needed."""

import copy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from argparse import Namespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from combined import intake, scorer, real
from combined.catalog import Dataset, assert_groups
from combined.common import check, files, fresh, load, parse, save, write

NONCE = "a" * 64


def choose(data, payload, states=None):
    return intake.select(data, "test", NONCE, payload, states or {})


def edit(data, t):
    entry = data.rows[t]["entry"]
    return {t + "/" + entry: data.inputs_for(t)[entry] + b"\n"}


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = Dataset("miri")
        cls.r = Dataset("realworld")

    def test_frozen_population(self):
        for data, values in (
            (self.m, (1115, 407, 406, 309, 1260, 12765, 1260)),
            (self.r, (1058, 119, 111, 97, 4071, 2250, 102)),
        ):
            self.assertEqual(
                tuple(
                    data.summary[k]
                    for k in (
                        "tasks",
                        "originals",
                        "families",
                        "isolation_groups",
                        "targets",
                        "semantic_checks",
                        "public_targets",
                    )
                ),
                values,
            )
            self.assertEqual(
                set(data.choose()), set().union(*(data.choose(fold=f) for f in range(1, 6)))
            )
            self.assertEqual(sum(map(len, data.groups.values())), len(data.ids))
            self.assertEqual(len({r["key"] for r in data.config.values()}), len(data.ids))

    def test_original_only_denominators(self):
        for full, n, families, targets, semantics in (
            (self.m, 407, 406, 455, 4558),
            (self.r, 119, 111, 456, 251),
        ):
            data = Dataset(full.ds, original_only=True)
            self.assertNotEqual(data.taskset, full.taskset)
            self.assertEqual(data.release, full.release)
            self.assertTrue(all(t == row["parent_id"] for t, row in data.rows.items()))
            self.assertEqual(
                (len(data.ids), data.summary["targets"], data.summary["semantic_checks"]),
                (n, targets, semantics),
            )
            sub, _ = choose(data, {}, {t: "no_patch" for t in data.ids})
            result = scorer.join(data, sub, {})
            self.assertTrue(result["original_only"])
            self.assertEqual(set(result["strata"]), {"original"})
            self.assertEqual(
                (
                    result["denominator"],
                    result["group_count"],
                    result["failed"],
                    result["unresolved"],
                ),
                (n, families, n, 0),
            )
            variant = next(t for t in full.ids if t not in data.rows)
            with self.assertRaises(ValueError):
                choose(data, {}, {variant: "no_patch"})

    def test_external_wave_inventory(self):
        with TemporaryDirectory() as d:
            root = Path(d).resolve()
            key = "wave-001"
            # Only the envelope is checked here. No test observations are submitted.
            h = write(root / key / "manifest.json", {"observations": []})
            pin = write(root / "targets.json", {"plan_pin": NONCE, "waves": {key: h}})
            schedule = {key: {}, "wave-002": {}}
            self.assertEqual(
                scorer.target_stores(root, pin, NONCE, schedule), {key: (root / key, h)}
            )
            for candidate, owner, waves in (
                ("d" * 64, NONCE, schedule),
                (pin, "d" * 64, schedule),
                (pin, NONCE, {"wave-002": {}}),
                (None, NONCE, schedule),
            ):
                with self.assertRaises(ValueError):
                    scorer.target_stores(root, candidate, owner, waves)
            (root / key / "manifest.json").write_bytes(b"{}")
            with self.assertRaises(ValueError):
                scorer.target_stores(root, pin, NONCE, schedule)

    def test_no_mixed_units(self):
        for data in (self.m, self.r):
            r = copy.deepcopy(data.rows)
            t = next(t for t in r if t != r[t]["parent_id"])
            r[t]["fold"] = str(1 + int(r[t]["fold"]) % 5)
            with self.assertRaises(ValueError):
                assert_groups(data.ds, r, data.trees)

    def test_support_and_metadata(self):
        m = self.m
        ids = m.choose(["M-296-v01"])
        visible = dict(m.enumerate(ids))
        self.assertEqual(len(visible), 10)
        row = parse(visible["inputs.jsonl"])
        self.assertEqual(row["entry"], "M-296-v01/src/nested/main.rs")
        self.assertEqual(set(row), {"entry", "editable", "id", "constraints", "sha256", "edition"})
        for k in visible:
            self.assertTrue(
                k.startswith("M-296-v01/") or k in ("inputs.jsonl", "LICENSE-APACHE", "LICENSE-MIT")
            )
        with self.assertRaises(ValueError):
            choose(m, dict(edit(m, ids[0]), **{"M-296-v01/REQUIREMENTS.md": b""}))

    def test_selection_errors(self):
        m = self.m
        for ids in ([], ["M-001", "M-001"], ["R-001"], ["M-001-v1"], ["M-999"]):
            with self.assertRaises(ValueError):
                m.choose(ids)
        for payload, states in (
            ({}, {}),
            (edit(m, "M-001"), {"M-001": "no_patch"}),
            ({}, {"M-001": "pass"}),
            ({"M-001/../x.rs": b"x"}, {}),
            ({"M-001/src/main.rs": b"\0"}, {}),
            ({"M-001/src/main.rs": b"\xff"}, {}),
        ):
            with self.assertRaises(ValueError):
                choose(m, payload, states)
        with self.assertRaises(ValueError):
            parse(b'{"id":0,"id":1}')
        with self.assertRaises(ValueError):
            Dataset("miri", True).choose(["M-001-v01"])

    def test_shared_pairs(self):
        m = self.m
        t, u = "M-252-v01", "M-336-v01"
        with self.assertRaises(ValueError):
            choose(m, edit(m, t))
        with self.assertRaises(ValueError):
            choose(m, {}, {t: "method_timeout", u: "no_patch"})
        changed = edit(m, u)
        k = next(iter(changed))
        changed[k] += b" "
        with self.assertRaises(ValueError):
            choose(m, {**edit(m, t), **changed})
        payload = {k: v for task in (t, u, t[:5], u[:5]) for k, v in edit(m, task).items()}
        doc, active = choose(m, payload)
        self.assertEqual(len(active), 4)
        waves = dict(intake.waves(m, doc))
        self.assertEqual(len(waves), 2)
        for wave in waves.values():
            h = intake.trial(m, doc, wave, active)
            self.assertEqual(len(h["submissions"]), 2)
            for k in ("source", "selection"):
                self.assertEqual(h["submissions"][0][k], h["submissions"][1][k])

    def test_unchanged_and_undo(self):
        for data, t in ((self.m, "M-001-v01"), (self.r, "R-001-v01"), (self.r, "R-028-v01")):
            for case, state in ((t, "unchanged"), (t[:5], "reverted_to_parent")):
                doc, active = choose(
                    data, {t + "/" + k: b for k, b in data.inputs_for(case).items()}
                )
                self.assertFalse(active)
                self.assertEqual(doc["selected"][t]["state"], state)
                result = scorer.join(data, doc, {})
                self.assertEqual(
                    (result["fixed"], result["failed"], result["unresolved"]),
                    (0, 1, len(data.ids) - 1),
                )

    def test_partial_view_and_masks(self):
        t = "R-001-v01"
        visible, edits, masks = real.project(self.r, t)
        self.assertEqual(edits.keys(), masks.keys())
        k = next(iter(masks))
        rule = masks[k]
        writable = {n for a, b in rule["editable"] for n in range(a, b + 1)}
        rows = visible[k].split(b"\n")
        line = min(writable) - 1
        rows[line] += b" "
        state, h, changed = real.restore(self.r, t, {k: b"\n".join(rows)})
        self.assertEqual(state, "delivered")
        self.assertNotEqual(h, real.tree_id(real.parent("R-001")[2], edits))
        self.assertTrue(changed)

    def test_rejected_edit_is_local_to_one_task(self):
        r = self.r
        t = "R-001-v01"
        visible, _, masks = real.project(r, t)
        k = next(iter(masks))
        content = visible[k].split(b"\n")
        content[masks[k]["editable"][0][0] - 1] += b" "
        payload = {t + "/" + k: b"\n".join(content), "R-001/" + k: b" "}
        doc, active = choose(r, payload)
        self.assertEqual(set(active), {t})
        rejected = doc["selected"]["R-001"]
        self.assertEqual(
            (rejected["state"], rejected["source"], rejected["restored"]),
            ("invalid_edit", None, {}),
        )
        single, none = choose(r, {"R-001/" + k: b" "})
        result = scorer.join(r, single, none)
        self.assertEqual(
            (result["failed"], result["measured"], result["outcomes"]["invalid_edit"]), (1, 0, 1)
        )
        with self.assertRaises(ValueError):
            choose(r, {}, {"R-001": "invalid_edit"})

    def test_fr8_requests_and_missing_targets(self):
        r = self.r
        proposed = {}
        for t in ("R-001", "R-001-v01"):
            i = r.rows[t]["parent_id"]
            visible, _, masks = real.project(r, t)
            k = next(iter(real.project(r, "R-001-v01")[2]))
            rule = masks.get(k, real.parent(i)[0]["files"][k])
            lines = visible[k].split(b"\n")
            lines[rule["editable"][0][0] - 1] += b" "
            proposed[t + "/" + k] = b"\n".join(lines)
        doc, active = choose(r, proposed)
        requests = list(intake.requests(r, doc, active))
        self.assertEqual(len(requests), 4)
        self.assertNotEqual(requests[1][1]["run"], requests[3][1]["run"])
        for name, wave in intake.waves(r, doc):
            obj = intake.trial(r, doc, wave, active)
            self.assertEqual(len(list(obj.changed_cases(obj.request))), 1)
            report = obj.score()
            self.assertIsNone(report["rate"])
            self.assertIsNone(report["results"][0]["credit"])
            fake = copy.deepcopy(obj.request)
            fake["requests"][0]["source"] = "0" * 64
            with self.assertRaises(ValueError):
                list(obj.changed_cases(fake))

    def test_missing_and_macro(self):
        m = self.m
        doc, _ = choose(m, {}, {"M-001": "no_patch", "M-002": "method_timeout"})
        v = scorer.join(m, doc, {})
        self.assertEqual(v["failed"], 2)
        self.assertEqual(v["unresolved"], 1113)
        self.assertIsNone(v["rate"])
        self.assertIsNone(v["group_macro_rate"])
        self.assertEqual(v["rate_bounds"], [0, 1113 / 1115])
        # Synthetic states for arithmetic only. The CLI accepts no user-supplied positive label.
        rows = {
            "M-001": {"status": "pass", "outcome": "pass"},
            "M-001-v01": {"status": "failed", "outcome": "no_patch"},
            "M-002": {"status": "pass", "outcome": "pass"},
        }
        totals = scorer.aggregate(m, list(rows), rows)
        self.assertEqual(totals["rate"], 2 / 3)
        self.assertEqual(totals["group_macro_rate"], 0.75)
        with self.assertRaises(ValueError):
            scorer.join(m, doc, rows)

    def test_family_bounds(self):
        # Unequal family sizes make the task bounds differ from the family bounds.
        rows = {
            "M-001": {"status": "unresolved", "outcome": "not_submitted"},
            "M-001-v01": {"status": "pass", "outcome": "pass"},
            "M-002": {"status": "failed", "outcome": "no_patch"},
        }
        result = scorer.aggregate(self.m, list(rows), rows)
        self.assertEqual(result["rate_bounds"], [1 / 3, 2 / 3])
        self.assertEqual(result["group_macro_bounds"], [0.25, 0.5])
        self.assertIsNone(result["rate"])
        self.assertIsNone(result["group_macro_rate"])

    def test_no_silent_reuse(self):
        m = self.m
        doc, _ = choose(m, {**edit(m, "M-001"), **edit(m, "M-002")})
        with self.assertRaises(ValueError):
            scorer.join(m, doc, {})
        with self.assertRaises(ValueError):
            scorer.join(
                m,
                doc,
                {
                    t: dict(trial=NONCE, status="failed", outcome="target_rejected")
                    for t in ("M-001", "M-002")
                },
            )

    def test_pins_and_replay(self):
        with TemporaryDirectory() as d:
            root = Path(d).resolve()
            inp = fresh(root / "input")
            out = root / "plan"
            run = root / "run"
            write(root / "states.json", {t: "no_patch" for t in self.m.ids})
            pin = intake.prepare(self.m, "method", inp, root / "states.json", out)["plan_pin"]
            with self.assertRaises(ValueError):
                intake.reopen(out, "1" * 64)
            result = scorer.measure(
                Namespace(
                    plan=out,
                    pin=pin,
                    runtime=None,
                    targets=None,
                    targets_pin=None,
                    strict=False,
                    jobs=1,
                    out=run,
                )
            )
            trusted = result["receipt_pin"]
            self.assertEqual(scorer.score(run, trusted), result)
            self.assertEqual(
                (result["measured"], result["unresolved"], result["group_macro_rate"]), (0, 0, 0)
            )
            with self.assertRaises(ValueError):
                scorer.score(run, "1" * 64)
            with self.assertRaises(ValueError):
                fresh(run)
            changed = load(run / "score.json")
            changed["fixed"] = 1
            (run / "score.json").write_text(json.dumps(changed))
            with self.assertRaises(ValueError):
                scorer.score(run, trusted)
            save(out / "surprise", b"extra")
            with self.assertRaises(ValueError):
                intake.reopen(out, pin)

    def test_paths(self):
        with TemporaryDirectory() as d:
            root = Path(d).resolve()
            save(root / "x", b"extra")
            (root / "y").symlink_to("x")
            with self.assertRaises(ValueError):
                list(files(root))
            with self.assertRaises(ValueError):
                fresh(root / "y")


if __name__ == "__main__":
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__, "use python3 -IB")
    unittest.main(verbosity=2)
