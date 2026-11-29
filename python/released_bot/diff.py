"""The difference between two redist manifests: archives added, removed and changed, and for a changed archive whose two
indexes exist, the files added, removed and changed inside it.

Archives are matched by position in the manifest ("libnpp/windows-arm64"), since file names embed versions. Files are
matched by path below the archive's top-level directory when each archive has exactly one (NVIDIA's archives are
`<name>-<version>-archive/...`), so a re-published archive with a new name still compares file by file. No other
rewriting is done: a file whose own name changed (libfoo.so.13.4.92 -> libfoo.so.13.4.93) is one removed and one added.
"""

from pathlib import Path
from typing import Any

from . import facts, indexer, manifest


def _root_stripped(files: dict[bytes, indexer.Entry]) -> dict[bytes, indexer.Entry]:
    tops = {p.split(b"/", 1)[0] for p in files}
    if len(tops) == 1 and all(b"/" in p for p in files):
        return {p.split(b"/", 1)[1]: e for p, e in files.items()}
    return files


def files(old: dict[bytes, indexer.Entry], new: dict[bytes, indexer.Entry]) -> dict[str, list[str]]:
    a, b = _root_stripped(old), _root_stripped(new)

    def names(paths: set[bytes]) -> list[str]:
        return [indexer.quote(p) for p in sorted(paths)]

    return {
        "added": names(b.keys() - a.keys()),
        "removed": names(a.keys() - b.keys()),
        "changed": names({p for p in a.keys() & b.keys() if (a[p].mode, a[p].blob) != (b[p].mode, b[p].blob)}),
    }


def _index(root: Path | None, sha256: str) -> dict[bytes, indexer.Entry] | None:
    path = facts.index_path(root, sha256) if root is not None else None
    return indexer.parse(path.read_bytes().decode()) if path is not None and path.is_file() else None


def diff(old: bytes, new: bytes, root: Path | None = None) -> dict[str, Any]:
    """The diff of two manifests' bytes. With a data root, changed archives with both indexes get a file diff."""
    (a, bad_a), (b, bad_b) = manifest.archives(manifest.parse(old)), manifest.archives(manifest.parse(new))
    if bad_a or bad_b:  # a diff that left out the entries it cannot read would say they did not change
        raise ValueError("; ".join(bad_a + bad_b))
    changes: dict[str, Any] = {}
    counts = {"added": 0, "removed": 0, "changed": 0, "unchanged": 0}
    for key in sorted(a.keys() | b.keys()):
        if key not in a:
            status, change = "added", {"new": b[key].relative_path, "sha256": b[key].sha256}
        elif key not in b:
            status, change = "removed", {"old": a[key].relative_path, "sha256": a[key].sha256}
        elif a[key].sha256 == b[key].sha256:
            status, change = "unchanged", {}
        else:
            old_index, new_index = _index(root, a[key].sha256), _index(root, b[key].sha256)
            status, change = (
                "changed",
                {
                    "old": a[key].relative_path,
                    "new": b[key].relative_path,
                    "sha256": {"old": a[key].sha256, "new": b[key].sha256},
                    # null when either index is missing: the archives differ, and which files is not known
                    "files": files(old_index, new_index) if old_index is not None and new_index is not None else None,
                },
            )
        counts[status] += 1
        if status != "unchanged":
            changes[key] = {"status": status, **change}
    return {"summary": counts, "changes": changes}
