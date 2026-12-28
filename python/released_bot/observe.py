"""One observation pass: write what upstream says now into the data root. The caller commits (cli.py).

What a pass promises, per source:
  git     refs.json is the remote's listing. objects.json has a fact for every object refs.json names, and the narHash
          of every release commit (a tag matching releaseTags) that could be hashed. Opted-in sources record published
          GitHub releases and their uploaded assets independently of the Git refs.
  redist  each version at or above the floor that the CDN lists, and each version already recorded, has its manifest as
          served, if it is a JSON object. A recorded version the CDN no longer lists and no longer serves (404) is
          removed.
  pypi    pypi/<project>.json lists the project's files as PyPI's simple index does, and keeps those it listed before
          (see facts.PypiFile).
  trees   every commit a release may be verified against (verify.release_tags) has its tree recorded, with the
          targets of its own symlinks and the file `declared` or `version` reads: once, at first sight, since tags move and
          repositories go away.

A source that fails changes none of its files and no other source's: every file is computed first and written
atomically, and a failure in one source, of whatever kind, is reported and the pass goes on with the rest. Sources are
observed several at once (JOBS); what each reports is reported in the configured order.
"""

import collections
import os
import re
import tempfile
import time
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path

from . import config, facts, git, github_releases, http, indexer, manifest, nix, sources, transforms, verify
from .facts import CommitFact

_VERSION = re.compile(r"^[0-9]+(\.[0-9]+)*$")
_LISTED = re.compile(r"redistrib_([0-9]+(?:\.[0-9]+)*)\.json")


@dataclass
class Run:
    root: Path
    failures: list[str] = field(default_factory=list[str])
    notes: list[str] = field(default_factory=list[str])
    downloaded: int = 0
    skipped: int = 0
    trees: int = 0
    seen: str = field(default_factory=facts.now)  # when this pass began
    phases: dict[str, float] = field(default_factory=dict[str, float])  # the seconds each part of the pass took
    slowest: tuple[float, str] = (0.0, "")  # the seconds the slowest source (or redist version) took, and which

    def fail(self, what: str, error: BaseException) -> None:
        # One line per failure: a commit body lists one entry per line, and some messages (pydantic's) span several.
        message = " ".join(str(error).split())[:400]
        self.failures.append(f"failed {what}: {type(error).__name__}: {message}")

    def summary(self) -> str:
        return (
            f"observe: {self.downloaded} downloaded, {self.skipped} unchanged (by ETag), {self.trees} tree(s) recorded, "
            f"{len(self.failures)} failed; "
            + ", ".join(f"{phase} {seconds:.1f} s" for phase, seconds in self.phases.items())
            + (f" (the slowest: {self.slowest[1]}, {self.slowest[0]:.1f} s)" if self.slowest[1] else "")
        )

    def add(self, other: Run) -> None:
        self.failures += other.failures
        self.notes += other.notes
        self.downloaded += other.downloaded
        self.skipped += other.skipped
        self.trees += other.trees
        self.slowest = max(self.slowest, other.slowest)


# Sources (and the versions of redist sources) observed at once. Each writes only its own files, into its own Run; what
# a pass spends is waiting on the network (a redist source is a listing, then one HEAD per version), so this many at
# once divides a pass's time by about as much while asking no host for more than this many things at a time.
JOBS = 8


def observe(
    root: Path, configured: list[sources.GitSource | sources.RedistSource | sources.PypiSource], jobs: int = JOBS
) -> Run:
    run = Run(root)

    def one(
        source: sources.GitSource | sources.RedistSource | sources.PypiSource,
    ) -> tuple[Run, list[tuple[str, bool]]]:
        """The source observed, or for a redist source, listed: the versions it has to check."""
        part = Run(root, seen=run.seen)
        versions: list[tuple[str, bool]] = []
        start = time.monotonic()
        try:
            if isinstance(source, sources.GitSource):
                observe_git(part, source)
            elif isinstance(source, sources.RedistSource):
                versions = redist_versions(root, source)
            else:
                observe_pypi(part, source)
        except Exception as error:  # noqa: BLE001  # isolation: every failure is the source's own, reported, and the pass goes on
            part.fail(source.id, error)
        if isinstance(source, sources.GitSource) and source.releaseAssetsSince is not None:
            try:
                github_releases.observe(root / source.id, source, source.releaseAssetsSince)
                part.downloaded += 1
            except Exception as error:  # noqa: BLE001  # release assets and Git refs are independent
                part.fail(f"{source.id} release assets", error)
        part.slowest = (time.monotonic() - start, source.id)
        return part, versions

    def check(source: sources.RedistSource, version: str, listed: bool) -> Run:
        part = Run(root, seen=run.seen)
        start = time.monotonic()
        try:
            _observe_version(part, source, version, listed)
        except Exception as error:  # noqa: BLE001  # isolation: one version's failure is its own
            part.fail(f"{source.id}/{version}", error)
        part.slowest = (time.monotonic() - start, f"{source.id}/{version}")
        return part

    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        # A redist source's versions go to the same pool as soon as its listing is in, rather than one after another
        # in its own worker: the largest have tens, and would otherwise be most of the pass.
        started = {pool.submit(one, s): i for i, s in enumerate(configured)}
        checks: list[list[Future[Run]]] = [[] for _ in configured]
        for done in as_completed(started):
            if isinstance(source := configured[i := started[done]], sources.RedistSource):
                checks[i] = [pool.submit(check, source, v, listed) for v, listed in done.result()[1]]
        for done, versions in zip(started, checks, strict=True):  # in the configured order, however they finish
            run.add(done.result()[0])
            for version in versions:
                run.add(version.result())
    run.phases["sources"] = time.monotonic() - start
    # After the listings and refs: the commits to record follow from them.
    start = time.monotonic()
    observe_releases(run, configured)
    run.phases["trees"] = time.monotonic() - start
    return run


def observe_releases(run: Run, configured: list[sources.GitSource | sources.RedistSource | sources.PypiSource]) -> None:
    """The trees of every repository PyPI sources are released from (see observe_trees)."""
    repos = {s.id: s for s in configured if isinstance(s, sources.GitSource)}
    by_repo: dict[str, list[list[sources.PypiSource]]] = collections.defaultdict(list)
    for members in sources.releases(configured):
        if members[0].repo in repos:
            by_repo[members[0].repo].append(members)
    for repo, releases in by_repo.items():
        try:
            observe_trees(run, repos[repo], releases)
        except Exception as error:  # noqa: BLE001  # isolation, as above
            run.fail(f"{repo} trees", error)


def observe_git(run: Run, source: sources.GitSource) -> None:
    base = run.root / source.id
    listing, skipped = git.ls_remote(source.url)
    run.notes += [f"{source.id}: ref name is not UTF-8, not recorded: {name}" for name in skipped]
    known: dict[str, CommitFact | facts.TagFact | facts.OtherFact] = facts.read_json(
        base / "objects.json", facts.OBJECTS, {}
    )
    new = git.objects(source.url, set(listing.values()) - known.keys())
    objects = {**known, **new}
    # Release commits get the narHash of their source archive. A tag's commit is its peeled object.
    releases = {
        t: oid
        for t, oid in git.tag_commits(listing).items()
        if source.releaseTags is not None and re.search(source.releaseTags, t)
    }
    for tag, oid in sorted(releases.items()):
        if isinstance(fact := objects[oid], CommitFact) and fact.narHash is None:
            try:
                objects[oid] = fact.model_copy(update=_source_hash(source.url, oid))
            except Exception as error:  # noqa: BLE001  # the hash is retried next pass; the refs are still recorded
                run.fail(f"{source.id} refs/tags/{tag} narHash", error)
    # objects.json first: if the pass stops between the two writes, every object refs.json names still has its fact.
    facts.write_json(base / "objects.json", facts.OBJECTS, objects)
    facts.write_json(base / "refs.json", facts.REFS, listing)


def _source_hash(url: str, commit: str) -> dict[str, object]:
    """A release commit's narHash, and the export-subst files it was taken with put back (see CommitFact)."""
    unpacked = nix.prefetch_unpacked(f"{url}/archive/{commit}.tar.gz")
    put_back: dict[str, str] = {}
    for path, content in git.export_subst(url, commit).items():
        archived = Path(unpacked.storePath) / os.fsdecode(path)
        if archived.is_symlink() or not archived.is_file():
            continue  # export-ignore'd as well: the archive does not hold it
        if b"\0" in content:
            raise ValueError(f"export-subst file {path!r} holds a NUL, which a Nix string cannot")
        put_back[path.decode()] = content.decode()  # a Nix string is text, so this must be UTF-8 (or it raises)
    if not put_back:
        return {"narHash": unpacked.hash}
    return {"narHash": nix.hash_with(unpacked.storePath, put_back), "exportSubst": put_back}


def redist_versions(root: Path, source: sources.RedistSource) -> list[tuple[str, bool]]:
    """Each version to check (_observe_version), in order, and whether the CDN lists it: those it lists at or above
    the floor, and those recorded."""
    base = root / source.id
    page = http.get(f"{config.cdn_base()}/{source.product}/redist/").decode(errors="replace")
    listed = {v for v in _LISTED.findall(page) if sources.version_key(v) >= sources.version_key(source.floor)}
    recorded: set[str] = (
        {d.name for d in base.iterdir() if d.is_dir() and _VERSION.match(d.name)} if base.is_dir() else set()
    )
    return [(v, v in listed) for v in sorted(listed | recorded, key=sources.version_key)]


def _observe_version(run: Run, source: sources.RedistSource, version: str, listed: bool) -> None:
    path = run.root / source.id / version / "manifest.json"
    url = f"{config.cdn_base()}/{source.product}/redist/redistrib_{version}.json"
    head = http.request(url, method="HEAD")
    if head.status == 404:
        if listed:
            raise RuntimeError(f"listed but not served: {url}")
        path.unlink(missing_ok=True)  # neither listed nor served: upstream removed it, and git keeps what it was
        if path.parent.is_dir() and not any(path.parent.iterdir()):
            path.parent.rmdir()
        return
    # The ETag carries the md5 of the body. Compared with the md5 of the bytes on disk, it says whether they differ,
    # with nothing cached: a stale ETag or a racing edge only means a download next time.
    served_md5 = http.etag_md5(head.headers.get("ETag"))
    if served_md5 is not None and path.is_file() and http.md5(path.read_bytes()) == served_md5:
        run.skipped += 1
        return
    body = http.get(url)
    manifest.parse(body)  # a JSON object; its archive entries are checked where they are used (index, check)
    run.downloaded += 1
    facts.write(path, body)


def observe_pypi(run: Run, source: sources.PypiSource) -> None:
    page = http.get(
        f"{config.pypi_base()}/{source.project}/", headers={"Accept": "application/vnd.pypi.simple.v1+json"}
    )
    path = run.root / f"{source.id}.json"
    files = facts.SimpleProject.model_validate_json(page).files_by_name()
    run.downloaded += 1
    facts.write_json(path, facts.PYPI, facts.listing(facts.read_json(path, facts.PYPI, {}), files, run.seen))


def observe_trees(run: Run, repo: sources.GitSource, releases: list[list[sources.PypiSource]]) -> None:
    """Record the tree of each commit these releases may be verified against that has none yet, with the blobs verify
    reads: the commit's own symlinks' targets, and the file a release's `declared` or `version` names. The blobs are
    written first: a tree on disk means its record is whole. A commit that fails is reported, and tried again next
    pass. A tree recorded before its release named a file is given that file's blob: a blob id names its content, so
    it is the content the tree had, however late it is fetched."""
    wanted = {c for members in releases for c in verify.release_tags(run.root, members).values()}
    todo = sorted(c for c in wanted if not facts.tree_path(run.root, repo.id, c).is_file())
    named = {f.file.encode() for m in releases for f in (m[0].declared, m[0].version) if f is not None}
    for members in releases:
        for source in members:
            named.update(transforms.inputs(source.transforms))
    if any(source.known_behavior == "warp-commit-stamp" for members in releases for source in members):
        named.add(verify.WARP_CONFIG)
    late: dict[str, str] = {}  # blob -> a recorded commit whose tree names it at one of those paths
    for commit in sorted(wanted - set(todo)) if named else []:
        tree = facts.tree_path(run.root, repo.id, commit).read_bytes().decode()  # written whole, so not parsed again
        for path in named:
            if (blob := indexer.blob_at(tree, path)) is not None and not facts.blob_path(
                run.root, repo.id, blob
            ).is_file():
                late.setdefault(blob, commit)
    if not todo and not late:
        return
    with tempfile.TemporaryDirectory() as tmp:
        bare = Path(tmp) / "repo.git"
        git.run(["init", "--quiet", "--bare", str(bare)])
        try:
            git.fetch(bare, repo.url, todo)  # every commit in one fetch, rather than one each
        except RuntimeError:
            pass  # only a shortcut: each commit is then fetched on its own, and a failure there is reported as one
        if late:
            try:
                git.fetch(bare, repo.url, set(late.values()))  # their trees first, as release_tree does
                for oid, content in git.blobs(bare, repo.url, set(late)).items():
                    facts.write(facts.blob_path(run.root, repo.id, oid), content)
            except Exception as error:  # noqa: BLE001  # isolation: the trees still get recorded; tried again next pass
                run.fail(f"{repo.id} blobs of recorded trees", error)
        for commit in todo:
            try:
                files, links = git.release_tree(bare, repo.url, commit)
                read = set(links.values()) | {files[p][1] for p in named if p in files}
                for oid, content in git.blobs(bare, repo.url, read).items():
                    facts.write(facts.blob_path(run.root, repo.id, oid), content)
                entries = [indexer.Entry(mode, oid, path) for path, (mode, oid) in sorted(files.items())]
                facts.write(facts.tree_path(run.root, repo.id, commit), indexer.format_lines(entries).encode())
                run.trees += 1
            except Exception as error:  # noqa: BLE001  # isolation: one commit's failure is its own
                run.fail(f"{repo.id} tree of {commit}", error)
