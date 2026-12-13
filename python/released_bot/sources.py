"""sources.json: what observe watches. It lives with the code, not with the data: changing what is watched is a change
to the tool's configuration, made by a person."""

import re
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    # pydantic's first Field overload annotates `default` with the unresolved name `ellipsis` (fields.py), so pyright
    # reports the symbol as partly unknown. The use sites are fine; this is the library's annotation.
    Field,  # pyright: ignore[reportUnknownVariableType]
    StringConstraints,
    TypeAdapter,
    ValidationError,
)

# Every pattern is anchored: pydantic finds a pattern anywhere in the string unless it is.
# An https URL with a host and nothing that can carry a credential: no userinfo, query or fragment.
HttpsUrl = Annotated[str, StringConstraints(pattern=r"^https://[A-Za-z0-9.-]+(:[0-9]+)?(/[A-Za-z0-9._~%/-]*)?$")]
Version = Annotated[str, StringConstraints(pattern=r"^[0-9]+(\.[0-9]+)*$")]


def _python_re(pattern: str) -> str:
    """re.error is not a ValueError, so pydantic would not report it as one: it is re-raised as one."""
    try:
        re.compile(pattern)
    except re.error as error:
        raise ValueError(f"not a regular expression: {error}") from error
    return pattern


def _date(text: str) -> str:
    return date.fromisoformat(text).isoformat()


class _Source(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class GitSource(_Source):
    id: Annotated[str, StringConstraints(pattern=r"^github/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")]
    kind: Literal["git"]
    url: HttpsUrl
    # Tags matching this regex are releases: their commits get the narHash fetchFromGitHub verifies (nix/releases.nix
    # makes a package of every tag whose commit has one).
    releaseTags: Annotated[str, AfterValidator(_python_re)] | None = None
    # Published GitHub releases at or after this UTC date, plus any releases already recorded.
    releaseAssetsSince: (
        Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$"), AfterValidator(_date)] | None
    ) = None


class RedistSource(_Source):
    id: Annotated[str, StringConstraints(pattern=r"^redist/nvidia/[a-z0-9][a-z0-9_-]*$")]
    kind: Literal["redist"]
    product: Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]*$")]
    # Versions below the floor are not discovered. Versions already recorded are observed whatever the floor.
    floor: Version


class VersionFile(BaseModel):
    """The file of a tree that declares the version (the first group of `pattern`, a multi-line regular expression)."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    file: Annotated[str, StringConstraints(pattern=r"^[^/].*[^/]$")]
    pattern: Annotated[str, AfterValidator(_python_re)]


class Declared(VersionFile):
    tags: Annotated[str, AfterValidator(_python_re)]


class PypiSource(_Source):
    id: Annotated[str, StringConstraints(pattern=r"^pypi/[a-z0-9][a-z0-9._-]*$")]
    kind: Literal["pypi"]
    project: Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9._-]*$")]  # normalized (PEP 503)
    # The git source the project is released from, and the tags a version may be released as, tried in order. In a
    # tag, `{version}` is the version and `{short}` the version without one trailing ".0", for projects whose tags drop
    # it (2.12.0 is v2.12). `{padded}` pads the minor and patch to two digits for calendar releases, and `{base}`
    # drops the fourth numeric component for wheels that append a build number. With no source tag configured,
    # artifacts are only compared with each other.
    repo: str | None = None
    tag: list[Annotated[str, StringConstraints(pattern=r"^[^{}]*\{(version|short|padded|base)\}[^{}]*$")]] = Field(
        default_factory=list[str]
    )
    # Instead of tags: a version is released from the tags matching `tags` whose tree's `file` declares it (the first
    # group of `pattern`, a multi-line regular expression), for a subproject versioned on its own inside a repository
    # tagged for another (nvidia-cutlass-operators in cutlass).
    declared: Declared | None = None
    # With `tag`: the file of the tag's tree that declares the version, which must be the version PyPI has (a repository
    # that does not bump it releases a version that, built from its tag, says it is another). Not for a project whose
    # version comes from git or the build (setuptools-scm): its tree declares none.
    version: VersionFile | None = None
    # Files of versions below the floor are recorded but not indexed or verified; nor are pre-releases (a, b, rc, dev),
    # unless asked for.
    floor: Version
    prereleases: bool = False
    # Paths, as globs (`**` spans directories): `generated`, of an artifact, are produced by the build from the tagged
    # source (setuptools-scm's _version.py, Cython's .cpp), so the tag cannot hold them; `unshipped`, of the tag, are
    # files a release need not hold (tests, CI). Neither is compared. Everything else must match: a file an artifact has
    # and the tag lacks, has differently, or the tag has where the artifact maps and the artifact lacks, is a failure.
    generated: list[str] = Field(default_factory=list[str])
    unshipped: list[str] = Field(default_factory=list[str])
    # Of the build outputs, those that may differ from one artifact of a version to another, as globs: Cython's C++
    # (which embeds the build's temporary paths), sources generated per platform. Every other file must agree.
    varies: list[str] = Field(default_factory=list[str])
    known_behavior: (
        Literal[
            "license-only-wheel",
            "warp-commit-stamp",
            "cuda-tile-version",
            "nemo-relay-patch-version",
            "earth2studio-version",
        ]
        | None
    ) = None
    # Projects one release is split across (Transformer Engine's Python layer, its library and its framework
    # extensions) share a group: a version is checked against one tree for all of them, and a tag file another project
    # of the group holds as it is, is not missing from this one. Members share their repo and tags.
    group: Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9._-]*$")] | None = None

    def tags_for(self, version: str) -> list[str]:
        spellings = {"version": version}
        if version.endswith(".0") and version.count(".") >= 2:
            spellings["short"] = version.removesuffix(".0")
        if release := re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?", version):
            major, minor, patch, build = release.groups()
            if build is None:
                spellings["padded"] = f"{major}.{minor.zfill(2)}.{patch.zfill(2)}"
            else:
                spellings["base"] = f"{major}.{minor}.{patch}"
        tags: list[str] = []
        for template in self.tag:
            prefix, field = template.split("{")
            key, suffix = field.split("}")
            if key in spellings:
                tags.append(f"{prefix}{spellings[key]}{suffix}")
        return tags


Source = Annotated[GitSource | RedistSource | PypiSource, Field(discriminator="kind")]


def _rules(sources: list[GitSource | RedistSource | PypiSource]) -> list[GitSource | RedistSource | PypiSource]:
    ids = [s.id for s in sources]
    problems = [f"duplicate id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    git = {s.id for s in sources if isinstance(s, GitSource)}
    pypi = [s for s in sources if isinstance(s, PypiSource)]
    problems += [f"{s.id}: repo {s.repo} is not a git source" for s in pypi if s.repo is not None and s.repo not in git]
    problems += [
        f"{s.id}: a repo goes with exactly one of tag and declared"
        for s in pypi
        if (s.repo is None) != (not s.tag and s.declared is None) or (bool(s.tag) and s.declared is not None)
    ]
    problems += [f"{s.id}: version goes with tag" for s in pypi if s.version is not None and not s.tag]
    groups: dict[str, list[PypiSource]] = {}
    for s in pypi:
        if s.group is not None:
            groups.setdefault(s.group, []).append(s)
    for name, members in sorted(groups.items()):
        if len(members) < 2:
            problems.append(f"group {name} has one member")
        if members[0].repo is None or len({(m.repo, tuple(m.tag), m.declared, m.version) for m in members}) > 1:
            problems.append(f"group {name}: members must share one repo, its tags and version")
    if problems:
        raise ValueError("; ".join(problems))
    return sources


SOURCES: TypeAdapter[list[GitSource | RedistSource | PypiSource]] = TypeAdapter(
    Annotated[list[Source], AfterValidator(_rules)]
)


def load(path: Path) -> list[GitSource | RedistSource | PypiSource]:
    """The sources in a sources.json. Raises ValueError naming every problem."""
    try:
        return SOURCES.validate_json(path.read_bytes())
    except ValidationError as error:
        # Not chained: pydantic's own message quotes each rejected value, and a rejected URL can hold credentials.
        raise ValueError(f"{path}: {'; '.join(problems(error))}") from None


def releases(configured: Sequence[GitSource | RedistSource | PypiSource]) -> list[list[PypiSource]]:
    """The PyPI sources by release: a group's members together, every other project alone, in configured order."""
    found: dict[str, list[PypiSource]] = {}
    for source in configured:
        if isinstance(source, PypiSource):
            found.setdefault(source.group or source.id, []).append(source)
    return list(found.values())


def problems(error: ValidationError) -> list[str]:
    """One message per problem a validation found: where, then what."""
    return [f"{'/'.join(str(p) for p in e['loc']) or '<root>'}: {e['msg']}" for e in error.errors()]


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


class Acknowledgment(BaseModel):
    """Failures known and accepted, for one reason: source id -> version -> the digest of the findings accepted (see
    verify.findings). Any other finding for the version, such as a new file or a tag that moved, is not accepted."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    reason: Annotated[str, StringConstraints(min_length=1)]
    versions: dict[
        Annotated[str, StringConstraints(pattern=r"^pypi/[a-z0-9][a-z0-9._-]*$")],
        dict[str, Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]],
    ]


ACKNOWLEDGED: TypeAdapter[list[Acknowledgment]] = TypeAdapter(list[Acknowledgment])


def load_acknowledged(
    path: Path, configured: list[GitSource | RedistSource | PypiSource]
) -> dict[tuple[str, str], tuple[str, str]]:
    """acknowledged.json, if there is one: (source id, version) -> (reason, digest). Raises ValueError naming every
    problem: a version acknowledged twice, or a source sources.json does not have."""
    if not path.is_file():
        return {}
    try:
        entries = ACKNOWLEDGED.validate_json(path.read_bytes())
    except ValidationError as error:
        raise ValueError(f"{path}: {'; '.join(problems(error))}") from None
    known = {s.id for s in configured if isinstance(s, PypiSource)}
    found: dict[tuple[str, str], tuple[str, str]] = {}
    errors: list[str] = []
    for entry in entries:
        for source_id, versions in entry.versions.items():
            if source_id not in known:
                errors.append(f"{source_id} is not a PyPI source")
            for version, digest in versions.items():
                if (source_id, version) in found:
                    errors.append(f"{source_id} {version} is acknowledged twice")
                found[source_id, version] = (entry.reason, digest)
    if errors:
        raise ValueError(f"{path}: {'; '.join(errors)}")
    return found
