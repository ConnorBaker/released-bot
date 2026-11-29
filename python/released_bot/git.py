"""Git, run as a subprocess: listing a remote, reading facts about its objects, and committing the data branch."""

import hashlib
import os
import re
import subprocess
import tempfile
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path

from . import config, lfs
from .facts import CommitFact, OtherFact, TagFact, git_time

# Attributes come from the repository alone: not the user's (core.attributesFile, $XDG_CONFIG_HOME/git/attributes by
# default, which GIT_CONFIG_GLOBAL does not turn off) and not the system's (GIT_ATTR_NOSYSTEM). They decide which files
# are export-subst or Git LFS, and what `git add` does to data.
_GIT = ["git", "-c", f"core.attributesFile={os.devnull}"]


def _env() -> dict[str, str]:
    """Never prompt for credentials, never read the user's or the system's configuration: a remote is read as anyone
    would. The rest of the environment is the one git runs in, read then, not when this module was imported."""
    return {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_ATTR_NOSYSTEM": "1",
        # A partial clone fetches each object it lacks, one request at a time, when cat-file asks for it. An object the
        # fetch did not send must show as missing instead.
        "GIT_NO_LAZY_FETCH": "1",
    }


def run(args: list[str], stdin: bytes | None = None, env: dict[str, str] | None = None) -> bytes:
    """Run git; its stdout. Raises RuntimeError with git's stderr on failure, and on the timeout."""
    try:
        result = subprocess.run(
            [*_GIT, *args], input=stdin, capture_output=True, env=env or _env(), timeout=config.TIMEOUT, check=False
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"git {args[0]} timed out after {config.TIMEOUT}s") from error
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:3])} failed: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def batch(repo: Path, names: Iterable[str]) -> Iterator[tuple[str, str, bytes]]:
    """`git cat-file --batch` in `repo` over these object names (ids, or `<rev>:<path>`): for each, in order, the name,
    the type of the object it names, and its content. In place of a type, `missing` (or git's other word, such as
    `ambiguous`) says there is no such object, and the content is empty."""
    if not (asked := list(names)):
        return
    out = run(["-C", str(repo), "cat-file", "--batch"], stdin=_lines(asked))
    for name in asked:
        header, _, out = out.partition(b"\n")
        kind, size = (b" " + header).rsplit(b" ", 2)[-2:]  # `<oid> <type> <size>`, or `<name> missing`
        if not size.isdigit():
            yield name, size.decode(), b""
            continue
        yield name, kind.decode(), out[: int(size)]
        out = out[int(size) + 1 :]


def tag_commits(listing: dict[str, str]) -> dict[str, str]:
    """Each tag of an `ls_remote` listing -> the object it names, peeled (an annotated tag's commit)."""
    return {
        ref.removeprefix("refs/tags/"): listing.get(f"{ref}^{{}}", oid)
        for ref, oid in listing.items()
        if ref.startswith("refs/tags/") and not ref.endswith("^{}")
    }


def ls_remote(url: str) -> tuple[dict[str, str], list[str]]:
    """The remote's branches and tags as `git ls-remote --heads --tags` lists them (ref -> object id, with the peeled
    `<tag>^{}`), and the refs it lists whose names are not UTF-8, which JSON cannot hold and are left out."""
    refs: dict[str, str] = {}
    skipped: list[str] = []
    for line in run(["ls-remote", "--heads", "--tags", url]).splitlines():
        oid, _, raw = line.partition(b"\t")
        try:
            name = raw.decode()
        except UnicodeDecodeError:
            skipped.append(raw.decode(errors="replace"))
            continue
        refs[name] = oid.decode()
    return refs, skipped


_SIGNATURE_TIME = re.compile(rb" ([0-9]+) ([+-][0-9]{4})$")


def _signature_time(line: bytes | None) -> str | None:
    """The time of a `author|committer|tagger Name <email> <seconds> <offset>` line; None for a line without one that
    a Timestamp holds (git stores whatever a commit says: an offset of +9900, or none)."""
    match = _SIGNATURE_TIME.search(line or b"")
    if match is None:
        return None
    try:
        return git_time(match[1].decode(), match[2].decode())
    except ValueError, OverflowError, OSError:  # an offset of 24 hours or more, a year past 9999
        return None


def _parse(kind: str, body: bytes) -> CommitFact | TagFact | OtherFact:
    if kind in ("tree", "blob"):
        return OtherFact(type=kind)  # pyright: ignore[reportArgumentType]  # kind is checked to be one of the two
    headers: dict[bytes, bytes] = {}
    for line in body.split(b"\n\n", 1)[0].split(b"\n"):
        key, _, value = line.partition(b" ")
        headers.setdefault(key, value)  # continuation lines of a signature start with a space and have an empty key
    if kind == "commit":
        return CommitFact(
            type="commit",
            tree=headers[b"tree"].decode(),
            authored=_signature_time(headers.get(b"author")),
            committed=_signature_time(headers.get(b"committer")),
        )
    if kind == "tag":
        return TagFact(
            type="tag",
            object=headers[b"object"].decode(),
            objectType=headers[b"type"].decode(),  # pyright: ignore[reportArgumentType]  # validated by the model
            tagged=_signature_time(headers.get(b"tagger")),
        )
    raise ValueError(f"unknown object type {kind}")


def _fetch(repo: Path) -> list[str]:
    return ["-C", str(repo), "fetch", "--quiet", "--no-tags", "--no-write-fetch-head"]


def _lines(names: list[str]) -> bytes:
    return "".join(f"{n}\n" for n in names).encode()


def objects(url: str, oids: set[str]) -> dict[str, CommitFact | TagFact | OtherFact]:
    """Facts about these objects of a remote, fetched by id: commits and tag objects only, no trees or blobs (a commit
    names its tree, and that id is what is recorded). Fetching by id, not by ref name, means the facts are about exactly
    the objects a listing named, however the refs have moved since. Every id must be fetched, or this raises."""
    if not oids:
        return {}
    wanted = sorted(oids)
    facts: dict[str, CommitFact | TagFact | OtherFact] = {}
    with tempfile.TemporaryDirectory() as tmp:
        bare = Path(tmp) / "objects.git"
        run(["init", "--quiet", "--bare", str(bare)])
        run([*_fetch(bare), "--depth=1", "--filter=tree:0", "--stdin", url], stdin=_lines(wanted))
        for oid, kind, body in batch(bare, wanted):
            if kind == "missing":
                raise RuntimeError(f"{url} did not send object {oid}")
            facts[oid] = _parse(kind, body)
    return facts


def fetch(bare: Path, url: str, commits: Iterable[str]) -> None:
    """Fetch these commits of `url` into `bare` in one request, with their trees but not their blobs or history (depth
    1); a commit whose tree `bare` already has is not asked for. Raises if the remote does not send them all. `tree`
    and `release_tree` then read a commit without a fetch of their own."""
    wanted = sorted(set(commits))
    if not wanted:
        return
    present = {name for name, kind, _ in batch(bare, [f"{c}^{{tree}}" for c in wanted]) if kind == "tree"}
    missing = [c for c in wanted if f"{c}^{{tree}}" not in present]
    if missing:
        run([*_fetch(bare), "--depth=1", "--filter=blob:none", "--stdin", url], stdin=_lines(missing))


def blobs(bare: Path, url: str, oids: set[str]) -> dict[str, bytes]:
    """These blobs' contents, fetched by id in one request unless `bare` has them already (a blob id names its
    content). Every one must arrive, or this raises."""
    found = {oid: body for oid, kind, body in batch(bare, sorted(oids)) if kind == "blob"}
    if missing := sorted(oids - found.keys()):
        run([*_fetch(bare), "--filter=blob:none", "--stdin", url], stdin=_lines(missing))
        for oid, kind, body in batch(bare, missing):
            if kind != "blob":
                raise RuntimeError(f"{url} did not send blob {oid}")
            found[oid] = body
    return found


_SYMLINK = "120000"
_GITLINK = "160000"
_SCHEME = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]*)://")


def _entries(bare: Path, url: str, commit: str) -> tuple[dict[bytes, tuple[str, str]], dict[bytes, str]]:
    """A commit's files, path -> (mode, blob id), and its gitlinks, path -> commit id; fetched into `bare` (see
    `fetch`) without their blobs."""
    fetch(bare, url, [commit])
    files: dict[bytes, tuple[str, str]] = {}
    links: dict[bytes, str] = {}
    for record in run(["-C", str(bare), "ls-tree", "-r", "-z", commit]).split(b"\0"):
        if record:
            meta, path = record.split(b"\t", 1)
            mode, kind, oid = meta.decode().split(" ")
            if kind == "blob":
                files[path] = (mode, oid)
            elif mode == _GITLINK:
                links[path] = oid
            else:
                raise RuntimeError(f"{url} {commit}: unexpected tree entry {mode} {kind} at {path!r}")
    return files, links


def tree(bare: Path, url: str, commit: str) -> dict[bytes, tuple[str, str]]:
    """A commit's files, path -> (mode, blob id), fetched into `bare` without their blobs; submodules are left out."""
    return _entries(bare, url, commit)[0]


def _attributed(
    bare: Path, url: str, commit: str, files: dict[bytes, tuple[str, str]], attribute: str, value: bytes
) -> dict[bytes, bytes]:
    """The commit's regular files (not symlinks) whose `attribute` is `value`, path -> content as committed. The
    attributes are read from the commit's own .gitattributes files, as `git archive` and a checkout read them."""
    attributes = {oid for path, (_, oid) in files.items() if path.rsplit(b"/", 1)[-1] == b".gitattributes"}
    if not attributes:
        return {}
    # check-attr reads .gitattributes blobs that are present and says nothing of absent ones, so all must be here.
    blobs(bare, url, attributes)
    regular = sorted(path for path, (mode, _) in files.items() if mode != _SYMLINK)
    out = run(
        ["-C", str(bare), "check-attr", f"--source={commit}", "-z", "--stdin", attribute],
        stdin=b"".join(p + b"\0" for p in regular),
    ).split(b"\0")
    marked = [out[i] for i in range(0, len(out) - 2, 3) if out[i + 2] == value]
    contents = blobs(bare, url, {files[p][1] for p in marked})
    return {p: contents[files[p][1]] for p in marked}


def export_subst(url: str, commit: str) -> dict[bytes, bytes]:
    """The files of a commit that `git archive` fills in, path -> content as committed: those with the export-subst
    attribute whose content has a `$Format:` placeholder. GitHub's and Gitea's archives are `git archive` output, and
    what such a file becomes can depend on the moment the archive is made: `%D` lists the refs at the commit then, and
    `%(describe)` and abbreviated hashes change as the repository grows."""
    with tempfile.TemporaryDirectory() as tmp:
        bare = Path(tmp) / "attributes.git"
        run(["init", "--quiet", "--bare", str(bare)])
        marked = _attributed(bare, url, commit, tree(bare, url, commit), "export-subst", b"set")
    return {p: content for p, content in marked.items() if b"$Format:" in content}


def submodule_url(parent: str, url: str) -> str:
    """A submodule's URL as git resolves it against its superproject's (`relative_url` in git's submodule code): one
    starting with `./` or `../` is relative to the parent's URL, each `../` dropping one component (up to a `/`, or
    else a `:` of an scp-like address); any other URL is taken as it is."""
    if not url.startswith(("./", "../")):
        return url
    base = parent.rstrip("/")
    colon = False
    while True:
        if url.startswith("../"):
            url = url[3:]
            slash = base.rfind("/")
            if slash >= 0:
                base = base[:slash]
            elif (sep := base.rfind(":")) >= 0:
                base, colon = base[:sep], True
            else:
                raise ValueError(f"cannot resolve a relative submodule URL against {parent}")
        elif url.startswith("./"):
            url = url[2:]
        else:
            break
    return f"{base}{':' if colon else '/'}{url}".removesuffix("/")


def _submodule_urls(
    bare: Path, url: str, commit: str, files: dict[bytes, tuple[str, str]], paths: list[bytes]
) -> dict[bytes, str]:
    """Each gitlink's remote, from the commit's own .gitmodules: the `submodule.<name>.url` of the name whose
    `submodule.<name>.path` is the gitlink's path, as git matches them, resolved against `url`. It must use the
    scheme of `url`, so that a repository's content can only lead to fetches of the kind the operator chose (no local
    paths, no ssh, no options). A gitlink without exactly one such entry raises."""
    where = f"{url} {commit}"
    if b".gitmodules" not in files or files[b".gitmodules"][0] == _SYMLINK:
        raise RuntimeError(f"{where}: submodules at {paths} and no .gitmodules")
    oid = files[b".gitmodules"][1]
    blobs(bare, url, {oid})
    config: dict[bytes, bytes] = {}
    for item in run(["-C", str(bare), "config", f"--blob={oid}", "--null", "--list"]).split(b"\0"):
        if item:
            key, _, value = item.partition(b"\n")
            config[key] = value  # the last value wins, as git's lookups take it
    names: dict[bytes, list[bytes]] = {}
    for key, value in config.items():
        if key.startswith(b"submodule.") and key.endswith(b".path"):
            names.setdefault(value, []).append(key[len(b"submodule.") : -len(b".path")])
    urls: dict[bytes, str] = {}
    for path in paths:
        found = names.get(path, [])
        if len(found) != 1:
            raise RuntimeError(f"{where}: .gitmodules has {len(found)} submodules at {path!r}, not one")
        raw = config.get(b"submodule." + found[0] + b".url")
        if raw is None:
            raise RuntimeError(f"{where}: .gitmodules gives submodule {path!r} no url")
        resolved = submodule_url(url, raw.decode())
        scheme, own = _SCHEME.match(resolved), _SCHEME.match(url)
        if scheme is None or own is None or scheme[1].lower() != own[1].lower():
            raise RuntimeError(f"{where}: submodule {path!r} has url {resolved!r}, not a {own and own[1]} URL")
        urls[path] = resolved
    return urls


def _lfs_files(bare: Path, url: str, commit: str, files: dict[bytes, tuple[str, str]]) -> dict[bytes, tuple[str, str]]:
    """The commit's Git LFS pointers, path -> (the pointer's mode, the blob id of the content it names). A pointer is
    a regular file that the commit's .gitattributes mark `filter=lfs` and whose content is a pointer (see lfs.py)."""
    pointers: dict[bytes, lfs.Pointer] = {}
    for path, content in _attributed(bare, url, commit, files, "filter", b"lfs").items():
        try:
            found = lfs.pointer(content)
        except ValueError as error:
            raise ValueError(f"{url} {commit}: {path!r}: {error}") from error
        if found is not None:
            pointers[path] = found
    if not pointers:
        return {}
    ids = lfs.blob_ids(lfs.endpoint(url), set(pointers.values()))
    return {path: (files[path][0], ids[p]) for path, p in pointers.items()}


def release_tree(bare: Path, url: str, commit: str) -> tuple[dict[bytes, tuple[str, str]], dict[bytes, str]]:
    """A commit's files as a release built from a full checkout of it (submodules and Git LFS included) sees them,
    path -> (mode, blob id); and the commit's own symlinks (not its submodules'), path -> the blob id of the target.
    Starting from the commit's own files (see `tree`):
    - each submodule (a gitlink) is replaced, under its path, by the files of the commit it records, recursively. Its
      remote is the URL the commit's own .gitmodules gives that path (see _submodule_urls). A gitlink .gitmodules
      does not name, and a commit its remote does not send, raise: leaving the submodule out would hide content.
    - each Git LFS pointer keeps its mode and gets the blob id of the object it names, downloaded from the remote's
      LFS server (lfs.endpoint) and checked against the pointer. A submodule's LFS files come from its own server.
    `bare` holds the objects of `url`. Every other remote is fetched into a repository of its own beside `bare` (kept
    with it, so the next commit read finds what this one fetched), so an object one remote sent can never stand in for
    one another does not have. All fetches are by commit id, depth 1, blob-less, and a commit or blob the remote's
    repository already has (see `fetch` and `blobs`) is not fetched again."""
    done: dict[tuple[str, str], dict[bytes, tuple[str, str]]] = {}
    symlinks: dict[bytes, str] = {}

    def repo(remote: str) -> Path:
        if remote == url:
            return bare
        path = bare.with_name(f"{bare.name}.{hashlib.sha256(remote.encode()).hexdigest()[:16]}.git")
        if not path.exists():
            run(["init", "--quiet", "--bare", str(path)])
        return path

    def files_of(remote: str, oid: str) -> dict[bytes, tuple[str, str]]:
        if (remote, oid) in done:
            return done[(remote, oid)]
        where = repo(remote)
        files, links = _entries(where, remote, oid)
        top = (remote, oid) == (url, commit)
        if top:
            symlinks.update({p: blob for p, (mode, blob) in files.items() if mode == _SYMLINK})
        # In one request, the blobs a checkout is read by: the attributes, .gitmodules, and the symlinks followed.
        read = {
            o
            for p, (mode, o) in files.items()
            if p.rsplit(b"/", 1)[-1] == b".gitattributes" or links and p == b".gitmodules" or top and mode == _SYMLINK
        }
        blobs(where, remote, read)
        files.update(_lfs_files(where, remote, oid, files))
        if links:
            urls = _submodule_urls(where, remote, oid, files, sorted(links))
            for path, sub in sorted(links.items()):
                try:
                    inner = files_of(urls[path], sub)
                except RuntimeError as error:
                    raise RuntimeError(f"{remote} {oid}: submodule {path!r} ({urls[path]} {sub}): {error}") from error
                files.update({path + b"/" + p: entry for p, entry in inner.items()})
        done[(remote, oid)] = files
        return files

    return dict(sorted(files_of(url, commit).items())), symlinks


# The data branch's paths. A commit covers these and nothing else, so an unrelated edit is never swept in.
DATA_PATHS = ["github", "redist", "pypi", "indexes"]
# What a pass stopped between facts.write's mkstemp and its rename leaves: `.<name>.<random>`. The layout has no
# dot-files, so none is ever added.
_TEMPORARY = ":(exclude,glob)**/.*"
_STATUS = {"A": "added", "M": "changed", "D": "removed", "T": "changed"}


def commit(root: Path, subject: str, notes: list[str], only: Sequence[str] = DATA_PATHS) -> list[str]:
    """Commit every change under these paths (the data paths), dot-files aside, as one commit whose body names each
    changed file (`added`, `changed` or `removed`), then the notes. Returns the changed paths; empty, and no commit,
    when nothing changed."""
    env = {**_env(), "GIT_CONFIG_GLOBAL": os.environ.get("GIT_CONFIG_GLOBAL", str(Path.home() / ".gitconfig"))}
    paths = [p for p in only if (root / p).exists()]
    if not paths:
        return []
    git = ["-C", str(root)]
    # --force: a user's global excludes cannot hide data from the commit.
    run([*git, "add", "--all", "--force", "--", *paths, _TEMPORARY], env=env)
    listing = run([*git, "diff", "--cached", "--no-renames", "--name-status", "-z", "--", *paths], env=env).split(b"\0")
    changes = [(listing[i].decode(), listing[i + 1].decode(errors="replace")) for i in range(0, len(listing) - 1, 2)]
    if not changes:
        return []
    body = "\n".join(sorted(f"{_STATUS.get(status[0], status)} {path}" for status, path in changes) + notes)
    # Only the data paths that changed: each path a commit names must match a file git knows, and a data directory
    # may hold none (an empty indexes/, say).
    changed = sorted({path.split("/", 1)[0] for _, path in changes})
    run(
        [*git, "commit", "--quiet", "--no-verify", "-F", "-", "--", *changed],
        stdin=f"{subject}\n\n{body}\n".encode(),
        env=env,
    )
    return [path for _, path in changes]
