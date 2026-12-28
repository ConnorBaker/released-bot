"""Compare artifact members with recorded source trees, including completeness of split releases."""

import dataclasses
import functools
import itertools
import posixpath
import re
from collections.abc import Collection, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from . import facts, indexer, sources, transforms
from .mapping import LICENSES, Rules, describe, learn_rules, mapped_path, match_content, parents
from .results import ArtifactResult

# Compiled code (a shared library's suffixes may be words, libaws-c-s3-0.so.0unstable, but not Python's own: x.so.pth
# is a .pth); and the packaging metadata the packaging writes: a wheel's top-level .dist-info (but its licenses, copied
# from the source as they are), an sdist's PKG-INFO and .egg-info. Bytecode is compared: no tag has it, so it fails.
_COMPILED = re.compile(rb"\.(pyd|dll|dylib|a|lib|exe)$|\.so(\.(?!(py|pyi|pth)$)[0-9A-Za-z_]+)*$")
WHEEL_METADATA = re.compile(rb"^[^/]+\.dist-info/(?!licenses/)")
_SDIST_METADATA = re.compile(rb"^[^/]+/(PKG-INFO$|([^/]+/)?[^/]+\.egg-info/)")
# A wheel's .data/purelib and .data/platlib are installed into site-packages: they are compared as package files.
_INSTALLED = re.compile(rb"^[^/]+\.data/(purelib|platlib)/(.+)$")
_WHEEL_DATA = re.compile(rb"^[^/]+\.data/")


_LICENSE_NAME = re.compile(rb"^(LICEN[CS]E|COPYING|NOTICE|EULA)(\.(txt|md|rst))?$", re.IGNORECASE)
_WINDOWS = re.compile(r"-win[0-9a-z_]*\.whl$")


def unverifiable(path: bytes, wheel: bool) -> bool:
    return bool(_COMPILED.search(path) or (WHEEL_METADATA if wheel else _SDIST_METADATA).match(path))


def patchable(name: str, path: bytes) -> bool:
    """delvewheel patches a Windows wheel's package __init__.py, and nothing else."""
    return _WINDOWS.search(name) is not None and path.rsplit(b"/", 1)[-1] == b"__init__.py"


@functools.cache
def _globbed_cached(path: bytes, globs: tuple[str, ...]) -> bool:
    pure = PurePosixPath(path.decode("utf-8", "surrogateescape"))
    return any(pure.full_match(g) for g in globs)


def globbed(path: bytes, globs: Sequence[str]) -> bool:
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


def candidates_for(
    name: str,
    files: dict[bytes, indexer.Entry],
    problems: list[str] | None = None,
    recipes: Sequence[transforms.Rule] = (),
) -> Candidates:
    """Map to installed paths, but never silently replace a competing file at the same destination."""
    wheel = name.endswith(".whl")
    out: Candidates = {}
    # For explicitly reconstructed manifests, compare the actual file. A second .orig is just another file,
    # not authority to skip checking the shipped manifest.
    exact = {
        f"{name.removesuffix('.tar.gz')}/{rule.manifest}".encode()
        for rule in recipes
        if isinstance(rule, transforms.CargoReadme) and name.endswith(".tar.gz")
    }
    for path, entry in files.items():
        if unverifiable(path, wheel) or (_cargo_rewrite(path, files, wheel) and path not in exact):
            continue
        at = _compared_as(path, wheel)
        if at in exact:
            at = path
        if at in out:
            message = (
                f"{name}: {indexer.quote(out[at][0])} and {indexer.quote(path)} both install at {indexer.quote(at)}"
            )
            if problems is None:
                raise ValueError(message)
            problems.append(message)
            continue
        out[at] = (path, entry)
    return out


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
    candidates = candidates_for(name, files)
    result, reach = _compare(
        name, files, candidates, tree, learn_rules({at: e for at, (_, e) in candidates.items()}, tree), generated
    )
    _missing(result, tree, reach, unshipped, optional)
    return result


def artifact_result(name: str, files: dict[bytes, indexer.Entry], *, no_tree: bool = False) -> ArtifactResult:
    metadata = WHEEL_METADATA if name.endswith(".whl") else _SDIST_METADATA
    excluded = [p for p in files if metadata.match(p) or _COMPILED.search(p)]
    return ArtifactResult(
        name,
        unverifiable=sorted(indexer.quote(p) for p in excluded),
        metadata=sum(bool(metadata.match(p)) for p in excluded),
        without_tree=len(files) - len(excluded) if no_tree else 0,
    )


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
    result, reach = artifact_result(name, files), _Reach()
    result.generated = [indexer.quote(p) for p in files if _cargo_rewrite(p, files, wheel) and candidates[p][0] != p]
    result.path_map = {g.decode(errors="replace"): describe(g, r) for g, r in sorted(rules.shown.items())}
    licenses: list[tuple[bytes, indexer.Entry, bytes]] = []  # each copied license, with its name relative to the copy
    for at, (path, entry) in sorted(candidates.items()):
        if (license := LICENSES.match(at)) is not None:
            licenses.append((path, entry, license.group(1)))
            continue
        can_patch, rule, parts = patchable(name, path), rules.by_path.get(at), at.split(b"/")
        mapped = mapped_path(at, rule) if rule is not None else b""  # no tree path is empty
        if rule is not None and len(parts) > 1 and not (wheel and _WHEEL_DATA.match(at)):
            reach.into.add(mapped[: mapped.rfind(b"/") + 1])  # a wheel's scripts, headers and data are single files
        if mapped not in tree:
            # Where its directory maps, the tag has nothing. Under another root, the tag may have this very file at
            # the whole path the rule keeps (two components or more): a directory the build lays over another
            # (DALI's include/dali/util/half.hpp over dali/util/). A file merely of the same name elsewhere (a
            # test's) is not.
            kept = b"/".join(parts[rule[0] if rule is not None else 0 :])
            elsewhere = rules.by_suffix.get(kept, []) if b"/" in kept else []
            mapped = next((t for t in elsewhere if match_content(entry, tree[t], can_patch) is not None), mapped)
            if mapped not in tree and not wheel and len(parts) == 2 and _LICENSE_NAME.match(parts[1]):
                licenses.append((path, entry, parts[1]))  # an sdist's license, copied in by its build (see below)
                continue
        how = None
        if mapped in tree:
            reach.targets.add(mapped)
            how = match_content(entry, tree[mapped], can_patch)
        direct_license = not wheel and len(parts) == 2 and bool(_LICENSE_NAME.match(parts[1]))
        if how is not None:
            result.licenses += direct_license
            reach.held.add(mapped)
            result.same += 1  # a wheel's file modes say nothing about the repository's, so the content decides
            result.crlf += how == "crlf"  # the repository's content, with the line endings a Windows checkout writes
            result.delvewheel += how == "delvewheel"
        elif direct_license:
            result.license_findings.append(indexer.quote(path))
            result.differs.append(indexer.quote(path))
        elif globbed(path, generated):
            result.generated.append(indexer.quote(path))  # a build output; the tag's file, if any, is its source
        else:
            (result.differs if mapped in tree else result.not_in_tag).append(indexer.quote(path))
    # A license is copied as it is, from wherever packaging is told to take it (license-files may name any path; an
    # sdist of a subproject may copy the root's in). The tag must have it byte for byte: where the artifact maps or
    # above under its own name; else under its name anywhere (cutlass-operators' is python/LICENSE.txt); else in
    # another file named as a license is (packaging may rename it: nvidia-cutlass-dsl's LICENSE is the tag's
    # EULA.txt). Otherwise a file of its name where the artifact maps or above differs, and none is not in the tag.
    above = sorted({b"", *(g for d in reach.into for g in parents(d))}, key=len, reverse=True)
    for path, entry, rel in licenses:
        named = [a + rel for a in above if a + rel in tree]
        anywhere = itertools.chain(named, rules.by_suffix.get(rel.rsplit(b"/", 1)[-1], []), _license_named(tree))
        if (found := next((t for t in anywhere if match_content(entry, tree[t]) is not None), None)) is not None:
            result.same += 1
            result.licenses += 1
            result.crlf += match_content(entry, tree[found]) == "crlf"
            reach.targets.add(found)
            reach.held.add(found)
        else:
            result.license_findings.append(indexer.quote(path))
            if named:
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
    result.missing = [indexer.quote(t) for t in lacking if not globbed(t, unshipped)]
    result.unshipped = [indexer.quote(t) for t in lacking if globbed(t, unshipped)]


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


def against_tree(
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


def reconstruct(
    root: Path,
    source: sources.PypiSource,
    tree: Tree,
    version: str,
    indexed: dict[str, dict[bytes, indexer.Entry]],
    results: list[ArtifactResult],
) -> None:
    """Replace only a proved mismatch. Other files, release problems and cross-wheel checks stay independent."""
    assert source.repo is not None
    for rule in source.transforms:
        if isinstance(rule, transforms.VersionHeader):
            assert source.version is not None
            version_file = transforms.tagged_blob(root, source.repo, tree.files.get(source.version.file.encode()))
            template = transforms.tagged_blob(root, source.repo, tree.files.get(rule.template.encode()))
            if template is None or version_file is None or version_file.strip() != version.encode():
                continue
            header = transforms.version_header(template, version, rule.variable)
            for a in results:
                if (
                    header is not None
                    and a.name.endswith(".whl")
                    and rule.output in a.not_in_tag
                    # Headers in DALI wheels are regular files with the owner-execute bit set.
                    and (output := indexed[a.name].get(rule.output.encode())) is not None
                    and output.mode in (indexer.REGULAR, indexer.EXECUTABLE)
                    and indexer.blob_id(header) == output.blob
                ):
                    a.not_in_tag.remove(rule.output)
                    a.transformed[rule.output] = rule.kind
        else:
            original = transforms.tagged_blob(root, source.repo, tree.files.get(rule.manifest.encode()))
            if original is None or (expected := transforms.cargo_readme(original)) is None:
                continue
            readme = str(PurePosixPath(rule.manifest).with_name("README.md"))
            tagged = tree.files.get(readme.encode())
            if tagged is None or tagged.mode != indexer.REGULAR or tagged.alt:
                continue
            for a in results:
                prefix = a.name.removesuffix(".tar.gz") + "/"
                path = prefix + rule.manifest
                shipped = indexed[a.name].get((prefix + readme).encode())
                if (
                    a.name.endswith(".tar.gz")
                    and path in a.differs
                    and shipped is not None
                    and shipped.mode == indexer.REGULAR
                    and match_content(shipped, tagged)
                    and transforms.matches(indexed[a.name].get(path.encode()), expected)
                ):
                    a.differs.remove(path)
                    a.transformed[path] = rule.kind
