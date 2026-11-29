"""Artifact indexes: which artifacts the data names, which have no index yet, and building those.

An artifact is a file with a known sha256: an archive in a redist manifest, or a file PyPI lists for a version at or
above its source's floor. Its index (indexes/<aa>/<sha256>) is keyed by that sha256, so it never goes stale: an artifact
NVIDIA re-publishes has a new sha256 and needs a new index, and the old one stays, as does the old archive's place in
history. That is what lets a diff name the files a re-publish changed after the old archive is gone.
"""

import itertools
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from . import config, facts, git, indexer, manifest, nix, sources


@dataclass(frozen=True)
class Wanted:
    url: str
    sha256: str
    size: int | None
    origin: str  # the data file that names it, e.g. redist/nvidia/cuda/13.4.3/manifest.json
    version: str


def pypi_version(filename: str) -> str | None:
    """The version in a wheel's or an sdist's file name (PEP 427, PEP 625)."""
    if filename.endswith(".whl"):
        parts = filename[:-4].split("-")
        return parts[1] if len(parts) >= 5 else None
    match = re.match(r"^.+-([^-]+)\.(tar\.gz|zip)$", filename)
    return match.group(1) if match else None


def release_key(version: str) -> tuple[int, ...]:
    """The release segment of a version, for comparing with a floor: 1.32.0.dev3 -> (1, 32, 0)."""
    match = re.match(r"^[0-9]+(\.[0-9]+)*", version)
    return sources.version_key(match.group(0)) if match else ()


def _redist(root: Path, source: sources.RedistSource, path: Path) -> tuple[list[Wanted], list[str]]:
    base = f"{config.cdn_base()}/{source.product}/redist"
    origin = path.relative_to(root).as_posix()
    found, problems = manifest.archives(manifest.parse(path.read_bytes()))
    artifacts = [
        Wanted(
            f"{base}/{a.relative_path}",
            a.sha256,
            int(a.size) if a.size and a.size.isdigit() else None,
            origin,
            path.parent.name,
        )
        for a in found.values()
    ]
    return artifacts, [f"{origin}: {p}" for p in problems]


_PRERELEASE = re.compile(r"^[0-9]+(\.[0-9]+)*(a|b|rc|\.?dev)[0-9]*")


def pypi_versions(source: sources.PypiSource, names: Iterable[str]) -> dict[str, list[str]]:
    """The versions to index and verify among these file names, each with its names: at or above the floor, and
    pre-releases only if the source asks for them."""
    found: dict[str, list[str]] = {}
    for name in sorted(names):
        version = pypi_version(name)
        if version is None or release_key(version) < sources.version_key(source.floor):
            continue
        if source.prereleases or not _PRERELEASE.match(version):
            found.setdefault(version, []).append(name)
    return found


def _pypi(root: Path, source: sources.PypiSource) -> list[Wanted]:
    path = root / f"{source.id}.json"
    files: dict[str, facts.PypiFile] = facts.read_json(path, facts.PYPI, {})
    origin = path.relative_to(root).as_posix()
    return [
        Wanted(files[n].url, files[n].sha256, files[n].size, origin, version)
        for version, names in pypi_versions(source, files.keys()).items()
        for n in names
    ]


def wanted(
    root: Path, configured: list[sources.GitSource | sources.RedistSource | sources.PypiSource]
) -> tuple[list[Wanted], list[str]]:
    """Every artifact the data names, newest version first (so a staged population indexes what matters first); and a
    problem for each manifest archive entry manifest.Archive does not accept (NVIDIA changed its schema), which is
    left out: one bad entry stops nothing else."""
    found: list[Wanted] = []
    problems: list[str] = []
    for source in configured:
        if isinstance(source, sources.RedistSource):
            for path in sorted((root / source.id).glob("*/manifest.json")):
                artifacts, bad = _redist(root, source, path)
                found += artifacts
                problems += bad
        elif isinstance(source, sources.PypiSource):
            found += _pypi(root, source)
    unique = {w.sha256: w for w in found}  # one artifact can appear in several versions
    return sorted(unique.values(), key=lambda w: (release_key(w.version), w.origin, w.url), reverse=True), problems


def missing(root: Path, candidates: list[Wanted]) -> list[Wanted]:
    return [w for w in candidates if not facts.index_path(root, w.sha256).is_file()]


def introduced_since(root: Path, rev: str, candidates: list[Wanted]) -> list[Wanted]:
    """The candidates whose sha256 no data file named at `rev`: the artifacts first seen since then. Raises ValueError
    if `rev` is not a commit of the data root's repository."""
    try:
        git.run(["-C", str(root), "rev-parse", "--quiet", "--verify", f"{rev}^{{commit}}"])
    except RuntimeError as error:
        raise ValueError(f"not a commit of {root}: {rev}") from error
    before: set[str] = set()
    for name, kind, old in git.batch(root, sorted({f"{rev}:{w.origin}" for w in candidates})):
        if kind != "blob":  # not there at `rev`
            continue
        if name.endswith("manifest.json"):
            before |= {a.sha256 for a in manifest.archives(manifest.parse(old))[0].values()}
        else:
            before |= {f.sha256 for f in facts.PYPI.validate_json(old).values()}
    return [w for w in candidates if w.sha256 not in before]


def budget(candidates: list[Wanted], max_bytes: int | None) -> list[Wanted]:
    """The candidates, in order, up to a total download size (an artifact of unknown size counts as zero)."""
    if max_bytes is None:
        return candidates
    totals = itertools.accumulate(w.size or 0 for w in candidates)  # never smaller further on: what fits is a prefix
    return [w for w, total in zip(candidates, totals) if total <= max_bytes] or candidates[:1]


def batches(chosen: list[Wanted], max_bytes: int) -> list[list[Wanted]]:
    """The chosen artifacts in order, cut into runs of at most max_bytes (a larger artifact is a batch of its own)."""
    out: list[list[Wanted]] = []
    total = 0
    for w in chosen:
        if not out or total + (w.size or 0) > max_bytes:
            out.append([])
            total = 0
        out[-1].append(w)
        total += w.size or 0
    return out


def build(root: Path, chosen: list[Wanted]) -> tuple[list[str], str]:
    """Build and write the indexes of the chosen artifacts. Returns the sha256 of each index written, and Nix's errors
    for those that did not build. An index is validated before it is written; an invalid one is reported, not written."""
    built, errors = nix.build_indexes([nix.Artifact(w.url, w.sha256) for w in chosen])
    written: list[str] = []
    problems = [errors] if errors else []
    for sha256, text in sorted(built.items()):
        try:
            indexer.parse(text)
        except ValueError as error:  # an indexer bug: this index is not written, the others are
            problems.append(f"index of {sha256} is invalid: {error}")
            continue
        facts.write(facts.index_path(root, sha256), text.encode())
        written.append(sha256)
    return written, "\n".join(problems)
