"""Manifest diffs, the archives a manifest names, and the data check."""

import json
from pathlib import Path

import pytest
from fakes import E, pypi_file
from pydantic import JsonValue
from released_bot import check, diff, facts, git, indexer, manifest

FIXTURES = Path(__file__).parents[2] / "tests/fixtures"


def _entry(path: str, sha: str) -> dict[str, str]:
    return {"relative_path": path, "sha256": sha, "md5": "0" * 32, "size": "1"}


def test_the_real_cuda_13_4_3_republish_names_exactly_five_archives() -> None:
    """nixpkgs vendors 13.4.3 from before NVIDIA re-published five windows-arm64 archives."""
    d = diff.diff(
        (FIXTURES / "cuda-13.4.3/nixpkgs.json").read_bytes(), (FIXTURES / "cuda-13.4.3/current.json").read_bytes()
    )
    assert d["summary"] == {"added": 0, "removed": 0, "changed": 5, "unchanged": 135}
    assert sorted(d["changes"]) == [
        f"{c}/windows-arm64" for c in ("libcufft", "libcurand", "libcusolver", "libcusparse", "libnpp")
    ]
    assert all(c["files"] is None for c in d["changes"].values())  # no indexes given


def test_diff_of_a_manifest_with_itself_is_empty_and_reverses() -> None:
    a = (FIXTURES / "cuda-13.4.3/nixpkgs.json").read_bytes()
    b = (FIXTURES / "cuda-13.4.3/current.json").read_bytes()
    assert diff.diff(a, a)["changes"] == {}
    assert diff.diff(b, a)["summary"] == diff.diff(a, b)["summary"]


def test_an_archive_inside_an_archive_entry_is_found_and_diffed() -> None:
    """cudnn's windows-arm64 entry is an archive and holds a cuda13 archive inside it."""

    def m(inner: str) -> bytes:
        return json.dumps(
            {"cudnn": {"windows-arm64": {**_entry("w.zip", "1" * 64), "cuda13": _entry("w13.zip", inner)}}}
        ).encode()

    d = diff.diff(m("2" * 64), m("3" * 64))
    assert list(d["changes"]) == ["cudnn/windows-arm64/cuda13"] and d["summary"]["unchanged"] == 1


def test_a_changed_archive_with_both_indexes_names_its_files_below_the_root(tmp_path: Path) -> None:
    old, new = "4" * 64, "5" * 64
    for sha, top, files in (
        (old, b"lib-1.0-archive/", {b"a.so": b"a", b"b.so": b"b", b"libx.so.13.4": b"x", b"libx.so.13.4.92": b"y"}),
        (new, b"lib-1.1-archive/", {b"a.so": b"a", b"c.so": b"c", b"libx.so.13.4": b"x", b"libx.so.13.4.92": b"Y"}),
    ):
        entries = [E(c, path=top + p) for p, c in sorted(files.items())]
        facts.write(facts.index_path(tmp_path, sha), indexer.format_lines(entries).encode())

    def m(sha: str, name: str) -> bytes:
        return json.dumps({"lib": {"linux": _entry(name, sha)}}).encode()

    d = diff.diff(m(old, "lib-1.0-archive.tar.xz"), m(new, "lib-1.1-archive.tar.xz"), tmp_path)
    # Two files that differ only in a version suffix stay two files: nothing is merged.
    assert d["changes"]["lib/linux"]["files"] == {
        "added": ["c.so"],
        "removed": ["b.so"],
        "changed": ["libx.so.13.4.92"],
    }


def test_diff_strips_a_root_only_when_there_is_exactly_one() -> None:
    two = diff.files({b"a/x": E(b"1"), b"b/y": E(b"2")}, {b"a/x": E(b"1"), b"b/z": E(b"2")})
    assert two == {"added": ["b/z"], "removed": ["b/y"], "changed": []}
    assert diff.files({b"README": E(b"1")}, {b"README": E(b"2")})["changed"] == ["README"]
    assert diff.files({b"r/x": E(b"1")}, {b"r/x": E(b"1", "100755")})["changed"] == ["x"]  # a mode change is a change


def test_archives_in_lists_are_found_and_two_at_one_position_refused() -> None:
    a: JsonValue = {"relative_path": "a.zip", "sha256": "1" * 64}
    in_lists: JsonValue = {"x": [a, {"y": a}]}
    assert list(manifest.archives(in_lists)[0]) == ["x/0", "x/1/y"]
    collide: JsonValue = {"x": {"relative_path": "p", "sha256": "1" * 64, "y": a}, "x/y": a}
    with pytest.raises(ValueError):
        manifest.archives(collide)


# Check

BAD_INDEX = f"indexes/ab/ab{'0' * 62}"


@pytest.mark.parametrize(
    ("rel", "content", "expect"),
    [
        ("redist/nvidia/cuda/1.0/manifest.json", b"<html>", ""),
        ("redist/nvidia/cuda/latest/manifest.json", b"{}", "not a file the layout has"),
        ("pypi/p.json", b'{"f": {}}', ""),
        ("pypi/a/b.json", b"{}", "not a file the layout has"),
        ("github/o/r/objects.json", b'{"x": 1}', ""),
        ("github/o/r/stray.txt", b"", "not a file the layout has"),
        (f"indexes/00/{'1' * 64}", b"", "not a file the layout has"),
        # An index the indexer would not write: malformed, out of order, a file that is also a directory, a CR.
        (BAD_INDEX, b'100644 blob 0\t"a\\', ""),
        (BAD_INDEX, b"not an index line\n", ""),
        (BAD_INDEX, f"100644 blob {'1' * 40}\tb\n100644 blob {'2' * 40}\ta\n".encode(), ""),
        (BAD_INDEX, f"100644 blob {'1' * 40}\ta\n100644 blob {'2' * 40}\ta/b\n".encode(), ""),
        (BAD_INDEX, f"100644 blob {'1' * 40}\ta\r\n".encode(), ""),  # read as bytes: no newline translation hides it
    ],
)
def test_check_reports_each_kind_of_bad_file(tmp_path: Path, rel: str, content: bytes, expect: str) -> None:
    facts.write(tmp_path / rel, content)
    problems = check.check(tmp_path)
    assert problems and all(p.startswith(f"{rel}: {expect}") for p in problems), problems
    assert len(problems) == 1 or content.startswith(b"{")  # a JSON document has a problem per field


def test_check_reports_refs_without_facts(tmp_path: Path) -> None:
    facts.write(tmp_path / "github/o/r/refs.json", json.dumps({"refs/heads/main": "1" * 40}).encode())
    facts.write(tmp_path / "github/o/r/objects.json", b"{}")
    assert any("objects.json lacks" in p for p in check.check(tmp_path))


def test_check_reports_each_archive_entry_a_manifest_holds_that_is_not_one(tmp_path: Path) -> None:
    body = {
        "a": {"linux": {"relative_path": "a.tar.xz", "sha256": "1" * 64, "size": 10}},
        "b": {"linux": {"relative_path": "b.tar.xz"}},
        "c": {"linux": {"relative_path": "c.tar.xz", "sha256": "2" * 64, "size": "10"}},
    }
    rel = "redist/nvidia/cuda/1.0/manifest.json"
    facts.write(tmp_path / rel, json.dumps(body).encode())
    assert check.check(tmp_path) == [
        f"{rel}: a/linux/size: Input should be a valid string",
        f"{rel}: b/linux/sha256: Field required",
    ]


def test_check_reports_what_the_branch_tracks_outside_the_layout(tmp_path: Path) -> None:
    """A file the data paths do not hold is in the branch only if someone added it by hand (a dev shell's
    .pre-commit-config.yaml, a symlink into the store, once was)."""
    git.run(["init", "-q", str(tmp_path)])
    (tmp_path / "README.md").write_text("data\n")
    (tmp_path / ".pre-commit-config.yaml").symlink_to("/nix/store/x-pre-commit-config.json")
    git.run(["-C", str(tmp_path), "add", "README.md", ".pre-commit-config.yaml"])
    assert check.check(tmp_path) == [".pre-commit-config.yaml: tracked, and not a file the layout has"]


# Append-only checks compare a real working tree, not just two revisions.

_OBJECTS = "github/o/r/objects.json"
_PYPI = "pypi/pkg.json"
_COMMIT = facts.CommitFact(type="commit", tree="1" * 40, authored=None, committed=None)
_HASH = "sha256-" + "A" * 43 + "="
_SEEN = "2026-01-02T00:00:00Z"


def _base(root: Path) -> str:
    git.run(["init", "-q", str(root)])
    assert git.commit(root, "before", [])
    return git.run(["-C", str(root), "rev-parse", "HEAD"]).decode().strip()


def test_append_only_accepts_additions_enrichment_and_mutable_listings(root: Path) -> None:
    oid, other = "a" * 40, "b" * 40
    facts.write_json(root / _OBJECTS, facts.OBJECTS, {oid: _COMMIT, other: _COMMIT})
    refs = root / "github/o/r/refs.json"
    releases = root / "github/o/r/releases.json"
    manifest = root / "redist/nvidia/cuda/1.0/manifest.json"
    facts.write_json(refs, facts.REFS, {"refs/heads/main": oid})
    facts.write(releases, b"{}")
    facts.write(manifest, b"{}")
    facts.write_json(facts.unavailable_path(root, "a" * 64), facts.UNAVAILABLE, {"observed": _SEEN, "error": "404"})
    base = _base(root)
    assert check.append_only(root, "HEAD") == []

    facts.write_json(
        root / _OBJECTS,
        facts.OBJECTS,
        {
            oid: _COMMIT.model_copy(update={"narHash": _HASH}),
            other: _COMMIT.model_copy(update={"narHash": _HASH, "exportSubst": {"v": "$Format:%H$"}}),
            "c" * 40: {"type": "tree"},
        },
    )
    facts.write_json(refs, facts.REFS, {"refs/heads/main": other})
    releases.unlink()
    manifest.unlink()
    facts.write(facts.index_path(root, "a" * 64), b"")  # successful retry, keeping the original marker
    assert check.check(root) == []
    assert check.append_only(root, base) == []
    assert git.commit(root, "after", [])
    assert check.append_only(root, base) == []


def test_append_only_rejects_dropped_and_rewritten_objects_even_if_valid_and_unreferenced(root: Path) -> None:
    hashed = _COMMIT.model_copy(update={"narHash": _HASH})
    exported = hashed.model_copy(update={"exportSubst": {"v": "$Format:%H$"}})
    tag = facts.TagFact(type="tag", object="a" * 40, objectType="commit", tagged=None)
    old = [_COMMIT, _COMMIT, _COMMIT, tag, hashed, exported, exported, hashed, _COMMIT]
    new = [
        _COMMIT.model_copy(update={"tree": "2" * 40, "narHash": _HASH}),
        _COMMIT.model_copy(update={"authored": _SEEN}),
        _COMMIT.model_copy(update={"exportSubst": {"v": "content"}}),  # no hash
        tag.model_copy(update={"object": "b" * 40}),
        exported,  # cannot add files after taking the hash
        hashed,
        exported.model_copy(update={"exportSubst": {"v": "changed"}}),
        _COMMIT,
        # last object gone entirely
    ]
    facts.write_json(root / _OBJECTS, facts.OBJECTS, {str(i) * 40: f for i, f in enumerate(old)})
    base = _base(root)
    facts.write_json(root / _OBJECTS, facts.OBJECTS, {str(i) * 40: f for i, f in enumerate(new)})
    assert check.check(root) == []
    problems = check.append_only(root, base)
    assert len(problems) == len(old)
    for i, problem in enumerate(problems):
        assert problem.startswith(f"{_OBJECTS}: {str(i) * 40}: ")
    assert "tree" in problems[0] and "narHash" not in problems[0]
    assert "exportSubst" in problems[6] and "narHash" in problems[7] and "removed" in problems[8]


def test_append_only_keeps_pypi_file_names_and_ordered_hash_history_not_current_metadata(root: Path) -> None:
    a, b, c, d = (s * 64 for s in "abcd")
    file = pypi_file(c).model_copy(update={"previous": [a, b]})
    old = {"x": file, "y": pypi_file(a), "z": file.model_copy(update={"removed": _SEEN})}
    facts.write_json(root / _PYPI, facts.PYPI, old)
    base = _base(root)
    new = facts.listing(old, {"x": pypi_file(a), "z": pypi_file(c, yanked="broken"), "n": pypi_file()}, _SEEN)
    facts.write_json(root / _PYPI, facts.PYPI, new)
    assert check.append_only(root, base) == []  # y disappeared, z reappeared, x went back to a
    again = facts.listing(new, {"x": pypi_file(d)}, _SEEN)
    facts.write_json(root / _PYPI, facts.PYPI, again)
    assert check.append_only(root, base) == []  # a is already in previous, so it needn't be appended twice
    damaged = {
        "x": pypi_file(d).model_copy(update={"previous": [a, b]}),
        "z": file.model_copy(update={"previous": [b, a]}),
    }
    facts.write_json(root / _PYPI, facts.PYPI, damaged)
    assert check.check(root) == []
    problems = check.append_only(root, base)
    assert [p.split(": ")[1] for p in problems] == ["x", "y", "z"]
    assert "previous" in problems[0] and "removed" in problems[1] and "previous" in problems[2]


def test_append_only_checks_immutable_bytes_and_whole_file_deletions(root: Path) -> None:
    index = facts.index_path(root, "1" * 64)
    tree = facts.tree_path(root, "github/o/r", "2" * 40)
    blob = facts.blob_path(root, "github/o/r", indexer.blob_id(b"content"))
    unavailable = facts.unavailable_path(root, "3" * 64)
    files = [index, tree, blob, unavailable, root / _OBJECTS, root / _PYPI]
    facts.write(index, b"")
    facts.write(tree, b"")
    facts.write(blob, b"content")
    facts.write_json(unavailable, facts.UNAVAILABLE, {"observed": _SEEN, "error": "404"})
    for path in files[4:]:
        facts.write(path, b"{}")
    base = _base(root)
    facts.write(index, indexer.format_lines([E(b"entry", path=b"p")]).encode())
    git.run(["-C", str(root), "add", "indexes"])
    facts.write(tree, index.read_bytes())
    facts.write(blob, b"changed")
    facts.write_json(unavailable, facts.UNAVAILABLE, {"observed": _SEEN, "error": "410"})
    changed = check.append_only(root, base)
    assert sorted(changed) == sorted(f"{p.relative_to(root)}: immutable file changed" for p in files[:4])

    for path in files:
        path.unlink()
    facts.write(facts.index_path(root, "4" * 64), b"")  # a rename cannot hide the loss
    git.run(["-C", str(root), "add", "-A"])
    git.run(["-C", str(root), "commit", "-q", "-m", "removed"])
    assert sorted(check.append_only(root, base)) == sorted(f"{p.relative_to(root)}: removed" for p in files)
    assert check.append_only(root, "HEAD") == []


def test_append_only_reports_unavailable_base_and_invalid_documents(root: Path) -> None:
    assert check.append_only(root, "HEAD")  # not a checkout
    facts.write(root / _OBJECTS, b"{}")
    facts.write(root / _PYPI, b"{")
    base = _base(root)
    assert check.append_only(root, "no-such-commit")
    assert check.append_only(root, "HEAD^{tree}")
    facts.write(root / _OBJECTS, b"{")
    facts.write(root / _PYPI, b"{}")
    assert [p.split(": ")[0] for p in check.append_only(root, base)] == [_OBJECTS, _PYPI]


def test_incremental_rechecks_changed_committed_staged_and_untracked_inputs(root: Path) -> None:
    from released_bot import cli

    path = root / _OBJECTS
    oid = "a" * 40
    facts.write_json(path, facts.OBJECTS, {oid: _COMMIT})
    refs = path.with_name("refs.json")
    facts.write_json(refs, facts.REFS, {"refs/heads/main": oid})
    base = _base(root)
    args = ["--data", str(root), "check", "--incremental"]
    with pytest.raises(SystemExit):
        cli.main(args)
    cmd = [*args, "--against", base, "--storage-only"]
    assert cli.main(cmd) == 0
    facts.write_json(path, facts.OBJECTS, {})
    assert any("lacks" in p for p in check.check(root, changed_since=base))
    assert cli.main(cmd) == 1
    facts.write_json(path, facts.OBJECTS, {oid: _COMMIT})
    new = facts.index_path(root, "1" * 64)
    facts.write(new, b"malformed")
    assert cli.main(cmd) == 1
    git.run(["-C", str(root), "add", "indexes"])
    assert cli.main(cmd) == 1
    git.commit(root, "new index", [])
    assert cli.main(cmd) == 1
    assert check.check(root, changed_since=base) == check.check(root)
    facts.write(new, b"")
    assert cli.main(cmd) == 0
    git.commit(root, "repaired", [])
    new.unlink()
    assert cli.main([*args, "--against", "HEAD"]) == 1


def test_incremental_uses_trusted_baseline_full_check_still_detects_older_damage(root: Path) -> None:
    facts.write(facts.index_path(root, "a" * 64), b"bad index")
    base = _base(root)
    assert check.check(root, changed_since=base) == []
    assert check.check(root) and check.check(root, changed_since="not-a-base")
    (root / "indexes/stray").symlink_to("absent")
    assert any("regular" in p for p in check.check(root, changed_since=base))
