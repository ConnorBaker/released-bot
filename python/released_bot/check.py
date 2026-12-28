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


def check(root: Path, *, storage_only: bool = False, changed_since: str | None = None) -> list[str]:
    """Storage requires a JSON object as observed. Archive interpretation is a separate indexing concern."""
    problems: list[str] = []
    if changed_since is not None and not (root / ".git").exists():
        return [f"{root}: not a git checkout"]
    if (root / ".git").exists():  # what the branch holds outside the data paths: only what _ALSO names
        tracked = git.run(["-C", str(root), "ls-files", "-z"]).decode(errors="replace").split("\0")
        problems += [
            f"{name}: tracked, and not a file the layout has"
            for name in tracked
            if name and name.split("/")[0] not in git.DATA_PATHS and name not in _ALSO
        ]
    if changed_since is None:
        paths = (
            p for data in git.DATA_PATHS for p in sorted((root / data).rglob("*")) if not p.is_dir() or p.is_symlink()
        )
    else:
        try:
            paths = iter(_changed(root, changed_since))
        except RuntimeError as error:
            return [*problems, f"cannot compare against {changed_since}: {error}"]
    for path in paths:
        if path.is_symlink() or not path.is_file():
            problems.append(f"{path.relative_to(root)}: not a regular data file")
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
                document = manifest.parse(path.read_bytes())
                if not storage_only:
                    problems += [f"{rel}: {p}" for p in manifest.archives(document)[1]]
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


def _commit(repo: list[str], base: str) -> str:
    return git.run([*repo, "rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}"]).decode().strip()


def _changed(root: Path, base: str) -> list[Path]:
    """Diff against a trusted full checkout. Include untracked (even ignored) data and dependent ref checks.

    Git compares the working tree to the base, including changes that have already been committed. The separate
    continuity check enforces allowed deletions and the content of immutable paths.
    """
    repo = ["-C", str(root)]
    commit = _commit(repo, base)
    names = git.run([*repo, "diff", "--name-only", "--no-renames", "-z", commit, "--", *git.DATA_PATHS])
    names += git.run([*repo, "ls-files", "--others", "-z", "--", *git.DATA_PATHS])
    paths: set[Path] = set()
    for raw in names.split(b"\0"):
        if not raw:
            continue
        path = root / raw.decode(errors="surrogateescape")
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            paths.add(path)
        if path.name == "objects.json" and (refs := path.with_name("refs.json")).is_file():
            paths.add(refs)
    return sorted(paths)


def _objects(before: bytes, after: bytes) -> list[str]:
    old, new = facts.OBJECTS.validate_json(before), facts.OBJECTS.validate_json(after)
    problems: list[str] = []
    for oid, fact in old.items():
        current = new.get(oid)
        if current is None:
            problems.append(f"{oid}: object fact removed")
        elif current != fact:
            # observe takes the hash and the export-subst files together, and only once.
            expected, actual = fact.model_dump(), current.model_dump()
            if isinstance(fact, facts.CommitFact) and fact.narHash is None and actual.get("narHash"):
                expected["narHash"] = actual["narHash"]
                if fact.exportSubst is None and "exportSubst" in actual:
                    expected["exportSubst"] = actual["exportSubst"]
            if expected != actual:
                changed = sorted(k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k))
                problems.append(f"{oid}: object fact changed ({', '.join(changed)})")
    return problems


def _pypi(before: bytes, after: bytes) -> list[str]:
    old, new = facts.PYPI.validate_json(before), facts.PYPI.validate_json(after)
    problems: list[str] = []
    for name, file in old.items():
        current = new.get(name)
        if current is None:
            problems.append(f"{name}: file removed from listing instead of being marked removed")
            continue
        # facts.listing appends a displaced hash only the first time. More than one pass may separate the snapshots.
        prefix = file.previous
        if file.sha256 != current.sha256 and file.sha256 not in prefix:
            prefix = [*prefix, file.sha256]
        if current.previous[: len(prefix)] != prefix:
            problems.append(f"{name}: previous must retain earlier sha256s in order, including any replaced sha256")
    return problems


def append_only(root: Path, base: str) -> list[str]:
    """Compare a data checkout (including staged and unstaged changes) with one local commit, not its history.

    Run alongside check(): this tests continuity, not the validity of new files or the truth of additions. It
    assumes a full checkout, and cannot detect a change undone between the snapshots. Refs, releases, redist and
    current PyPI metadata can change. An existing .unavailable is immutable even on retry; a new index can coexist.
    """
    if not (root / ".git").exists():
        return [f"{root}: not a git checkout"]
    repo = ["-C", str(root)]
    problems: list[str] = []
    documents: list[tuple[str, str]] = []
    try:
        commit = _commit(repo, base)
        # --raw gives the old blob IDs. Ignore additions and let git compare the immutable files without reading
        # them back into Python. --no-renames makes a move show up as a removal at the original key.
        changes = git.run(
            [
                *repo,
                "diff",
                "--raw",
                "--no-abbrev",
                "--no-renames",
                "-z",
                "--diff-filter=a",
                commit,
                "--",
                "github",
                "indexes",
                "pypi",
            ]
        ).split(b"\0")
        for i in range(0, len(changes) - 1, 2):
            _, _, oid, _, status = changes[i].split()
            rel = changes[i + 1].decode(errors="surrogateescape")
            kind = next((k for pattern, k in _LAYOUT if pattern.fullmatch(rel)), None)
            document = kind == "pypi" or (kind == "git" and rel.endswith("/objects.json"))
            if not document and kind not in {"index", "blob", "unavailable"}:
                continue
            if status == b"D":
                problems.append(f"{rel}: removed")
            elif document and status == b"M":
                documents.append((rel, oid.decode()))
            else:
                problems.append(f"{rel}: immutable file changed")

        old = git.batch(root, (oid for _, oid in documents))
        for (rel, _), (oid, kind, before) in zip(documents, old, strict=True):
            if kind != "blob":
                problems.append(f"{rel}: cannot read {base} blob {oid} ({kind})")
                continue
            compare = _pypi if rel.startswith("pypi/") else _objects
            try:
                problems += [f"{rel}: {p}" for p in compare(before, (root / rel).read_bytes())]
            except ValidationError as error:
                problems += [f"{rel}: {p}" for p in sources.problems(error)]
            except OSError as error:
                problems.append(f"{rel}: {error}")
    except RuntimeError as error:
        problems.append(f"cannot compare against {base}: {error}")
    return problems
