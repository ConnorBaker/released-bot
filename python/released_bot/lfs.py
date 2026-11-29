"""Git LFS: what a checkout puts in place of a pointer file, fetched through the remote's LFS batch API.

A file that .gitattributes marks `filter=lfs` is committed as a pointer (spec v1), for example

    version https://git-lfs.github.com/spec/v1
    oid sha256:4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393
    size 12345

and git-lfs checks out, in its place, the object the pointer names, downloaded from the remote's LFS server. Here only
the git blob id that content has is computed. No content is kept: each object is hashed (sha256, and git's blob id) as
it streams in, and must have the pointer's sha256 and size. Only the blob id is kept, for the rest of the process.

Content that does not start with the version line is not a pointer: git-lfs checks it out as it is, and so it stays.
Content that starts with it but is not a valid pointer raises. git-lfs would check that out as it is too, but a broken
pointer in a release tag is a mistake to see, not a file to compare. Pointer extensions (`ext-<n>-<name>` lines, whose
content a further filter produces) are not supported and raise.
"""

import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict

from . import http

VERSION = b"version https://git-lfs.github.com/spec/v1"
_POINTER = re.compile(rb"version https://git-lfs\.github\.com/spec/v1\noid sha256:([0-9a-f]{64})\nsize ([0-9]+)\n?")
_MEDIA = "application/vnd.git-lfs+json"
_BATCH = 100  # objects per batch request, as git-lfs sends them


@dataclass(frozen=True, order=True)
class Pointer:
    oid: str  # the sha256 of the content, 64 hex digits
    size: int


def pointer(content: bytes) -> Pointer | None:
    """The pointer this content is; None if it is not one (it does not start with the version line). Raises if it
    starts with the version line and is not a valid pointer."""
    if not content.startswith(VERSION):
        return None
    if b"\next-" in content:
        raise ValueError(f"Git LFS pointer extensions are not supported: {content[:300]!r}")
    match = _POINTER.fullmatch(content)
    if match is None:
        raise ValueError(f"malformed Git LFS pointer: {content[:300]!r}")
    return Pointer(match[1].decode(), int(match[2]))


def endpoint(url: str) -> str:
    """The LFS server git-lfs uses for a remote by default: `<url>.git/info/lfs`, or `<url>/info/lfs` when the URL
    already ends in .git. (A `lfs.url` in the repository's .lfsconfig is not read.) Tests point this elsewhere."""
    base = url.rstrip("/")
    return f"{base}/info/lfs" if base.endswith(".git") else f"{base}.git/info/lfs"


class _Model(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)


class _Action(_Model):
    href: str
    header: dict[str, str] = {}


class _Actions(_Model):
    download: _Action | None = None


class _Error(_Model):
    code: int
    message: str


class _Object(_Model):
    oid: str
    size: int
    actions: _Actions | None = None
    error: _Error | None = None


class _Batch(_Model):
    transfer: str = "basic"
    objects: list[_Object]


class _Hashes:
    """An object's sha256 and git blob id, computed as it arrives. More than the pointer's size raises at once."""

    def __init__(self, size: int) -> None:
        self.expected = size
        self.size = 0
        self.sha256 = hashlib.sha256()
        self.blob = hashlib.sha1(b"blob %d\0" % size, usedforsecurity=False)

    def update(self, chunk: bytes) -> None:
        self.size += len(chunk)
        if self.size > self.expected:
            raise ValueError(f"LFS object is larger than its pointer's {self.expected} bytes")
        self.sha256.update(chunk)
        self.blob.update(chunk)


def _download(server: str, action: _Action, want: Pointer) -> str:
    attempts: list[_Hashes] = []

    def start() -> Callable[[bytes], None]:
        attempts.append(_Hashes(want.size))
        return attempts[-1].update

    http.stream(action.href, start, action.header)
    got = attempts[-1]
    if got.size != want.size or got.sha256.hexdigest() != want.oid:
        raise ValueError(
            f"{server} sent LFS object {want.oid} ({want.size} bytes) as {got.size} bytes with sha256 "
            f"{got.sha256.hexdigest()}"
        )
    return got.blob.hexdigest()


# (server, pointer) -> the blob id of the object that server sent for it, for the life of the process: the tags of one
# repository share most of their LFS objects, and each is downloaded once.
_RESOLVED: dict[tuple[str, Pointer], str] = {}


def blob_ids(server: str, pointers: set[Pointer]) -> dict[Pointer, str]:
    """For each pointer, the git blob id of the object it names, downloaded from the LFS server at `server` (an
    endpoint, as `endpoint` gives) and checked against the pointer's sha256 and size, unless this process already
    did so. Every object must be served as the pointer names it, or this raises."""
    found = {p: _RESOLVED[(server, p)] for p in pointers if (server, p) in _RESOLVED}
    wanted = sorted(pointers - found.keys())
    for i in range(0, len(wanted), _BATCH):
        chunk = wanted[i : i + _BATCH]
        body = {
            "operation": "download",
            "transfers": ["basic"],
            "objects": [{"oid": p.oid, "size": p.size} for p in chunk],
        }
        response = http.request(
            f"{server}/objects/batch",
            "POST",
            {"Accept": _MEDIA, "Content-Type": _MEDIA},
            data=json.dumps(body).encode(),
        )
        if response.status != 200:
            raise RuntimeError(f"POST {server}/objects/batch: HTTP {response.status}")
        batch = _Batch.model_validate_json(response.body)
        if batch.transfer != "basic":
            raise RuntimeError(f"{server} offered transfer {batch.transfer!r}, not basic")
        offered = {Pointer(o.oid, o.size): o for o in batch.objects}
        for want in chunk:
            obj = offered.get(want)
            if obj is None:
                raise RuntimeError(f"{server} did not answer for LFS object {want.oid} ({want.size} bytes)")
            if obj.error is not None:
                raise RuntimeError(f"{server}: LFS object {want.oid}: {obj.error.code} {obj.error.message}")
            if obj.actions is None or obj.actions.download is None:
                raise RuntimeError(f"{server} gave no download for LFS object {want.oid}")
            found[want] = _RESOLVED[(server, want)] = _download(server, obj.actions.download, want)
    return found
