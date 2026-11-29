"""Manifest diffs, the archives a manifest names, and the data check."""

import json
from pathlib import Path

import pytest
from fakes import E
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
