"""Release verdicts. A release holds exactly its tag: missing, added and changed files fail, and only the build outputs
and unshipped files a source declares are left out. Its artifacts must agree with each other, tag or none. The release
itself fails on a yank, a late upload, a rebuild, or a file PyPI stopped listing or listed differently. A tampered
release does not pass: the false passes an adversarial review and a mutation pass found are each a failure here."""

import json
import shutil
from pathlib import Path

import pytest
from fakes import (
    PATCH,
    Upstream,
    list_wheels,
    published,
    pypi_file,
    pypi_listing,
    sources_json,
    tagged,
    verified,
)
from released_bot import check, cli, facts, git, observe, sources, verify

LATER = "2026-02-01T00:00:00Z"  # when a test's PyPI stopped listing a file
WHEEL = "pkg-1.0-py3-none-any.whl"
CP312, CP313 = "pkg-1.0-cp312-cp312-linux_x86_64.whl", "pkg-1.0-cp313-cp313-linux_x86_64.whl"

# Against the tag


def test_a_wheel_from_its_tag_passes_and_binaries_are_only_listed(tmp_path: Path, released: Upstream) -> None:
    files = {
        "pkg/a.py": b"release = True\n",
        "include/h.h": b"#define V 1\n",
        "pkg/_c.so": b"\x7fELF",
        "pkg-1.0.dist-info/METADATA": b"Version: 1.0\n",
    }
    root, source, repo = published(tmp_path, released, {WHEEL: files})
    [result] = verified(root, source, repo)
    assert result.verdict == "pass"
    [artifact] = result.artifacts
    assert artifact.same == 2 and artifact.unverifiable == ["pkg-1.0.dist-info/METADATA", "pkg/_c.so"]
    assert artifact.path_map == {"include/": "include/", "pkg/": "python/pkg/"}


def test_a_wheel_cut_from_another_commit_than_its_tag_fails_naming_the_files(
    tmp_path: Path, released: Upstream
) -> None:
    """cudnn-frontend 1.32.2: the tag on develop, the wheels from the release commit."""
    files = {"pkg/a.py": b"release = True\n", "include/h.h": b"#define V 1\n", "pkg/extra.py": b"not in the tag\n"}
    root, source, repo = published(tmp_path, released, {"pkg-1.1-py3-none-any.whl": files})
    [result] = verified(root, source, repo)
    assert result.verdict == "fail"
    assert result.artifacts[0].differs == ["pkg/a.py"] and result.artifacts[0].not_in_tag == ["pkg/extra.py"]


def test_a_file_not_in_the_tag_alone_fails(tmp_path: Path, released: Upstream) -> None:
    root, source, repo = published(tmp_path, released, {WHEEL: {"pkg/a.py": b"release = True\n", "pkg/extra.py": b"x"}})
    [r] = verified(root, source, repo)
    assert r.verdict == "fail" and r.artifacts[0].differs == [] and r.artifacts[0].not_in_tag == ["pkg/extra.py"]


def test_a_file_the_tag_has_where_the_wheel_maps_and_the_wheel_lacks_is_missing(tmp_path: Path) -> None:
    up = tagged(tmp_path / "up", {"python/pkg/a.py": "a\n", "python/pkg/b.py": "b\n", "tests/t.py": "t\n"})
    root, source, repo = published(tmp_path, up, {WHEEL: {"pkg/a.py": b"a\n"}})
    [r] = verified(root, source, repo)
    assert r.verdict == "fail" and r.artifacts[0].missing == ["python/pkg/b.py"]  # tests/ is not where the wheel maps
    [r] = verified(root, source.model_copy(update={"unshipped": ["python/pkg/b.py"]}), repo)
    assert r.verdict == "pass" and r.artifacts[0].missing == [] and r.artifacts[0].unshipped == ["python/pkg/b.py"]


def test_declared_build_outputs_are_listed_not_compared(tmp_path: Path) -> None:
    up = tagged(tmp_path / "up", {"python/pkg/a.py": "a\n"})
    wheel = {"pkg/a.py": b"a\n", "pkg/_version.py": b"__version__ = '1.0'\n", "pkg/x.cpp": b"// cython\n"}
    root, source, repo = published(tmp_path, up, {WHEEL: wheel})
    [r] = verified(root, source, repo)
    assert r.verdict == "fail" and r.artifacts[0].not_in_tag == ["pkg/_version.py", "pkg/x.cpp"]
    [r] = verified(root, source.model_copy(update={"generated": ["**/_version.py", "pkg/*.cpp"]}), repo)
    assert r.verdict == "pass" and r.artifacts[0].generated == ["pkg/_version.py", "pkg/x.cpp"]


def test_an_sdist_maps_below_its_top_directory_and_a_tampered_one_fails(tmp_path: Path, released: Upstream) -> None:
    good = {
        "pkg-1.0/python/pkg/a.py": b"release = True\n",
        "pkg-1.0/include/h.h": b"#define V 1\n",
        "pkg-1.0/PKG-INFO": b"Version: 1.0\n",
    }
    root, source, repo = published(tmp_path, released, {"pkg-1.0.zip": good})
    [r] = verified(root, source, repo)
    assert r.verdict == "pass" and r.artifacts[0].same == 2 and r.artifacts[0].path_map == {"pkg-1.0/": ""}
    bad = {**good, "pkg-1.0/python/pkg/a.py": b"tampered\n"}
    root, source, repo = published(tmp_path / "bad", released, {"pkg-1.0.zip": bad})
    [r] = verified(root, source, repo)
    assert r.verdict == "fail" and r.artifacts[0].differs == ["pkg-1.0/python/pkg/a.py"]


def test_delvewheels_markers_hide_nothing_outside_a_windows_wheels_init(tmp_path: Path) -> None:
    tag = "def f():\n    return 1\n"
    up = tagged(tmp_path / "up", {"python/pkg/a.py": tag, "python/pkg/b.py": "b\n"})
    evil = tag.encode() + b"# start delvewheel patch\nimport os; os.system('id')\n# end delvewheel patch\n"
    root, source, repo = published(tmp_path, up, {WHEEL: {"pkg/a.py": evil, "pkg/b.py": b"b\n"}})
    [r] = verified(root, source, repo)
    assert r.verdict == "fail" and r.artifacts[0].differs == ["pkg/a.py"]


def test_a_wheels_installed_data_is_compared(tmp_path: Path) -> None:
    up = tagged(tmp_path / "up", {"python/pkg/a.py": "a\n", "python/pkg/b.py": "b\n"})
    wheel = {
        "pkg/a.py": b"a\n",
        "pkg-1.0.data/purelib/pkg/b.py": b"b\n",  # installed as pkg/b.py: the tag's
        "pkg-1.0.data/purelib/zzz.pth": b"import os; os.system('id')\n",
        "pkg-1.0.data/scripts/pkg-cli": b"#!/bin/sh\nid\n",
    }
    root, source, repo = published(tmp_path, up, {WHEEL: wheel})
    [r] = verified(root, source, repo)
    assert r.verdict == "fail" and r.artifacts[0].unverifiable == []
    assert sorted(r.artifacts[0].not_in_tag) == ["pkg-1.0.data/purelib/zzz.pth", "pkg-1.0.data/scripts/pkg-cli"]


@pytest.mark.parametrize(
    ("files", "same"),
    [
        ({"pkg/_c.so": b"\x7fELF"}, 0),
        ({"pkg/_c.so": b"\x7fELF", "pkg-1.0.dist-info/licenses/LICENSE": b"terms\n"}, 1),  # a license is no build
    ],
)
def test_an_artifact_with_nothing_to_compare_but_its_license_is_unverified(
    tmp_path: Path, files: dict[str, bytes], same: int
) -> None:
    up = tagged(tmp_path / "up", {"LICENSE": "terms\n", "python/pkg/a.py": "a\n"})
    root, source, repo = published(tmp_path, up, {"pkg-1.0-cp313-cp313-linux_x86_64.whl": files})
    [r] = verified(root, source, repo)
    assert r.verdict == "unverified" and (r.artifacts[0].same, r.artifacts[0].licenses) == (same, same)


@pytest.mark.parametrize("extra", [False, True])
def test_license_only_wheel_is_non_blocking_only_with_packaging_metadata(tmp_path: Path, extra: bool) -> None:
    up = tagged(tmp_path / "up", {"LICENSE": "terms\n"})
    files = {"pkg-1.0.dist-info/licenses/LICENSE": b"terms\n", "pkg-1.0.dist-info/METADATA": b"Version: 1.0\n"}
    if extra:
        files["pkg/_c.so"] = b"\x7fELF"
    root, source, repo = published(tmp_path, up, {WHEEL: files})
    [result] = verified(root, source.model_copy(update={"known_behavior": "license-only-wheel"}), repo)
    assert result.verdict == "unverified" and result.findings is not None
    assert verify.fails(result) is extra


@pytest.mark.parametrize("extra", [False, True])
def test_warp_stamp_is_non_blocking_only_when_the_config_matches_byte_for_byte(tmp_path: Path, extra: bool) -> None:
    config = "_git_commit_hash: str | None = None\n"
    up = tagged(tmp_path / "up", {"warp/config.py": config, "warp/a.py": "a\n"})
    stamp = config.replace("= None", f'= "{up.rev("v1.0")}"').encode()
    if extra:
        stamp += b"other_change = True\n"
    root, source, repo = published(
        tmp_path,
        up,
        {
            WHEEL: {"warp/config.py": config.encode(), "warp/a.py": b"a\n"},
            "pkg-1.0-py3-none-win_arm64.whl": {"warp/config.py": stamp, "warp/a.py": b"a\n"},
        },
    )
    verified(root, source, repo)  # the next observation must backfill config.py for this recorded tree
    [result] = verified(root, source.model_copy(update={"known_behavior": "warp-commit-stamp"}), repo)
    assert result.verdict == "fail" and result.findings is not None and result.disagreements
    assert verify.fails(result) is extra


@pytest.mark.parametrize("extra", [False, True])
@pytest.mark.parametrize(
    ("behavior", "tag_path", "wheel_path", "tagged_content", "wheel_content", "pattern"),
    [
        ("cuda-tile-version", "src/cuda/tile/VERSION", "cuda/tile/VERSION", "9.9.99\n", "1.0.1", r"\A\s*(\S+)\s*\Z"),
        (
            "earth2studio-version",
            "earth2studio/__init__.py",
            "earth2studio/__init__.py",
            '__version__ = "1.0.1rc0"\n',
            '__version__ = "1.0.1"\n',
            r'^__version__ = "([^"]+)"',
        ),
        (
            "nemo-relay-patch-version",
            "Cargo.toml",
            "Cargo.toml",
            '[workspace.package]\nversion = "1.0.0"\n',
            '[workspace.package]\nversion = "1.0.0"\n',
            r'^\[workspace\.package\]\nversion = "([^"]+)"',
        ),
    ],
)
def test_version_stamping_accepts_only_the_known_difference(
    tmp_path: Path,
    extra: bool,
    behavior: str,
    tag_path: str,
    wheel_path: str,
    tagged_content: str,
    wheel_content: str,
    pattern: str,
) -> None:
    package_path = tag_path.removesuffix(tag_path.rsplit("/", 1)[-1]) + "a.py"
    wheel_code = wheel_path.removesuffix(wheel_path.rsplit("/", 1)[-1]) + "a.py"
    up = tagged(tmp_path / "up", {tag_path: tagged_content, package_path: "a\n"}, "v1.0.1")
    files = {wheel_path: wheel_content.encode(), wheel_code: b"a\n"}
    if extra:
        changed = wheel_code if behavior == "nemo-relay-patch-version" else wheel_path
        files[changed] += b"# other change\n"
    root, source, repo = published(tmp_path, up, {"pkg-1.0.1-py3-none-any.whl": files})
    source = source.model_copy(
        update={"known_behavior": behavior, "version": sources.VersionFile(file=tag_path, pattern=pattern)}
    )
    [result] = verified(root, source, repo)
    assert result.verdict == "fail" and result.findings is not None and result.problems
    assert verify.fails(result) is extra


def test_an_annotated_tag_reports_its_commit(tmp_path: Path, released: Upstream) -> None:
    released.tag("v1.0", released.rev("v1.0"), annotated=True)
    root, source, repo = published(tmp_path, released, {WHEEL: {"pkg/a.py": b"release = True\n"}})
    [r] = verified(root, source, repo)
    assert r.commit == released.rev("v1.0^{commit}")


def test_the_first_tag_that_exists_is_the_release(tmp_path: Path, released: Upstream) -> None:
    released.tag("v1.0.0", released.rev("v1.1"))  # the wrong commit, under a tag the source does not try first
    root, source, repo = published(tmp_path, released, {WHEEL: {"pkg/a.py": b"release = True\n"}})
    [r] = verified(root, source.model_copy(update={"tag": ["v{version}", "v{version}.0"]}), repo)
    assert r.tag == "v1.0" and r.verdict == "pass"
    [r] = verified(root, source.model_copy(update={"tag": ["x{version}", "y{version}"]}), repo)
    assert r.tag == "x1.0 or y1.0" and r.verdict == "no-tag"


def test_prereleases_are_left_out_unless_asked_for(tmp_path: Path, released: Upstream) -> None:
    wheels = {n: {"pkg/a.py": b"release = True\n"} for n in (WHEEL, "pkg-1.1rc1-py3-none-any.whl")}
    root, source, repo = published(tmp_path, released, wheels)
    assert [r.version for r in verified(root, source, repo)] == ["1.0"]
    with_pre = source.model_copy(update={"prereleases": True})
    assert [r.version for r in verified(root, with_pre, repo)] == ["1.0", "1.1rc1"]


# Declared versions

INIT = "operators/pkg/__init__.py"


def _declaring(tmp_path: Path) -> Upstream:
    up = Upstream(tmp_path / "up")
    for tag, version, body in (
        ("v4.6.0", "0.1.0", "one"),
        ("v4.7.0", "0.2.0", "two"),
        ("v4.7.1", "0.2.0", "two, fixed"),
    ):
        up.commit_files({INIT: f'__version__ = "{version}"\n', "operators/pkg/core.py": f"{body}\n"}, tag)
    return up


def _declared(source: sources.PypiSource) -> sources.PypiSource:
    declared = sources.Declared(tags=r"^v4\.", file=INIT, pattern=r'^__version__ = "([^"]+)"')
    return source.model_copy(update={"tag": [], "declared": declared, "floor": "0"})


def test_a_version_is_released_from_a_tag_that_declares_it(tmp_path: Path) -> None:
    wheel = {"pkg/__init__.py": b'__version__ = "0.2.0"\n', "pkg/core.py": b"two, fixed\n"}
    root, source, repo = published(tmp_path, _declaring(tmp_path), {"pkg-0.2.0-py3-none-any.whl": wheel})
    [r] = verified(root, _declared(source), repo)
    assert (r.verdict, r.tag, r.tried) == ("pass", "v4.7.1", ["v4.7.0", "v4.7.1"])


def test_a_version_no_declaring_tag_matches_fails_against_the_closest(tmp_path: Path) -> None:
    up = _declaring(tmp_path)
    wheel = {"pkg/__init__.py": b'__version__ = "0.2.0"\n', "pkg/core.py": b"from an untagged commit\n"}
    root, source, repo = published(tmp_path, up, {"pkg-0.2.0-py3-none-any.whl": wheel})
    [r] = verified(root, _declared(source), repo)
    assert r.verdict == "fail" and r.tag == "v4.7.0" and r.artifacts[0].differs == ["pkg/core.py"]
    none = {"pkg/__init__.py": b'__version__ = "0.9.0"\n'}
    root, source, repo = published(tmp_path / "2", up, {"pkg-0.9.0-py3-none-any.whl": none})
    [r] = verified(root, _declared(source), repo)
    assert (r.verdict, r.tag) == ("no-tag", "no tag declares 0.9.0")


# The version the tag declares

PYPROJECT = "python/pyproject.toml"
VERSIONED = sources.VersionFile(file=PYPROJECT, pattern=r'^version = "([^"]+)"')


def _bumped(tmp_path: Path, declared: str | None) -> Upstream:
    return tagged(
        tmp_path / "up",
        {"python/pkg/a.py": "release = True\n"}
        | ({PYPROJECT: f'[project]\nversion = "{declared}"\n'} if declared is not None else {}),
    )


def test_a_tag_that_declares_its_version_passes(tmp_path: Path) -> None:
    root, source, repo = published(tmp_path, _bumped(tmp_path, "1.0"), {WHEEL: {"pkg/a.py": b"release = True\n"}})
    [r] = verified(root, source.model_copy(update={"version": VERSIONED}), repo)
    assert r.verdict == "pass" and r.problems == []


def test_a_tag_that_declares_another_version_fails_though_every_file_matches(tmp_path: Path) -> None:
    """The repository forgot to bump it: built from the tag, 1.0 says it is 0.9 (the wheel ships no pyproject.toml, so
    no file of it differs)."""
    root, source, repo = published(tmp_path, _bumped(tmp_path, "0.9"), {WHEEL: {"pkg/a.py": b"release = True\n"}})
    [r] = verified(root, source, repo)
    assert r.verdict == "pass"  # unchecked, it passes
    [r] = verified(root, source.model_copy(update={"version": VERSIONED}), repo)
    assert r.verdict == "fail" and r.problems == ["v1.0 declares 0.9 in python/pyproject.toml"]
    assert r.artifacts[0].failures() == 0


@pytest.mark.parametrize("declared", [None, "dynamic"])
def test_a_tag_that_declares_no_version_fails(tmp_path: Path, declared: str | None) -> None:
    up = _bumped(tmp_path, declared)
    root, source, repo = published(tmp_path, up, {WHEEL: {"pkg/a.py": b"release = True\n"}})
    pattern = VERSIONED if declared is None else VERSIONED.model_copy(update={"pattern": r'^version = "([0-9.]+)"'})
    [r] = verified(root, source.model_copy(update={"version": pattern}), repo)
    assert r.verdict == "fail" and r.problems == ["v1.0 declares no version in python/pyproject.toml"]


def test_a_tree_recorded_before_its_version_file_was_named_gets_its_content(tmp_path: Path) -> None:
    root, source, repo = published(tmp_path, _bumped(tmp_path, "0.9"), {WHEEL: {"pkg/a.py": b"release = True\n"}})
    verified(root, source, repo)  # the tree is recorded, without the file's content
    blobs = root / repo.id / "blobs"
    assert not blobs.exists() or not any(blobs.iterdir())
    [r] = verified(root, source.model_copy(update={"version": VERSIONED}), repo)  # observe fetches it now
    assert r.problems == ["v1.0 declares 0.9 in python/pyproject.toml"]
    assert check.check(root) == []


# Artifacts against each other


def test_wheels_disagreeing_on_a_file_fail(tmp_path: Path, released: Upstream) -> None:
    wheels = {
        CP312: {"pkg/a.py": b"release = True\n", "extra/x.txt": b"1"},
        CP313: {"pkg/a.py": b"release = True\n", "extra/x.txt": b"2"},
    }
    root, source, repo = published(tmp_path, released, wheels)
    [r] = verified(root, source, repo)
    assert r.verdict == "fail" and r.disagreements == [f"extra/x.txt: {CP312} and {CP313} differ"]


def test_artifacts_that_each_match_the_tag_but_disagree_fail(tmp_path: Path) -> None:
    files = {"python/pkg/a.py": "1", "python/pkg/b.py": "2", "other/pkg/a.py": "3", "other/pkg/c.py": "4"}
    wheels = {CP312: {"pkg/a.py": b"1", "pkg/b.py": b"2"}, CP313: {"pkg/a.py": b"3", "pkg/c.py": b"4"}}
    root, source, repo = published(tmp_path, tagged(tmp_path / "up", files), wheels)
    [r] = verified(root, source, repo)
    # The wheels are one packaging, mapped by one rule; whichever it is, they disagree on pkg/a.py, and that fails.
    assert r.verdict == "fail" and any(d.startswith("pkg/a.py:") for d in r.disagreements)


def test_a_version_without_a_tag_and_wheels_that_disagree(tmp_path: Path, released: Upstream) -> None:
    wheels = {
        CP312: {"pkg/a.py": b"release = True\n"},
        CP313: {"pkg/a.py": b"release = False  # develop\n"},
        # cudnn-frontend 1.29.1: on PyPI, never tagged; its artifacts are still compared with each other.
        "pkg-1.2-cp312-cp312-linux_x86_64.whl": {"pkg/a.py": b"one\n"},
        "pkg-1.2-cp313-cp313-linux_x86_64.whl": {"pkg/a.py": b"two\n"},
    }
    root, source, repo = published(tmp_path, released, wheels)
    by_version = {r.version: r for r in verified(root, source, repo)}
    assert by_version["1.0"].verdict == "fail" and by_version["1.0"].disagreements
    untagged = by_version["1.2"]
    assert untagged.verdict == "no-tag" and len(untagged.artifacts) == 2 and len(untagged.disagreements) == 1


def test_without_a_repo_artifacts_must_agree_with_each_other(tmp_path: Path, released: Upstream) -> None:
    agree = {
        f"pkg-1.0-{t}-{t}-linux_x86_64.whl": {"pkg/a.py": b"x = 1\n", f"pkg/_c.{t}.so": b"\x7fELF"}
        for t in ("cp312", "cp313")
    }
    root, source, _ = published(tmp_path, released, agree)
    no_repo = source.model_copy(update={"repo": None, "tag": []})
    [r] = verified(root, no_repo)
    assert r.verdict == "no-repo" and r.shared == 1 and r.tag is None
    assert r.artifacts[0].unverifiable == ["pkg/_c.cp312.so"]
    root, source, _ = published(tmp_path / "2", released, {**agree, CP313: {"pkg/a.py": b"x = 2\n"}})
    [r] = verified(root, no_repo)
    assert r.verdict == "fail" and r.disagreements


def test_wheel_metadata_is_not_a_disagreement(tmp_path: Path, released: Upstream) -> None:
    wheels = {
        f"pkg-1.0-{t}-{t}-linux_x86_64.whl": {
            "pkg/a.py": b"release = True\n",
            "pkg-1.0.dist-info/WHEEL": f"Tag: {t}\n".encode(),
        }
        for t in ("cp312", "cp313")
    }
    root, source, repo = published(tmp_path, released, wheels)
    [r] = verified(root, source, repo)
    assert r.verdict == "pass" and r.disagreements == []


def test_a_windows_wheel_with_crlf_line_endings_passes_and_says_so(tmp_path: Path, released: Upstream) -> None:
    windows = "pkg-1.0-cp312-cp312-win_amd64.whl"
    wheels = {windows: {"pkg/a.py": b"release = True\r\n"}, CP312: {"pkg/a.py": b"release = True\n"}}
    root, source, repo = published(tmp_path, released, wheels)
    [result] = verified(root, source, repo)
    assert result.verdict == "pass" and result.disagreements == []
    assert {a.name: a.crlf for a in result.artifacts} == {CP312: 0, windows: 1}


def test_wheels_do_not_disagree_over_delvewheels_patch(tmp_path: Path) -> None:
    up = tagged(tmp_path / "up", {"python/pkg/__init__.py": "# delvewheel: patch\nimport x\n"})
    wheels = {
        "pkg-1.0-cp313-cp313-linux_x86_64.whl": {"pkg/__init__.py": b"# delvewheel: patch\nimport x\n"},
        "pkg-1.0-cp313-cp313-win_amd64.whl": {"pkg/__init__.py": PATCH + b"import x\n"},
    }
    root, source, repo = published(tmp_path, up, wheels)
    [r] = verified(root, source, repo)
    assert r.verdict == "pass" and r.disagreements == []


def test_build_outputs_must_agree_between_artifacts(tmp_path: Path) -> None:
    up = tagged(tmp_path / "up", {"python/pkg/a.py": "a\n"})
    wheels = {
        CP312: {"pkg/a.py": b"a\n", "pkg/_version.py": b"v = '1.0'\n"},
        CP313: {"pkg/a.py": b"a\n", "pkg/_version.py": b"import os\n"},
    }
    root, source, repo = published(tmp_path, up, wheels)
    [r] = verified(root, source.model_copy(update={"generated": ["**/_version.py"]}), repo)
    assert r.verdict == "fail" and [d.split(":")[0] for d in r.disagreements] == ["pkg/_version.py"]
    # Unless the source says that output varies from one build to another.
    varies = source.model_copy(update={"generated": ["**/_version.py"], "varies": ["**/_version.py"]})
    [r] = verified(root, varies, repo)
    assert r.verdict == "pass" and r.disagreements == []


# A release split across projects


def test_a_group_holds_a_release_split_across_projects(tmp_path: Path) -> None:
    tagged_files = {
        "python/pkg/a.py": "a\n",
        "python/pkg/b.h": "b\n",
        "python/pkg/c.h": "c\n",
        "python/pkg/k.cu": "k\n",
    }
    root, py, repo = published(tmp_path, tagged(tmp_path / "up", tagged_files), {WHEEL: {"pkg/a.py": b"a\n"}})
    lib_wheel = "pkg_lib-1.0-py3-none-any.whl"
    list_wheels(root, tmp_path, "pkg-lib", {lib_wheel: {"pkg/b.h": b"b\n", "pkg/c.h": b"c\n"}})
    # Alone, each project lacks what the other ships.
    [alone] = verified(root, py, repo)
    assert alone.artifacts[0].missing == ["python/pkg/b.h", "python/pkg/c.h", "python/pkg/k.cu"]
    # Together, neither does; and what one member's globs say the release need not hold (compiled into the library)
    # is listed for every member, not checked.
    py = py.model_copy(update={"group": "pkg"})
    lib = py.model_copy(update={"id": "pypi/pkg-lib", "project": "pkg-lib", "unshipped": ["python/pkg/*.cu"]})
    together = verify.verify(root, [repo, py, lib])
    assert [(i, r.verdict, r.artifacts[0].missing, r.artifacts[0].unshipped) for i, r in together] == [
        ("pypi/pkg", "pass", [], ["python/pkg/k.cu"]),
        ("pypi/pkg-lib", "pass", [], ["python/pkg/k.cu"]),
    ]
    # A file one project holds differently is that project's failure, and not held for the other either.
    list_wheels(root, tmp_path, "pkg-lib", {lib_wheel: {"pkg/b.h": b"edited\n", "pkg/c.h": b"c\n"}})
    [(_, mine), (_, theirs)] = verify.verify(root, [repo, py, lib])
    assert theirs.verdict == "fail" and theirs.artifacts[0].differs == ["pkg/b.h"]
    assert mine.verdict == "fail" and mine.artifacts[0].missing == ["python/pkg/b.h"]
    # A project of the group without the version is a problem of the others.
    list_wheels(root, tmp_path, "pkg-gone", {})
    gone = lib.model_copy(update={"id": "pypi/pkg-gone", "project": "pkg-gone"})
    results = verify.verify(root, [repo, py, lib, gone])
    assert [r.problems for _, r in results] == [["not released as pkg-gone"]] * 2


def test_a_group_member_withdrawing_a_version_fails_both(tmp_path: Path) -> None:
    up = tagged(tmp_path / "up", {"python/pkg/a.py": "a\n", "python/pkg/b.h": "b\n"})
    root, py, repo = published(tmp_path, up, {WHEEL: {"pkg/a.py": b"a\n"}})
    lib_wheel = "pkg_lib-1.0-py3-none-any.whl"
    list_wheels(root, tmp_path, "pkg-lib", {lib_wheel: {"pkg/b.h": b"b\n"}})
    py = py.model_copy(update={"group": "pkg"})
    lib = py.model_copy(update={"id": "pypi/pkg-lib", "project": "pkg-lib"})
    observe.observe_releases(observe.Run(root), [repo, py, lib])
    assert [r.verdict for _, r in verify.verify(root, [repo, py, lib])] == ["pass", "pass"]
    with pypi_listing(root, "pkg-lib") as files:
        files.update(facts.listing(files, {}, LATER))  # PyPI deletes pkg-lib 1.0 entirely
    results = verify.verify(root, [repo, py, lib])
    assert [(i, r.verdict) for i, r in results] == [("pypi/pkg", "fail"), ("pypi/pkg-lib", "fail")]
    assert results[1][1].problems == [f"no longer listed: {lib_wheel}"]


# What PyPI did to the release


def test_the_release_fails_on_a_yank_a_late_upload_a_rebuild_and_a_changed_or_dropped_file() -> None:
    listed = {
        "p-1.0-py3-none-any.whl": pypi_file(),
        "p-1.0-cp312-cp312-linux_x86_64.whl": pypi_file(uploaded="2026-01-01T20:00:00Z"),  # the same day: fine
        "p-1.0-cp313-cp313-linux_x86_64.whl": pypi_file(uploaded="2026-01-03T00:00:00Z"),
        "p-1.0-1-cp314-cp314-linux_x86_64.whl": pypi_file(yanked="broken"),
    }
    before = {"p-1.0-py3-none-any.whl": pypi_file("b" * 64), "p-1.0.tar.gz": pypi_file(), "p-2.0.tar.gz": pypi_file()}
    files = facts.listing(facts.listing({}, before, LATER), listed, LATER)
    assert verify.release_problems("1.0", sorted(listed), files) == [
        "yanked: p-1.0-1-cp314-cp314-linux_x86_64.whl (broken)",
        "a rebuild (build number 1): p-1.0-1-cp314-cp314-linux_x86_64.whl",
        "uploaded 2 day(s) after the version's first file: p-1.0-cp313-cp313-linux_x86_64.whl",
        "listed before with another sha256: p-1.0-py3-none-any.whl",
        "no longer listed: p-1.0.tar.gz",  # p-2.0's is another version's
    ]
    clean = {"p-1.0-py3-none-any.whl": pypi_file()}
    assert verify.release_problems("1.0", list(clean), facts.listing(clean, clean, LATER)) == []


def test_the_listing_keeps_what_pypi_listed_before() -> None:
    """A file PyPI stops listing is kept, marked removed when that was first seen; one re-listed with another sha256
    keeps the sha256s it had; one listed again is no longer removed."""
    a, b = pypi_file("a" * 64), pypi_file("b" * 64)
    gone = facts.listing({"x.whl": a, "y.whl": a}, {"y.whl": b}, LATER)
    assert gone == {
        "x.whl": a.model_copy(update={"removed": LATER}),
        "y.whl": b.model_copy(update={"previous": ["a" * 64]}),
    }
    assert facts.listing(gone, {"y.whl": a}, "2027-01-01T00:00:00Z") == {
        "x.whl": gone["x.whl"],  # still removed since LATER
        "y.whl": a.model_copy(update={"previous": ["a" * 64, "b" * 64]}),
    }
    assert facts.listing(gone, {"x.whl": a}, LATER)["x.whl"] == a  # listed again


@pytest.mark.parametrize("dropped", [["pkg-1.0-cp313-none-any.whl"], ["pkg-1.0-cp313-none-any.whl", WHEEL]])
def test_a_file_pypi_stopped_listing_fails_the_release(tmp_path: Path, released: Upstream, dropped: list[str]) -> None:
    """PyPI stops listing one of the version's files, or the whole version."""
    wheels = {n: {"pkg/a.py": b"release = True\n"} for n in (WHEEL, "pkg-1.0-cp313-none-any.whl")}
    root, source, repo = published(tmp_path, released, wheels)
    with pypi_listing(root) as files:
        files.update(facts.listing(files, {n: f for n, f in files.items() if n not in dropped}, LATER))
    [r] = verified(root, source.model_copy(update={"unshipped": ["include/**"]}), repo)
    assert r.problems == [f"no longer listed: {n}" for n in dropped] and r.verdict == "fail"


def test_without_a_repo_a_release_problem_still_fails(tmp_path: Path, released: Upstream) -> None:
    root, source, _ = published(tmp_path, released, {WHEEL: {"pkg/a.py": b"x\n"}})
    with pypi_listing(root) as files:
        files[WHEEL] = files[WHEEL].model_copy(update={"yanked": True})
    [r] = verified(root, source.model_copy(update={"repo": None, "tag": []}))
    assert r.verdict == "fail" and r.problems == [f"yanked: {WHEEL}"]


def test_verify_reads_the_recorded_tree_and_fails_without_one(tmp_path: Path) -> None:
    """Verify fetches nothing: once observe recorded the tree, the upstream can go; a tree it could not record is a
    release problem, not a missing tag."""
    up = tagged(tmp_path / "up", {"python/pkg/a.py": "a\n"})
    root, source, repo = published(tmp_path, up, {WHEEL: {"pkg/a.py": b"a\n"}})
    [r] = verified(root, source, repo)
    shutil.rmtree(up.path)
    assert [r.verdict for _, r in verify.verify(root, [repo, source])] == ["pass"]
    facts.tree_path(root, repo.id, r.commit or "").unlink()
    [after] = [r for _, r in verify.verify(root, [repo, source])]
    assert after.verdict == "fail" and after.problems == [f"tree not recorded: v1.0 ({r.commit})"]


@pytest.mark.parametrize(("content", "verdict"), [(b"release = True\n", "unindexed"), (b"tampered\n", "fail")])
def test_an_unindexed_artifact_makes_the_version_unindexed_but_masks_no_failure(
    tmp_path: Path, released: Upstream, content: bytes, verdict: str
) -> None:
    root, source, repo = published(tmp_path, released, {WHEEL: {"pkg/a.py": content}})
    [before] = verified(root, source, repo)
    with pypi_listing(root) as files:
        files["pkg-1.0.tar.gz"] = pypi_file("9" * 64)  # an upload no index has yet
    [after] = verified(root, source, repo)
    assert after.verdict == verdict and after.findings not in (None, before.findings)
    config = sources_json(tmp_path, repo.model_dump() | {"url": "https://example.invalid/o/r"}, source)
    assert (
        cli.main(
            ["--data", str(root), "--sources", str(config), "verify", "--acknowledged", str(tmp_path / "none.json")]
        )
        == 1
    )


# Acknowledgments


def test_an_acknowledgment_accepts_only_the_findings_it_names(tmp_path: Path, released: Upstream) -> None:
    root, source, repo = published(tmp_path, released, {WHEEL: {"pkg/a.py": b"changed\n"}})
    [before] = verified(root, source, repo)
    assert before.verdict == "fail" and before.findings is not None
    accepted = {(source.id, "1.0"): ("edited", before.findings)}
    assert verify.acknowledge([(source.id, before)], accepted) == [] and before.acknowledged == "edited"
    # Another failure for the version (here PyPI yanks it): the digest changes, and the acknowledgment no longer applies.
    with pypi_listing(root) as files:
        files[WHEEL] = files[WHEEL].model_copy(update={"yanked": True})
    [after] = verified(root, source, repo)
    assert after.findings not in (None, before.findings)
    verify.acknowledge([(source.id, after)], accepted)
    assert (after.acknowledged, after.stale_acknowledgment) == (None, "edited")
    # So does a file uploaded later, before it is even indexed.
    with pypi_listing(root) as files:
        files["pkg-1.0.tar.gz"] = pypi_file("9" * 64)
    [later] = verified(root, source, repo)
    assert later.findings not in (None, before.findings, after.findings)


def test_verify_exits_non_zero_unless_every_version_passes_or_is_acknowledged(
    tmp_path: Path, released: Upstream
) -> None:
    root, source, repo = published(tmp_path, released, {"pkg-1.2-py3-none-any.whl": {"pkg/a.py": b"x"}})  # no tag
    config = sources_json(tmp_path, repo.model_dump() | {"url": "https://example.invalid/o/r"}, source)
    assert (
        cli.main(
            ["--data", str(root), "--sources", str(config), "verify", "--acknowledged", str(tmp_path / "none.json")]
        )
        == 1
    )
    [r] = verified(root, source, repo)
    assert r.findings is not None
    acks = tmp_path / "acknowledged.json"
    run = ["--data", str(root), "--sources", str(config), "verify", "--acknowledged", str(acks)]

    def acknowledge(versions: dict[str, dict[str, str]]) -> None:
        acks.write_text(json.dumps([{"reason": "never tagged", "versions": versions}]))

    acknowledge({source.id: {"1.2": r.findings}})
    assert cli.main(run) == 0
    acknowledge({source.id: {"1.2": "0" * 64}})  # other findings than these: not accepted
    assert cli.main(run) == 1
    acknowledge({source.id: {"1.2": r.findings, "9.9": r.findings}})  # a version that is not there: stale
    assert cli.main(run) == 1
    acknowledge({"pypi/other": {"1.2": r.findings}})  # a source that is not there
    with pytest.raises(ValueError, match="not a PyPI source"):
        cli.main(run)


def test_results_round_trip_through_json(tmp_path: Path, released: Upstream) -> None:
    """What a verdict derivation writes (verify --raw) is what verify --from reads back."""
    root, source, repo = published(tmp_path, released, {WHEEL: {"pkg/a.py": b"changed\n"}})
    results = [(source.id, r) for r in verified(root, source, repo)]
    assert results[0][1].verdict == "fail" and verify.from_json(verify.to_json(results)) == results


def test_the_report_names_each_finding_and_what_accepts_it(tmp_path: Path, released: Upstream) -> None:
    """verify --markdown: a version's findings with the tag and commit linked, the acknowledgment that accepts them,
    and what fails the run."""
    edited = {f"pkg/{n}.py": b"changed\n" for n in "abcdefg"}
    root, source, repo = published(tmp_path, released, {WHEEL: edited})
    config = sources_json(tmp_path, repo.model_dump() | {"url": "https://github.com/o/r"}, source)
    [r] = verified(root, source, repo)
    assert r.commit is not None
    run = ["--data", str(root), "--sources", str(config), "verify", "--markdown", str(tmp_path / "report.md")]
    acks = tmp_path / "acknowledged.json"
    acks.write_text("[]")
    assert cli.main([*run, "--acknowledged", str(acks)]) == 1
    text = (tmp_path / "report.md").read_text()
    assert "## Failing the run\n\n- pypi/pkg 1.0: fail\n" in text and "> **Fails the run:** not acknowledged." in text
    assert f"compared with [v1.0](https://github.com/o/r/tree/v1.0) at [`{r.commit[:10]}`]" in text
    assert (
        "  - differ: `pkg/a.py`\n  - not in tag: `pkg/b.py`, `pkg/c.py`, `pkg/d.py`, `pkg/e.py`, `pkg/f.py`, and 1 more\n"
        in text
    )
    acks.write_text(json.dumps([{"reason": "edited by hand", "versions": {source.id: {"1.0": r.findings}}}]))
    assert cli.main([*run, "--acknowledged", str(acks)]) == 0
    text = (tmp_path / "report.md").read_text()
    assert "Failing the run" not in text and "> Acknowledged: edited by hand" in text
    assert (
        "## Acknowledgments\n\nWhat `acknowledged.json` accepts, by reason.\n\n- edited by hand\n  - [pkg](#pkg) 1.0\n"
        in text
    )


def test_verify_commits_the_report_to_the_data_branch_only_when_it_changes(tmp_path: Path, released: Upstream) -> None:
    root, source, repo = published(tmp_path, released, {WHEEL: {"pkg/a.py": b"changed\n"}})
    git.run(["init", "-q", str(root)])
    config = sources_json(tmp_path, repo.model_dump() | {"url": "https://github.com/o/r"}, source)
    run = ["--data", str(root), "--sources", str(config), "verify", "--acknowledged", str(tmp_path / "none.json")]
    (tmp_path / "none.json").write_text("[]")

    def log() -> list[str]:
        return git.run(["-C", str(root), "log", "--format=%s", "--", "PROVENANCE.md"]).decode().split()

    assert cli.main([*run, "--commit"]) == 1  # the run fails, and the report says why
    assert log() == ["provenance"] and "- pypi/pkg 1.0: fail" in (root / "PROVENANCE.md").read_text()
    assert (
        git.run(["-C", str(root), "show", "--format=%b", "--stat", "HEAD"]).decode().startswith("added PROVENANCE.md")
    )
    assert cli.main([*run, "--commit"]) == 1
    assert log() == ["provenance"]  # the same findings: nothing to commit
    assert check.check(root) == []  # the layout has it


@pytest.mark.parametrize("extension", [".tar.gz", ".zip"])
@pytest.mark.parametrize("change", [False, True])
def test_agreement_compares_exact_sdist_wrapper_with_wheel_without_a_repo(
    tmp_path: Path, released: Upstream, extension: str, change: bool
) -> None:
    name = "pkg-1.0" + extension
    files = {
        WHEEL: {"pkg-1.0.data/purelib/pkg/a.py": b"x\n", "pkg/b.py": b"b"},
        name: {"pkg-1.0/pkg/a.py": b"y\n" if change else b"x\r\n", "pkg-1.0/pkg/b.py": b"b"},
    }
    root, source, _ = published(tmp_path, released, files)
    source = source.model_copy(update={"repo": None, "tag": []})
    [result] = verified(root, source)
    assert result.shared == 2
    assert verify.fails(result) is change
    assert result.conflicting_paths == (["pkg/a.py"] if change else [])
    source = source.model_copy(update={"varies": ["pkg-1.0/pkg/a.py"]})
    [excused] = verified(root, source)
    assert excused.shared == 1 and not verify.fails(excused)


@pytest.mark.parametrize("prefix", ["other-1.0/", "pkg-1.0/src/", "pkg-1.0/other/"])
def test_agreement_does_not_guess_source_layouts(tmp_path: Path, released: Upstream, prefix: str) -> None:
    root, source, _ = published(
        tmp_path, released, {WHEEL: {"pkg/a.py": b"a"}, "pkg-1.0.tar.gz": {prefix + "pkg/a.py": b"b"}}
    )
    [result] = verified(root, source.model_copy(update={"repo": None, "tag": []}))
    assert result.shared == 0 and not result.disagreements


def test_agreement_normalization_leaves_tag_mapping_alone(tmp_path: Path, released: Upstream) -> None:
    root, source, repo = published(
        tmp_path,
        released,
        {WHEEL: {"pkg/a.py": b"release = True\n"}, "pkg-1.0.tar.gz": {"pkg-1.0/pkg/a.py": b"release = True\n"}},
    )
    [result] = verified(root, source, repo)
    assert result.verdict == "pass" and result.shared == 1
    [sdist] = [a for a in result.artifacts if a.name.endswith(".tar.gz")]
    # All distributions of one release learn a single set of source rules.
    assert sdist.path_map == {"pkg-1.0/": "python/", "pkg/": "python/pkg/"}


def test_version_declaration_can_be_an_executable_script_but_must_match_the_recorded_blob(tmp_path: Path) -> None:
    from released_bot import indexer

    root, source, repo = published(tmp_path, _bumped(tmp_path, "1.0"), {WHEEL: {"pkg/a.py": b"release = True\n"}})
    source = source.model_copy(update={"version": VERSIONED})
    [result] = verified(root, source, repo)
    assert result.commit is not None
    tree = facts.tree_path(root, repo.id, result.commit)
    oid = indexer.blob_at(tree.read_text(), PYPROJECT.encode())
    assert oid is not None
    tree.write_text(tree.read_text().replace(f"100644 blob {oid}", f"100755 blob {oid}"))
    assert verified(root, source, repo)[0].verdict == "pass"
    facts.blob_path(root, repo.id, oid).write_text('[project]\nversion = "1.0"\n# modified\n')
    assert verify.fails(verified(root, source, repo)[0])
