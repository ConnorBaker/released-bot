"""The files of the data branch, and the documents the tool reads from upstream, as pydantic models.

Data branch layout (every file is written whole and atomically, as canonical JSON unless said otherwise):

    github/<owner>/<repo>/refs.json     what `git ls-remote --heads --tags` lists: ref name -> object id, with
                                        "<tag>^{}" -> the peeled object for an annotated tag. Nothing else.
    github/<owner>/<repo>/objects.json  facts about every object refs.json has named, keyed by object id. Objects
                                        are immutable, so an entry is kept and the fields it has never change; a
                                        release commit's entry gains narHash (and exportSubst) once that is taken.
    github/<owner>/<repo>/releases.json
                                        published GitHub releases and uploaded assets, keyed by their GitHub IDs.
    github/<owner>/<repo>/trees/<commit>
                                        the commit's files as a release built from a full checkout of it sees them
                                        (submodules included, Git LFS objects resolved), in indexer.py's format.
                                        Recorded at first sight for the commits verify reads (see verify.release_tags).
    github/<owner>/<repo>/blobs/<id>    a blob's content, by its git blob id: the targets of those commits' own
                                        symlinks, and the files a source's `declared` or `version` reads.
    redist/nvidia/<product>/<version>/manifest.json
                                        NVIDIA's manifest: the bytes as served.
    pypi/<project>.json                 PyPI's files for the project, by file name: those it lists, and those it listed
                                        before and no longer does (`removed`), each with the sha256s it was listed with
                                        before (`previous`).
    indexes/<aa>/<sha256>               the files inside the artifact with that sha256 (indexer.py's format, not JSON).
                                        Content-addressed: an index is either right or absent.
    indexes/<aa>/<sha256>.unavailable   instead, when the artifact could not be fetched for good (gone, or not what its
                                        sha256 says): when, and the error. Not tried again unless asked.
"""

import json
import os
import tempfile
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,  # pyright: ignore[reportUnknownVariableType]  # pydantic's Field overload (see sources.py)
    StringConstraints,
    TypeAdapter,
)

Oid = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{40}$")]
Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
SriHash = Annotated[str, StringConstraints(pattern=r"^sha256-[A-Za-z0-9+/]{43}=$")]
RefName = Annotated[str, StringConstraints(pattern=r"^refs/(heads|tags)/[^\x00-\x1f\x7f]+$")]
Timestamp = Annotated[
    str, StringConstraints(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}([+-][0-9]{2}:[0-9]{2}|Z)$")
]


class _Fact(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class CommitFact(_Fact):
    type: Literal["commit"]
    tree: Oid
    # null when the signature has no time a Timestamp holds: git stores a commit whose offset is +9900, or missing.
    authored: Timestamp | None
    committed: Timestamp | None
    # Recorded for release commits: the hash of the commit's source archive as fetchzip verifies it, taken with each
    # file `git archive` fills in (export-subst, `$Format:`) put back as committed. Those files are named here, with
    # their committed content, so a fetch can put them back too. What the archive puts in them depends on when it is
    # made, so without this the hash would hold only until a ref moved or the repository grew.
    narHash: SriHash | None = Field(default=None, exclude_if=lambda v: v is None)
    exportSubst: dict[str, str] | None = Field(default=None, exclude_if=lambda v: v is None)


class TagFact(_Fact):
    type: Literal["tag"]
    object: Oid
    objectType: Literal["commit", "tag", "tree", "blob"]
    tagged: Timestamp | None  # very old tags have no tagger; null too when its time is not one (see CommitFact)


class OtherFact(_Fact):
    """A ref may name a tree or a blob directly. Such an object is recorded as what it is, and is never a release."""

    type: Literal["tree", "blob"]


Fact = Annotated[CommitFact | TagFact | OtherFact, Field(discriminator="type")]

REFS: TypeAdapter[dict[str, str]] = TypeAdapter(dict[RefName, Oid])
OBJECTS: TypeAdapter[dict[str, CommitFact | TagFact | OtherFact]] = TypeAdapter(dict[Oid, Fact])


GitHubId = Annotated[str, StringConstraints(pattern=r"^[1-9][0-9]*$")]
ReleaseDownloadUrl = Annotated[
    str,
    StringConstraints(
        pattern=r"^https://github\.com/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+/releases/download/[A-Za-z0-9._~%/+()-]+$"
    ),
]


class GitHubAsset(_Fact):
    name: str
    url: ReleaseDownloadUrl
    size: Annotated[int, Field(ge=0)]
    sha256: Sha256 | None
    created: Timestamp
    updated: Timestamp


class GitHubRelease(_Fact):
    tag: str
    published: Timestamp
    prerelease: bool
    assets: dict[GitHubId, GitHubAsset]


GITHUB_RELEASES: TypeAdapter[dict[str, GitHubRelease]] = TypeAdapter(dict[GitHubId, GitHubRelease])


class PypiFile(_Fact):
    sha256: Sha256
    size: int
    uploaded: Timestamp
    yanked: bool | str  # PyPI says false, true, or the reason
    url: Annotated[str, StringConstraints(pattern=r"^https://")]
    # A file PyPI stopped listing is kept, with when that was first seen; a file listed again loses it.
    removed: Timestamp | None = Field(default=None, exclude_if=lambda v: v is None)
    # The sha256s the file was listed with before, oldest first (PyPI never reuses a file name).
    previous: list[Sha256] = Field(default_factory=list[str], exclude_if=lambda v: not v)


def listing(old: dict[str, PypiFile], now: dict[str, PypiFile], seen: str) -> dict[str, PypiFile]:
    """The listing to record: PyPI's files now, with the history of those it listed before (see PypiFile)."""
    out: dict[str, PypiFile] = {}
    for name in sorted(old.keys() | now.keys()):
        before, file = old.get(name), now.get(name)
        if file is None:
            assert before is not None
            out[name] = before if before.removed else before.model_copy(update={"removed": seen})
            continue
        previous = list(before.previous) if before else []
        if before and before.sha256 != file.sha256 and before.sha256 not in previous:
            previous.append(before.sha256)
        out[name] = file.model_copy(update={"previous": previous}) if previous else file
    return out


class Unavailable(_Fact):
    observed: Timestamp
    error: str


PYPI: TypeAdapter[dict[str, PypiFile]] = TypeAdapter(dict[str, PypiFile])
UNAVAILABLE: TypeAdapter[Unavailable] = TypeAdapter(Unavailable)


# Documents read from upstream. Only the fields used are modelled; the rest of each document is ignored.


class _Upstream(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)


class _SimpleFile(_Upstream):
    filename: str
    url: str
    hashes: dict[str, str]
    size: int
    upload_time: str = Field(alias="upload-time")
    yanked: bool | str = False


class SimpleProject(_Upstream):
    """PyPI's simple index page for a project, as JSON (PEP 691, with PEP 700's size and upload-time)."""

    files: list[_SimpleFile]

    def files_by_name(self) -> dict[str, PypiFile]:
        return {
            f.filename: PypiFile(
                sha256=f.hashes["sha256"], size=f.size, uploaded=_utc(f.upload_time), yanked=f.yanked, url=f.url
            )
            for f in self.files
        }


def _utc(text: str) -> str:
    """PyPI's upload-time (ISO 8601, fractional seconds, Z) as a Timestamp, to the second."""
    return datetime.fromisoformat(text).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def git_time(seconds: str, offset: str) -> str:
    """A git signature's time (`1776221879 -0700`) as a Timestamp in its own offset."""
    sign = -1 if offset.startswith("-") else 1
    zone = timezone(sign * timedelta(hours=int(offset[1:3]), minutes=int(offset[3:5])))
    return datetime.fromtimestamp(int(seconds), zone).isoformat()


# Writing.


def dump(value: Any) -> str:
    """Canonical JSON: sorted keys, two-space indent, a final newline. Equal content gives equal bytes."""
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"


def write(path: Path, data: bytes) -> bool:
    """Replace a file's content atomically (a reader or an interruption sees the old bytes or the new, never a part).
    Returns whether the content changed; an unchanged file is left untouched."""
    if path.is_file() and path.read_bytes() == data:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
        os.chmod(tmp, 0o644)  # mkstemp makes the file 0600
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return True


def write_json(path: Path, adapter: TypeAdapter[Any], value: Any) -> bool:
    """Validate a value with its model and write it canonically."""
    return write(path, dump(adapter.dump_python(adapter.validate_python(value), mode="json")).encode())


def read_json(path: Path, adapter: TypeAdapter[Any], default: Any) -> Any:
    return adapter.validate_json(path.read_bytes()) if path.is_file() else default


def index_path(root: Path, sha256: str) -> Path:
    return root / "indexes" / sha256[:2] / sha256


def unavailable_path(root: Path, sha256: str) -> Path:
    return index_path(root, sha256).with_name(f"{sha256}.unavailable")


def tree_path(root: Path, repo: str, commit: str) -> Path:
    return root / repo / "trees" / commit


def blob_path(root: Path, repo: str, oid: str) -> Path:
    return root / repo / "blobs" / oid


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
