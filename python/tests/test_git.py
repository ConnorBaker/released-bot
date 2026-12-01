"""Git: a tag's files as a full checkout has them (release_tree, submodules and Git LFS objects included), its
export-subst files, fetching objects, and committing the data branch, whose files are written whole and atomically.

Submodules are checked against git itself: a `git clone --recurse-submodules` of the same upstreams, listed with
`git ls-files --recurse-submodules` and hashed from the files it wrote. LFS is checked against a fake LFS server and
the blob id of the content it serves.
"""

import hashlib
import json
import os
from collections.abc import Iterator
from pathlib import Path

import pytest
import requests
from fakes import Route, Server, Upstream, cuda, manifest, publish, server, sh
from released_bot import config, facts, git, indexer, lfs, observe

ARCHIVAL = "node: $Format:%H$\nref-names: $Format:%D$\n"

POINTER = "version https://git-lfs.github.com/spec/v1\noid sha256:{oid}\nsize {size}\n"
LFS_ATTRIBUTES = b"*.bin filter=lfs diff=lfs merge=lfs -text\n"


def pointer(content: bytes) -> bytes:
    return POINTER.format(oid=hashlib.sha256(content).hexdigest(), size=len(content)).encode()


def make(
    path: Path,
    files: dict[str, bytes],
    links: dict[str, str] | None = None,
    executable: tuple[str, ...] = (),
    symlinks: dict[str, str] | None = None,
) -> tuple[Upstream, str]:
    """An upstream whose main branch is one commit holding these files, symlinks and gitlinks (path -> commit id)."""
    up = Upstream(path)
    for name, data in files.items():
        (up.path / name).parent.mkdir(parents=True, exist_ok=True)
        (up.path / name).write_bytes(data)
        if name in executable:
            (up.path / name).chmod(0o755)
    for name, target in (symlinks or {}).items():
        os.symlink(target, up.path / name)
    up.git("add", "-A")
    for name, oid in (links or {}).items():
        up.git("update-index", "--add", "--cacheinfo", f"160000,{oid},{name}")
    up.git("commit", "-q", "-m", "release")
    return up, up.rev("HEAD")


def url(up: Upstream) -> str:
    return f"file://{up.path}"


def gitmodules(entries: dict[str, str]) -> bytes:
    """A .gitmodules naming each submodule after its path: path -> url."""
    return "".join(f'[submodule "{p}"]\n\tpath = {p}\n\turl = {u}\n' for p, u in entries.items()).encode()


def release_tree(tmp_path: Path, up: Upstream, commit: str) -> dict[bytes, tuple[str, str]]:
    bare = tmp_path / "work.git"
    if not bare.exists():
        git.run(["init", "--quiet", "--bare", str(bare)])
    files, symlinks = git.release_tree(bare, url(up), commit)
    own = git.tree(bare, url(up), commit)
    assert symlinks == {p: oid for p, (mode, oid) in own.items() if mode == "120000"}  # the commit's own only
    return files


def checkout(tmp_path: Path, up: Upstream) -> dict[bytes, tuple[str, str]]:
    """The oracle: what git itself checks out, submodules included, as path -> (mode, blob id). Each id is checked
    against the file git wrote."""
    dest = tmp_path / "checkout"
    sh("git", "-c", "protocol.file.allow=always", "clone", "-q", "--recurse-submodules", url(up), dest)
    listed: dict[bytes, tuple[str, str]] = {}
    for record in sh("git", "-C", dest, "ls-files", "--recurse-submodules", "-s", "-z").split(b"\0"):
        if record:
            meta, path = record.split(b"\t", 1)
            mode, oid, _ = meta.decode().split(" ")
            on_disk = dest / os.fsdecode(path)
            data = os.fsencode(os.readlink(on_disk)) if mode == "120000" else on_disk.read_bytes()
            assert indexer.blob_id(data) == oid, path
            listed[path] = (mode, oid)
    return listed


@pytest.fixture
def submodules(tmp_path: Path) -> tuple[Upstream, str, Upstream, str, Upstream, str]:
    """deep <- lib (nested, relative ../deep) <- parent (third/lib relative ../lib, abs absolute file://.../deep)."""
    deep, deep_commit = make(tmp_path / "deep", {"d.txt": b"deep\n"})
    lib, lib_commit = make(
        tmp_path / "lib",
        {
            "include/lib.h": b"#define LIB 1\n",
            "run.sh": b"#!/bin/sh\n",
            ".gitmodules": gitmodules({"vendor": "../deep"}),
        },
        links={"vendor": deep_commit},
        executable=("run.sh",),
        symlinks={"latest.h": "include/lib.h"},
    )
    parent, parent_commit = make(
        tmp_path / "parent",
        {"src/main.c": b"int main;\n", ".gitmodules": gitmodules({"third/lib": "../lib", "abs": url(deep)})},
        links={"third/lib": lib_commit, "abs": deep_commit},
    )
    return parent, parent_commit, lib, lib_commit, deep, deep_commit


def test_submodules_are_their_commits_files_as_a_recursive_checkout_has_them(
    tmp_path: Path, submodules: tuple[Upstream, str, Upstream, str, Upstream, str]
) -> None:
    parent, commit, *_ = submodules
    found = release_tree(tmp_path, parent, commit)
    assert found == checkout(tmp_path, parent)
    assert {b"third/lib/vendor/d.txt", b"abs/d.txt", b"third/lib/run.sh", b"third/lib/latest.h"} <= found.keys()
    assert found[b"third/lib/run.sh"][0] == "100755" and found[b"third/lib/latest.h"][0] == "120000"
    assert not any(mode == "160000" for mode, _ in found.values())
    # the commit's own files are exactly what git.tree lists, which still leaves submodules out
    own = git.tree(tmp_path / "work.git", url(parent), commit)
    assert {p: e for p, e in found.items() if not p.startswith((b"third/", b"abs/"))} == own


def test_symlinks_are_the_commits_own(tmp_path: Path) -> None:
    lib, lib_commit = make(tmp_path / "lib", {"a": b"a\n"}, symlinks={"inner": "a"})
    parent, commit = make(
        tmp_path / "parent",
        {"b": b"b\n", ".gitmodules": gitmodules({"lib": "../lib"})},
        links={"lib": lib_commit},
        symlinks={"outer": "b"},
    )
    bare = tmp_path / "work.git"
    git.run(["init", "--quiet", "--bare", str(bare)])
    files, symlinks = git.release_tree(bare, url(parent), commit)
    assert symlinks == {b"outer": indexer.blob_id(b"b")}
    assert files[b"lib/inner"] == ("120000", indexer.blob_id(b"a"))
    assert lib.rev("HEAD") == lib_commit


def test_commits_fetched_together_are_not_fetched_again(tmp_path: Path) -> None:
    up, first = make(tmp_path / "up", {"a": b"1\n"})
    (up.path / "a").write_bytes(b"2\n")
    up.git("commit", "-q", "-am", "second")
    second = up.rev("HEAD")
    bare = tmp_path / "work.git"
    git.run(["init", "--quiet", "--bare", str(bare)])
    git.fetch(bare, url(up), [first, second, first])
    gone = f"file://{tmp_path}/gone"  # every fetch from here on fails
    git.fetch(bare, gone, [second])
    assert git.release_tree(bare, gone, first) == ({b"a": ("100644", indexer.blob_id(b"1\n"))}, {})
    assert git.tree(bare, gone, second) == {b"a": ("100644", indexer.blob_id(b"2\n"))}
    with pytest.raises(RuntimeError):
        git.fetch(bare, gone, [first, "1" * 40])


def test_a_gitlink_gitmodules_does_not_name_raises(tmp_path: Path) -> None:
    lib, lib_commit = make(tmp_path / "lib", {"a": b"a\n"})
    named, commit = make(
        tmp_path / "named", {".gitmodules": gitmodules({"other": url(lib)})}, links={"vendor": lib_commit}
    )
    with pytest.raises(RuntimeError, match="0 submodules at b'vendor'"):
        release_tree(tmp_path, named, commit)
    bare_parent, commit = make(tmp_path / "none", {"a": b"a\n"}, links={"vendor": lib_commit})
    with pytest.raises(RuntimeError, match="no .gitmodules"):
        release_tree(tmp_path, bare_parent, commit)


def test_a_submodule_commit_its_remote_lacks_raises(tmp_path: Path) -> None:
    lib, _ = make(tmp_path / "lib", {"a": b"a\n"})
    _, elsewhere = make(tmp_path / "elsewhere", {"b": b"b\n"})  # a real commit, but not one lib has
    parent, commit = make(
        tmp_path / "parent", {".gitmodules": gitmodules({"vendor": "../lib"})}, links={"vendor": elsewhere}
    )
    with pytest.raises(RuntimeError, match=f"submodule b'vendor' \\(file://{lib.path} {elsewhere}\\)"):
        release_tree(tmp_path, parent, commit)


@pytest.mark.parametrize("sub_url", ["/somewhere/local.git", "ssh://host/x.git", "--upload-pack=touch /tmp/x"])
def test_a_submodule_url_of_another_scheme_raises(tmp_path: Path, sub_url: str) -> None:
    lib, lib_commit = make(tmp_path / "lib", {"a": b"a\n"})
    parent, commit = make(
        tmp_path / "parent", {".gitmodules": gitmodules({"vendor": sub_url})}, links={"vendor": lib_commit}
    )
    with pytest.raises(RuntimeError, match="not a file URL"):
        release_tree(tmp_path, parent, commit)
    assert lib.rev("HEAD") == lib_commit


@pytest.mark.parametrize(
    ("parent", "sub"),
    [
        ("https://github.com/NVIDIA/TransformerEngine", "../cutlass.git"),
        ("https://github.com/NVIDIA/TransformerEngine.git/", "../cutlass.git/"),
        ("https://github.com/NVIDIA/a", "./sub"),
        ("https://github.com/NVIDIA/a", "./../../other/b"),
        ("https://github.com/NVIDIA/a", "https://example.com/x.git"),
        ("git@github.com:NVIDIA/a.git", "../b.git"),
        ("git@github.com:a.git", "../b.git"),
        ("file:///srv/git/parent", "../lib"),
    ],
)
def test_relative_submodule_urls_resolve_as_git_resolves_them(tmp_path: Path, parent: str, sub: str) -> None:
    """The oracle is `git submodule init`, which writes each submodule's resolved URL to the repository's config."""
    work = Upstream(tmp_path / "w").path
    (work / ".gitmodules").write_text(f'[submodule "x"]\n\tpath = x\n\turl = {sub}\n')
    sh("git", "-C", work, "add", ".gitmodules")
    sh("git", "-C", work, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},x")
    sh("git", "-C", work, "remote", "add", "origin", parent)
    sh("git", "-C", work, "submodule", "--quiet", "init")
    assert git.submodule_url(parent, sub) == sh("git", "-C", work, "config", "submodule.x.url").decode().strip()


# --- Git LFS


@pytest.fixture
def lfs_server(monkeypatch: pytest.MonkeyPatch) -> Iterator[Server]:
    """A fake LFS server; a repository at file://.../<name> has its endpoint at <server>/<name>/info/lfs."""
    with server() as s:

        def endpoint(remote: str) -> str:
            return f"{s.base}/{remote.rsplit('/', 1)[-1]}/info/lfs"

        monkeypatch.setattr(config, "TIMEOUT", 10)
        monkeypatch.setattr(config, "RETRY_DELAY", 0)
        monkeypatch.setattr(lfs, "endpoint", endpoint)
        monkeypatch.setattr(lfs, "_RESOLVED", {})  # a server of another test may have had this one's port
        yield s


def serve_objects(srv: Server, name: str, objects: dict[bytes, bytes]) -> None:
    """The repository `name`'s LFS server: it offers each object (the content a pointer names -> what is served)."""
    answer: dict[str, object] = {
        "transfer": "basic",
        "objects": [
            {
                "oid": hashlib.sha256(named).hexdigest(),
                "size": len(named),
                "actions": {"download": {"href": f"{srv.base}/o/{hashlib.sha256(named).hexdigest()}", "header": {}}},
            }
            for named in objects
        ],
    }
    srv.routes[f"/{name}/info/lfs/objects/batch"] = Route(json.dumps(answer).encode())
    for named, served in objects.items():
        srv.routes[f"/o/{hashlib.sha256(named).hexdigest()}"] = Route(served)


def test_lfs_pointers_get_the_blob_id_of_the_content_they_name(tmp_path: Path, lfs_server: Server) -> None:
    big, small = os.urandom(3 << 20), b"small asset\n"
    files = {
        ".gitattributes": LFS_ATTRIBUTES,
        "assets/big.bin": pointer(big),
        "assets/again.bin": pointer(big),  # the same object twice: downloaded once
        "tool.bin": pointer(small),
        "plain.bin": b"not a pointer, checked out as it is\n",
        "pointer.txt": pointer(small),  # not marked filter=lfs: the pointer is the file
        "nested/.gitattributes": b"*.dat filter=lfs\n",
        "nested/x.dat": pointer(small),
    }
    up, commit = make(tmp_path / "repo", files, executable=("tool.bin",))
    serve_objects(lfs_server, "repo", {big: big, small: small})
    found = release_tree(tmp_path, up, commit)
    own = git.tree(tmp_path / "work.git", url(up), commit)
    resolved = {b"assets/big.bin": big, b"assets/again.bin": big, b"tool.bin": small, b"nested/x.dat": small}
    assert found == {p: (e[0], indexer.blob_id(resolved[p])) if p in resolved else e for p, e in own.items()}
    assert found[b"tool.bin"][0] == "100755"  # the pointer's mode
    [(path, body)] = lfs_server.posted
    assert path == "/repo/info/lfs/objects/batch"
    sent = json.loads(body)
    assert sent["operation"] == "download" and sent["transfers"] == ["basic"]
    assert sorted((o["oid"], o["size"]) for o in sent["objects"]) == sorted(
        (hashlib.sha256(c).hexdigest(), len(c)) for c in (big, small)
    )
    assert [r for r in lfs_server.requests if r[0] == "GET"].count(
        ("GET", f"/o/{hashlib.sha256(big).hexdigest()}")
    ) == 1
    (up.path / "other.bin").write_bytes(pointer(big))  # another commit with the same object: not downloaded again
    up.git("add", "other.bin")
    up.git("commit", "-q", "-m", "again")
    assert release_tree(tmp_path, up, up.rev("HEAD"))[b"other.bin"] == ("100644", indexer.blob_id(big))
    assert len(lfs_server.posted) == 1 and sum(1 for method, _ in lfs_server.requests if method == "GET") == 2


@pytest.mark.parametrize("served", [b"wrong content", b"short", b"right content and more"])
def test_an_lfs_object_unlike_its_pointer_raises(tmp_path: Path, lfs_server: Server, served: bytes) -> None:
    """Another content of the same size (wrong sha256), a shorter one, and a longer one."""
    named = b"right content"
    up, commit = make(tmp_path / "repo", {".gitattributes": LFS_ATTRIBUTES, "a.bin": pointer(named)})
    serve_objects(lfs_server, "repo", {named: served})
    with pytest.raises(ValueError, match="LFS object"):
        release_tree(tmp_path, up, commit)


@pytest.mark.parametrize(
    "content",
    [
        POINTER.format(oid="g" * 64, size=3).encode(),
        POINTER.format(oid="a" * 63, size=3).encode(),
        b"version https://git-lfs.github.com/spec/v1\noid sha256:" + b"a" * 64 + b"\n",
        b"version https://git-lfs.github.com/spec/v1\nsize 3\noid sha256:" + b"a" * 64 + b"\n",
        POINTER.format(oid="a" * 64, size=3).encode() + b"extra line\n",
        POINTER.format(oid="a" * 64, size=3).replace("\n", "\r\n").encode(),
        b"version https://git-lfs.github.com/spec/v1\next-0-foo sha256:" + b"b" * 64 + b"\n"
        b"oid sha256:" + b"a" * 64 + b"\nsize 3\n",
    ],
)
def test_a_malformed_lfs_pointer_raises(tmp_path: Path, lfs_server: Server, content: bytes) -> None:
    up, commit = make(tmp_path / "repo", {".gitattributes": LFS_ATTRIBUTES, "a.bin": content})
    with pytest.raises(ValueError, match="b'a.bin'.*(malformed|extensions)"):
        release_tree(tmp_path, up, commit)
    assert lfs_server.posted == []


def test_pointer_without_trailing_newline_and_non_pointers() -> None:
    oid = "a" * 64
    assert lfs.pointer(POINTER.format(oid=oid, size=7).encode().rstrip(b"\n")) == lfs.Pointer(oid, 7)
    assert lfs.pointer(b"") is None
    assert lfs.pointer(b"version 2\n") is None


def test_an_lfs_object_the_server_refuses_raises(tmp_path: Path, lfs_server: Server) -> None:
    named = b"content"
    up, commit = make(tmp_path / "repo", {".gitattributes": LFS_ATTRIBUTES, "a.bin": pointer(named)})
    answer = {
        "objects": [{"oid": hashlib.sha256(named).hexdigest(), "size": 7, "error": {"code": 404, "message": "x"}}]
    }
    lfs_server.routes["/repo/info/lfs/objects/batch"] = Route(json.dumps(answer).encode())
    with pytest.raises(RuntimeError, match="404 x"):
        release_tree(tmp_path, up, commit)
    lfs_server.routes["/repo/info/lfs/objects/batch"] = Route(json.dumps({"objects": []}).encode())
    with pytest.raises(RuntimeError, match="did not answer"):
        release_tree(tmp_path, up, commit)
    del lfs_server.routes["/repo/info/lfs/objects/batch"]
    with pytest.raises(RuntimeError, match="HTTP 404"):
        release_tree(tmp_path, up, commit)


def test_a_truncated_lfs_download_is_retried_then_raises(tmp_path: Path, lfs_server: Server) -> None:
    named = b"content"
    up, commit = make(tmp_path / "repo", {".gitattributes": LFS_ATTRIBUTES, "a.bin": pointer(named)})
    serve_objects(lfs_server, "repo", {named: named})
    lfs_server.routes[f"/o/{hashlib.sha256(named).hexdigest()}"] = Route(b"cont", short=True)
    with pytest.raises(requests.exceptions.ChunkedEncodingError):
        release_tree(tmp_path, up, commit)
    assert sum(1 for method, _ in lfs_server.requests if method == "GET") == 3


def test_lfs_files_in_a_submodule_come_from_its_own_server(tmp_path: Path, lfs_server: Server) -> None:
    named = b"submodule asset\n"
    lib, lib_commit = make(tmp_path / "lib", {".gitattributes": LFS_ATTRIBUTES, "a.bin": pointer(named)})
    parent, commit = make(
        tmp_path / "parent",
        {".gitattributes": LFS_ATTRIBUTES, "own.bin": b"plain\n", ".gitmodules": gitmodules({"lib": "../lib"})},
        links={"lib": lib_commit},
    )
    serve_objects(lfs_server, "lib", {named: named})
    found = release_tree(tmp_path, parent, commit)
    assert found[b"lib/a.bin"] == ("100644", indexer.blob_id(named))
    assert found[b"own.bin"] == ("100644", indexer.blob_id(b"plain\n"))
    assert [p for p, _ in lfs_server.posted] == ["/lib/info/lfs/objects/batch"]
    assert lib.rev("HEAD") == lib_commit


def test_default_lfs_endpoint() -> None:
    assert lfs.endpoint("https://github.com/NVIDIA/warp") == "https://github.com/NVIDIA/warp.git/info/lfs"
    assert lfs.endpoint("https://github.com/NVIDIA/warp.git/") == "https://github.com/NVIDIA/warp.git/info/lfs"


# --- export-subst and fetching


def test_export_subst_files_are_those_git_archive_fills_in(tmp_path: Path) -> None:
    up = Upstream(tmp_path / "up")
    assert git.export_subst(url(up), up.commit_files({"a": "$Format:%H$"})) == {}  # no .gitattributes, none
    commit = up.commit_files(
        {
            ".gitattributes": ".git_archival.txt export-subst\nplain.txt export-subst\n",
            ".git_archival.txt": ARCHIVAL,
            "plain.txt": "no placeholder here\n",  # marked, but git archive changes nothing in it
            "unmarked.txt": "$Format:%H$\n",  # a placeholder, but not marked
            "sub/.gitattributes": "v.txt export-subst\n",
            "sub/v.txt": "describe: $Format:%(describe)$\n",
        }
    )
    assert git.export_subst(url(up), commit) == {
        b".git_archival.txt": ARCHIVAL.encode(),
        b"sub/v.txt": b"describe: $Format:%(describe)$\n",
    }


def test_only_the_repositorys_own_attributes_say_what_is_export_subst(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Not the user's ($XDG_CONFIG_HOME/git/attributes, core.attributesFile's default), not the system's."""
    up = Upstream(tmp_path / "up")
    attributes = {".gitattributes": "unrelated.bin binary\nSTAMP export-subst\n"}
    commit = up.commit_files(attributes | {"VERSION": "$Format:%H$\n", "STAMP": "$Format:%H$\n"})
    xdg = tmp_path / "xdg"
    (xdg / "git").mkdir(parents=True)
    (xdg / "git/attributes").write_text("VERSION export-subst\n")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(xdg))
    assert git.export_subst(url(up), commit) == {b"STAMP": b"$Format:%H$\n"}


def test_an_object_the_fetch_did_not_send_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    up = Upstream(tmp_path / "up")
    oid = up.commit()
    real = git.run

    def no_fetch(args: list[str], stdin: bytes | None = None, env: dict[str, str] | None = None) -> bytes:
        return b"" if "fetch" in args else real(args, stdin, env)

    monkeypatch.setattr(git, "run", no_fetch)
    with pytest.raises(RuntimeError, match="did not send"):
        git.objects(url(up), {oid})


def test_objects_are_never_fetched_lazily() -> None:
    assert git._env()["GIT_NO_LAZY_FETCH"] == "1"  # pyright: ignore[reportPrivateUsage]


# --- The data branch: writes and commits


def test_a_write_replaces_the_file_and_leaves_nothing_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    p = tmp_path / "x"
    p.write_bytes(b"old")
    os.link(p, tmp_path / "alias")
    facts.write(p, b"new")
    assert (tmp_path / "alias").read_bytes() == b"old" and p.read_bytes() == b"new"  # a new file was renamed in
    assert p.stat().st_mode & 0o777 == 0o644

    def refuse(*args: object) -> None:
        raise OSError("boom")

    monkeypatch.setattr(os, "replace", refuse)
    with pytest.raises(OSError):
        facts.write(p, b"newer")
    assert p.read_bytes() == b"new" and sorted(f.name for f in tmp_path.iterdir()) == ["alias", "x"]


def test_json_is_canonical(tmp_path: Path) -> None:
    facts.write_json(tmp_path / "r.json", facts.REFS, {"refs/tags/b": "1" * 40, "refs/heads/a": "2" * 40})
    assert list(json.loads((tmp_path / "r.json").read_text())) == ["refs/heads/a", "refs/tags/b"]


def test_a_commit_names_each_change_and_nothing_else(cdn: Server, root: Path) -> None:
    git.run(["init", "-q", str(root)])
    (root / "unrelated").write_text("a person's edit")
    publish(cdn, "1.0", "2.0")
    observe.observe(root, [cuda()])
    assert git.commit(root, "observe", ["a note"]) == [
        "redist/nvidia/cuda/1.0/manifest.json",
        "redist/nvidia/cuda/2.0/manifest.json",
    ]
    publish(cdn, "2.0")
    del cdn.routes["/cuda/redist/redistrib_1.0.json"]
    cdn.serve("/cuda/redist/redistrib_2.0.json", manifest("2.0", sha="f" * 64))
    observe.observe(root, [cuda()])
    git.commit(root, "observe", [])
    body = git.run(["-C", str(root), "log", "-1", "--format=%b"]).decode()
    assert body.strip().splitlines() == [
        "changed redist/nvidia/cuda/2.0/manifest.json",
        "removed redist/nvidia/cuda/1.0/manifest.json",
    ]
    assert git.run(["-C", str(root), "status", "--porcelain", "unrelated"]).decode().startswith("??")
    assert git.commit(root, "observe", []) == []  # nothing changed: no commit


def test_a_remove_and_a_similar_add_are_two_changes_and_a_staged_file_stays_out(cdn: Server, root: Path) -> None:
    git.run(["init", "-q", str(root)])
    publish(cdn, "1.0")
    observe.observe(root, [cuda()])
    git.commit(root, "observe", [])
    (root / "unrelated").write_text("staged by a person")
    git.run(["-C", str(root), "add", "unrelated"])
    publish(cdn, "1.1")
    del cdn.routes["/cuda/redist/redistrib_1.0.json"]
    cdn.serve("/cuda/redist/redistrib_1.1.json", manifest("1.0"))  # the same bytes under a new version
    observe.observe(root, [cuda()])
    assert sorted(git.commit(root, "observe", [])) == [
        "redist/nvidia/cuda/1.0/manifest.json",
        "redist/nvidia/cuda/1.1/manifest.json",
    ]
    body = git.run(["-C", str(root), "log", "-1", "--format=%b"]).decode().split()
    assert body == ["added", "redist/nvidia/cuda/1.1/manifest.json", "removed", "redist/nvidia/cuda/1.0/manifest.json"]
    assert git.run(["-C", str(root), "diff", "--cached", "--name-only"]).decode().split() == ["unrelated"]


def test_a_commit_leaves_out_what_an_interrupted_write_left(root: Path) -> None:
    git.run(["init", "-q", str(root)])
    facts.write(root / "pypi/p.json", b"{}\n")
    git.commit(root, "first", [])
    (root / "redist/nvidia/cuda/12.0").mkdir(parents=True)
    (root / "redist/nvidia/cuda/12.0/.manifest.json.k3j2l1").write_bytes(b'{"partial')  # mkstemp's name, never renamed
    facts.write(root / "pypi/.p.json.x8a2", b"{")
    assert git.commit(root, "observe", []) == []
    facts.write(root / "pypi/p.json", b'{"a": 1}\n')
    assert git.commit(root, "observe", []) == ["pypi/p.json"]
    assert git.run(["-C", str(root), "ls-files"]).decode().split() == ["pypi/p.json"]


def test_a_commit_works_whichever_data_directories_exist_or_hold_nothing(root: Path) -> None:
    git.run(["init", "-q", str(root)])
    (root / "indexes/ab").mkdir(parents=True)  # an empty directory git knows nothing of
    (root / "github").mkdir()
    assert git.commit(root, "observe", []) == []
    facts.write(root / "pypi/p.json", b"{}\n")
    assert git.commit(root, "observe", []) == ["pypi/p.json"]
    (root / "pypi/p.json").unlink()  # the only file of a data directory removed
    facts.write(facts.index_path(root, "ab" + "0" * 62), b"")
    assert sorted(git.commit(root, "observe", [])) == [f"indexes/ab/ab{'0' * 62}", "pypi/p.json"]
    assert git.run(["-C", str(root), "status", "--porcelain"]) == b""


def test_data_is_committed_whatever_a_global_excludes_file_says(
    tmp_path: Path, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    excludes = tmp_path / "ignore"
    excludes.write_text("redist/\n")
    gitconfig = tmp_path / "gitconfig"
    gitconfig.write_text(f"[core]\n\texcludesFile = {excludes}\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(gitconfig))
    git.run(["init", "-q", str(root)])
    (root / "redist/nvidia/cuda/1.0").mkdir(parents=True)
    (root / "redist/nvidia/cuda/1.0/manifest.json").write_text("{}")
    assert git.commit(root, "observe", []) == ["redist/nvidia/cuda/1.0/manifest.json"]
