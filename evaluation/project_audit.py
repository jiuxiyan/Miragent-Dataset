"""Conservative Cargo metadata attribution. Never open paths or invoke Cargo.

old/reference describe a version declaration or a recorded resolution only.
A lock edge is meaningful only for the local root package. A same-named
transitive package, archive directory or bare semver requirement cannot bind
a project to an endpoint. A path basename is at most a hint.
"""
import re
from typing import Optional

try:
    import tomllib
except ImportError:
    import tomli as tomllib


VARIANT = re.compile(r"(?:^|[/_-])(?:rootfix|initfix|min(?:imum)?[-_]?fix|patched|stub)(?:$|[/_-])")
EXACT = re.compile(r"=\s*(\d+\.\d+\.\d+(?:-[\w.-]+)?(?:\+[\w.-]+)?)")
BAD_TOML = (ValueError, TypeError, KeyError, AttributeError, RecursionError)


def _deps(manifest, crate):
    # Only direct library or development deps, including platform-specific ones.
    for block in [manifest, *manifest.get("target", {}).values()]:
        for section in ("dependencies", "dev-dependencies", "dev_dependencies"):
            for alias, spec in block.get(section, {}).items():
                if isinstance(spec, str):
                    spec = {"version": spec}
                if spec.get("package", alias) == crate:
                    yield spec


def _resolution(lock, package, crate, inline):
    """Read a lock edge including disambiguating version/source when present."""
    packages = tomllib.loads(lock.decode("utf-8-sig"))["package"]
    owners = [p for p in packages if not p.get("source") and p["name"] == package["name"]
              and p.get("version") == package.get("version")]
    if len(owners) != 1:
        return ("ambiguous" if owners else "unlinked"), None
    if inline:
        return "linked", owners[0]
    edges = [edge.split() for edge in owners[0].get("dependencies", [])]
    edges = [e for e in edges if e and e[0] == crate]
    if len(edges) != 1:
        return ("ambiguous" if edges else "unlinked"), None
    edge = edges[0]
    targets = [p for p in packages if p["name"] == crate
               and (len(edge) == 1 or p["version"] == edge[1])
               and (len(edge) < 3 or edge[2] == "(" + p.get("source", "") + ")")]
    if len(targets) != 1:
        return ("ambiguous" if targets else "unlinked"), None
    return "linked", targets[0]


def _endpoint(case, version):
    if not isinstance(version, str) or not version:
        return "unresolved"
    if version == case["version"]:
        return "old"
    if version == case["reference_endpoint"]:
        return "reference"
    return "other_version"


def _inspect(case, manifest, lock, root, result):
    doc = tomllib.loads(manifest.decode("utf-8-sig"))
    crate = case["crate"]
    pkg = doc.get("package", {})
    inline = pkg.get("name") == crate
    deps = list(_deps(doc, crate))
    result.update(layout="inline" if inline else "direct" if deps else "none",
                  direct_count=len(deps))
    if not inline and not deps:
        return "no_target"
    if len(deps) > 1 or (inline and deps):
        return "ambiguous"
    dep = deps[0] if deps else {}
    source = "self" if inline else next(
        (k for k in ("path", "git", "workspace", "registry") if k in dep), "registry")
    result["dependency_source"] = source
    if not isinstance(pkg.get("name"), str) or source == "workspace":
        return "unresolved"

    path = dep.get("path", "").replace("\\", "/").rstrip("/")
    basename = path.rsplit("/", 1)[-1]
    hint = next((role for role, version in (("old", case["version"]),
                                             ("reference", case["reference_endpoint"]))
                 if basename == crate + "-" + version), None)
    if VARIANT.search(str(root).lower()) or VARIANT.search(path.lower()):
        return "variant"
    if any(crate in patches for patches in doc.get("patch", {}).values()) or any(
            k.split(":")[0] == crate for k in doc.get("replace", {})):
        return "ambiguous"
    pin = EXACT.fullmatch(dep.get("version", "").strip())
    if lock is not None:
        try:
            state, target = _resolution(lock, pkg, crate, inline)
        except BAD_TOML:
            result["lock_state"] = "invalid"
            return "invalid"
        result["lock_state"] = state
        if state != "linked":
            return "ambiguous" if state == "ambiguous" else "unresolved"
        version = target["version"]
        if not inline:
            if source == "path" and target.get("source"):
                return "ambiguous"
            if source == "registry" and not target.get("source", "").startswith("registry+"):
                return "ambiguous"
            if source == "git" and not target.get("source", "").startswith("git+"):
                return "ambiguous"
            if pin and pin.group(1).split("+")[0] != version.split("+")[0]:
                return "ambiguous"
        side = _endpoint(case, version)
        if hint and hint != side:
            return "ambiguous"
        key = {"old": "source_sha256", "reference": "reference_sha256"}.get(side)
        if key and target.get("checksum") and case.get(key) and target["checksum"] != case[key]:
            return "ambiguous"
        return side
    if inline:
        return _endpoint(case, pkg.get("version"))
    if pin:
        side = _endpoint(case, pin.group(1))
        return "ambiguous" if hint and hint != side else side
    return hint + "_hint" if hint else "unresolved"


def inspect_project(case, manifest: bytes, lock: Optional[bytes], root: str) -> dict:
    """Return only categorical metadata. No raw names, paths or diagnostics."""
    result = dict(binding="invalid", layout="unknown", dependency_source="none",
                  lock_state="missing" if lock is None else "unchecked", direct_count=0)
    try:
        result["binding"] = _inspect(case, manifest, lock, root, result)
    except BAD_TOML:
        result["binding"] = "invalid"
    return result
