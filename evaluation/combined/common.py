"""Small, strict readers for versioned datasets, selections and measurements."""

import csv
import hashlib
import io
import json
from pathlib import Path
import re
import stat

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets"
NAMES = {"miri": "Miragent-Miri", "realworld": "Miragent-RealWorld"}
VERSION = "miragent-v2"
LICENSES = ("LICENSE-APACHE", "LICENSE-MIT")


def check(test, what):
    if not test:
        raise ValueError(what)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def canonical(obj):
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()


def mark(obj):
    return sha(canonical(obj))


def packed(obj):
    return (
        json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode()


def jsonl(rows):
    return b"".join(canonical(r) + b"\n" for r in rows)


def table(rows, fields):
    text = io.StringIO(newline="")
    writer = csv.DictWriter(text, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return text.getvalue().encode()


def unique(pairs):
    d = {}
    for k, v in pairs:
        check(k not in d, "duplicate key " + str(k))
        d[k] = v
    return d


def parse(raw):
    def fail(x):
        raise ValueError("invalid JSON number " + x)

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=fail)


def digest(pin):
    return isinstance(pin, str) and re.fullmatch(r"[a-f0-9]{64}", pin) is not None


def read(path):
    check(stat.S_ISREG(path.lstat().st_mode), "regular file required " + str(path))
    return path.read_bytes()


def load(path):
    return parse(read(path))


def records(path):
    return [parse(line) for line in read(path).splitlines()]


def csvrows(path):
    return list(csv.DictReader(io.StringIO(read(path).decode("utf-8"), newline="")))


def by(rows, key):
    return unique((r[key], r) for r in rows)


def safe(name):
    return (
        isinstance(name, str)
        and name
        and "\\" not in name
        and not re.search(r"[\x00-\x1f\x7f]", name)
        and all(s not in ("", ".", "..") for s in name.split("/"))
    )


def directory(path):
    path = Path(path).expanduser().absolute()
    check(not path.is_symlink() and path.is_dir(), "directory required " + str(path))
    return path.resolve(strict=True)


def files(root):
    """List regular files without following links or ignoring hidden extras."""
    check(root == directory(root), "redirected directory " + str(root))
    for path in sorted(root.rglob("*")):
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            continue
        name = path.relative_to(root).as_posix()
        check(stat.S_ISREG(mode) and safe(name), "unexpected entry " + name)
        yield name


def hashes(root):
    return {k: sha(read(root / k)) for k in files(root)}


def fresh(path, *excluded):
    path = Path(path).expanduser().absolute()
    check(path.name not in ("", ".", ".."), "choose a new output directory")
    dest = path.parent.resolve(strict=True) / path.name
    check(not dest.is_symlink() and not dest.exists(), "destination exists")
    for root in (ROOT, *excluded):
        check(
            root is None or (dest != root and root not in dest.parents),
            "output must be outside the checkout, submissions and runtimes",
        )
    dest.mkdir(mode=0o700)
    return dest


def save(path, raw):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(raw)
    return sha(raw)


def write(path, doc):
    return save(path, packed(doc))
