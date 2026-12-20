"""Static path checks only. No Cargo, no recovered test code, no execution.

A binding is a new metadata view over the pinned release. It does not certify
that the historical build used unmodified sources or that this project builds.
"""
import re
from pathlib import Path, PurePosixPath

from project_audit import inspect_project
from stage import BIND, PKG, put, redirect, require, sha, sums, tomllib, verified
from verify import SOURCE_SUMS


def _result(state, updated=None):
    return {"state": state, "manifest_sha256": sha(updated) if updated else ""}


def _features(subject):
    features = subject.get("features", {})
    hidden = {v[4:] for group in features.values() for v in group if v.startswith("dep:")}
    implicit = {name for block in (subject, *subject.get("target", {}).values())
                for name, dep in block.get("dependencies", {}).items()
                if isinstance(dep, dict) and dep.get("optional") is True}
    return set(features) | (implicit - hidden)


def _safe_layout(doc, crate, lock):
    # Redirect one target path only. Extra paths and overrides require review.
    if any(key in doc for key in ("patch", "replace")):
        return "external_paths"
    if (doc.get("workspace") or set(doc) - {"workspace", "package", "features", "bin",
                                             "dependencies", "profile"} or
            {"workspace", "build", "links"} & doc["package"].keys()):
        return "configuration_review"
    for b in doc.get("bin", []):
        name = b.get("path", "")
        if name and (not name.startswith(("src/", "tests/")) or "\\" in name
                     or ".." in PurePosixPath(name).parts):
            return "external_paths"
    for alias, spec in doc["dependencies"].items():
        if alias != crate and isinstance(spec, dict) and {"path", "git", "workspace"} & spec.keys():
            return "external_paths"
    locals_ = [p["name"] for p in lock["package"] if not p.get("source")]
    if sorted(locals_) != sorted((doc["package"]["name"], crate)):
        return "external_paths"
    dep = doc["dependencies"].get(crate)
    if (not isinstance(dep, dict) or not dep.get("path") or
            set(dep) - {"path", "features", "default-features"} or
            not isinstance(dep.get("default-features", True), bool)):
        return "configuration_review"
    return None


def _write(folder, content):
    require(not folder.is_symlink(), "symlink in metadata directory")
    folder.mkdir(mode=0o700, exist_ok=True)
    for relative, data in content.items():
        require(relative and not relative.startswith("/") and "\\" not in relative
                and all(part not in ("", ".", "..") for part in relative.split("/")), "invalid file name")
        path = folder
        for part in Path(relative).parts[:-1]:
            path = path / part
            require(not path.is_symlink(), "symlink in source view")
            path.mkdir(mode=0o700, exist_ok=True)
        dest = folder / relative
        require(not dest.is_symlink(), "symlink in destination")
        if dest.exists():
            require(dest.is_file() and dest.read_bytes() == data, "refusing to overwrite")
        else:
            put(dest, data)
            dest.chmod(0o400)


def bind(case, view, raw, destination=None, index=None):
    """Check a direct lock edge and construct a read-only metadata view if requested."""
    cid = case["a_id"]
    require(view["a_id"] == cid and re.fullmatch(r"A-\d{3}", cid), "case mismatch")
    if (view["binding"], view["layout"], view["lock_state"]) != ("old", "direct", "linked"):
        return _result("not_applicable")
    manifest = raw[view["manifest_sha256"]]
    lock = raw[view["lock_sha256"]]
    require(sha(manifest) == view["manifest_sha256"] and sha(lock) == view["lock_sha256"],
            "metadata digest mismatch")
    info = inspect_project(case, manifest, lock, "")
    require(all(info[k] == view[k] for k in ("binding", "layout", "lock_state")),
            "lock does not identify the old direct dependency")
    crate = case["crate"]
    doc = tomllib.loads(manifest.decode("utf-8-sig"))
    hold = _safe_layout(doc, crate, tomllib.loads(lock.decode("utf-8-sig")))
    if hold:
        return _result(hold)
    require(sha((PKG / "SHA256SUMS").read_bytes()) == SOURCE_SUMS, "wrong source inventory")
    if index is None:
        index = sums()
    tree = case["source_tree"]
    require(tree == f"cases/{cid}/source/{crate}-{case['version']}" and
            case["source_archive"] == tree + ".crate", "wrong release path")
    require(sha(verified(case["source_archive"], index)) == case["source_sha256"], "wrong archive")
    subject = tomllib.loads(verified(tree + "/Cargo.toml", index).decode("utf-8-sig"))
    package = subject["package"]
    require((package["name"], package["version"]) == (crate, case["version"]), "release mismatch")
    features = doc["dependencies"][crate].get("features", [])
    if not isinstance(features, list) or any(f not in _features(subject) for f in features):
        return _result("feature_review")
    try:
        updated = redirect(manifest.decode("utf-8-sig"), crate)
    except ValueError:
        return _result("configuration_review")
    doc["dependencies"][crate]["path"] = BIND
    require(tomllib.loads(updated.decode()) == doc, "non-path metadata drift")
    if destination is not None:
        base = Path(destination)
        vid = view["view_sha256"]
        require(base.is_absolute() and base.resolve() == base and base.name == cid
                and re.fullmatch("[0-9a-f]{64}", vid), "invalid destination")
        base.mkdir(mode=0o700, parents=True, exist_ok=True)
        src = {p[len(tree)+1:]: verified(p, index) for p in index if
               p.startswith(tree + "/src/") or p in (tree + "/Cargo.toml", tree + "/Cargo.toml.orig")}
        require(any(p.startswith("src/") for p in src), "empty source view")
        _write(base / "subject", src)
        _write(base / "metadata", {})
        local = base / "metadata" / vid
        _write(local, {"Cargo.toml": updated, "Cargo.lock": lock})
        require((local / BIND).resolve() == base / "subject", "unexpected target directory")
    return _result("metadata_bound", updated)
