"""Provenance result records shared by the verifier, policy, reporting and raw verdict bundles."""

import dataclasses
import json
from dataclasses import dataclass, field
from typing import Literal


@dataclass
class ArtifactResult:
    name: str
    same: int = 0
    crlf: int = 0  # of `same`, the files that match only with their CRLF line endings made LF
    delvewheel: int = 0  # of `same`, the files that match only with delvewheel's patch taken out
    licenses: int = 0  # of `same`, licenses: a license alone verifies nothing of what was built
    differs: list[str] = field(default_factory=list[str])
    not_in_tag: list[str] = field(default_factory=list[str])
    missing: list[str] = field(default_factory=list[str])  # paths in the tag
    # Paths in the tag, where `missing` would have them, that the source's `unshipped` globs excuse: not checked.
    unshipped: list[str] = field(default_factory=list[str])
    generated: list[str] = field(default_factory=list[str])
    unverifiable: list[str] = field(default_factory=list[str])
    path_map: dict[str, str] = field(default_factory=dict[str, str])

    # How the files were checked. Verified stamps still appear in differs when a known behavior retains the raw
    # finding. Exclusions and missing source paths aren't comparable files and are reported separately.
    transformed: dict[str, str] = field(default_factory=dict[str, str])
    metadata: int = 0  # subset of unverifiable; the rest are compiled files
    without_tree: int = 0  # comparable files with no source tree to compare them with
    license_findings: list[str] = field(default_factory=list[str])

    def failures(self) -> int:
        return len(self.differs) + len(self.not_in_tag) + len(self.missing)


@dataclass
class IndexGap:
    name: str
    sha256: str
    state: Literal["pending", "unavailable", "fetch-failed", "index-failed", "missing", "invalid"]
    detail: str | None = None


@dataclass
class VersionResult:
    version: str
    tag: str | None  # the tag compared against, or the tags tried
    verdict: str
    commit: str | None = None
    tried: list[str] = field(default_factory=list[str])  # with `declared`: every tag declaring the version
    artifacts: list[ArtifactResult] = field(default_factory=list[ArtifactResult])
    disagreements: list[str] = field(default_factory=list[str])
    problems: list[str] = field(default_factory=list[str])  # of the release itself
    shared: int = 0  # comparable paths at least two artifacts have: they must agree
    findings: str | None = None  # of a verdict other than pass or no-repo: the digest an acknowledgment names
    acknowledged: str | None = None  # the reason, when acknowledged.json accepts exactly these findings
    stale_acknowledgment: str | None = None  # the reason, when it accepted other findings, or a good verdict
    known_behavior: str | None = None
    unindexed: list[IndexGap] = field(default_factory=list[IndexGap])
    conflicting_paths: list[str] = field(default_factory=list[str])  # distinct shared paths, not pair comparisons


def to_json(results: list[tuple[str, VersionResult]]) -> str:
    return json.dumps([{"source": s, **dataclasses.asdict(r)} for s, r in results], indent=2, sort_keys=True) + "\n"


def from_json(text: str) -> list[tuple[str, VersionResult]]:
    """Results to_json wrote (by verdict derivations: nix/verdicts.nix)."""
    out: list[tuple[str, VersionResult]] = []
    for item in json.loads(text):
        source, artifacts = item.pop("source"), [ArtifactResult(**a) for a in item.pop("artifacts")]
        gaps = [IndexGap(**g) for g in item.pop("unindexed", [])]
        out.append((source, VersionResult(**item, artifacts=artifacts, unindexed=gaps)))
    return out
