"""Choosing what to index: wanted, missing, first sight, budgets and batches, PyPI file names."""

import json
import re
from pathlib import Path

import pytest
from fakes import cuda, pypi, pypi_file, sources_json
from released_bot import cli, facts, git, index, nix

CUDA, PYPI = cuda(), pypi(floor="1.1")


def _manifest(root: Path, version: str, shas: list[str]) -> None:
    body = {
        f"c{i}": {"linux": {"relative_path": f"c{i}/x-{version}.tar.xz", "sha256": s, "size": "100"}}
        for i, s in enumerate(shas)
    }
    facts.write(root / "redist/nvidia/cuda" / version / "manifest.json", json.dumps(body).encode())


@pytest.mark.parametrize(
    ("name", "version"),
    [
        ("pkg-1.0-py3-none-any.whl", "1.0"),
        ("nvidia_cudnn_frontend-1.33.0-cp314-cp314t-win_arm64.whl", "1.33.0"),
        ("pkg-1.0-1-py3-none-any.whl", "1.0"),  # a build tag
        ("pkg-2.0rc1.tar.gz", "2.0rc1"),
        ("pkg-1.0.zip", "1.0"),
        ("pkg.egg", None),
    ],
)
def test_the_version_in_a_file_name(name: str, version: str | None) -> None:
    assert index.pypi_version(name) == version


def test_wanted_is_unique_newest_first_and_floored(tmp_path: Path) -> None:
    _manifest(tmp_path, "1.0", ["a" * 64, "b" * 64])
    _manifest(tmp_path, "2.0", ["b" * 64, "c" * 64])  # b is in both versions: one artifact
    files = {"pkg-1.0-py3-none-any.whl": pypi_file("d" * 64), "pkg-1.2.dev3-py3-none-any.whl": pypi_file("e" * 64)}
    facts.write_json(tmp_path / "pypi/pkg.json", facts.PYPI, files)
    wanted = index.wanted(tmp_path, [CUDA, PYPI])[0]
    # 1.0 is below the PyPI floor of 1.1, and 1.2.dev3 is a pre-release, which the source does not ask for
    assert sorted(w.sha256[0] for w in wanted) == ["a", "b", "c"]
    assert [w.version for w in wanted][:2] == ["2.0", "2.0"]
    assert next(w for w in wanted if w.sha256[0] == "c").url.endswith("/cuda/redist/c1/x-2.0.tar.xz")
    with_pre = index.wanted(tmp_path, [CUDA, PYPI.model_copy(update={"prereleases": True})])[0]
    assert sorted(w.sha256[0] for w in with_pre) == ["a", "b", "c", "e"]


@pytest.mark.parametrize(
    ("version", "pre"),
    [("1.0", False), ("1.0.post1", False), ("1.0rc1", True), ("1.0.0b2", True), ("2.0a0", True), ("4.9.0.dev1", True)],
)
def test_what_a_prerelease_is(version: str, pre: bool) -> None:
    names = [f"p-{version}-py3-none-any.whl"]
    assert (index.pypi_versions(PYPI.model_copy(update={"floor": "0"}), names) == {}) == pre


def test_missing_skips_what_has_an_index(tmp_path: Path) -> None:
    _manifest(tmp_path, "1.0", ["a" * 64, "b" * 64])
    facts.write(facts.index_path(tmp_path, "a" * 64), b"")
    assert [w.sha256 for w in index.missing(tmp_path, index.wanted(tmp_path, [CUDA])[0])] == ["b" * 64]


def test_first_sight_is_what_the_earlier_commit_did_not_name(tmp_path: Path) -> None:
    git.run(["init", "-q", str(tmp_path)])
    _manifest(tmp_path, "1.0", ["a" * 64])
    git.commit(tmp_path, "one", [])
    before = git.run(["-C", str(tmp_path), "rev-parse", "HEAD"]).decode().strip()
    _manifest(tmp_path, "1.0", ["a" * 64, "b" * 64])  # re-published with one more archive
    _manifest(tmp_path, "2.0", ["c" * 64])  # a new version
    new = index.introduced_since(tmp_path, before, index.wanted(tmp_path, [CUDA])[0])
    assert sorted(w.sha256[0] for w in new) == ["b", "c"]


@pytest.mark.parametrize("rev", ["HEAD~5-typo", "1" * 40, "HEAD^{tree}"])
def test_first_sight_since_what_is_not_a_commit_raises(tmp_path: Path, rev: str) -> None:
    git.run(["init", "-q", str(tmp_path)])
    _manifest(tmp_path, "1.0", ["a" * 64])
    git.commit(tmp_path, "one", [])
    with pytest.raises(ValueError, match=re.escape(rev)):
        index.introduced_since(tmp_path, rev, index.wanted(tmp_path, [CUDA])[0])


def test_budget_and_batches(tmp_path: Path) -> None:
    _manifest(tmp_path, "1.0", [c * 64 for c in "abcde"])
    chosen = index.wanted(tmp_path, [CUDA])[0]  # five artifacts of 100 bytes
    assert len(index.budget(chosen, 250)) == 2
    assert len(index.budget(chosen, 50)) == 1  # one artifact larger than the budget is still chosen
    assert [len(b) for b in index.batches(chosen, 250)] == [2, 2, 1]
    assert [len(b) for b in index.batches(chosen, 10)] == [1, 1, 1, 1, 1]


def test_build_writes_only_valid_indexes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _manifest(tmp_path, "1.0", ["a" * 64, "b" * 64])
    good = f"100644 blob {'1' * 40}\tf\n"

    def fake(artifacts: list[nix.Artifact]) -> tuple[dict[str, str], str]:
        return {"a" * 64: good}, "b failed to build"

    monkeypatch.setattr(nix, "build_indexes", fake)
    written, errors = index.build(tmp_path, index.wanted(tmp_path, [CUDA])[0])
    assert written == ["a" * 64] and errors == "b failed to build"
    assert facts.index_path(tmp_path, "a" * 64).read_text() == good
    assert not facts.index_path(tmp_path, "b" * 64).exists()

    def corrupt(artifacts: list[nix.Artifact]) -> tuple[dict[str, str], str]:
        return {"b" * 64: "garbage\n"}, ""

    monkeypatch.setattr(nix, "build_indexes", corrupt)
    written, errors = index.build(tmp_path, index.wanted(tmp_path, [CUDA])[0])
    assert written == [] and "is invalid" in errors
    assert not facts.index_path(tmp_path, "b" * 64).exists()


def test_index_builds_in_batches_commits_each_and_reports_failures(
    tmp_path: Path, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    git.run(["init", "-q", str(root)])
    _manifest(root, "1.0", [c * 64 for c in "abc"])
    calls: list[int] = []

    def build(artifacts: list[nix.Artifact]) -> tuple[dict[str, str], str]:
        calls.append(len(artifacts))
        if artifacts[0].sha256[0] == "b":
            raise RuntimeError("nix eval failed")  # a whole batch that cannot even be evaluated
        return {a.sha256: f"100644 blob {'1' * 40}\tf\n" for a in artifacts}, ""

    monkeypatch.setattr(nix, "build_indexes", build)
    config = sources_json(tmp_path, CUDA)
    rc = cli.main(["--data", str(root), "--sources", str(config), "index", "--batch-bytes", "100", "--commit"])
    assert calls == [1, 1, 1] and rc == 1
    subjects = git.run(["-C", str(root), "log", "--format=%s"]).decode().split("\n")
    assert subjects[:2] == ["index 1 artifact(s)", "index 1 artifact(s)"]  # the batches either side of the failure
    assert not facts.index_path(root, "b" * 64).exists()
