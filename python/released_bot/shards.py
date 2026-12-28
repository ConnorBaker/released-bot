"""Raw verdicts for one or more complete releases (nix/verdicts.nix).

The producer and consumer can see different roots: a link farm containing a release's inputs, and the whole data
checkout. Bind each release's results to the same logical slice in either. These checks detect stale, incomplete or
mixed-up builds; they don't authenticate the builder, which must still be trusted to have run verify.
"""

import functools
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError

from . import facts, index, sources, verify

type Configured = list[sources.GitSource | sources.PypiSource | sources.RedistSource]
type Results = list[tuple[str, verify.VersionResult]]


class _Shard(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    format: Literal["released-bot/verdicts-v2"]
    groups: dict[str, facts.Sha256]
    results: list[dict[str, object]]


# from_json constructs ordinary dataclasses. Check their field types too, including each nested ArtifactResult.
_RESULTS: TypeAdapter[Results] = TypeAdapter(Results, config=ConfigDict(strict=True, revalidate_instances="always"))


def _digest(value: object) -> str:
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


@dataclass
class _Group:
    inputs: str
    expected: set[tuple[str, str]]


def _groups(root: Path, configured: Configured) -> dict[str, _Group]:
    """Match the slice in nix/verdicts.nix. Hash bytes, not link targets; never parse a tree or index on merge."""
    verify.require_observations(root, configured)
    repos = {s.id: s for s in configured if isinstance(s, sources.GitSource)}

    @functools.cache
    def content(path: Path) -> str | None:
        if not path.is_file():
            return None
        with path.open("rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest()

    @functools.cache
    def repository(repo: str) -> str:
        if repo not in repos:
            raise ValueError(f"unknown git source: {repo}")
        refs: dict[str, str] = facts.read_json(root / repo / "refs.json", facts.REFS, {})
        tags = {ref: oid for ref, oid in refs.items() if ref.startswith("refs/tags/")}
        trees = {oid: content(facts.tree_path(root, repo, oid)) for oid in set(tags.values())}
        blobs = {path.name: content(path) for path in (root / repo / "blobs").glob("*")}
        return _digest([repos[repo].model_dump(), tags, trees, blobs])

    groups: dict[str, _Group] = {}
    for members in sources.releases(configured):
        lead = members[0]
        repo = repository(lead.repo) if lead.repo is not None else None
        listings: dict[str, object] = {}
        indexes: dict[str, str | None] = {}
        expected: set[tuple[str, str]] = set()
        for m in members:
            files: dict[str, facts.PypiFile] = facts.read_json(root / f"{m.id}.json", facts.PYPI, {})
            listings[m.id] = facts.PYPI.dump_python(files)
            expected.update((m.id, version) for version in index.pypi_versions(m, files))
            for file in files.values():
                indexes[file.sha256] = content(facts.index_path(root, file.sha256))
                if indexes[file.sha256] is None:
                    indexes[file.sha256 + ".unavailable"] = content(facts.unavailable_path(root, file.sha256))
        inputs = _digest([repo, [m.model_dump() for m in members], listings, indexes])
        groups[lead.group or lead.id] = _Group(inputs, expected)
    return groups


def _bindings(groups: dict[str, _Group], results: Results, rows: list[dict[str, object]]) -> dict[str, str]:
    """Check coverage within this shard, not just across the union of the shards. Row order is immaterial."""
    expected = {key for group in groups.values() for key in group.expected}
    found: dict[tuple[str, str], dict[str, object]] = {}
    for (source, r), row in zip(results, rows, strict=True):
        key = source, r.version
        if key not in expected:
            raise ValueError(f"unexpected result: {source} {r.version}")
        if key in found:
            raise ValueError(f"duplicate result: {source} {r.version}")
        if r.acknowledged is not None or r.stale_acknowledgment is not None:
            raise ValueError(f"raw result already acknowledged: {source} {r.version}")
        if r.verdict not in (*verify.GOOD, "no-tag", "fail", "unindexed", "unverified"):
            raise ValueError(f"invalid verdict: {source} {r.version}: {r.verdict!r}")
        if (r.verdict in verify.GOOD) != (r.findings is None) or (
            r.findings is not None and not re.fullmatch(r"[0-9a-f]{64}", r.findings)
        ):
            raise ValueError(f"invalid findings digest: {source} {r.version}")
        found[key] = row
    if missing := expected - found.keys():
        raise ValueError("missing results: " + ", ".join(f"{s} {v}" for s, v in sorted(missing)))
    return {name: _digest([group.inputs, [found[k] for k in sorted(group.expected)]]) for name, group in groups.items()}


def dump(root: Path, configured: Configured) -> str:
    """Write a --raw envelope, including a binding even for a release with no versions."""
    # Nix slices are immutable; a local checkout can also be updated by an observer while --raw runs.
    before = _groups(root, configured)
    results = verify.verify(root, configured)
    if before != _groups(root, configured):
        raise ValueError("verification inputs changed during analysis")
    rows: list[dict[str, object]] = json.loads(verify.to_json(results))
    bindings = _bindings(before, results, rows)
    return facts.dump({"format": "released-bot/verdicts-v2", "groups": bindings, "results": rows})


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    for name, value in pairs:
        if name in out:
            raise ValueError(f"duplicate JSON key: {name}")
        out[name] = value
    return out


def load(root: Path, configured: Configured, paths: list[Path]) -> Results:
    """Read exactly one current, complete set of raw verdicts, in verify.verify order."""
    groups = _groups(root, configured)
    seen: set[str] = set()
    results: Results = []
    for path in paths:
        try:
            shard = _Shard.model_validate(json.loads(path.read_bytes(), object_pairs_hook=_unique))
            if not shard.groups and (groups or len(paths) != 1):
                raise ValueError("no release groups in shard")
            if unknown := shard.groups.keys() - groups.keys():
                raise ValueError(f"unexpected group: {min(unknown)}")
            if duplicate := shard.groups.keys() & seen:
                raise ValueError(f"duplicate group: {min(duplicate)}")
            seen.update(shard.groups)
            loaded = _RESULTS.validate_python(verify.from_json(json.dumps(shard.results)))
            bindings = _bindings({name: groups[name] for name in shard.groups}, loaded, shard.results)
            for name, binding in bindings.items():
                if binding != shard.groups[name]:
                    raise ValueError(f"stale inputs or altered results for group {name}")
            results.extend(loaded)
        except ValidationError as error:
            raise ValueError(f"{path}: invalid raw verdicts: {'; '.join(sources.problems(error))}") from None
        except (KeyError, OSError, RecursionError, TypeError, ValueError) as error:
            raise ValueError(f"{path}: invalid raw verdicts: {error}") from None
    if missing := groups.keys() - seen:
        raise ValueError("missing groups: " + ", ".join(sorted(missing)))
    order = {s.id: n for n, s in enumerate(configured)}
    return sorted(results, key=lambda r: (order[r[0]], index.release_key(r[1].version), r[1].version))
