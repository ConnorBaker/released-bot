"""Compare shared distribution paths independently of any mapping to a release tag."""

from . import indexer, sources
from .comparison import Artifacts, globbed, patchable


def agreement(source: sources.PypiSource, artifacts: Artifacts) -> tuple[list[str], int, list[str]]:
    """Where a version's artifacts disagree, and how many comparable paths two or more of them have. Every compared
    file must agree, build outputs included (but those the source says vary). CRLF line endings, and delvewheel's
    patch where it patches, are not a disagreement."""
    seen: dict[bytes, tuple[str, set[str]]] = {}  # a path's ids in the first artifact that has it
    shared: set[bytes] = set()
    disagreements: list[str] = []
    conflicts: set[bytes] = set()
    for name, (files, candidates) in artifacts.items():
        # Strip a single, exact archive wrapper only for agreement. Never guess a src/ layout, strip a package
        # directory from a wheel, or alter the original paths used for glob matching and tag comparison.
        wrapper = b""
        for suffix in (".tar.gz", ".zip"):
            if name.endswith(suffix):
                prefix = name.removesuffix(suffix).encode() + b"/"
                if all(p.startswith(prefix) for p in files):
                    wrapper = prefix
                break
        for at, (path, e) in candidates.items():
            at = at.removeprefix(wrapper)
            if globbed(path, source.varies):
                continue
            ids = {e.blob, *([e.lf] if e.lf else []), *(e.alt if patchable(name, path) else ())}
            if at not in seen:
                seen[at] = (name, ids)
                continue
            shared.add(at)
            if not seen[at][1] & ids:
                conflicts.add(at)
                disagreements.append(f"{indexer.quote(at)}: {seen[at][0]} and {name} differ")
    return disagreements, len(shared), sorted(indexer.quote(p) for p in conflicts)
