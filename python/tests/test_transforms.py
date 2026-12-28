"""Exact transformations explain only the named outputs; missing evidence never implies a match."""

from pathlib import Path

import pytest
from fakes import list_wheels, published, tagged, verified
from released_bot import facts, indexer, sources, transforms, verify

HEADER = transforms.VersionHeader(
    kind="version-header", template="version.h.in", output="pkg/version.h", variable="MY_VERSION", reason="CMake"
)
TEMPLATE = "@MY_VERSION@ @MY_VERSION_MAJOR@ @MY_VERSION_MINOR@ @MY_VERSION_PATCH@ '@MY_VERSION_SUFFIX@'\n"
EXPECTED = b"1.2.3 1 2 3 ''\n"
WHEEL = "pkg-1.2.3-py3-none-any.whl"


def test_version_template_uses_the_recorded_tag_and_backfills_existing_trees(tmp_path: Path) -> None:
    files = {"pkg/a.py": "x", "version.h.in": TEMPLATE, "VERSION": "1.2.3\n"}
    up = tagged(tmp_path / "up", files, "v1.2.3")
    root, source, repo = published(tmp_path, up, {WHEEL: {"pkg/a.py": b"x", HEADER.output: EXPECTED}})
    [initial] = verified(root, source, repo)
    assert initial.artifacts[0].not_in_tag == [HEADER.output]
    version = sources.VersionFile(file="VERSION", pattern=r"^(\S+)")
    configured = source.model_copy(update={"version": version, "transforms": [HEADER]})
    [without] = verify.verify(root, [repo, configured])
    assert verify.fails(without[1])
    assert any("missing or invalid source blob: version.h.in" in p for p in without[1].problems)
    [result] = verified(root, configured, repo)
    assert result.verdict == "pass" and result.artifacts[0].transformed == {HEADER.output: HEADER.kind}
    path = facts.blob_path(root, repo.id, indexer.blob_id(TEMPLATE.encode()))
    assert path.read_bytes() == TEMPLATE.encode()
    path.write_bytes(b"not the recorded input")
    assert verify.fails(verify.verify(root, [repo, configured])[0][1])
    path.unlink()
    assert verify.fails(verify.verify(root, [repo, configured])[0][1])


@pytest.mark.parametrize("mode", [indexer.REGULAR, indexer.EXECUTABLE, indexer.SYMLINK])
@pytest.mark.parametrize("extra", [b"", b"x"])
def test_version_header_checks_exact_bytes_and_refuses_links(tmp_path: Path, mode: str, extra: bytes) -> None:
    up = tagged(tmp_path / "up", {"pkg/a.py": "x", "version.h.in": TEMPLATE, "VERSION": "1.2.3\n"}, "v1.2.3")
    root, source, repo = published(tmp_path, up, {WHEEL: {"pkg/a.py": b"x", HEADER.output: EXPECTED + extra}})
    file = facts.PYPI.validate_json((root / "pypi/pkg.json").read_bytes())[WHEEL]
    index = facts.index_path(root, file.sha256)
    entries = indexer.parse(index.read_text())
    path = HEADER.output.encode()
    entries[path] = indexer.Entry(mode, entries[path].blob, path)
    index.write_text(indexer.format_lines(list(entries.values())))
    version = sources.VersionFile(file="VERSION", pattern=r"^(\S+)")
    [result] = verified(root, source.model_copy(update={"version": version, "transforms": [HEADER]}), repo)
    assert verify.fails(result) == (bool(extra) or mode == indexer.SYMLINK)
    assert not result.artifacts[0].generated


@pytest.mark.parametrize(
    "other", ["@UNKNOWN@", "${UNKNOWN}", "#cmakedefine FOO", "#  cmakedefine01 FOO", "$ENV{NAME}", "$CACHE{NAME}"]
)
def test_version_header_rejects_other_cmake_constructs(other: str) -> None:
    assert transforms.version_header((TEMPLATE + other).encode(), "1.2.3", HEADER.variable) is None
    assert transforms.version_header(TEMPLATE.encode(), "1.2.3rc1", HEADER.variable) is None


def test_crate_readme_rewrite_requires_the_tagged_sibling_and_no_other_changes(tmp_path: Path) -> None:
    manifest = "crates/a/Cargo.toml"
    readme = "crates/a/README.md"
    original = '[package]\nname = "a"\n\n[lints]\nworkspace = true\n'
    changed = original.replace("\n\n[lints]", '\nreadme = "README.md"\n\n[lints]').encode()
    up = tagged(tmp_path / "up", {manifest: original, readme: "A"})
    sdist = "pkg-1.0.tar.gz"
    contents = {"pkg-1.0/" + manifest: changed, "pkg-1.0/" + readme: b"A"}
    root, source, repo = published(tmp_path, up, {sdist: contents})
    rule = transforms.CargoReadme(kind="cargo-readme", reason="Maturin", manifest=manifest)
    configured = source.model_copy(update={"transforms": [rule]})
    [initial] = verified(root, configured, repo)
    assert initial.verdict == "pass" and initial.artifacts[0].transformed == {"pkg-1.0/" + manifest: rule.kind}
    for edits in ({manifest: changed + b"x"}, {readme: b"wrong"}, {"crates/a/new.py": b"extra"}):
        list_wheels(root, tmp_path, "pkg", {sdist: contents | {"pkg-1.0/" + k: v for k, v in edits.items()}})
        [after] = verified(root, configured, repo)
        assert verify.fails(after)
    # A .orig must not displace the actual manifest that the exact recipe promises to verify.
    other = {"pkg-1.0/" + manifest: b"[package]\n", "pkg-1.0/" + manifest + ".orig": original.encode()}
    list_wheels(root, tmp_path, "pkg", {sdist: contents | other})
    [after] = verified(root, configured, repo)
    assert verify.fails(after) and "pkg-1.0/" + manifest in after.artifacts[0].differs
    assert transforms.cargo_readme(changed) is None
    assert transforms.cargo_readme(b"not a package\n\n[lints]\n") is None


@pytest.mark.parametrize("corrupt", [True, False])
def test_version_stamping_requires_the_regular_recorded_blob(tmp_path: Path, corrupt: bool) -> None:
    path = "src/cuda/tile/VERSION"
    files = {path: "9.9.99\n", "src/cuda/tile/a.py": "x"}
    up = tagged(tmp_path / "up", files, "v1.2.3")
    root, source, repo = published(tmp_path, up, {WHEEL: {"cuda/tile/VERSION": b"1.2.3", "cuda/tile/a.py": b"x"}})
    version = sources.VersionFile(file=path, pattern=r"^(\S+)")
    source = source.model_copy(update={"known_behavior": "cuda-tile-version", "version": version})
    [r] = verified(root, source, repo)
    assert r.known_behavior is not None and r.commit is not None
    blob = indexer.blob_id(files[path].encode())
    if corrupt:
        facts.blob_path(root, repo.id, blob).write_bytes(b"9.9.99\nmore\n")
    else:
        tree = facts.tree_path(root, repo.id, r.commit)
        tree.write_text(tree.read_text().replace(f"100644 blob {blob}", f"120000 blob {blob}"))
    [(_, after)] = verify.verify(root, [repo, source])
    assert after.known_behavior is None and verify.fails(after)
