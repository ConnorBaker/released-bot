"""Apply release checks, narrowly recognized packaging behavior and exact acknowledgments."""

import hashlib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

from . import facts, index, indexer, sources, transforms
from .comparison import WHEEL_METADATA, Tree
from .mapping import LICENSES
from .results import ArtifactResult, VersionResult

LATE = timedelta(days=1)
# Verdicts that need nothing done: the version holds what its tag holds, or it has no source to hold it against.
GOOD = ("pass", "no-repo")
WARP_CONFIG = b"warp/config.py"
_WARP_COMMIT = re.compile(rb"(?m)^(_git_commit_hash: str \| None = )None(?=\r?$)")
_METAPACKAGE_METADATA = {b"METADATA", b"RECORD", b"WHEEL", b"top_level.txt"}


def fails(result: VersionResult) -> bool:
    """Whether a version fails the run: findings no acknowledgment accepts, or an acknowledgment of other findings."""
    return result.stale_acknowledgment is not None or (
        result.verdict not in GOOD and result.acknowledged is None and result.known_behavior is None
    )


def findings(result: VersionResult, listed: list[tuple[str, str]], unindexed: list[str]) -> str:
    """The digest of what a version's verdict rests on: the files PyPI lists for it (name and sha256) and which are
    not indexed yet, the tag and commit compared against, every failure of every artifact, the disagreements and the
    release problems. It changes with any of them: a file uploaded later is another finding, indexed or not."""
    what: dict[str, object] = {
        "listed": sorted(listed),
        "unindexed": sorted(unindexed),
        "verdict": result.verdict,
        "tag": result.tag,
        "commit": result.commit,
        "tried": sorted(result.tried),
        "artifacts": sorted([a.name, a.differs, a.not_in_tag, a.missing] for a in result.artifacts),
        "disagreements": sorted(result.disagreements),
        "problems": sorted(result.problems),
    }
    # A permanent failure is new evidence. A transient worker outcome, in contrast, is run-local.
    permanent = [(g.name, g.detail) for g in result.unindexed if g.state == "unavailable"]
    if permanent:
        what["unavailable"] = sorted(permanent)
    return hashlib.sha256(json.dumps(what, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def release_problems(version: str, names: list[str], files: dict[str, facts.PypiFile]) -> list[str]:
    """What fails the release itself: of the files PyPI lists for the version, and of those it listed before (the
    listing keeps them: see facts.PypiFile)."""
    uploaded = {n: datetime.fromisoformat(files[n].uploaded) for n in names}
    first = min(uploaded.values(), default=None)
    problems: list[str] = []
    for n in names:
        f = files[n]
        if f.yanked:
            problems.append(f"yanked: {n}" + (f" ({f.yanked})" if isinstance(f.yanked, str) else ""))
        if first is not None and (late := uploaded[n] - first) > LATE:
            problems.append(f"uploaded {late.days} day(s) after the version's first file: {n}")
        if n.endswith(".whl") and len(n[:-4].split("-")) == 6:
            problems.append(f"a rebuild (build number {n[:-4].split('-')[2]}): {n}")
        if f.previous:
            problems.append(f"listed before with another sha256: {n}")
    problems += [
        f"no longer listed: {n}" for n in sorted(files) if files[n].removed and index.pypi_version(n) == version
    ]
    return problems


def _version_stamp_matches(artifact: ArtifactResult, files: dict[bytes, indexer.Entry], path: str, oid: str) -> bool:
    entry = files.get(path.encode())
    return (
        artifact.differs == [path]
        and entry is not None
        and entry.mode == indexer.REGULAR
        and oid in (entry.blob, entry.lf)
    )


def known_version_stamp(
    root: Path,
    source: sources.PypiSource,
    result: VersionResult,
    indexed: dict[str, dict[bytes, indexer.Entry]],
    tree: Tree,
    declared: str,
) -> str | None:
    """Recognize only the tagged version mismatch and the exact artifact rewrite, where applicable."""
    if (
        not result.artifacts
        or result.disagreements
        or any(a.not_in_tag or a.missing or a.same == a.licenses for a in result.artifacts)
    ):
        return None
    assert source.repo is not None and source.version is not None
    original = transforms.tagged_blob(root, source.repo, tree.files.get(source.version.file.encode()))
    if original is None:
        return None
    if source.known_behavior == "nemo-relay-patch-version":
        patch_release = re.fullmatch(r"(\d+\.\d+)\.[1-9]\d*", result.version)
        if patch_release and declared == patch_release[1] + ".0" and not any(a.differs for a in result.artifacts):
            return "The tagged Cargo workspace declares the base minor version for this patch release."
    if source.known_behavior == "cuda-tile-version" and declared == "9.9.99" and original.strip() == b"9.9.99":
        oid = indexer.blob_id(result.version.encode())
        if all(
            a.name.endswith(".whl") and _version_stamp_matches(a, indexed[a.name], "cuda/tile/VERSION", oid)
            for a in result.artifacts
        ):
            for a in result.artifacts:
                a.transformed[a.differs[0]] = "substitute-version"
            return "Each wheel replaces the tagged VERSION placeholder with the published version."
    if source.known_behavior == "earth2studio-version" and re.fullmatch(
        re.escape(result.version) + r"(?:a|b|rc)\d+", declared
    ):
        path = source.version.file
        expected = transforms.substitute_version(original, source.version.pattern, declared, result.version)
        if expected is None:
            return None
        oid = indexer.blob_id(expected)
        if all(
            _version_stamp_matches(
                a,
                indexed[a.name],
                f"{a.name.removesuffix('.tar.gz')}/{path}" if a.name.endswith(".tar.gz") else path,
                oid,
            )
            for a in result.artifacts
        ):
            for a in result.artifacts:
                a.transformed[a.differs[0]] = "substitute-version"
            return "Each artifact changes only the tagged prerelease version to the published version."
    return None


def known_behavior(
    root: Path,
    source: sources.PypiSource,
    result: VersionResult,
    indexed: dict[str, dict[bytes, indexer.Entry]],
    tree: Tree,
    commit: str,
) -> str | None:
    if source.known_behavior == "license-only-wheel" and result.verdict == "unverified" and len(indexed) == 1:
        artifact = result.artifacts[0]
        if (
            artifact.name.endswith(".whl")
            and artifact.same == artifact.licenses > 0
            and all(
                entry.mode == indexer.REGULAR
                and (
                    LICENSES.fullmatch(path)
                    or (WHEEL_METADATA.match(path) and path.split(b"/", 1)[1] in _METAPACKAGE_METADATA)
                )
                for path, entry in indexed[artifact.name].items()
            )
        ):
            return "The metapackage wheel contains only packaging metadata and licenses matching the tag."
        return None
    if source.known_behavior != "warp-commit-stamp" or result.verdict != "fail":
        return None
    changed = [a for a in result.artifacts if a.failures()]
    if len(changed) != 1:
        return None
    (wheel,) = changed
    if (
        not wheel.name.endswith("-win_arm64.whl")
        or wheel.differs != ["warp/config.py"]
        or wheel.not_in_tag
        or wheel.missing
        or any(a.same == a.licenses for a in result.artifacts)
        or any(not d.startswith("warp/config.py: ") for d in result.disagreements)
    ):
        return None
    tagged = tree.files.get(WARP_CONFIG)
    stamped = indexed[wheel.name].get(WARP_CONFIG)
    if stamped is None or stamped.mode != indexer.REGULAR:
        return None
    assert source.repo is not None
    original = transforms.tagged_blob(root, source.repo, tagged)
    if original is None:
        return None
    expected = transforms.commit_stamp(original, _WARP_COMMIT, commit)
    if expected is not None and transforms.matches(stamped, expected):
        wheel.transformed["warp/config.py"] = "commit-stamp"
        return "The Windows ARM64 wheel's warp/config.py differs only by the build stamping the tagged commit."
    return None


def missing_inputs(root: Path, source: sources.PypiSource, tree: Tree, artifacts: list[ArtifactResult]) -> list[str]:
    """Name missing evidence when a mismatch needed an exact transformation to be checked."""
    assert source.repo is not None
    paths: set[bytes] = set()
    for rule in source.transforms:
        if isinstance(rule, transforms.VersionHeader):
            if any(rule.output in a.not_in_tag for a in artifacts):
                paths.add(rule.template.encode())
        elif any(f"{a.name.removesuffix('.tar.gz')}/{rule.manifest}" in a.differs for a in artifacts):
            paths.add(rule.manifest.encode())
    if source.known_behavior == "warp-commit-stamp" and any("warp/config.py" in a.differs for a in artifacts):
        paths.add(WARP_CONFIG)
    return [
        f"missing or invalid source blob: {indexer.quote(p)} ({entry.blob})"
        for p in sorted(paths)
        if (entry := tree.files.get(p)) is not None and transforms.tagged_blob(root, source.repo, entry) is None
    ]


def acknowledge(
    results: list[tuple[str, VersionResult]], accepted: dict[tuple[str, str], tuple[str, str]]
) -> list[str]:
    """Marks each result acknowledged.json accepts (reason, findings digest), and each it accepted other findings for
    (or a verdict that needs no acknowledgment); returns the acknowledgments that name no version verified."""
    seen: set[tuple[str, str]] = set()
    for source_id, result in results:
        key = (source_id, result.version)
        if (ack := accepted.get(key)) is None:
            continue
        seen.add(key)
        reason, digest = ack
        if digest == result.findings:
            result.acknowledged = reason
        else:
            result.stale_acknowledgment = reason
    return [f"acknowledged, but no such version: {s} {v}" for s, v in sorted(accepted.keys() - seen)]
