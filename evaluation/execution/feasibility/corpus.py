"""Find already-existing *records* in the supplied archives, including unlabeled streams.
This scan emits metadata only, never extracts or executes source or a command from an archive.
"""

from baseline import *
from pair_support import archive, entries, original, archives_index, TASKS, AUDIT, MATERIAL, history, sha
from nested_inventory import EXTS, SIZE
from pathlib import PurePosixPath
from collections import Counter, defaultdict
import zipfile, tarfile, bz2, lzma, gzip

TEXT = {
    ".txt",
    ".log",
    ".json",
    ".jsonl",
    ".csv",
    ".md",
    ".stderr",
    ".stdout",
    ".out",
    ".err",
    ".tsv",
    ".yaml",
    ".yml",
    ".rc",
    ".exit",
    ".report",
    ".data",
    ".ndjson",
    ".output",
    ".result",
    ".html",
    ".xml",
    ".rst",
    ".json5",
    ".snap",
    "",
}
STREAM = {".log", ".stderr", ".stdout", ".out", ".err", ".output"}
EARLY = {"A-008", "A-016", "A-046"}
MAGIC = {
    ".gz": b"\x1f\x8b",
    ".tgz": b"\x1f\x8b",
    ".xz": b"\xfd7zXZ\x00",
    ".bz2": b"BZh",
    ".zst": b"\x28\xb5\x2f\xfd",
    ".zip": b"PK",
}


def objects(stats, index_member=None):
    catalog = archives_index()
    seen = set()
    inspected = TEXT | EXTS | ({".rs", ".toml", ".lock"} if index_member else set())

    def visit(name, b, depth=0, parent=None):
        ext = PurePosixPath(name).suffix.lower()
        if index_member is not None and ext in {".rs", ".toml", ".lock"}:
            index_member(parent, name, b)
            return
        if ext in TEXT:
            yield name, b
            return
        if ext not in EXTS:
            return
        check(depth <= 12 and len(b) <= 768 * SIZE, "envelope limits")
        h = sha(b)
        if h in seen:
            stats["duplicates"] += 1
            return
        seen.add(h)
        stats["archives"] += 1
        if ext in MAGIC and not b.startswith(MAGIC[ext]):
            stats["suffix_only"] += 1
            yield name + ".txt", b
            return
        if ext in (".gz", ".tgz", ".xz", ".bz2", ".zst"):
            if ext == ".zst":
                import zstandard as z

                check(z.get_frame_parameters(b).window_size <= 256 * SIZE, "zstd bound")
                stream = z.ZstdDecompressor(max_window_size=256 * SIZE).stream_reader(io.BytesIO(b))
            else:
                stream = {".xz": lzma.open, ".gz": gzip.open, ".tgz": gzip.open, ".bz2": bz2.open}[ext](
                    io.BytesIO(b), "rb"
                )
            with stream:
                b = stream.read(768 * SIZE + 1)
            check(len(b) <= 768 * SIZE, "member too large")
            name = name[: -len(ext)] + (".tar" if ext == ".tgz" else "")
            if b[257:262] == b"ustar":
                ext = ".tar"
            else:
                if PurePosixPath(name).suffix.lower() in EXTS:
                    yield from visit(name, b, depth + 1)
                else:
                    yield name + ".txt", b
                return
        if ext == ".zip":
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                check(sum(m.file_size for m in z.infolist()) < 1024 * SIZE, "expanded limit")
                for m in z.infolist():
                    if (
                        not m.is_dir()
                        and m.file_size
                        and PurePosixPath(m.filename).suffix.lower() in inspected
                    ):
                        yield from visit(m.filename, z.read(m), depth + 1, h)
        elif ext == ".tar":
            with tarfile.open(fileobj=io.BytesIO(b), mode="r:") as tf:
                for m in tf:
                    if (
                        not m.isfile()
                        or not m.size
                        or PurePosixPath(m.name).suffix.lower() not in inspected
                    ):
                        continue
                    check(m.size <= 512 * SIZE, "tar member size")
                    yield from visit(m.name, tf.extractfile(m).read(), depth + 1, h)
        else:
            raise ValueError("unsupported nested format")

    volumes = defaultdict(list)
    for k, r in sorted(catalog.items()):
        volumes[r["delivery_volume"]].append(r)
    for v, rows in sorted(volumes.items()):
        with zipfile.ZipFile(MATERIAL / "materials" / v) as z:
            for r in rows:
                b = z.read(r["delivery_member"])
                check(sha(b) == r["sha256"], "source checksum")
                stats["primary"] += 1
                yield from visit(r["delivery_member"], b)
    audit = AUDIT / "Miragent-Recovery-Inventory-and-Audit.zip"
    check(
        sha(audit.read_bytes())
        == json.loads((EX.parent / "data/recovered/summary.json").read_bytes())["audit_sha256"],
        "audit source",
    )
    with zipfile.ZipFile(audit) as z:
        for m in z.infolist():
            if m.filename.startswith("historical-source/") and m.file_size:
                stats["original_catalogs"] += 1
                yield m.filename, z.read(m)


def scan():
    stats = Counter()
    ids = sorted(indexed(data(84, "cases.csv")))
    cases = history()
    tokens = defaultdict(set)
    entries_by_id = defaultdict(set)
    for i in ids:
        for k in ("old", "reference"):
            key = "version" if k == "old" else "reference_endpoint"
            tokens[(TASKS[i]["crate"] + "-" + TASKS[i][key]).lower().encode()].add((i, k))
        tokens[TASKS[i]["case_id"].lower().encode()].add((i, "case"))
        for h in entries(i):
            tokens[h.encode()].add((i, "input"))
        if i in EARLY:
            for m in original(i)["members"]:
                if m["sha256"] in entries(i):
                    n = PurePosixPath(m["member"]).stem.lower().encode()
                    check(len(n) > 6, "ambiguous short tag")
                    tokens[n].add((i, "name"))
                    entries_by_id[i].add(n)
            tokens[cases[i]["miri_failure_excerpt"].lower().encode()].add((i, "excerpt"))
    check(sum(map(len, entries_by_id.values())) == 5, "early target count")
    matches = defaultdict(set)
    # Anchor on complete release labels, case IDs, exact file digests or the preserved test label.
    patterns = sorted(tokens)
    try:
        from ahocorasick_rs import BytesAhoCorasick

        index = BytesAhoCorasick(patterns)

        def hits(b):
            return {patterns[k] for k, _, _ in index.find_matches_as_indexes(b, overlapping=True)}

    except ImportError:

        def hits(b):
            return {key for key in patterns if key in b}

    known = set()
    seen_roles = set()
    candidates = defaultdict(set)
    for name, b in objects(stats):
        if not b:
            continue
        stats["text_candidates"] += 1
        ext = PurePosixPath(name).suffix.lower()
        h = sha(b)
        known.add(h)
        if ext == "" and b"\0" in b[:1000]:
            stats["ignored_binary"] += 1
            continue
        stream = (ext in STREAM) or (
            ext in ("", ".txt", ".data", ".report")
            and any(
                t in b for t in (b"cargo-miri", b"Running ", b"test result: ", b"error: Undefined Behavior")
            )
        )
        path = name.lower().encode(errors="replace")
        hit = {q for x in hits(path) for q in tokens[x]}
        if (h, stream) in seen_roles and not hit:
            continue
        seen_roles.add((h, stream))
        attrs = defaultdict(set)
        for i, f in hit:
            attrs[i].add(f)
        if b[:4] != b"\x7fELF":
            for w in hits(b.lower()):
                for i, f in tokens[w]:
                    attrs[i].add(f)
        for i, s in attrs.items():
            if stream:
                matches[i, "stream"].add(h)
                if "reference" in s:
                    matches[i, "reference_label"].add(h)
                if b"error: Undefined Behavior" in b:
                    matches[i, "diagnostic"].add(h)
                if "input" in s or "name" in s:
                    matches[i, "target_stream"].add(h)
                if i in EARLY:
                    candidates[i].add((h, tuple(sorted(s))))
            elif "input" in s:
                matches[i, "input_index"].add(h)
            if "excerpt" in s:
                matches[i, "excerpt"].add(h)
            if "name" in s:
                matches[i, "name"].add(h)
                if b"error: Undefined Behavior" in b and "excerpt" not in s:
                    matches[i, "other_diagnostic_document"].add(h)
    stats["distinct_nonempty"] = len(known)
    rows = []
    for i in ids:
        evidence = {
            k: sorted(matches[i, k])
            for k in [
                "stream",
                "reference_label",
                "diagnostic",
                "target_stream",
                "input_index",
                "excerpt",
                "name",
                "other_diagnostic_document",
            ]
        }
        rows.append(dict(a_id=i, **{k: len(v) for k, v in evidence.items()}, digest=mark(evidence)))
    return (
        dict(
            scan=dict(stats),
            early_candidates={
                i: dict(count=len(candidates[i]), digest=mark(sorted(candidates[i]))) for i in sorted(EARLY)
            },
        ),
        rows,
    )


if __name__ == "__main__":
    a = settings()
    report, rows = scan()
    publish({"P5.91/scan.json": report, "P5.91/sources.csv": rows}, a.create)
    print(report)
    print([v for v in rows if v["a_id"] in EARLY])
