"""Choosing what to index (wanted, missing, PyPI file names), building it, and merging what was built elsewhere."""

import contextlib
import io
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


def test_missing_skips_what_was_found_unavailable_unless_asked(tmp_path: Path) -> None:
    _manifest(tmp_path, "1.0", ["a" * 64, "b" * 64])
    fact = facts.Unavailable(observed="2026-01-01T00:00:00Z", error="404")
    facts.write_json(facts.unavailable_path(tmp_path, "a" * 64), facts.UNAVAILABLE, fact)
    wanted = index.wanted(tmp_path, [CUDA])[0]
    assert [w.sha256[0] for w in index.missing(tmp_path, wanted)] == ["b"]
    assert sorted(w.sha256[0] for w in index.missing(tmp_path, wanted, retry_unavailable=True)) == ["a", "b"]


def test_a_file_pypi_stopped_listing_is_not_wanted(tmp_path: Path) -> None:
    files = {"pkg-1.1-py3-none-any.whl": pypi_file("d" * 64).model_copy(update={"removed": "2026-02-01T00:00:00Z"})}
    facts.write_json(tmp_path / "pypi/pkg.json", facts.PYPI, files)
    assert index.wanted(tmp_path, [PYPI])[0] == []


class FakeNix:
    """nix.index_derivations, nix.build and nix.delete: each artifact's build fails as `outcome` says (by the first
    character of its sha256), and every archive deleted is noted."""

    def __init__(self, tmp: Path, outcome: dict[str, str]) -> None:
        self.tmp, self.outcome, self.deleted = tmp, outcome, list[str]()

    def derivations(self, artifacts: list[nix.Artifact]) -> list[nix.Derivations]:
        return [
            nix.Derivations(f"index-{a.sha256[0]}", f"fetch-{a.sha256[0]}", f"archive-{a.sha256[0]}") for a in artifacts
        ]

    def build(self, drv: str) -> tuple[str | None, str]:
        what, c = drv.split("-")
        if self.outcome.get(c) == what:
            return None, f"error: ...\ncurl: (22) The requested URL returned error: 404\n{what} failed"
        if self.outcome.get(c) == f"{what} transient":
            return None, "curl: (56) Recv failure: Connection reset by peer"
        out = self.tmp / f"out-{c}"
        out.write_text("garbage\n" if self.outcome.get(c) == "invalid" else f"100644 blob {'1' * 40}\tf\n")
        return str(out), ""

    def delete(self, path: str) -> None:
        self.deleted.append(path)


def test_build_writes_valid_indexes_and_records_what_is_gone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "data"
    _manifest(root, "1.0", [c * 64 for c in "abcde"])
    fake = FakeNix(tmp_path, {"b": "fetch", "c": "fetch transient", "d": "invalid", "e": "index"})
    monkeypatch.setattr(nix, "index_derivations", fake.derivations)
    monkeypatch.setattr(nix, "build", fake.build)
    monkeypatch.setattr(nix, "delete", fake.delete)
    told: list[str] = []
    written, problems = index.build(root, index.wanted(root, [CUDA])[0], jobs=2, progress=told.append)
    assert written == ["a" * 64] and len(problems) == 4
    # One line per artifact, as each finishes, with its size and times.
    assert sorted(line.split(" (")[0] for line in told) == ["indexed"] + ["not indexed"] * 4
    assert all(re.search(r"\([0-9]+ MiB, fetched in [0-9]+ s, indexed in [0-9]+ s\): https://", line) for line in told)
    assert facts.index_path(root, "a" * 64).read_text() == f"100644 blob {'1' * 40}\tf\n"
    # Gone for good: recorded, and not tried again. A transient failure, an invalid index, a failed index: nothing.
    gone = facts.UNAVAILABLE.validate_json(facts.unavailable_path(root, "b" * 64).read_bytes())
    assert "404" in gone.error
    assert [p.name for p in sorted((root / "indexes").rglob("*")) if p.is_file()] == [
        "a" * 64,
        f"{'b' * 64}.unavailable",
    ]
    assert sorted(fake.deleted) == [f"archive-{c}" for c in "abcde"]  # every archive, whatever became of its build


def test_index_plans_builds_elsewhere_and_merges(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """What a workflow does: the plan from the data, the builds in an empty data root of their own, then the indexes
    and facts merged into the data and committed."""
    root, elsewhere = tmp_path / "data", tmp_path / "built"
    git.run(["init", "-q", str(root)])
    _manifest(root, "1.0", [c * 64 for c in "ab"])
    config = sources_json(tmp_path, CUDA)
    run = ["--data", str(root), "--sources", str(config), "index"]
    plan = tmp_path / "plan.json"
    with contextlib.redirect_stdout(io.StringIO()) as out:
        assert cli.main([*run, "--dry-run", "--json"]) == 0
    plan.write_text(out.getvalue())
    assert sorted(w["sha256"][0] for w in json.loads(plan.read_text())) == ["a", "b"]
    fake = FakeNix(tmp_path, {"b": "fetch"})
    monkeypatch.setattr(nix, "index_derivations", fake.derivations)
    monkeypatch.setattr(nix, "build", fake.build)
    monkeypatch.setattr(nix, "delete", fake.delete)
    elsewhere.mkdir()
    assert cli.main(["--data", str(elsewhere), "--sources", str(config), "index", "--plan", str(plan)]) == 1
    (elsewhere / "indexes/zz").mkdir()
    (elsewhere / "indexes/zz/stray").write_text("x")  # not one of the layout's: left out
    assert cli.main([*run, "--from", str(elsewhere), "--commit"]) == 1
    assert facts.index_path(root, "a" * 64).is_file() and facts.unavailable_path(root, "b" * 64).is_file()
    assert not (root / "indexes/zz").exists()
    assert git.run(["-C", str(root), "log", "--format=%s"]).decode().split("\n")[0] == "index 1 artifact(s)"
    with contextlib.redirect_stdout(io.StringIO()) as out:
        assert cli.main([*run, "--dry-run", "--json"]) == 0
    assert json.loads(out.getvalue()) == []  # nothing left: b is unavailable
