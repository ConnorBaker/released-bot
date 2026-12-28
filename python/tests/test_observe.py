"""Observation against real sources: git remotes (refs.json is the remote's listing; objects.json has a fact for every
object it names, and a release commit's narHash), the redist CDN and PyPI behind a real HTTP server, and failure
isolation through observe() itself."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import requests
from fakes import LISTING, Route, Server, Upstream, cuda, manifest, path, publish, pypi, sh, sources_json
from released_bot import cli, facts, git, http, index, nix, observe, sources

ARCHIVAL = "node: $Format:%H$\nref-names: $Format:%D$\n"
M = "/cuda/redist/redistrib_1.0.json"


@pytest.fixture
def upstream(tmp_path: Path) -> Upstream:
    return Upstream(tmp_path / "upstream")


@pytest.fixture(autouse=True)
def no_prefetch(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every archive asked for, none fetched."""
    asked: list[str] = []

    def prefetch(url: str) -> nix.Prefetched:
        asked.append(url)
        return nix.Prefetched(hash="sha256-" + "A" * 43 + "=", storePath="/nonexistent")

    monkeypatch.setattr(nix, "prefetch_unpacked", prefetch)
    return asked


def listing(upstream: Upstream) -> dict[str, str]:
    out = sh("git", "ls-remote", "--heads", "--tags", f"file://{upstream.path}").decode()
    return {line.split("\t")[1]: line.split("\t")[0] for line in out.splitlines()}


# Git


def test_refs_json_is_the_listing_and_every_object_has_a_fact(upstream: Upstream, root: Path) -> None:
    first = upstream.commit()
    upstream.tag("light")
    upstream.commit("dev")
    upstream.tag("ann", annotated=True)
    upstream.tag("tag-of-tag", "ann", annotated=True)
    tree = upstream.rev("HEAD^{tree}")
    upstream.git("tag", "to-tree", tree)
    run = observe.observe(root, [upstream.source()])
    assert run.failures == []
    refs = json.loads((root / "github/o/r/refs.json").read_text())
    assert refs == listing(upstream)
    objects = facts.OBJECTS.validate_json((root / "github/o/r/objects.json").read_bytes())
    assert set(refs.values()) <= objects.keys()
    commit = objects[first]
    assert isinstance(commit, facts.CommitFact) and commit.tree == upstream.rev(f"{first}^{{tree}}")
    ann = objects[refs["refs/tags/ann"]]
    assert isinstance(ann, facts.TagFact) and ann.objectType == "commit" and ann.tagged is not None
    tot = objects[refs["refs/tags/tag-of-tag"]]
    assert isinstance(tot, facts.TagFact) and tot.objectType == "tag"
    assert objects[tree] == facts.OtherFact(type="tree")


def test_dates_are_the_commits_own(upstream: Upstream, root: Path) -> None:
    dates = ("GIT_AUTHOR_DATE=2001-02-03T04:05:06+0130", "GIT_COMMITTER_DATE=2002-03-04T05:06:07-0700")
    sh("env", *dates, "git", "-C", upstream.path, "commit", "-q", "--allow-empty", "-m", "dated")
    observe.observe(root, [upstream.source()])
    fact = facts.OBJECTS.validate_json((root / "github/o/r/objects.json").read_bytes())[upstream.rev("HEAD")]
    assert isinstance(fact, facts.CommitFact)
    assert (fact.authored, fact.committed) == ("2001-02-03T04:05:06+01:30", "2002-03-04T05:06:07-07:00")


@pytest.mark.parametrize(
    ("author", "authored"),
    [
        (b"a <a@b> 1700000000 +9900", None),  # an offset of 99 hours, which git stores as it is
        (b"a <a@b> 1700000000", None),  # no offset
        (b"a <a@b>", None),
        (b"a <a@b> 1700000000 +0130", "2023-11-14T23:43:20+01:30"),
    ],
)
def test_a_commit_with_a_time_no_timestamp_holds_is_recorded_without_it(
    upstream: Upstream, root: Path, author: bytes, authored: str | None
) -> None:
    upstream.commit()
    tree = upstream.rev("HEAD^{tree}")
    body = b"tree %s\nauthor %s\ncommitter c <c@d> 1700000000 +0000\n\nodd\n" % (tree.encode(), author)
    hashed = sh("git", "-C", upstream.path, "hash-object", "-t", "commit", "-w", "--literally", "--stdin", stdin=body)
    odd = hashed.decode().strip()
    upstream.git("branch", "imported", odd)
    run = observe.observe(root, [upstream.source()])
    assert run.failures == []
    assert json.loads((root / "github/o/r/refs.json").read_text()) == listing(upstream)
    fact = facts.OBJECTS.validate_json((root / "github/o/r/objects.json").read_bytes())[odd]
    assert fact == facts.CommitFact(type="commit", tree=tree, authored=authored, committed="2023-11-14T22:13:20+00:00")


def test_each_pass_follows_upstream_and_facts_accumulate(upstream: Upstream, root: Path) -> None:
    old = upstream.commit()
    upstream.tag("v1")
    observe.observe(root, [upstream.source()])
    upstream.git("reset", "-q", "--hard", "HEAD")
    upstream.git("commit", "-q", "--amend", "-m", "force-pushed")  # main moves to a new commit
    upstream.git("tag", "-d", "v1")
    observe.observe(root, [upstream.source()])
    refs = json.loads((root / "github/o/r/refs.json").read_text())
    assert refs == listing(upstream) and "refs/tags/v1" not in refs
    objects = facts.OBJECTS.validate_json((root / "github/o/r/objects.json").read_bytes())
    assert old in objects  # a fact once learned is kept: the object it describes does not change


def test_facts_are_about_the_listed_objects_even_if_refs_move(
    upstream: Upstream, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = upstream.commit()
    real = git.ls_remote

    def then_push(url: str) -> tuple[dict[str, str], list[str]]:
        found = real(url)
        upstream.commit()  # main moves on before the objects are fetched
        return found

    monkeypatch.setattr(git, "ls_remote", then_push)
    run = observe.observe(root, [upstream.source()])
    assert run.failures == []
    assert first in facts.OBJECTS.validate_json((root / "github/o/r/objects.json").read_bytes())


def test_an_interrupted_pass_leaves_no_ref_without_a_fact(
    upstream: Upstream, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    upstream.commit()
    observe.observe(root, [upstream.source()])
    upstream.commit()
    real = facts.write_json
    n = 0

    def second_fails(*args: object) -> bool:
        nonlocal n
        n += 1
        if n == 2:
            raise OSError("disk full")
        return real(*args)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]

    monkeypatch.setattr(facts, "write_json", second_fails)
    observe.observe(root, [upstream.source()])
    refs = facts.REFS.validate_json((root / "github/o/r/refs.json").read_bytes())
    objects = facts.OBJECTS.validate_json((root / "github/o/r/objects.json").read_bytes())
    assert set(refs.values()) <= objects.keys()


def test_an_outage_changes_nothing(upstream: Upstream, root: Path) -> None:
    upstream.commit()
    observe.observe(root, [upstream.source()])
    before = {p: p.read_bytes() for p in root.rglob("*.json")}
    gone = upstream.source().model_copy(update={"url": f"file://{upstream.path}-gone"})
    run = observe.observe(root, [gone])
    assert len(run.failures) == 1
    assert {p: p.read_bytes() for p in root.rglob("*.json")} == before


def test_observe_exits_non_zero_when_a_source_fails(tmp_path: Path, root: Path) -> None:
    config = sources_json(tmp_path, {"id": "github/o/gone", "kind": "git", "url": "https://127.0.0.1:9/o/gone"})
    assert cli.main(["--data", str(root), "--sources", str(config), "observe"]) == 1


# A release commit's narHash


def test_release_commits_get_their_nar_hash_and_others_do_not(
    upstream: Upstream, root: Path, no_prefetch: list[str]
) -> None:
    rel = upstream.commit()
    upstream.tag("v1.0", annotated=True)
    upstream.commit()
    upstream.tag("nightly")
    upstream.commit("v2.0")  # a branch named like a release tag
    observe.observe(root, [upstream.source(release_tags=r"^v[0-9]")])
    objects = facts.OBJECTS.validate_json((root / "github/o/r/objects.json").read_bytes())
    assert no_prefetch == [f"file://{upstream.path}/archive/{rel}.tar.gz"]  # the peeled commit, not the tag object
    assert {o for o, f in objects.items() if isinstance(f, facts.CommitFact) and f.narHash} == {rel}
    observe.observe(root, [upstream.source(release_tags=r"^v[0-9]")])
    assert len(no_prefetch) == 1  # known, so not hashed again


@pytest.mark.parametrize("error", [RuntimeError, ValueError])  # the archive unavailable; output nix did not expect
def test_a_failed_nar_hash_still_records_the_refs_and_is_retried(
    upstream: Upstream, root: Path, monkeypatch: pytest.MonkeyPatch, error: type[Exception]
) -> None:
    upstream.commit()
    upstream.tag("v1")

    def broken(url: str) -> str:
        raise error("no hash")

    monkeypatch.setattr(nix, "prefetch_unpacked", broken)
    run = observe.observe(root, [upstream.source(release_tags="^v")])
    assert len(run.failures) == 1 and "narHash" in run.failures[0]
    assert json.loads((root / "github/o/r/refs.json").read_text()) == listing(upstream)


def test_a_release_hash_is_taken_with_export_subst_files_put_back(
    upstream: Upstream, tmp_path: Path, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {".gitattributes": "*.txt export-subst\ngone.txt export-ignore\n", ".git_archival.txt": ARCHIVAL}
    commit = upstream.commit_files(files | {"gone.txt": "$Format:%H$"}, "v1.0")
    archive = tmp_path / "archive"  # what the forge served: the placeholders filled in, gone.txt left out
    archive.mkdir()
    (archive / ".git_archival.txt").write_text(f"node: {commit}\nref-names: HEAD -> main, tag: v1.0\n")
    hashed: list[tuple[str, dict[str, str]]] = []

    def prefetch(url: str) -> nix.Prefetched:
        return nix.Prefetched(hash="sha256-" + "A" * 43 + "=", storePath=str(archive))

    def hash_with(tree: str, files: dict[str, str]) -> str:
        hashed.append((tree, files))
        return "sha256-" + "B" * 43 + "="

    monkeypatch.setattr(nix, "prefetch_unpacked", prefetch)
    monkeypatch.setattr(nix, "hash_with", hash_with)
    observe.observe(root, [upstream.source(release_tags="^v")])
    fact = facts.OBJECTS.validate_json((root / "github/o/r/objects.json").read_bytes())[commit]
    assert isinstance(fact, facts.CommitFact)
    assert hashed == [(str(archive), {".git_archival.txt": ARCHIVAL})]
    assert fact.narHash == "sha256-" + "B" * 43 + "=" and fact.exportSubst == {".git_archival.txt": ARCHIVAL}


@pytest.mark.skipif(shutil.which("nix") is None, reason="needs nix")
def test_hash_with_is_the_hash_of_the_tree_with_the_files_replaced(tmp_path: Path) -> None:
    tree, expected = tmp_path / "tree", tmp_path / "expected"
    for d, content in ((tree, "filled in"), (expected, "as committed")):
        (d / "sub").mkdir(parents=True)
        (d / "sub/f").write_text(content)
        (d / "run").write_text("#!/bin/sh\n")
        (d / "run").chmod(0o755)
        (d / "link").symlink_to("run")
        tree.chmod(0o555)  # a store path is read-only
    want = subprocess.run(
        ["nix", "--extra-experimental-features", "nix-command", "hash", "path", "--algo", "sha256", str(expected)],
        capture_output=True,
        check=True,
    )
    try:
        assert nix.hash_with(str(tree), {"sub/f": "as committed"}) == want.stdout.decode().strip()
    finally:
        tree.chmod(0o755)


# Redist


def test_a_manifest_is_stored_as_served(cdn: Server, root: Path) -> None:
    publish(cdn, "1.0", "2.0")
    run = observe.observe(root, [cuda()])
    assert run.failures == []
    assert path(root, "1.0").read_bytes() == manifest("1.0")  # the bytes, not a re-serialization


def test_the_summary_says_where_the_time_went(cdn: Server, root: Path) -> None:
    publish(cdn, "1.0")
    summary = observe.observe(root, [cuda()]).summary()
    counts, times = summary.split("; ")
    assert counts == "observe: 1 downloaded, 0 unchanged (by ETag), 0 tree(s) recorded, 0 failed"
    assert re.fullmatch(
        r"sources \d+\.\d s, trees \d+\.\d s \(the slowest: redist/nvidia/cuda(/1\.0)?, \d+\.\d s\)", times
    )


def test_below_the_floor_is_not_discovered_but_a_recorded_version_is_kept(cdn: Server, root: Path) -> None:
    publish(cdn, "0.9", "1.0")
    path(root, "0.8").parent.mkdir(parents=True)
    path(root, "0.8").write_bytes(b"{}")  # recorded earlier; the CDN still serves it below
    cdn.serve("/cuda/redist/redistrib_0.8.json", manifest("0.8"))
    observe.observe(root, [cuda(floor="1.0")])
    assert not path(root, "0.9").exists()
    assert path(root, "0.8").read_bytes() == manifest("0.8")


def test_an_unchanged_manifest_is_not_downloaded(cdn: Server, root: Path) -> None:
    publish(cdn, "1.0")
    observe.observe(root, [cuda()])
    cdn.requests.clear()
    run = observe.observe(root, [cuda()])
    assert ("GET", M) not in cdn.requests
    assert run.skipped == 1


def test_a_changed_manifest_is_downloaded_even_under_a_stale_etag(cdn: Server, root: Path) -> None:
    """The skip compares the ETag's md5 with the bytes on disk, so an ETag that disagrees with the body only costs a
    download: the body is what is recorded."""
    publish(cdn, "1.0")
    observe.observe(root, [cuda()])
    cdn.serve(M, manifest("1.0", sha="b" * 64), etag=f'"{"9" * 32}:1"')
    observe.observe(root, [cuda()])
    assert path(root, "1.0").read_bytes() == manifest("1.0", sha="b" * 64)


@pytest.mark.parametrize("form", ['W/"{}:1"', '"{}-3"', '"{}"x', '"{}'])
def test_an_untrusted_etag_with_the_stored_md5_still_downloads(cdn: Server, root: Path, form: str) -> None:
    publish(cdn, "1.0")
    observe.observe(root, [cuda()])
    on_disk = http.md5(path(root, "1.0").read_bytes())
    cdn.serve(M, manifest("1.0", sha="b" * 64), etag=form.format(on_disk))
    observe.observe(root, [cuda()])
    assert path(root, "1.0").read_bytes() == manifest("1.0", sha="b" * 64)


@pytest.mark.parametrize("etag", [None, 'W/"abc"', '"5d41402abc4b2a76b9719d911017c592-3"', '"6b0a6f93-3"'])
def test_an_etag_without_an_md5_means_a_download_and_no_change(cdn: Server, root: Path, etag: str | None) -> None:
    publish(cdn, "1.0")
    cdn.serve(M, manifest("1.0"), etag=etag)
    observe.observe(root, [cuda()])
    before = path(root, "1.0").stat().st_mtime_ns
    run = observe.observe(root, [cuda()])
    assert run.downloaded == 1 and path(root, "1.0").stat().st_mtime_ns == before


def test_a_version_neither_listed_nor_served_is_removed_and_asked_for_once(cdn: Server, root: Path) -> None:
    publish(cdn, "1.0", "2.0")
    observe.observe(root, [cuda()])
    publish(cdn, "2.0")
    del cdn.routes[M]
    cdn.requests.clear()
    run = observe.observe(root, [cuda()])
    assert run.failures == [] and not path(root, "1.0").parent.exists()
    assert cdn.requests.count(("HEAD", M)) == 1  # a 404 is not retried


def test_a_version_listed_but_not_served_is_a_failure_and_kept(cdn: Server, root: Path) -> None:
    publish(cdn, "1.0")
    observe.observe(root, [cuda()])
    del cdn.routes[M]
    run = observe.observe(root, [cuda()])
    assert len(run.failures) == 1 and path(root, "1.0").is_file()


def test_a_version_unlisted_but_still_served_is_kept(cdn: Server, root: Path) -> None:
    publish(cdn, "1.0", "2.0")
    observe.observe(root, [cuda()])
    publish(cdn, "1.0", "2.0", listed=("2.0",))
    run = observe.observe(root, [cuda()])
    assert run.failures == [] and path(root, "1.0").is_file()


@pytest.mark.parametrize("kind", ["not-json", "truncated", "server-error", "not-an-object"])
def test_one_bad_version_fails_alone(cdn: Server, root: Path, kind: str) -> None:
    publish(cdn, "1.0", "2.0", "3.0")
    observe.observe(root, [cuda()])
    before = path(root, "2.0").read_bytes()
    bad = "/cuda/redist/redistrib_2.0.json"
    if kind == "not-json":
        cdn.serve(bad, b"<html>maintenance</html>")
    elif kind == "truncated":
        cdn.serve(bad, manifest("2.0", sha="c" * 64), short=True)
    elif kind == "server-error":
        cdn.serve(bad, b"", status=500)
    else:
        cdn.serve(bad, b'["a list"]')
    cdn.serve("/cuda/redist/redistrib_3.0.json", manifest("3.0", sha="d" * 64))
    run = observe.observe(root, [cuda()])
    assert len(run.failures) == 1 and "redist/nvidia/cuda/2.0" in run.failures[0]
    assert path(root, "2.0").read_bytes() == before
    assert path(root, "3.0").read_bytes() == manifest("3.0", sha="d" * 64)  # the version after it was observed


def test_a_bug_in_one_version_fails_alone(cdn: Server, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    publish(cdn, "1.0", "2.0")
    real = observe._observe_version  # pyright: ignore[reportPrivateUsage]

    def buggy(run: observe.Run, source: sources.RedistSource, version: str, listed: bool) -> None:
        if version == "1.0":
            raise KeyError("bug")
        real(run, source, version, listed)

    monkeypatch.setattr(observe, "_observe_version", buggy)
    run = observe.observe(root, [cuda()])
    assert run.failures == ["failed redist/nvidia/cuda/1.0: KeyError: 'bug'"] and path(root, "2.0").is_file()


def test_a_listing_outage_changes_nothing_and_other_sources_go_on(cdn: Server, root: Path, upstream: Upstream) -> None:
    publish(cdn, "1.0")
    observe.observe(root, [cuda()])
    cdn.serve(LISTING, b"", status=503)
    upstream.commit()
    run = observe.observe(root, [cuda(), upstream.source()])
    assert len(run.failures) == 1 and path(root, "1.0").is_file()
    assert (root / "github/o/r/refs.json").is_file()  # the source after the failing one was observed


def test_any_exception_in_a_source_is_isolated(
    cdn: Server, root: Path, upstream: Upstream, monkeypatch: pytest.MonkeyPatch
) -> None:
    upstream.commit()

    def boom(root: Path, source: sources.RedistSource) -> list[tuple[str, bool]]:
        raise KeyError("a bug, not an outage")

    monkeypatch.setattr(observe, "redist_versions", boom)
    run = observe.observe(root, [cuda(), upstream.source()])
    assert run.failures == ["failed redist/nvidia/cuda: KeyError: 'a bug, not an outage'"]
    assert (root / "github/o/r/refs.json").is_file()


def test_a_failure_is_one_line_of_the_commit_body(cdn: Server, root: Path) -> None:
    publish(cdn, "1.0")
    cdn.serve(M, b"[]")  # pydantic's message spans lines
    run = observe.observe(root, [cuda()])
    assert len(run.failures) == 1 and "\n" not in run.failures[0]


def test_a_manifest_whose_archive_entries_drift_is_still_recorded_as_served(
    cdn: Server, root: Path, tmp_path: Path
) -> None:
    """NVIDIA may change an entry's form (a size as a number, an entry without a sha256): observation records the
    manifest as served all the same, and the entries are reported where they are used."""
    publish(cdn, "1.0")
    observe.observe(root, [cuda()])
    other = {"linux-x86_64": {"relative_path": "other/y.tar.xz"}}
    drifted = json.dumps(
        {"lib": {"linux-x86_64": {"relative_path": "lib/x.tar.xz", "sha256": "b" * 64, "size": 10}}, "other": other}
    ).encode()
    cdn.serve(M, drifted)
    run = observe.observe(root, [cuda()])
    assert run.failures == [] and path(root, "1.0").read_bytes() == drifted
    # The entries the tool cannot read are left out of indexing, each named; the others are still indexed.
    found, problems = index.wanted(root, [cuda()])
    assert found == [] and [p.split(": ")[1] for p in problems] == [
        "lib/linux-x86_64/size",
        "other/linux-x86_64/sha256",
    ]
    drifted = json.dumps(
        {"lib": {"linux-x86_64": {"relative_path": "lib/x.tar.xz", "sha256": "b" * 64, "size": "10"}}, "other": other}
    ).encode()
    cdn.serve(M, drifted)
    observe.observe(root, [cuda()])
    found, problems = index.wanted(root, [cuda()])
    assert [w.sha256 for w in found] == ["b" * 64] and len(problems) == 1
    config = sources_json(tmp_path, cuda())
    assert cli.main(["--data", str(root), "--sources", str(config), "index", "--dry-run"]) == 1  # the run fails


# HTTP


@pytest.mark.parametrize(
    ("fault", "method"),
    [
        ({"short": True}, "GET"),  # a truncated body; a HEAD has none
        ({"status": 503}, "HEAD"),
        ({"reset": True}, "HEAD"),  # a reset connection
    ],
)
def test_a_failed_request_is_retried(cdn: Server, root: Path, fault: dict[str, object], method: str) -> None:
    publish(cdn, "1.0")
    good = cdn.routes[M]
    cdn.routes[M] = Route(good.body, headers=good.headers, **fault)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]

    def heal() -> None:  # the first request it fails, the second is answered
        if cdn.requests.count((method, M)) == 2:
            cdn.routes[M] = good

    cdn.on_request = heal
    run = observe.observe(root, [cuda()])
    assert run.failures == [] and cdn.requests.count((method, M)) == 2
    assert path(root, "1.0").read_bytes() == manifest("1.0")


def test_a_client_error_is_asked_once_and_a_404_get_raises(cdn: Server) -> None:
    cdn.serve("/forbidden", b"", status=403)
    with pytest.raises(requests.HTTPError):
        http.request(f"{cdn.base}/forbidden")
    assert cdn.requests == [("GET", "/forbidden")]
    with pytest.raises(RuntimeError):
        http.get(f"{cdn.base}/nothing-here")


# PyPI


def test_pypi_files_are_recorded_by_name(cdn: Server, root: Path) -> None:
    page = {
        "meta": {"api-version": "1.1"},
        "name": "pkg",
        "versions": ["1.0"],
        "files": [
            {
                "filename": "pkg-1.0-py3-none-any.whl",
                "url": "https://files.example/pkg-1.0-py3-none-any.whl",
                "hashes": {"sha256": "e" * 64},
                "size": 5,
                "upload-time": "2026-01-02T03:04:05.678901Z",
                "yanked": False,
                "requires-python": None,
            },
        ],
    }
    cdn.serve("/simple/pkg/", json.dumps(page).encode(), etag=None)
    run = observe.observe(root, [pypi()])
    assert run.failures == []
    files = facts.PYPI.validate_json((root / "pypi/pkg.json").read_bytes())
    assert files["pkg-1.0-py3-none-any.whl"].uploaded == "2026-01-02T03:04:05Z"


def test_storage_preserves_schema_drift_and_plans_other_versions(
    cdn: Server, root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    git.run(["init", "-q", str(root)])
    config = sources_json(tmp_path, cuda())
    args = ["--data", str(root), "--sources", str(config)]
    publish(cdn, "1.0")
    assert cli.main([*args, "observe", "--commit"]) == 0
    base = git.run(["-C", str(root), "rev-parse", "HEAD"]).decode().strip()
    publish(cdn, "1.0", "1.1", "1.2")
    changed = manifest("1.0", "c" * 64)
    drift = manifest("1.1", "b" * 64).replace(b'"size": "10"', b'"size": 10')
    assert drift != manifest("1.1", "b" * 64)
    cdn.serve(M, changed)
    cdn.serve("/cuda/redist/redistrib_1.1.json", drift)
    cdn.serve("/cuda/redist/redistrib_1.2.json", b'{"x/y":{"relative_path":"1"},"x":{"y":{"relative_path":"2"}}}')
    assert cli.main([*args, "observe", "--commit"]) == 0
    assert cli.main([*args, "check", "--storage-only", "--against", base]) == 0
    for version, body in (("1.0", changed), ("1.1", drift)):
        assert git.run(["-C", str(root), "show", f"HEAD:redist/nvidia/cuda/{version}/manifest.json"]) == body
    assert cli.main([*args, "check"]) == 1
    capsys.readouterr()
    assert cli.main([*args, "index", "--dry-run", "--json"]) == 1
    output = capsys.readouterr()
    assert [a["sha256"] for a in json.loads(output.out)] == ["c" * 64]
    assert "1.1/manifest.json" in output.err and "1.2/manifest.json" in output.err
    path(root, "1.0").write_text("[]")
    assert cli.main([*args, "check", "--storage-only", "--against", base]) == 1
