"""Read only nested archive metadata and content fingerprints for the remaining identities."""

from pair_support import *
import tarfile, gzip, lzma, bz2

EXTS = {".zip", ".tar", ".gz", ".xz", ".zst", ".bz2", ".tgz", ".7z"}
UNPAIRED = {"A-008", "A-016", "A-046"}
SIZE = 1024**2


def metadata_index():
    rows = history()
    cases = UNPAIRED | HELD
    needles = defaultdict(set)
    digests = defaultdict(set)
    for i in sorted(cases):
        t = TASKS[i]
        v = rows[i]
        for k in ("source_sha256", "reference_sha256"):
            if t.get(k):
                digests[t[k]].add((i, "package"))
                needles[t[k].encode()].add((i, "release_pin"))
        for s in [t["case_id"], *(v.get("alias_ids") or [])]:
            if s and len(s) > 4:
                needles[s.lower().encode()].add((i, "id_or_alias"))
        for key in ("version", "reference_endpoint"):
            if t.get(key):
                needles[(t["crate"] + "-" + t[key]).lower().encode()].add((i, "release_label"))
        if i in UNPAIRED:
            for h in entries(i):
                digests[h].add((i, "input"))
                needles[h.encode()].add((i, "input_pin"))
    return needles, digests


def nested_inventory():
    table = archives_index()
    primary = {v["sha256"] for v in table.values()}
    needles, digests = metadata_index()
    pattern = re.compile(b"|".join(re.escape(k) for k in sorted(needles, key=len, reverse=True)))
    relevant = defaultdict(set)
    stats = Counter()
    objects = {}
    duplicate = Counter()
    mismatches = Counter()

    def terminal(name, b):
        ext = PurePosixPath(name).suffix.lower()
        h = sha(b)
        flags = set(digests.get(h, ()))
        nm = name.lower().encode("utf-8", "replace")
        flags.update(pair for m in pattern.finditer(nm) for pair in needles[m[0]])
        kind = "artifact"
        if ext in {
            ".jsonl",
            ".json",
            ".csv",
            ".txt",
            ".md",
            ".yaml",
            ".toml",
            ".tsv",
            ".stderr",
            ".log",
            ".stdout",
            ".out",
            ".err",
            ".rc",
            ".lock",
        }:
            kind = "metadata"
            if ext in {".stderr", ".log", ".out", ".err", ".stdout"}:
                kind = "diagnostic" if log_class(b)["ub"] else "output"
            flags.update(pair for m in pattern.finditer(b.lower()) for pair in needles[m[0]])
        if ext == ".rs":
            kind = "source"
        stats["files"] += 1
        stats[kind] += 1
        for i, flag in flags:
            relevant[i, flag, kind].add(h)

    def parse(name, data, level):
        require(level <= 12 and len(data) <= 768 * SIZE, "nested archive capacity")
        digest = sha(data)
        if digest in primary or digest in objects:
            duplicate["already_primary" if digest in primary else "repeated_child"] += 1
            return
        ext = PurePosixPath(name).suffix.lower()
        objects[digest] = ext
        magics = {
            ".gz": b"\x1f\x8b",
            ".tgz": b"\x1f\x8b",
            ".xz": b"\xfd7zXZ\x00",
            ".bz2": b"BZh",
            ".zst": b"\x28\xb5\x2f\xfd",
            ".zip": b"PK",
        }
        if ext in magics and not data.startswith(magics[ext]):
            mismatches[ext] += 1
            terminal(name + ".txt", data)
            return
        if ext in (".gz", ".tgz", ".zst", ".xz", ".bz2"):
            src = io.BytesIO(data)
            if ext == ".zst":
                import zstandard

                require(
                    zstandard.get_frame_parameters(data).window_size <= 256 * SIZE, "large zstd window"
                )
                reader = zstandard.ZstdDecompressor(max_window_size=256 * SIZE).stream_reader(src)
            elif ext == ".xz":
                reader = lzma.LZMAFile(src)
            elif ext == ".bz2":
                reader = bz2.BZ2File(src)
            else:
                reader = gzip.GzipFile(fileobj=src)
            with reader as f:
                b = f.read(768 * SIZE + 1)
            require(len(b) <= 768 * SIZE, "large compressed material")
            name = name[: -len(ext)]
            if ext == ".tgz":
                name += ".tar"
            ext = PurePosixPath(name).suffix.lower()
            if ext not in EXTS and b[257:262] != b"ustar":
                terminal(name, b)
                return
            if b[257:262] == b"ustar":
                ext = ".tar"
            data = b

        def handle(label, b):
            if PurePosixPath(label).suffix.lower() in EXTS:
                parse(label, b, level + 1)
            else:
                terminal(label, b)

        if ext == ".zip":
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                require(sum(m.file_size for m in z.infolist()) < 1024 * SIZE, "large archive")
                for m in z.infolist():
                    if m.is_dir() or not m.file_size:
                        continue
                    handle(m.filename, z.read(m))
        elif ext == ".tar":
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as t:
                for m in t:
                    if not m.isfile() or not m.size:
                        continue
                    require(0 < m.size <= 512 * SIZE, "large member")
                    handle(m.name, t.extractfile(m).read())
        else:
            raise ValueError("unhandled archive type")

    roots = 0
    for k, q in sorted(table.items()):
        if not q["delivery_member"].endswith(".zip"):
            continue
        with archive(k) as z:
            roots += 1
            for m in z.infolist():
                if m.is_dir() or not m.file_size:
                    continue
                if PurePosixPath(m.filename).suffix.lower() in EXTS:
                    require(m.file_size <= 768 * SIZE, "large child")
                    parse(m.filename, z.read(m), 1)
    findings = [
        dict(a_id=i, match=f, kind=e, unique=len(v), evidence=fingerprint(sorted(v)))
        for (i, f, e), v in sorted(relevant.items())
    ]
    return dict(
        archives=len(table),
        zip_roots=roots,
        nested_containers=len(objects),
        nested_types=dict(Counter(objects.values())),
        containers=fingerprint(objects),
        duplicates=dict(duplicate),
        unmatched_signatures=dict(mismatches),
        files=dict(stats),
        scope=sorted(HELD | UNPAIRED),
        findings=findings,
    )


if __name__ == "__main__":
    print(nested_inventory())
