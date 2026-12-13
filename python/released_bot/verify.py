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
(see _compare). Everything else is a failure:
  differs     the artifact has the file, and the tag has it differently
  not in tag  the artifact has the file, and the tag has nothing at its path
  missing     the tag has the file under a directory the artifact maps to, and the artifact lacks it
The artifacts of a version must also agree with each other on every file they share, build outputs included.

Groups. A release split across projects (Transformer Engine's Python layer, its CUDA library and its framework
extensions) is a group: a version is compared against one tree for all of them, and a tag file one project lacks is
missing only if no other project of the group holds it as it is. A project of the group without the version is a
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
import dataclasses
import functools
import hashlib
import itertools
import json
import posixpath
import re
from collections.abc import Collection, Iterator, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path, PurePosixPath

from . import facts, git, index, indexer, sources

# Compiled code (a shared library's suffixes may be words, libaws-c-s3-0.so.0unstable, but not Python's own: x.so.pth
# is a .pth); and the packaging metadata the packaging writes: a wheel's top-level .dist-info (but its licenses, copied
# from the source as they are), an sdist's PKG-INFO and .egg-info. Bytecode is compared: no tag has it, so it fails.
_COMPILED = re.compile(rb"\.(pyd|dll|dylib|a|lib|exe)$|\.so(\.(?!(py|pyi|pth)$)[0-9A-Za-z_]+)*$")
_WHEEL_METADATA = re.compile(rb"^[^/]+\.dist-info/(?!licenses/)")
_SDIST_METADATA = re.compile(rb"^[^/]+/(PKG-INFO$|([^/]+/)?[^/]+\.egg-info/)")
# A wheel's .data/purelib and .data/platlib are installed into site-packages: they are compared as package files.
_INSTALLED = re.compile(rb"^[^/]+\.data/(purelib|platlib)/(.+)$")
_WHEEL_DATA = re.compile(rb"^[^/]+\.data/")
_LICENSES = re.compile(rb"^[^/]+\.dist-info/licenses/(.+)$")
_LICENSE_NAME = re.compile(rb"^(LICEN[CS]E|COPYING|NOTICE|EULA)(\.(txt|md|rst))?$", re.IGNORECASE)
_WINDOWS = re.compile(r"-win[0-9a-z_]*\.whl$")
LATE = timedelta(days=1)
# Verdicts that need nothing done: the version holds what its tag holds, or it has no source to hold it against.
GOOD = ("pass", "no-repo")
WARP_CONFIG = b"warp/config.py"
_WARP_COMMIT = re.compile(rb"(?m)^(_git_commit_hash: str \| None = )None(?=\r?$)")
_METAPACKAGE_METADATA = {b"METADATA", b"RECORD", b"WHEEL", b"top_level.txt"}


def unverifiable(path: bytes, wheel: bool) -> bool:
    return bool(_COMPILED.search(path) or (_WHEEL_METADATA if wheel else _SDIST_METADATA).match(path))


def _patchable(name: str, path: bytes) -> bool:
    """delvewheel patches a Windows wheel's package __init__.py, and nothing else."""
    return _WINDOWS.search(name) is not None and path.rsplit(b"/", 1)[-1] == b"__init__.py"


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

    def failures(self) -> int:
        return len(self.differs) + len(self.not_in_tag) + len(self.missing)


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


def fails(result: VersionResult) -> bool:
    """Whether a version fails the run: findings no acknowledgment accepts, or an acknowledgment of other findings."""
    return result.stale_acknowledgment is not None or (
        result.verdict not in GOOD and result.acknowledged is None and result.known_behavior is None
    )


def findings(result: VersionResult, listed: list[tuple[str, str]], unindexed: list[str]) -> str:
    """The digest of what a version's verdict rests on: the files PyPI lists for it (name and sha256) and which are
    not indexed yet, the tag and commit compared against, every failure of every artifact, the disagreements and the
    release problems. It changes with any of them: a file uploaded later is another finding, indexed or not."""
    what = {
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
    return hashlib.sha256(json.dumps(what, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# Mapping


Rule = tuple[int, bytes]  # drop this many leading components, then prefix this


@dataclass
class Rules:
    by_path: dict[bytes, Rule]  # each artifact path that has a rule
    shown: dict[bytes, Rule]  # for the report: the outermost directory each rule applies to ("" for files at the top)
    by_suffix: dict[bytes, list[bytes]]  # every path of the tree, by each of its suffixes


def _mapped(path: bytes, rule: Rule) -> bytes:
    k, prefix = rule
    return prefix + b"/".join(path.split(b"/")[k:])


def _groups(path: bytes) -> list[bytes]:
    """The directories a path is under, outermost first, each ending in "/"; a file at the top is in the group ""."""
    parts = path.split(b"/")[:-1]
    return [b"/".join(parts[: i + 1]) + b"/" for i in range(len(parts))] or [b""]


def _parent(group: bytes) -> bytes | None:
    return group[: group.rstrip(b"/").rfind(b"/") + 1] if group.count(b"/") > 1 else None


def learn_rules(files: dict[bytes, indexer.Entry], tree: dict[bytes, indexer.Entry]) -> Rules:
    by_suffix: dict[bytes, list[bytes]] = collections.defaultdict(list)
    for t in tree:
        parts = t.split(b"/")
        for i in range(len(parts)):
            by_suffix[b"/".join(parts[i:])].append(t)
    # A license copied in says nothing about where the package's files come from.
    paths = [p for p in files if not _LICENSES.match(p)]
    # A vote weighs as many path components as it matched, so one file matched by its full path outweighs several
    # matched only by their name (__init__.py); and twice that for a candidate with the very same content, so a name
    # two places have (setup.py at the root and in a subproject) goes where the file is.
    below: dict[bytes, collections.Counter[Rule]] = collections.defaultdict(collections.Counter)  # every file under
    direct: dict[bytes, collections.Counter[Rule]] = collections.defaultdict(collections.Counter)  # files right in it
    for path in paths:
        groups, parts = _groups(path), path.split(b"/")
        for k in range(len(parts)):
            suffix = b"/".join(parts[k:])
            if suffix in by_suffix:  # the longest suffix the tree has: the most specific evidence
                candidates = by_suffix[suffix]
                if k > 1 and len(parts) - k <= 2 and parts[-1] in (b"__init__.py", b"__init__.pyi", b"py.typed"):
                    # A package marker under a common directory name cannot establish a relocation on its own.
                    candidates = []
                elif k > 1 and k == len(parts) - 1:
                    # A shared basename alone cannot relocate a nested file to an unrelated directory.
                    matches = [t for t in candidates if _match(files[path], tree[t])]
                    candidates = matches if len(matches) == 1 else []
                for candidate in candidates:
                    weight = (len(parts) - k) * (2 if _match(files[path], tree[candidate]) else 1)
                    rule = (k, candidate[: len(candidate) - len(suffix)])
                    direct[groups[-1]][rule] += weight
                    for group in groups:
                        below[group][rule] += weight
                break

    def order(r: Rule) -> tuple[int, int, bytes]:
        return (r[0], len(r[1]), r[1])  # on a tie: fewest components dropped, then the shortest prefix

    # Top down, each directory's context is the rule most files under it vote for, unless its parent's explains as many.
    # The files right in a directory take the rule most of them vote for; on a tie, the context's, if it is among those.
    context: dict[bytes, Rule | None] = {}
    here: dict[bytes, Rule | None] = {}
    ordered = sorted({g for p in paths for g in _groups(p)}, key=lambda g: (g.count(b"/"), g))
    for group in ordered:
        parent = _parent(group)
        inherited = context.get(parent) if parent is not None else None
        votes, mine = below[group], direct[group]
        own = min(votes, key=lambda r: (-votes[r], *order(r)), default=None)
        better = own is not None and (inherited is None or votes[own] > votes[inherited])
        context[group] = own if better else inherited
        here[group] = min(mine, key=lambda r: (-mine[r], r != context[group], *order(r)), default=context[group])
    by_path = {p: rule for p in paths if (rule := here[_groups(p)[-1]]) is not None}
    # Each rule in use, shown at the outermost directory it covers: up while the parent's context is the same rule and
    # the parent's own files (if any) use it too.
    shown: dict[bytes, Rule] = {}
    for group in ordered:
        rule = here[group]
        if rule is None or not direct[group]:
            continue
        top = group
        while (up := _parent(top)) is not None and context[up] == rule and (not direct[up] or here[up] == rule):
            top = up
        shown.setdefault(top, rule)
    return Rules(by_path, shown, by_suffix)


def _describe(group: bytes, rule: Rule) -> str:
    """Where a directory's files go, for the report."""
    k, prefix = rule
    if k <= group.count(b"/"):  # the directory itself maps somewhere (for the top level, k = 0: the prefix)
        return _mapped(group + b"_", rule)[:-1].decode(errors="replace")
    return f"{prefix.decode(errors='replace')} (in place of its first {k} path components)"


# Comparison


@functools.cache
def _globbed_cached(path: bytes, globs: tuple[str, ...]) -> bool:
    pure = PurePosixPath(path.decode("utf-8", "surrogateescape"))
    return any(pure.full_match(g) for g in globs)


def _globbed(path: bytes, globs: Sequence[str]) -> bool:
    return bool(globs) and _globbed_cached(path, tuple(globs))


def _cargo_rewrite(path: bytes, files: dict[bytes, indexer.Entry], wheel: bool) -> bool:
    """An sdist's Cargo.toml that Cargo's packaging rewrote: its Cargo.toml.orig is compared in its place."""
    return not wheel and path.rsplit(b"/", 1)[-1] == b"Cargo.toml" and path + b".orig" in files


def _compared_as(path: bytes, wheel: bool) -> bytes:
    """The path a file is held against the tag at: a wheel's installed .data file at its installed path; an sdist's
    Cargo.toml.orig as the Cargo.toml it was before packaging."""
    if wheel and (installed := _INSTALLED.match(path)) is not None:
        return installed.group(2)
    if not wheel and path.rsplit(b"/", 1)[-1] == b"Cargo.toml.orig":
        return path.removesuffix(b".orig")
    return path


Candidates = dict[bytes, tuple[bytes, indexer.Entry]]  # by the path a file is compared at: its own path, its entry
Artifacts = dict[str, tuple[dict[bytes, indexer.Entry], Candidates]]  # by name: an artifact's files, its candidates


def _candidates(name: str, files: dict[bytes, indexer.Entry]) -> Candidates:
    """Every file of an artifact that can be held against the tag."""
    wheel = name.endswith(".whl")
    return {
        _compared_as(path, wheel): (path, entry)
        for path, entry in files.items()
        if not unverifiable(path, wheel) and not _cargo_rewrite(path, files, wheel)
    }


def _match(entry: indexer.Entry, theirs: indexer.Entry, patchable: bool = False) -> str | None:
    """How an artifact's file equals the tag's, if it does: as it is, with CRLF made LF, or (where delvewheel patches)
    without delvewheel's patch; or, for a tag's followed symlink, as the link itself."""
    if theirs.blob == entry.blob or entry.blob in theirs.alt:
        return "same"
    if theirs.blob == entry.lf:
        return "crlf"
    if patchable and theirs.blob in entry.alt:
        return "delvewheel"
    return None


@dataclass
class _Reach:
    """What of the tag an artifact's comparison reached: the directories its files map into, the files they are held
    against, and of those, the ones it holds as they are."""

    into: set[bytes] = field(default_factory=set[bytes])
    targets: set[bytes] = field(default_factory=set[bytes])
    held: set[bytes] = field(default_factory=set[bytes])


def compare(
    name: str,
    files: dict[bytes, indexer.Entry],
    tree: dict[bytes, indexer.Entry],
    generated: Sequence[str] = (),
    unshipped: Sequence[str] = (),
    optional: Collection[bytes] = (),
) -> ArtifactResult:
    """One artifact against a tree, as the only artifact of its release (see _release)."""
    candidates = _candidates(name, files)
    result, reach = _compare(
        name, files, candidates, tree, learn_rules({at: e for at, (_, e) in candidates.items()}, tree), generated
    )
    _missing(result, tree, reach, unshipped, optional)
    return result


def _unverifiable(name: str, files: dict[bytes, indexer.Entry]) -> list[str]:
    return sorted(indexer.quote(p) for p in files if unverifiable(p, name.endswith(".whl")))


def _license_named(tree: dict[bytes, indexer.Entry]) -> Iterator[bytes]:
    """The tree's files named as a license is, in path order; read only when asked for."""
    yield from sorted(t for t in tree if _LICENSE_NAME.match(t.rsplit(b"/", 1)[-1]))


def _compare(
    name: str,
    files: dict[bytes, indexer.Entry],
    candidates: Candidates,
    tree: dict[bytes, indexer.Entry],
    rules: Rules,
    generated: Sequence[str],
) -> tuple[ArtifactResult, _Reach]:
    """An artifact's files against a tree, and what of the tree that reached; what it lacks is left to _missing."""
    wheel = name.endswith(".whl")
    result, reach = ArtifactResult(name, unverifiable=_unverifiable(name, files)), _Reach()
    result.generated = [indexer.quote(p) for p in files if _cargo_rewrite(p, files, wheel)]  # a build output
    result.path_map = {g.decode(errors="replace"): _describe(g, r) for g, r in sorted(rules.shown.items())}
    licenses: list[tuple[bytes, indexer.Entry, bytes]] = []  # each copied license, with its name relative to the copy
    for at, (path, entry) in sorted(candidates.items()):
        if (license := _LICENSES.match(at)) is not None:
            licenses.append((path, entry, license.group(1)))
            continue
        patchable, rule, parts = _patchable(name, path), rules.by_path.get(at), at.split(b"/")
        mapped = _mapped(at, rule) if rule is not None else b""  # no tree path is empty
        if rule is not None and len(parts) > 1 and not (wheel and _WHEEL_DATA.match(at)):
            reach.into.add(mapped[: mapped.rfind(b"/") + 1])  # a wheel's scripts, headers and data are single files
        if mapped not in tree:
            # Where its directory maps, the tag has nothing. Under another root, the tag may have this very file at
            # the whole path the rule keeps (two components or more): a directory the build lays over another
            # (DALI's include/dali/util/half.hpp over dali/util/). A file merely of the same name elsewhere (a
            # test's) is not.
            kept = b"/".join(parts[rule[0] if rule is not None else 0 :])
            elsewhere = rules.by_suffix.get(kept, []) if b"/" in kept else []
            mapped = next((t for t in elsewhere if _match(entry, tree[t], patchable) is not None), mapped)
            if mapped not in tree and not wheel and len(parts) == 2 and _LICENSE_NAME.match(parts[1]):
                licenses.append((path, entry, parts[1]))  # an sdist's license, copied in by its build (see below)
                continue
        how = None
        if mapped in tree:
            reach.targets.add(mapped)
            how = _match(entry, tree[mapped], patchable)
        if how is not None:
            reach.held.add(mapped)
            result.same += 1  # a wheel's file modes say nothing about the repository's, so the content decides
            result.crlf += how == "crlf"  # the repository's content, with the line endings a Windows checkout writes
            result.delvewheel += how == "delvewheel"
        elif _globbed(path, generated):
            result.generated.append(indexer.quote(path))  # a build output; the tag's file, if any, is its source
        else:
            (result.differs if mapped in tree else result.not_in_tag).append(indexer.quote(path))
    # A license is copied as it is, from wherever packaging is told to take it (license-files may name any path; an
    # sdist of a subproject may copy the root's in). The tag must have it byte for byte: where the artifact maps or
    # above under its own name; else under its name anywhere (cutlass-operators' is python/LICENSE.txt); else in
    # another file named as a license is (packaging may rename it: nvidia-cutlass-dsl's LICENSE is the tag's
    # EULA.txt). Otherwise a file of its name where the artifact maps or above differs, and none is not in the tag.
    above = sorted({b"", *(g for d in reach.into for g in _groups(d))}, key=len, reverse=True)
    for path, entry, rel in licenses:
        named = [a + rel for a in above if a + rel in tree]
        anywhere = itertools.chain(named, rules.by_suffix.get(rel.rsplit(b"/", 1)[-1], []), _license_named(tree))
        if (found := next((t for t in anywhere if _match(entry, tree[t]) is not None), None)) is not None:
            result.same += 1
            result.licenses += 1
            reach.targets.add(found)
            reach.held.add(found)
        elif named:
            result.differs.append(indexer.quote(path))
            reach.targets.add(named[0])
        else:
            result.not_in_tag.append(indexer.quote(path))
    result.generated.sort()
    return result, reach


def _missing(
    result: ArtifactResult,
    tree: dict[bytes, indexer.Entry],
    reach: _Reach,
    unshipped: Sequence[str],
    excused: Collection[bytes],
) -> None:
    """What the artifact lacks under the directories its files map into (files at the artifact's top level aside: a
    wheel's own top-level files would otherwise make that the whole repository), and of that, what the unshipped globs
    excuse. An excused file (reached only through a symlink, or held as it is by another project of the release) is
    neither."""
    into = tuple(reach.into)
    lacking = sorted(
        t
        for t in tree
        if t.startswith(into) and t not in reach.targets and t not in excused and not _COMPILED.search(t)
    )
    result.missing = [indexer.quote(t) for t in lacking if not _globbed(t, unshipped)]
    result.unshipped = [indexer.quote(t) for t in lacking if _globbed(t, unshipped)]


@dataclass
class Tree:
    files: dict[bytes, indexer.Entry]
    optional: set[bytes]  # reached only through a symlink: a release may hold them, and need not


def tree_of(root: Path, repo: str, commit: str) -> Tree | None:
    """A commit's files as recorded (trees/, see facts), its own symlinks followed: a build may copy what a symlink
    points to (see follow). What is only reachable through one is optional, since builds differ on whether they follow
    links. A link is followed when its target is recorded (blobs/): observe records those of the commit's own links,
    not its submodules'. None when the tree is not recorded."""
    path = facts.tree_path(root, repo, commit)
    if not path.is_file():
        return None
    files = indexer.parse(path.read_bytes().decode())
    targets = {
        p: target.read_bytes()
        for p, e in files.items()
        if e.mode == indexer.SYMLINK and (target := facts.blob_path(root, repo, e.blob)).is_file()
    }
    followed = follow(files, targets)
    return Tree(followed, {p for p in followed if p not in files or p in targets})


def follow(files: dict[bytes, indexer.Entry], links: dict[bytes, bytes]) -> dict[bytes, indexer.Entry]:
    """The tree with each symlink (path -> its target, as committed) replaced by what it points to: a file link by the
    file, keeping the link's own id as an alternative (an sdist may hold the link itself); a directory link by the
    directory's files under the link's path. A link outside the tree, or to nothing, stays as it is."""
    out = dict(files)
    for _ in range(8):  # links to links, to a bounded depth
        changed = False
        for path, target in sorted(links.items()):
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
            outside = target.startswith(b"/") or resolved == b".." or resolved.startswith(b"../")
            if outside or (link := out.get(path)) is None or link.mode != indexer.SYMLINK:
                continue  # outside the tree, or followed already
            if resolved in out and (there := out[resolved]).mode != indexer.SYMLINK:
                out[path] = indexer.Entry(there.mode, there.blob, path, alt=(files[path].blob,))
                changed = True
            elif resolved not in out and (below := {p: e for p, e in out.items() if p.startswith(resolved + b"/")}):
                del out[path]
                for p, e in below.items():
                    out[path + p[len(resolved) :]] = dataclasses.replace(e, path=path + p[len(resolved) :])
                changed = True
        if not changed:
            break
    return out


# The release itself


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


# Versions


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
    if not (content := facts.blob_path(root, repo, entry.blob)).is_file():
        raise LookupError(f"content not recorded: {file.file} of {commit}")
    match = re.search(file.pattern, content.read_bytes().decode(errors="replace"), re.MULTILINE)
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
        except LookupError:
            unread.append(tag)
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


def _agreement(source: sources.PypiSource, artifacts: Artifacts) -> tuple[list[str], int]:
    """Where a version's artifacts disagree, and how many comparable paths two or more of them have. Every compared
    file must agree, build outputs included (but those the source says vary). CRLF line endings, and delvewheel's
    patch where it patches, are not a disagreement."""
    seen: dict[bytes, tuple[str, set[str]]] = {}  # a path's ids in the first artifact that has it
    shared: set[bytes] = set()
    disagreements: list[str] = []
    for name, (_, candidates) in artifacts.items():
        for at, (path, e) in candidates.items():
            if _globbed(path, source.varies):
                continue
            ids = {e.blob, *([e.lf] if e.lf else []), *(e.alt if _patchable(name, path) else ())}
            if at not in seen:
                seen[at] = (name, ids)
                continue
            shared.add(at)
            if not seen[at][1] & ids:
                disagreements.append(f"{indexer.quote(at)}: {seen[at][0]} and {name} differ")
    return disagreements, len(shared)


def _against(
    tree: Tree,
    present: dict[str, sources.PypiSource],
    artifacts: dict[str, Artifacts],
) -> dict[str, list[ArtifactResult]]:
    """Each project's artifacts of a version against one tree. One packaging: each project's rules are learned once,
    from every artifact's files, build outputs included. A release split across projects: what an artifact lacks is
    missing only if no other project holds it as it is, and every member's `unshipped` globs apply to all of them."""
    compared: dict[str, list[tuple[ArtifactResult, _Reach]]] = {}
    for i, source in present.items():
        rules = learn_rules({at: e for _, c in artifacts[i].values() for at, (_, e) in c.items()}, tree.files)
        compared[i] = [_compare(n, f, c, tree.files, rules, source.generated) for n, (f, c) in artifacts[i].items()]
    unshipped = [g for source in present.values() for g in source.unshipped]
    for i, pairs in compared.items():
        covered = {t for j, other in compared.items() if j != i for _, reach in other for t in reach.held}
        for result, reach in pairs:
            _missing(result, tree.files, reach, unshipped, tree.optional | covered)
    return {i: [result for result, _ in pairs] for i, pairs in compared.items()}


def _tagged_blob(root: Path, repo: str, entry: indexer.Entry | None) -> bytes | None:
    if entry is None or entry.mode != indexer.REGULAR:
        return None
    blob = facts.blob_path(root, repo, entry.blob)
    if not blob.is_file():
        return None
    original = blob.read_bytes()
    return original if indexer.blob_id(original) == entry.blob else None


def _version_stamp_matches(artifact: ArtifactResult, files: dict[bytes, indexer.Entry], path: str, oid: str) -> bool:
    entry = files.get(path.encode())
    return (
        artifact.differs == [path]
        and entry is not None
        and entry.mode == indexer.REGULAR
        and oid in (entry.blob, entry.lf)
    )


def _known_version_stamp(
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
    if source.known_behavior == "nemo-relay-patch-version":
        patch_release = re.fullmatch(r"(\d+\.\d+)\.[1-9]\d*", result.version)
        if patch_release and declared == patch_release[1] + ".0" and not any(a.differs for a in result.artifacts):
            return "The tagged Cargo workspace declares the base minor version for this patch release."
    if source.known_behavior == "cuda-tile-version" and declared == "9.9.99":
        oid = indexer.blob_id(result.version.encode())
        if all(
            a.name.endswith(".whl") and _version_stamp_matches(a, indexed[a.name], "cuda/tile/VERSION", oid)
            for a in result.artifacts
        ):
            return "Each wheel replaces the tagged VERSION placeholder with the published version."
    if source.known_behavior == "earth2studio-version" and re.fullmatch(
        re.escape(result.version) + r"(?:a|b|rc)\d+", declared
    ):
        assert source.repo is not None and source.version is not None
        path = source.version.file
        original = _tagged_blob(root, source.repo, tree.files.get(path.encode()))
        if original is None:
            return None
        match = re.search(source.version.pattern.encode(), original, re.MULTILINE)
        if match is None or match[1] != declared.encode():
            return None
        expected = original[: match.start(1)] + result.version.encode() + original[match.end(1) :]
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
            return "Each artifact changes only the tagged prerelease version to the published version."
    return None


def _known_behavior(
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
                    _LICENSES.fullmatch(path)
                    or (_WHEEL_METADATA.match(path) and path.split(b"/", 1)[1] in _METAPACKAGE_METADATA)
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
    original = _tagged_blob(root, source.repo, tagged)
    if original is None:
        return None
    expected, count = _WARP_COMMIT.subn(lambda m: m[1] + b'"' + commit.encode() + b'"', original)
    if count == 1 and indexer.blob_id(expected) in (stamped.blob, stamped.lf):
        return "The Windows ARM64 wheel's warp/config.py differs only by the build stamping the tagged commit."
    return None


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
        artifacts = {i: {n: (f, _candidates(n, f)) for n, f in indexed[i].items()} for i in present}
        if lead.declared is not None:
            choices = tried = declared.get(version, [])
            tag = f"no tag declares {version}"
        else:
            choices, tried = [t for t in lead.tags_for(version) if t in tags][:1], []
            tag = " or ".join(lead.tags_for(version))
        tag, commit = (tag if repo else None), None
        # A tree observe could not record is a problem of the release, not a missing tag.
        unrecorded = [f"tree not recorded: {t}" for t in unread]
        # With nothing to compare against, the artifacts are still compared with each other.
        compared = {
            i: [ArtifactResult(n, unverifiable=_unverifiable(n, f)) for n, f in indexed[i].items()] for i in present
        }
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
            against = _against(tree, present, artifacts)
            attempts.append((sum(a.failures() for arts in against.values() for a in arts), choice, at, against))
            if attempts[-1][0] == 0:
                break
        if attempts:
            _, tag, commit, compared = min(attempts, key=lambda a: a[0])
        for i, source in present.items():
            disagreements, shared = _agreement(source, artifacts[i])
            other_problems = release_problems(version, listed[i], files[i]) + unrecorded
            declared_version, declaration_problems = None, []
            if lead.version is not None and repo is not None and commit is not None and tag is not None:
                declared_version, declaration_problems = _declares(root, repo, tag, commit, version, lead.version)
            missing_members = [f"not released as {o.project}" for o in members if o.id not in present]
            problems = other_problems + declaration_problems + missing_members
            r = VersionResult(version, tag, "", commit, tried, compared[i], disagreements, problems, shared)
            r.verdict = next(
                verdict
                for verdict, holds in (
                    ("no-tag", repo is not None and commit is None and not unrecorded),
                    ("fail", any(a.failures() for a in r.artifacts) or disagreements or problems),
                    ("unindexed", len(indexed[i]) < len(listed[i])),
                    ("unverified", commit is not None and any(a.same == a.licenses for a in r.artifacts)),
                    ("pass", commit is not None),
                    ("no-repo", True),
                )
                if holds
            )
            if r.verdict not in GOOD:
                listed_files = [(n, files[i][n].sha256) for n in listed[i]]
                r.findings = findings(r, listed_files, [n for n in listed[i] if n not in indexed[i]])
                if commit is not None and not (other_problems or missing_members) and len(indexed[i]) == len(listed[i]):
                    selected_tree = trees[commit]
                    assert selected_tree is not None
                    if not declaration_problems:
                        r.known_behavior = _known_behavior(root, source, r, indexed[i], selected_tree, commit)
                    elif declared_version is not None:
                        r.known_behavior = _known_version_stamp(
                            root, source, r, indexed[i], selected_tree, declared_version
                        )
            results.append((i, r))
    return results


def verify(
    root: Path, configured: Sequence[sources.GitSource | sources.RedistSource | sources.PypiSource]
) -> list[tuple[str, VersionResult]]:
    """Every PyPI source's versions, a group's together, from the data root alone: its listings, refs, recorded trees
    and indexes. Nothing is fetched."""
    trees: dict[str | None, dict[str, Tree | None]] = collections.defaultdict(dict)  # by repository, then commit
    found = [r for members in sources.releases(configured) for r in _release(root, members, trees[members[0].repo])]
    order = {s.id: n for n, s in enumerate(configured)}
    return sorted(found, key=lambda r: order[r[0]])  # stable: each source's versions stay in order


def to_json(results: list[tuple[str, VersionResult]]) -> str:
    return json.dumps([{"source": s, **dataclasses.asdict(r)} for s, r in results], indent=2, sort_keys=True) + "\n"


def from_json(text: str) -> list[tuple[str, VersionResult]]:
    """Results to_json wrote (by verdict derivations: nix/verdicts.nix)."""
    out: list[tuple[str, VersionResult]] = []
    for item in json.loads(text):
        source, artifacts = item.pop("source"), [ArtifactResult(**a) for a in item.pop("artifacts")]
        out.append((source, VersionResult(**item, artifacts=artifacts)))
    return out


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
