"""Validate a data root: every file is one the layout allows, in its format, and refs.json's objects all have facts."""

import re
from pathlib import Path

from pydantic import ValidationError

from . import facts, git, indexer, manifest, report, sources

_LAYOUT = [
    (re.compile(r"^github/[^/]+/[^/]+/(refs|objects)\.json$"), "git"),
    (re.compile(r"^github/[^/]+/[^/]+/releases\.json$"), "github-releases"),
    (re.compile(r"^github/[^/]+/[^/]+/trees/[0-9a-f]{40}$"), "index"),
    (re.compile(r"^github/[^/]+/[^/]+/blobs/[0-9a-f]{40}$"), "blob"),
    (re.compile(r"^redist/nvidia/[^/]+/[0-9]+(\.[0-9]+)*/manifest\.json$"), "manifest"),
    (re.compile(r"^pypi/[^/]+\.json$"), "pypi"),
    (re.compile(r"^indexes/([0-9a-f]{2})/\1[0-9a-f]{62}$"), "index"),
    (re.compile(r"^indexes/([0-9a-f]{2})/\1[0-9a-f]{62}\.unavailable$"), "unavailable"),
]


# Outside the data paths, all a data branch holds.
_ALSO = {"README.md", report.FILE}


def check(root: Path) -> list[str]:
    problems: list[str] = []
    if (root / ".git").exists():  # what the branch holds outside the data paths: only what _ALSO names
        tracked = git.run(["-C", str(root), "ls-files", "-z"]).decode(errors="replace").split("\0")
        problems += [
            f"{name}: tracked, and not a file the layout has"
            for name in tracked
            if name and name.split("/")[0] not in git.DATA_PATHS and name not in _ALSO
        ]
    for data in git.DATA_PATHS:
        for path in sorted((root / data).rglob("*")) if (root / data).is_dir() else []:
            if path.is_dir():
                continue
            rel = path.relative_to(root).as_posix()
            kind = next((k for pattern, k in _LAYOUT if pattern.match(rel)), None)
            try:
                if kind is None:
                    problems.append(f"{rel}: not a file the layout has")
                elif kind == "git" and path.name == "refs.json":
                    listing = facts.REFS.validate_json(path.read_bytes())
                    known = facts.OBJECTS.validate_json((path.parent / "objects.json").read_bytes())
                    problems += [
                        f"{rel}: {ref} names {oid}, which objects.json lacks"
                        for ref, oid in listing.items()
                        if oid not in known
                    ]
                elif kind == "git":
                    facts.OBJECTS.validate_json(path.read_bytes())
                elif kind == "github-releases":
                    facts.GITHUB_RELEASES.validate_json(path.read_bytes())
                elif kind == "manifest":
                    problems += [f"{rel}: {p}" for p in manifest.archives(manifest.parse(path.read_bytes()))[1]]
                elif kind == "pypi":
                    facts.PYPI.validate_json(path.read_bytes())
                elif kind == "unavailable":
                    facts.UNAVAILABLE.validate_json(path.read_bytes())
                elif kind == "blob":
                    if indexer.blob_id(path.read_bytes()) != path.name:
                        problems.append(f"{rel}: content is not that blob")
                else:
                    indexer.parse(path.read_bytes().decode())  # not read_text, which would make a CRLF an LF
            except ValidationError as error:
                problems += [f"{rel}: {p}" for p in sources.problems(error)]
            except (OSError, ValueError, UnicodeDecodeError) as error:
                problems.append(f"{rel}: {error}")
    return problems
