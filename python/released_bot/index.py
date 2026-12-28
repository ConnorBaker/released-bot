"""Artifact indexes: which artifacts the data names, which have no index yet, and building those.

An artifact is a file with a known sha256: an archive in a redist manifest, a GitHub release archive, or a file PyPI lists
for a version at or above its source's floor. Its index (indexes/<aa>/<sha256>) is keyed by that sha256: an artifact
NVIDIA re-publishes has a new sha256 and needs a new index, and the old one stays, as does the old archive's place in
history. That is what lets a diff name the files a re-publish changed after the old archive is gone.
"""

import re
import time
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import TypeAdapter

from . import config, facts, indexer, manifest, nix, sources


@dataclass(frozen=True)
class Wanted:
    url: str
    sha256: facts.Sha256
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
        if files[n].removed is None  # PyPI no longer serves it
    ]


_ARCHIVE_EXTENSIONS = (".zip", ".whl", ".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz", ".tar.zst")


def _github(root: Path, source: sources.GitSource) -> list[Wanted]:
    path = root / source.id / "releases.json"
    releases: dict[str, facts.GitHubRelease] = facts.read_json(path, facts.GITHUB_RELEASES, {})
    origin = path.relative_to(root).as_posix()
    return [
        Wanted(asset.url, asset.sha256, asset.size, origin, release.tag.removeprefix("v"))
        for release in releases.values()
        for asset in release.assets.values()
        if asset.sha256 is not None and asset.name.lower().endswith(_ARCHIVE_EXTENSIONS)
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
                try:
                    artifacts, bad = _redist(root, source, path)
                except ValueError as error:  # e.g. ambiguous archive positions: preserve the rest of the plan
                    problems.append(f"{path.relative_to(root)}: {error}")
                    continue
                found += artifacts
                problems += bad
        elif isinstance(source, sources.PypiSource):
            found += _pypi(root, source)
        elif source.releaseAssetsSince is not None:
            found += _github(root, source)
    unique = {w.sha256: w for w in found}  # one artifact can appear in several versions
    return sorted(unique.values(), key=lambda w: (release_key(w.version), w.origin, w.url), reverse=True), problems


def missing(root: Path, candidates: list[Wanted], retry_unavailable: bool = False) -> list[Wanted]:
    """The candidates with no index yet, but those found unavailable (unless asked to try them again)."""
    return [
        w
        for w in candidates
        if not facts.index_path(root, w.sha256).is_file()
        and (retry_unavailable or not facts.unavailable_path(root, w.sha256).is_file())
    ]


# A fetch that will not succeed if tried again: the CDN says the file is gone or forbidden, or it is not the file its
# sha256 says (curl's and Nix's own messages).
_GONE = re.compile(r"returned error: (403|404|410)\b|hash mismatch in fixed-output derivation")


type Outcome = Literal["indexed", "unavailable", "fetch-failed", "index-failed", "missing", "invalid"]
_OUTCOMES: TypeAdapter[dict[str, Outcome]] = TypeAdapter(dict[facts.Sha256, Outcome])


def read_outcomes(path: Path) -> dict[str, Outcome]:
    return _OUTCOMES.validate_json(path.read_bytes())


def build(
    root: Path,
    chosen: list[Wanted],
    jobs: int = 4,
    progress: Callable[[str], None] = lambda _: None,
    *,
    outcomes: Path | None = None,
) -> tuple[list[str], list[str]]:
    """Build and write the index of each chosen artifact, `jobs` at a time and in the order given, each its own `nix
    build`. Its archive is deleted once its index is built: a nix build keeps every path it realised alive until it
    exits, so one build of many artifacts would hold all their archives at once. An index is validated before it is
    written. Returns the sha256 of each index written, and a problem for each artifact not indexed: one that cannot be
    fetched for good gets an .unavailable fact instead (see facts), and is not tried again unless asked; any other is
    tried again next time. `progress` is told each artifact's size and times as it finishes."""
    derivations = nix.index_derivations([nix.Artifact(w.url, w.sha256) for w in chosen])

    def one(w: Wanted, d: nix.Derivations) -> tuple[Outcome, str | None]:
        start = time.monotonic()
        fetched_at = start
        failure: Outcome = "fetch-failed"
        problem: str | None = "stopped"  # what is reported if the build raises
        try:
            fetched, error = nix.build(d.fetch)
            fetched_at = time.monotonic()
            if fetched is not None:
                failure = "index-failed"
            problem = _indexed(w, d, fetched, error)
            if fetched is None and _GONE.search(error):
                return "unavailable", problem
            return (failure if problem else "indexed"), problem
        except (OSError, RuntimeError, ValueError) as error:
            problem = f"{w.url}: {error}"
            return failure, problem
        finally:
            nix.delete(d.archive)
            size = f"{w.size / 2**20:.0f} MiB" if w.size is not None else "size unknown"
            spent = f"fetched in {fetched_at - start:.0f} s, indexed in {time.monotonic() - fetched_at:.0f} s"
            progress(f"{'not indexed' if problem else 'indexed'} ({size}, {spent}): {w.url}")

    def _indexed(w: Wanted, d: nix.Derivations, fetched: str | None, error: str) -> str | None:
        """The problem, if any, with an artifact whose archive was fetched (or not: then `error` says why)."""
        if fetched is None:
            # Only what was seen of upstream: the rest of Nix's message names this machine and its builders.
            if gone := _GONE.search(error):
                fact = facts.Unavailable(observed=facts.now(), error=gone.group(0))
                marker = facts.unavailable_path(root, w.sha256)
                if not marker.exists():  # the first permanent failure is an immutable observation, even on retry
                    facts.write_json(marker, facts.UNAVAILABLE, fact)
                return f"unavailable: {w.url}: {fact.error}"
            return f"not fetched: {w.url}: {error}"
        out, error = nix.build(d.index)
        if out is None:
            return f"not indexed: {w.url}: {error}"
        text = Path(out).read_bytes().decode()
        try:
            indexer.parse(text)
        except ValueError as invalid:  # an indexer bug: this index is not written, the others are
            return f"index of {w.sha256} is invalid: {invalid}"
        target = facts.index_path(root, w.sha256)
        if target.exists() and target.read_bytes() != text.encode():
            return f"index of {w.sha256} conflicts with the recorded index"
        facts.write(target, text.encode())
        return None

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(one, chosen, derivations))
    states = {w.sha256: state for w, (state, _) in zip(chosen, results, strict=True)}
    if outcomes is not None:
        facts.write_json(outcomes, _OUTCOMES, states)
    return sorted(h for h, state in states.items() if state == "indexed"), [p for _, p in results if p is not None]


def merge(root: Path, built: Path, plan: list[Wanted], *, outcomes: Path | None = None) -> tuple[list[str], list[str]]:
    """Account for each planned SHA exactly once. A receipt alone cannot substitute for an index or marker.

    Keep independently valid files from interrupted builds. Per-worker receipts distinguish actual transient
    failures from absent deliveries. They and the merged outcome map are run artifacts, not historical facts.
    """
    states: dict[str, Outcome] = {w.sha256: "missing" for w in plan}
    if len(states) != len(plan):
        raise ValueError("duplicate SHA-256 in index plan")
    problems: list[str] = []
    claims: dict[str, Outcome] = {}
    for receipt in sorted((built / "outcomes").glob("*.json")):
        try:
            reported = _OUTCOMES.validate_json(receipt.read_bytes())
        except (OSError, ValueError) as error:
            problems.append(f"{receipt.name}: invalid worker outcomes: {error}")
            continue
        for sha, state in reported.items():
            if sha not in states or sha in claims:
                if sha in states:
                    states[sha] = "invalid"
                problems.append(f"{receipt.name}: unexpected or duplicate result for {sha}")
                continue
            claims[sha] = state
    delivered: dict[str, Path] = {}
    for path in sorted((built / "indexes").rglob("*")):
        if path.is_dir():
            continue
        name = path.relative_to(built).as_posix()
        if not (_INDEX.fullmatch(name) or _UNAVAILABLE.fullmatch(name)):
            problems.append(f"{name}: not an index or an .unavailable fact")
            continue
        sha = path.name.removesuffix(".unavailable")
        if sha not in states:
            problems.append(f"{name}: not in plan")
        elif sha in delivered:
            states[sha] = "invalid"
            problems.append(f"{name}: both an index and an unavailable marker")
        else:
            delivered[sha] = path
    for sha, path in delivered.items():
        if states[sha] == "invalid":
            continue
        name = path.relative_to(built)
        target = root / name
        outcome: Outcome = "indexed" if path.name == sha else "unavailable"
        try:
            if claims.get(sha, outcome) != outcome:
                raise ValueError("payload contradicts worker outcome")
            data = path.read_bytes()
            if outcome == "indexed":
                indexer.parse(data.decode())
                if target.exists() and target.read_bytes() != data:
                    raise ValueError("conflicts with the recorded index")
            else:
                facts.UNAVAILABLE.validate_json(data)
            if not target.exists():
                facts.write(target, data)
            states[sha] = outcome
        except (ValueError, OSError) as error:
            states[sha] = "invalid"
            problems.append(f"{name}: {error}")
    for sha, state in states.items():
        if state == "missing" and claims.get(sha) in ("fetch-failed", "index-failed"):
            states[sha] = claims[sha]
        if states[sha] not in ("indexed", "invalid"):
            problems.append(f"{sha}: {states[sha]}")
    if outcomes is not None:
        facts.write_json(outcomes, _OUTCOMES, states)
    return sorted(sha for sha, state in states.items() if state == "indexed"), problems


_INDEX = re.compile(r"^indexes/([0-9a-f]{2})/\1[0-9a-f]{62}$")
_UNAVAILABLE = re.compile(r"^indexes/([0-9a-f]{2})/\1[0-9a-f]{62}\.unavailable$")
