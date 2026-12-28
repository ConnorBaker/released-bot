"""Provenance: does each published file of a version hold exactly what the version's tag holds?

What is compared. A PyPI source's versions at or above the floor (pre-releases only if asked for) are checked against a
release commit: that of the first of the version's tags that exists (`tag`), or of the tags declaring the version
(`declared`: the version passes if one of them matches, and is reported against the closest). The tag's tree is the one
observe recorded at first sight (trees/, see facts): as a release built from a full checkout would see it, submodules
included and Git LFS objects resolved. Verify reads the data root alone and fetches nothing.

Mapping. Each file of an artifact is mapped to a path in the tree by a rule, learned from the tree: drop the first k path
components, then prefix the rest. Files vote using the longest suffix of their path found in the tree. Short matches
for nested package markers and ambiguous basename matches cannot establish a relocation. A top-level directory takes
the rule most of its files vote for. A directory below it takes its
own when that explains more of its files than its parent's does: a wheel's `cuda/cccl/headers/include/cub/` is the
repository's `cub/cub/`, while the rest of `cuda/` is `python/cuda_cccl/cuda/`.

Comparison. A file matches when its git blob id, or its id with CRLF line endings made LF, equals the tree's at its
mapped path; in a Windows wheel's __init__.py, also with delvewheel's patch taken out (the indexer recognises only
delvewheel's own patch). Where its directory maps, the tag may lack it and have it under another root at the whole path
the rule keeps (a directory the build lays over another). Compiled code and the packaging's own metadata (a wheel's
top-level .dist-info, an sdist's PKG-INFO and .egg-info) cannot be compared with a source tree: they are listed as
unverifiable. Everything else is compared, bytecode included; a wheel's .data/purelib and .data/platlib at the paths
they are installed at. The source's `generated` globs (artifact paths the build produces) and `unshipped` globs (tag
paths a release need not hold) are listed, not compared. An sdist's Cargo.toml that Cargo's packaging rewrote is set
aside, and its Cargo.toml.orig compared in its place. A license is compared in full, from wherever packaging took it
(see comparison.py). Everything else is a failure:
  differs     the artifact has the file, and the tag has it differently
  not in tag  the artifact has the file, and the tag has nothing at its path
  missing     the tag has the file under a directory the artifact maps to, and the artifact lacks it
The artifacts of a version must also agree with each other on every file they share, build outputs included.

Groups. A release split across projects (Transformer Engine's Python layer, its CUDA library and its framework
extensions) is a group: a version is compared against one tree for all of them, and a tag file one project lacks is
missing only if no other project of the group holds it unchanged. A project of the group without the version is a
release problem of the others.

The release itself, with or without a repository, fails on: a yanked file; a file uploaded more than a day after the
version's first; a wheel with a build number (a rebuild uploaded under the same version); a file PyPI listed and no longer
does, or listed with another sha256 (PyPI never reuses a file name: the listing keeps both, see facts.PypiFile); a tree
observe could not record; and, for a source with `version`, a tag whose tree declares another version than its own, or
none (a repository that did not bump it: built from the tag, the release says it is another). A version PyPI no longer
lists at all is still verified, and fails so.

A version's verdict, the first that applies:
  no-tag      PyPI has the version and the repository has none of its tags (its artifacts are still compared with
              each other)
  fail        any failure above
  unindexed   some artifact of the version has no index yet, so it was not checked
  unverified  some artifact had nothing to compare but licenses (all of it binary, metadata or generated)
  pass        every artifact was compared, and everything matches
  no-repo     (no repository configured) the artifacts agree with each other, and the release has no problem

Acknowledgments. acknowledged.json accepts known failures, grouped by reason: each version named with the digest of the
findings accepted (see findings). Only exactly those are accepted: a new file (indexed or not), a tag that moved or
another failure changes the digest, and the version fails again; so does an acknowledgment of a version that passes or
does not exist.
"""

import collections
import re
from collections.abc import Sequence
from pathlib import Path

from . import facts, git, index, indexer, sources, transforms
from .agreement import agreement
from .comparison import (
    Tree,
    against_tree,
    artifact_result,
    candidates_for,
    compare,
    follow,
    reconstruct,
    tree_of,
    unverifiable,
)
from .mapping import learn_rules
from .policy import (
    GOOD,
    WARP_CONFIG,
    acknowledge,
    fails,
    findings,
    known_behavior,
    known_version_stamp,
    missing_inputs,
    release_problems,
)
from .results import (
    ArtifactResult,
    IndexGap,
    VersionResult,
    from_json,
    to_json,
)

# Keep the public Python interface stable while the modules below own the individual stages.
__all__ = [
    "GOOD",
    "WARP_CONFIG",
    "ArtifactResult",
    "IndexGap",
    "Tree",
    "VersionResult",
    "acknowledge",
    "compare",
    "declaration",
    "declared_tags",
    "fails",
    "findings",
    "follow",
    "from_json",
    "learn_rules",
    "release_problems",
    "release_tags",
    "require_observations",
    "to_json",
    "tree_of",
    "unverifiable",
    "verify",
]


def release_tags(root: Path, members: list[sources.PypiSource]) -> dict[str, str]:
    """Tag -> commit, for every tag a release may be read from: each version's tags or, with `declared`, every tag
    matching declared.tags. observe records their trees."""
    lead = members[0]
    if lead.repo is None:
        return {}
    tags = git.tag_commits(facts.read_json(root / lead.repo / "refs.json", facts.REFS, {}))
    if lead.declared is not None:
        return {t: c for t, c in tags.items() if re.search(lead.declared.tags, t)}
    versions = {v for m in members for v in index.pypi_versions(m, _listing(root, m).keys())}
    return {t: tags[t] for v in versions for t in lead.tags_for(v) if t in tags}


def _listing(root: Path, source: sources.PypiSource) -> dict[str, facts.PypiFile]:
    return facts.read_json(root / f"{source.id}.json", facts.PYPI, {})


def declaration(root: Path, repo: str, commit: str, file: sources.VersionFile) -> str | None:
    """The version a commit's tree declares in `file` (the first group of its pattern); None if the tree has no such
    file or it does not match. Raises LookupError if the tree, or the file's content, is not recorded."""
    path = facts.tree_path(root, repo, commit)
    if not path.is_file():
        raise LookupError(f"tree not recorded: {commit}")
    if (entry := indexer.parse(path.read_bytes().decode()).get(file.file.encode())) is None:
        return None
    content = transforms.tagged_blob(root, repo, entry)
    if content is None:
        raise LookupError(f"missing or invalid source blob: {file.file} ({entry.blob}) of {commit}")
    match = re.search(file.pattern, content.decode(errors="replace"), re.MULTILINE)
    return match.group(1) if match else None


def declared_tags(
    root: Path, repo: str, tags: dict[str, str], declared: sources.Declared
) -> tuple[dict[str, list[str]], list[str]]:
    """Version -> the tags (of those matching declared.tags) whose tree's file declares it; and the tags whose tree, or
    whose file's content, is not recorded."""
    found: dict[str, list[str]] = collections.defaultdict(list)
    unread: list[str] = []
    for tag in sorted(t for t in tags if re.search(declared.tags, t)):
        try:
            if (version := declaration(root, repo, tags[tag], declared)) is not None:
                found[version].append(tag)
        except LookupError as error:
            unread.append(f"{tag}: {error}")
    return found, unread


def _declares(
    root: Path, repo: str, tag: str, commit: str, version: str, file: sources.VersionFile
) -> tuple[str | None, list[str]]:
    """The tagged version and any problem with its declaration."""
    try:
        declared = declaration(root, repo, commit, file)
    except LookupError as unrecorded:
        return None, [str(unrecorded)]
    if declared is None:
        return None, [f"{tag} declares no version in {file.file}"]
    return declared, [] if declared == version else [f"{tag} declares {declared} in {file.file}"]


def require_observations(
    root: Path, configured: Sequence[sources.GitSource | sources.RedistSource | sources.PypiSource]
) -> None:
    """Absent listings cannot establish zero releases, or the absence of a tag. Observation itself may still be partial."""
    projects = [m for group in sources.releases(configured) for m in group]
    required = {f"{p.id}.json" for p in projects} | {f"{p.repo}/refs.json" for p in projects if p.repo}
    if missing := sorted(rel for rel in required if not (root / rel).is_file()):
        raise ValueError("missing source observation(s): " + ", ".join(missing))


def _gap(root: Path, name: str, sha: str) -> IndexGap:
    marker = facts.unavailable_path(root, sha)
    if marker.is_file():
        failure = facts.UNAVAILABLE.validate_json(marker.read_bytes())
        return IndexGap(name, sha, "unavailable", f"{failure.observed}: {failure.error}")
    return IndexGap(name, sha, "pending")


def _release(
    root: Path, members: list[sources.PypiSource], trees: dict[str, Tree | None]
) -> list[tuple[str, VersionResult]]:
    """The versions of one project, or of a group's projects (which share their repo and tags), by source id: every
    version PyPI lists or has listed. A group's version is compared against one tree for every project, and a project
    of the group without it is a problem. `trees` (by commit) is shared by the releases of one repository."""
    lead = members[0]  # for the repo and tags, which members share
    repo = lead.repo
    tags = git.tag_commits(facts.read_json(root / repo / "refs.json", facts.REFS, {})) if repo else {}
    files = {m.id: _listing(root, m) for m in members}
    by_version = {m.id: index.pypi_versions(m, files[m.id].keys()) for m in members}
    versions = {v for vs in by_version.values() for v in vs}
    declared, unread = declared_tags(root, repo, tags, lead.declared) if repo and lead.declared else ({}, [])
    results: list[tuple[str, VersionResult]] = []
    for version in sorted(versions, key=lambda v: (index.release_key(v), v)):
        present = {m.id: m for m in members if version in by_version[m.id]}
        listed = {i: [n for n in by_version[i][version] if files[i][n].removed is None] for i in present}
        indexed = {
            i: {
                n: indexer.parse(p.read_bytes().decode())
                for n in listed[i]
                if (p := facts.index_path(root, files[i][n].sha256)).is_file()
            }
            for i in present
        }
        collisions: dict[str, list[str]] = {i: [] for i in present}
        artifacts = {
            i: {n: (f, candidates_for(n, f, collisions[i], source.transforms)) for n, f in indexed[i].items()}
            for i, source in present.items()
        }
        if lead.declared is not None:
            choices = tried = declared.get(version, [])
            tag = f"no tag declares {version}"
        else:
            choices, tried = [t for t in lead.tags_for(version) if t in tags][:1], []
            tag = " or ".join(lead.tags_for(version))
        tag, commit = (tag if repo else None), None
        # A tree observe could not record is a problem of the release, not a missing tag.
        unrecorded = list(unread)
        # The first that matches, or else the closest: its artifacts' failures are the fewest (their disagreements
        # are the same whichever it is).
        attempts: list[tuple[int, str, str, dict[str, list[ArtifactResult]]]] = []
        for choice in choices:
            assert repo is not None  # a source without one has no tags
            if (at := tags[choice]) not in trees:
                trees[at] = tree_of(root, repo, at)
            if (tree := trees[at]) is None:
                unrecorded.append(f"tree not recorded: {choice} ({at})")
                continue
            against = against_tree(tree, present, artifacts)
            for i, source in present.items():
                if source.transforms:
                    reconstruct(root, source, tree, version, indexed[i], against[i])
            attempts.append((sum(a.failures() for arts in against.values() for a in arts), choice, at, against))
            if attempts[-1][0] == 0:
                break
        if attempts:
            _, tag, commit, compared = min(attempts, key=lambda a: a[0])
        else:
            compared = {i: [artifact_result(n, f, no_tree=True) for n, f in indexed[i].items()] for i in present}
        for i, source in present.items():
            disagreements, shared, conflicting_paths = agreement(source, artifacts[i])
            other_problems = release_problems(version, listed[i], files[i]) + unrecorded + collisions[i]
            if commit is not None and (recorded := trees[commit]) is not None:
                other_problems += missing_inputs(root, source, recorded, compared[i])
            declared_version, declaration_problems = None, []
            if lead.version is not None and repo is not None and commit is not None and tag is not None:
                declared_version, declaration_problems = _declares(root, repo, tag, commit, version, lead.version)
            missing_members = [f"not released as {o.project}" for o in members if o.id not in present]
            problems = other_problems + declaration_problems + missing_members
            r = VersionResult(version, tag, "", commit, tried, compared[i], disagreements, problems, shared)
            r.conflicting_paths = conflicting_paths
            r.unindexed = [_gap(root, n, files[i][n].sha256) for n in listed[i] if n not in indexed[i]]
            r.verdict = next(
                verdict
                for verdict, holds in (
                    ("no-tag", repo is not None and commit is None and not unrecorded),
                    ("fail", any(a.failures() for a in r.artifacts) or disagreements or problems),
                    ("unindexed", bool(r.unindexed)),
                    ("unverified", commit is not None and any(a.same == a.licenses for a in r.artifacts)),
                    ("pass", commit is not None),
                    ("no-repo", True),
                )
                if holds
            )
            if r.verdict not in GOOD:
                listed_files = [(n, files[i][n].sha256) for n in listed[i]]
                r.findings = findings(r, listed_files, [gap.name for gap in r.unindexed])
                if commit is not None and not (other_problems or missing_members) and len(indexed[i]) == len(listed[i]):
                    selected_tree = trees[commit]
                    assert selected_tree is not None
                    if not declaration_problems:
                        r.known_behavior = known_behavior(root, source, r, indexed[i], selected_tree, commit)
                    elif declared_version is not None:
                        r.known_behavior = known_version_stamp(
                            root, source, r, indexed[i], selected_tree, declared_version
                        )
            results.append((i, r))
    return results


def verify(
    root: Path, configured: Sequence[sources.GitSource | sources.RedistSource | sources.PypiSource]
) -> list[tuple[str, VersionResult]]:
    """Every PyPI source's versions, a group's together, from the data root alone: its listings, refs, recorded trees
    and indexes. Nothing is fetched."""
    require_observations(root, configured)
    trees: dict[str | None, dict[str, Tree | None]] = collections.defaultdict(dict)  # by repository, then commit
    found = [r for members in sources.releases(configured) for r in _release(root, members, trees[members[0].repo])]
    order = {s.id: n for n, s in enumerate(configured)}
    return sorted(found, key=lambda r: order[r[0]])  # stable: each source's versions stay in order
