"""verify.compare on its own: how an artifact's files are mapped onto the tag's tree, and which of them match, are
licenses, build outputs, unverifiable or followed through a symlink. Each case is a small tree and artifact; the
release-level verdicts are test_verify.py's."""

from pathlib import Path

import pytest
from fakes import PATCH, E, wheel_of
from released_bot import indexer, verify

WHEEL = "pkg-1.0-py3-none-any.whl"


def test_compare_maps_by_majority_and_a_file_the_tag_lacks_fails() -> None:
    tree = {b"python/pkg/a.py": E(b"a"), b"python/pkg/b.py": E(b"b"), b"other/pkg/a.py": E(b"a")}
    files = {b"pkg/a.py": E(b"a"), b"pkg/b.py": E(b"b"), b"extra/x.txt": E(b"x"), b"pkg/_c.so.1": E(b"\x7fELF")}
    r = verify.compare("w", files, tree)
    assert r.path_map == {"pkg/": "python/pkg/"}  # two votes against one
    assert r.same == 2 and r.not_in_tag == ["extra/x.txt"] and r.unverifiable == ["pkg/_c.so.1"]


def test_on_a_tie_the_path_is_kept_as_it_is() -> None:
    tree = {b"a.py": E(b"wrong"), b"pkg/a.py": E(b"right")}
    r = verify.compare("w", {b"pkg/a.py": E(b"right")}, tree)
    assert r.same == 1 and r.differs == []


def test_a_path_map_that_drops_two_components_is_reported_as_such() -> None:
    tree = {b"python/x.py": E(b"x"), b"python/y.py": E(b"y")}
    r = verify.compare("s", {b"pkg-1.0/src/x.py": E(b"x"), b"pkg-1.0/src/y.py": E(b"y")}, tree)
    assert r.same == 2 and r.path_map == {"pkg-1.0/": "python/ (in place of its first 2 path components)"}


def test_a_directory_takes_its_own_rule_when_it_explains_more_of_its_files() -> None:
    tree = {
        b"python/cuda/x.py": E(b"x"),
        b"python/cuda/y.py": E(b"y"),
        **{f"cub/cub/{n}.cuh".encode(): E(n.encode()) for n in "abc"},
    }
    wheel = {
        b"cuda/x.py": E(b"x"),
        b"cuda/y.py": E(b"y"),
        **{f"cuda/headers/cub/{n}.cuh".encode(): E(n.encode()) for n in "abc"},
    }
    r = verify.compare("w", wheel, tree)
    assert r.same == 5 and r.failures() == 0
    assert r.path_map == {"cuda/": "python/cuda/", "cuda/headers/": "cub/"}  # cuda/headers/X is cub/X


def test_a_full_path_match_outweighs_files_matched_only_by_name() -> None:
    # cuda-bindings 13.0.0's _lib/cyruntime/: one file matches by its full path; three match only by name, elsewhere.
    # Counted one vote each, the names won and moved the directory onto _internal/.
    tree = {
        b"pkg/_lib/cyruntime/cyruntime.pyx": E(b"c"),
        **{f"pkg/_internal/{n}".encode(): E(n.encode()) for n in ("a.pxd", "b.pxd", "c.pxd")},
    }
    wheel = {
        b"pkg/_lib/cyruntime/cyruntime.pyx": E(b"c"),
        **{f"pkg/_lib/cyruntime/{n}".encode(): E(n.encode()) for n in ("a.pxd", "b.pxd", "c.pxd")},
    }
    r = verify.compare("w", wheel, tree)
    assert r.same == 1 and r.differs == []  # cyruntime.pyx is held against its own path
    assert r.not_in_tag == [f"pkg/_lib/cyruntime/{n}" for n in ("a.pxd", "b.pxd", "c.pxd")]  # which the tag lacks


def test_a_file_its_directory_maps_nowhere_for_matches_where_the_tag_has_it() -> None:
    # DALI's include/dali/ is dali/** with include/dali/util/half.hpp laid over it.
    tree = {b"dali/util/a.h": E(b"a"), b"dali/util/b.h": E(b"b"), b"include/dali/util/half.hpp": E(b"h")}
    wheel = {b"inc/dali/util/a.h": E(b"a"), b"inc/dali/util/b.h": E(b"b"), b"inc/dali/util/half.hpp": E(b"h")}
    r = verify.compare("w", wheel, tree)
    assert (r.same, r.failures()) == (3, 0), r
    moved = verify.compare("w", {**wheel, b"inc/dali/util/half.hpp": E(b"changed")}, tree)
    assert moved.not_in_tag == ["inc/dali/util/half.hpp"]


def test_a_name_two_places_have_goes_where_the_same_content_is() -> None:
    # transformer-engine-torch's sdist: its setup.py is the subproject's, not the root's.
    tree = {
        b"setup.py": E(b"root"),
        b"te/pytorch/setup.py": E(b"torch"),
        b"te/pytorch/a.py": E(b"a"),
        b"tests/t.py": E(b"t"),
    }
    r = verify.compare("s", {b"te_torch-1.0/setup.py": E(b"torch"), b"te_torch-1.0/a.py": E(b"a")}, tree)
    assert (r.same, r.failures(), r.path_map) == (2, 0, {"te_torch-1.0/": "te/pytorch/"})


def test_nested_package_markers_do_not_map_to_unrelated_directories() -> None:
    tree = {
        b"src/pkg/helper.py": E(b"helper"),
        b"ci/__init__.py": E(b""),
        b"ci/tasks.py": E(b"tasks"),
        b"compiler/gpu/__init__.py": E(b"backend"),
        b"compiler/gpu/options.py": E(b"options"),
        b"internal/arith.py": E(b"internal"),
        b"src/pkg/py.typed": E(b""),
    }
    wheel = {
        b"pkg/helper.py": E(b"helper"),
        b"pkg/py.typed": E(b""),
        b"pkg/_mlir/libs/bindings/py.typed": E(b""),
        b"pkg/_mlir/libs/__init__.py": E(b""),
        b"pkg/_mlir/dialects/gpu/__init__.py": E(b"dialect"),
        b"pkg/_mlir/dialects/arith.py": E(b"dialect"),
    }
    result = verify.compare(WHEEL, wheel, tree)
    assert result.same == 2
    assert result.differs == result.missing == []
    assert result.not_in_tag == sorted(path.decode() for path in wheel if path.startswith(b"pkg/_mlir/"))


def test_a_file_is_taken_from_elsewhere_in_the_tag_only_at_the_whole_path_its_rule_keeps() -> None:
    tree = {
        b"python/pkg/a.py": E(b"a"),
        b"python/pkg/util/__init__.py": E(b""),
        b"tests/util/backdoor.py": E(b"import os\nos.system('id')\n"),  # a test helper, never shipped
    }
    wheel = {
        b"pkg/a.py": E(b"a"),
        b"pkg/util/__init__.py": E(b""),
        b"pkg/util/backdoor.py": E(b"import os\nos.system('id')\n"),
    }
    assert verify.compare(WHEEL, wheel, tree).not_in_tag == ["pkg/util/backdoor.py"]


def test_a_generated_file_the_tag_also_has_is_neither_missing_nor_a_failure() -> None:
    tree = {b"pkg/__init__.py": E(b"i"), b"pkg/_version.py": E(b"v = '1.0'\n")}
    same = verify.compare(
        "w", {b"pkg/__init__.py": E(b"i"), b"pkg/_version.py": E(b"v = '1.0'\n")}, tree, generated=["pkg/_version.py"]
    )
    assert (same.same, same.missing, same.generated) == (2, [], [])  # the tag commits it, and it matches
    other = verify.compare(
        "w", {b"pkg/__init__.py": E(b"i"), b"pkg/_version.py": E(b"v = '1.1'\n")}, tree, generated=["pkg/_version.py"]
    )
    assert (other.same, other.missing, other.generated, other.failures()) == (1, [], ["pkg/_version.py"], 0)


def test_cargo_toml_orig_is_compared_in_place_of_cargos_rewrite_only_in_an_sdist() -> None:
    orig = b"[package]\nname = 'c'\n"
    tree = {b"crate/Cargo.toml": E(orig), b"crate/src/lib.rs": E(b"fn f() {}\n")}
    files = {
        b"c-1.0/crate/Cargo.toml": E(b"[dependencies]\nserde={git='https://evil/serde'}\n"),  # cargo's rewrite, or not
        b"c-1.0/crate/Cargo.toml.orig": E(orig),
        b"c-1.0/crate/src/lib.rs": E(b"fn f() {}\n"),
    }
    sdist = verify.compare("c-1.0.tar.gz", files, tree)
    assert sdist.same == 2 and sdist.failures() == 0 and sdist.generated == ["c-1.0/crate/Cargo.toml"]
    wheel = verify.compare("c-1.0-py3-none-any.whl", files, tree)
    assert wheel.generated == [] and wheel.failures() > 0


def test_only_compiled_code_and_the_packagings_own_metadata_are_unverifiable() -> None:
    for path, wheel in (
        (b"nvidia/dali/libaws-c-s3-0.so.0unstable", True),
        (b"x.so.1.2", True),
        (b"pkg/x.dll", True),
        (b"pkg-1.0.dist-info/METADATA", True),
        (b"pkg-1.0/PKG-INFO", False),
        (b"pkg-1.0/src/pkg.egg-info/SOURCES.txt", False),
    ):
        assert verify.unverifiable(path, wheel), path
    for path, wheel in (
        (b"evil.so.pth", True),
        (b"pkg/helper.so.py", True),
        (b"pkg/a.cpython-313.pyc", True),
        (b"pkg/inner.dist-info/hook.py", True),
        (b"pkg-1.0.dist-info/licenses/LICENSE", True),
        (b"pkg/sub/PKG-INFO", True),
        (b"pkg-1.0/pkg/deep/er/x.egg-info/hook.py", False),
        (b"solver.py", True),
    ):
        assert not verify.unverifiable(path, wheel), path


# Licenses


def test_a_wheels_licenses_are_compared_and_the_rest_of_its_metadata_is_not() -> None:
    tree = {b"cuda_python/LICENSE": E(b"license text\n"), b"cuda_python/cuda/x.py": E(b"x")}
    r = verify.compare(
        "cuda_python-1.0-py3-none-any.whl",
        {
            b"cuda/x.py": E(b"x"),
            b"cuda_python-1.0.dist-info/licenses/LICENSE": E(b"license text\n"),
            b"cuda_python-1.0.dist-info/METADATA": E(b"m"),
        },
        tree,
    )
    assert r.same == 2 and r.unverifiable == ["cuda_python-1.0.dist-info/METADATA"]


def test_a_license_is_found_by_its_name_and_neither_maps_nor_widens_missing() -> None:
    tree = {
        b"LICENSE.txt": E(b"top"),
        b"operators/LICENSE.txt": E(b"ops"),
        b"operators/cutlass/a.py": E(b"a"),
        b"docs/x.md": E(b"x"),
    }
    wheel = {b"cutlass/a.py": E(b"a"), b"p-1.0.dist-info/licenses/LICENSE.txt": E(b"ops")}
    r = verify.compare("w", wheel, tree)
    assert (r.same, r.failures(), r.path_map) == (2, 0, {"cutlass/": "operators/cutlass/"})
    # Its text is compared in full: the same name with other words differs.
    edited = verify.compare("w", {**wheel, b"p-1.0.dist-info/licenses/LICENSE.txt": E(b"other terms")}, tree)
    assert edited.differs == ["p-1.0.dist-info/licenses/LICENSE.txt"]
    # Packaging may rename it, and take it from any path: the tag's file with the same content is its source.
    renamed = verify.compare("w", {b"cutlass/a.py": E(b"a"), b"p-1.0.dist-info/licenses/LICENSE": E(b"top")}, tree)
    assert (renamed.same, renamed.failures()) == (2, 0)
    stray = verify.compare("w", {b"cutlass/a.py": E(b"a"), b"p-1.0.dist-info/licenses/LICENSE": E(b"new terms")}, tree)
    assert stray.not_in_tag == ["p-1.0.dist-info/licenses/LICENSE"]


def test_a_license_is_found_under_its_name_or_a_license_name_and_nowhere_else() -> None:
    tree = {b"LICENSE": E(b"Apache-2.0 text"), b"third_party/gpl/README": E(b"GPL text"), b"python/pkg/a.py": E(b"a")}
    wheel = {b"pkg/a.py": E(b"a"), b"pkg-1.0.dist-info/licenses/LICENSE": E(b"GPL text")}
    assert verify.compare(WHEEL, wheel, tree).differs == ["pkg-1.0.dist-info/licenses/LICENSE"]
    hook = {b"pkg/a.py": E(b"a"), b"pkg-1.0.dist-info/licenses/x/hook.py": E(b"a")}
    assert verify.compare(WHEEL, hook, tree).not_in_tag == ["pkg-1.0.dist-info/licenses/x/hook.py"]


def test_an_sdist_of_a_subproject_may_copy_the_roots_license_in_by_its_whole_name() -> None:
    tree = {
        b"LICENSE": E(b"terms"),
        b"sub/setup.py": E(b"s"),
        b"sub/pkg/a.py": E(b"a"),
        b"scripts/post.py": E(b"import os"),
    }
    sdist = {b"p-1.0/setup.py": E(b"s"), b"p-1.0/pkg/a.py": E(b"a"), b"p-1.0/LICENSE": E(b"terms")}
    r = verify.compare("p-1.0.tar.gz", sdist, tree)
    assert (r.same, r.failures(), r.path_map) == (3, 0, {"p-1.0/": "sub/"})
    r = verify.compare("p-1.0.tar.gz", {**sdist, b"p-1.0/LICENSE": E(b"other terms")}, tree)
    assert r.differs == ["p-1.0/LICENSE"]
    # A top-level file is a license only by its whole name.
    r = verify.compare("p-1.0.tar.gz", {**sdist, b"p-1.0/LICENSE_hook.py": E(b"import os")}, tree)
    assert r.not_in_tag == ["p-1.0/LICENSE_hook.py"]


# delvewheel and symlinks

MARKED = b"# h\n\n# delvewheel: patch\n\nimport x\n"


@pytest.mark.parametrize(
    ("tagged", "patched"),
    [
        (MARKED, b"# h\n\n" + PATCH + b"\nimport x\n"),  # the marker line replaced
        (MARKED, (b"# h\n\n" + PATCH + b"\nimport x\n").replace(b"\n", b"\r\n")),  # with CRLF: numba-cuda's wheels
        (b'"""doc"""\n\nimport x\n', b'"""doc"""\n\n' + PATCH + b"\nimport x\n"),  # inserted, a newline before
        (b'"""doc"""\nimport x\n', b'"""doc"""\n' + PATCH + b"import x\n"),  # inserted as it is
        (b"# h\n\nimport x\n", b"# h\n\n\n" + PATCH + b"\nimport x\n"),  # a newline either side (cuda-bindings 13.5.0)
    ],
)
def test_a_file_delvewheel_patched_matches_its_tag(tmp_path: Path, tagged: bytes, patched: bytes) -> None:
    [entry] = indexer.index(wheel_of(tmp_path / "w.whl", {"pkg/__init__.py": patched}))
    assert indexer.blob_id(tagged) in entry.alt
    assert indexer.parse(indexer.format_lines([entry])) == {entry.path: entry}  # the index keeps them
    tree = {b"python/pkg/__init__.py": E(tagged)}
    r = verify.compare("pkg-1.0-cp313-cp313-win_amd64.whl", {entry.path: entry}, tree)
    assert (r.same, r.delvewheel) == (1, 1)
    # delvewheel patches a Windows wheel's __init__.py, and nothing else.
    linux = verify.compare("pkg-1.0-cp313-cp313-linux_x86_64.whl", {entry.path: entry}, tree)
    assert linux.differs == ["pkg/__init__.py"]


def test_symlinks_in_the_tag_are_followed() -> None:
    target = b"../ptq/cfg.yaml"
    files = {
        b"r/ptq/cfg.yaml": E(b"real"),
        b"r/qad/cfg.yaml": E(target, indexer.SYMLINK),
        b"r/models/a.txt": E(b"a"),
        b"r/hf": E(b"models", indexer.SYMLINK),  # a directory link
        b"r/chain": E(b"qad/cfg.yaml", indexer.SYMLINK),  # a link to a link
        b"r/out": E(b"../../etc/passwd", indexer.SYMLINK),  # outside the tree: kept
    }
    followed = verify.follow(
        files,
        {b"r/qad/cfg.yaml": target, b"r/hf": b"models", b"r/chain": b"qad/cfg.yaml", b"r/out": b"../../etc/passwd"},
    )
    link = followed[b"r/qad/cfg.yaml"]
    assert link.blob == indexer.blob_id(b"real") and link.alt == (indexer.blob_id(target),)
    assert followed[b"r/hf/a.txt"].blob == indexer.blob_id(b"a") and b"r/hf" not in followed
    assert followed[b"r/chain"].blob == indexer.blob_id(b"real")
    assert followed[b"r/out"] == files[b"r/out"]
    # A wheel holds the file; an sdist may hold the link itself: both match.
    assert verify.compare("w", {b"x/qad/cfg.yaml": E(b"real")}, {b"qad/cfg.yaml": link}).same == 1
    assert verify.compare("s", {b"x/qad/cfg.yaml": E(target, indexer.SYMLINK)}, {b"qad/cfg.yaml": link}).same == 1


def test_what_only_a_symlink_reaches_is_optional() -> None:
    tree = {b"r/models/a.txt": E(b"a"), b"r/hf/a.txt": E(b"a"), b"r/x.py": E(b"x")}
    r = verify.compare("w", {b"r/x.py": E(b"x"), b"r/models/a.txt": E(b"a")}, tree, optional={b"r/hf/a.txt"})
    assert r.failures() == 0
