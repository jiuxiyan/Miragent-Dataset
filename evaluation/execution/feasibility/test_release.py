"""Regression and negative tests on metadata. No candidate path or code execution."""

import copy, tempfile, shutil, unittest, csv, io, re, json
from collections import Counter
from html.parser import HTMLParser
from verify import reader_at, HERE
from dataset import facts

ROOT = HERE / "P5.95"
reader = reader_at(ROOT)


class Cards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cards = []
        self.links = []
        self.tabs = []
        self.ids = []

    def handle_starttag(self, k, attrs):
        d = dict(attrs)
        if "id" in d:
            self.ids.append(d["id"])
        if k == "details":
            self.cards.append(d)
        if k == "a":
            self.links.append(d["href"])
        if k == "button" and "data-subset" in d:
            self.tabs.append(d["data-subset"])
        if "src" in d or "onclick" in d:
            raise AssertionError("unexpected external reference")


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = reader.verify()
        cls.rows = cls.parts["all"]
        cls.index = {r["a_id"]: r for r in cls.rows}
        cls.page = Cards()
        cls.page.feed((ROOT / "index.html").read_text())

    def test_build(self):
        self.assertEqual(facts(), self.rows)

    def test_numbers(self):
        self.assertEqual(
            {k: len(v) for k, v in self.parts.items()},
            dict(all=110, admitted=76, recommended=73, pending=34, review=6),
        )
        self.assertEqual(len({r["group"] for r in self.parts["recommended"]}), 68)

    def test_complement(self):
        a, b = ({r["a_id"] for r in self.parts[k]} for k in ("pending", "admitted"))
        self.assertFalse(a & b)
        self.assertEqual(a | b, reader.SCOPE)

    def test_ordinary_not_promoted(self):
        self.assertEqual(sum(r["reference_ordinary"] == "matched" for r in self.parts["pending"]), 31)
        self.assertTrue(all(not r["admitted_historical"] for r in self.parts["pending"]))

    def test_stop(self):
        self.assertEqual(
            {r["a_id"] for r in self.parts["review"] if r["admitted_historical"]},
            {"A-050", "A-104", "A-108"},
        )
        self.assertTrue(all(not r["recommended"] for r in self.parts["review"]))

    def test_profile(self):
        self.assertEqual(
            [r["a_id"] for r in self.rows if r["reference_ordinary"] == "profile_flag"], ["A-117"]
        )

    def test_missing(self):
        self.assertEqual(
            {r["a_id"] for r in self.rows if not r["original_ub_supported"]}, {"A-008", "A-016", "A-046"}
        )

    def test_different_tests(self):
        self.assertEqual(
            {r["a_id"] for r in self.rows if r["reason"] == "client"}, {"A-001", "A-022", "A-063"}
        )

    def test_compile_and_mixed(self):
        self.assertEqual(
            Counter(r["reason"] for r in self.parts["pending"]),
            dict(build=19, mixed=2, client=3, abort=5, weaker=1, summary=3, diagnostic=1),
        )

    def test_target_counts(self):
        for k, tot in [("admitted", (112, 223)), ("recommended", (109, 216)), ("pending", (54, 92))]:
            self.assertEqual(
                tuple(sum(r[a] for r in self.parts[k]) for a in ("target_count", "configuration_count")),
                tot,
            )

    def test_no_scripts_in_rows(self):
        for t in self.rows:
            self.assertFalse(
                re.search(
                    r"(?i)(https?://|file:///|/Users/|cargo miri|--manifest-path|fn main\(|error: Undefined Behavior|/private/tmp/|\.rs:\d+)",
                    json.dumps(t, ensure_ascii=False),
                )
            )
        for f in ROOT.glob("*.csv"):
            with f.open(encoding="utf-8-sig", newline="") as fp:
                self.assertFalse(
                    any(t.lstrip().startswith(("=", "-", "+", "@")) for r in csv.reader(fp) for t in r)
                )

    def test_view(self):
        self.assertEqual([c["id"] for c in self.page.cards], list(self.index))
        self.assertEqual(len(self.page.ids), len(set(self.page.ids)))
        self.assertEqual(set(self.page.tabs), set(reader.SELECTORS))
        for group, rs in self.parts.items():
            self.assertEqual(
                [c["id"] for c in self.page.cards if group in c["data-sets"].split()],
                [r["a_id"] for r in rs],
            )
        for c in self.page.cards:
            r = self.index[c["id"]]
            self.assertEqual((c["data-group"], c["data-reason"]), (r["group"], r["reason"]))
            self.assertIn(r["package"].lower(), c["data-search"])

    def test_links(self):
        for name in self.page.links + re.findall(r"\]\(([^)]+)\)", (ROOT / "README.md").read_text()):
            self.assertIn(name, reader.REQUIRED | {"#top"})

    def test_wrong_count_or_content(self):
        for case, change in [
            ("A-001", dict(admitted_historical=True)),
            ("A-008", dict(original_ub_supported=True)),
            ("A-050", dict(recommended=True)),
            ("A-063", dict(peers=["A-063"])),
            ("A-016", dict(new_target_runs=1)),
            ("A-003", dict(reference_archive="1" * 64)),
            ("A-013", dict(paired_reference_pass=True)),
            ("A-046", dict(level="paired")),
            ("A-102", dict(reason="ok")),
            ("A-117", dict(reference_ordinary="matched")),
        ]:
            obj = copy.deepcopy(self.rows)
            next(r for r in obj if r["a_id"] == case).update(change)
            with self.subTest(case=case), self.assertRaises(ValueError):
                reader.selections(obj)

    def test_duplicate_and_missing(self):
        for v in [self.rows[:-1], self.rows + [self.rows[-1]], self.rows[::-1]]:
            with self.assertRaises(ValueError):
                reader.selections(v)
        with self.assertRaises(ValueError):
            reader.parse('{"a":1,"a":2}')

    def test_local_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = (__import__("pathlib").Path(tmp) / "portable").resolve()
            shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns("__pycache__"))
            self.assertEqual(reader.verify(dst), self.parts)
            for f in [
                "recommended.jsonl",
                "review.zh.csv",
                "admitted.jsonl",
                "coverage.csv",
                "index.html",
                "catalog.json",
            ]:
                path = dst / f
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                with self.subTest(name=f), self.assertRaises(ValueError):
                    reader.verify(dst)
                path.write_bytes(original)
            (dst / "SHA256SUMS.txt").write_text("0" * 64 + "  ../outside\n")
            with self.assertRaises(ValueError):
                reader.verify(dst)


if __name__ == "__main__":
    unittest.main(verbosity=1)
