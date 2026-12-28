"""Raw verdicts cover every configured release from the same inputs, even if it has no versions."""

import json
from pathlib import Path

import pytest
from fakes import E, pypi, pypi_file, pypi_listing
from released_bot import facts, indexer, shards, sources, verify

REPO = sources.GitSource(id="github/o/r", kind="git", url="https://github.com/o/r")
PROJECT = pypi()
SOLO = sources.PypiSource(id="pypi/solo", kind="pypi", project="solo", floor="1.0")
EMPTY = sources.PypiSource(id="pypi/empty", kind="pypi", project="empty", floor="1.0")
TAG = "refs/tags/v1.0"
COMMIT = "b" * 40
BLOB = indexer.blob_id(b"1.0")
WHEEL = "pkg-1.0-py3-none-any.whl"
SHA = "a" * 64


def _raw(root: Path, path: Path, configured: shards.Configured) -> Path:
    path.write_text(shards.dump(root, configured))
    return path


def _release(root: Path) -> None:
    with pypi_listing(root) as files:
        files[WHEEL] = pypi_file()
    facts.write_json(root / REPO.id / "refs.json", facts.REFS, {TAG: COMMIT, "refs/heads/main": "c" * 40})
    content = indexer.format_lines([E(b"1.0", path=b"pkg/version.py")]).encode()
    facts.write(facts.tree_path(root, REPO.id, COMMIT), content)
    facts.write(facts.blob_path(root, REPO.id, BLOB), b"1.0")
    facts.write(facts.index_path(root, SHA), content)


def test_verdicts_of_whole_groups_are_direct_verdicts_in_configured_order(
    root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _release(root)
    pkg = PROJECT.model_copy(update={"group": "split"})
    other = pkg.model_copy(update={"id": "pypi/other", "project": "other"})
    facts.write_json(root / "pypi/empty.json", facts.PYPI, {})
    configured: shards.Configured = [pkg, SOLO, REPO, EMPTY, other]
    with pypi_listing(root, "other") as files:
        files["other-1.0.zip"] = pypi_file()
        files["other-2.0.zip"] = pypi_file().model_copy(update={"removed": "2026-02-03T00:00:00Z"})
    with pypi_listing(root, "solo") as files:
        for v in ("2.10", "2.2", "0.1", "2.2rc1"):
            files[f"solo-{v}.zip"] = pypi_file()
    direct = verify.verify(root, configured)
    assert [(s, r.version) for s, r in direct] == [
        (pkg.id, "1.0"),
        (SOLO.id, "2.2"),
        (SOLO.id, "2.10"),
        (other.id, "1.0"),
        (other.id, "2.0"),
    ]
    assert direct[0][1].verdict == "pass" and direct[-1][1].problems
    group = _raw(root, tmp_path / "split", [REPO, pkg, other])
    solo = _raw(root, tmp_path / "solo", [EMPTY, SOLO])
    envelope = json.loads(solo.read_text())
    envelope["results"].reverse()
    solo.write_text(json.dumps(envelope))
    everything = _raw(root, tmp_path / "all", configured)

    def no_verification(*_: object) -> None:
        pytest.fail("merge must not re-verify or parse indexes")

    monkeypatch.setattr(indexer, "parse", no_verification)
    monkeypatch.setattr(verify, "verify", no_verification)
    assert shards.load(root, configured, [solo, group]) == shards.load(root, configured, [everything]) == direct
    with pytest.raises(ValueError, match="missing groups: split"):
        shards.load(root, configured, [solo])
    with pytest.raises(ValueError, match="duplicate group"):
        shards.load(root, configured, [everything, group])
    with pytest.raises(ValueError, match="unexpected group"):
        shards.load(root, [SOLO, EMPTY], [solo, group])


def test_even_a_release_without_versions_is_required_once(root: Path, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="missing source observation.*empty.json"):
        _raw(root, tmp_path / "raw", [EMPTY])
    facts.write_json(root / "pypi/empty.json", facts.PYPI, {})
    raw = _raw(root, tmp_path / "raw", [EMPTY])
    with pytest.raises(ValueError, match="missing groups: pypi/empty"):
        shards.load(root, [EMPTY], [])
    with pytest.raises(ValueError, match="duplicate group"):
        shards.load(root, [EMPTY], [raw, raw])
    assert shards.load(root, [EMPTY], [raw]) == []
    extra = _raw(root, tmp_path / "extra", [])
    with pytest.raises(ValueError, match="no release groups"):
        shards.load(root, [EMPTY], [raw, extra])


def test_missing_observation_is_not_an_empty_tag_listing(root: Path, tmp_path: Path) -> None:
    with pypi_listing(root) as files:
        files[WHEEL] = pypi_file()
    configured: shards.Configured = [REPO, PROJECT]
    with pytest.raises(ValueError, match="missing source observation.*refs.json"):
        _raw(root, tmp_path / "raw", configured)
    facts.write_json(root / REPO.id / "refs.json", facts.REFS, {})
    raw = _raw(root, tmp_path / "raw", configured)
    loaded = shards.load(root, configured, [raw])
    assert loaded == verify.verify(root, configured) and loaded[0][1].verdict == "no-tag"
    facts.write_json(root / REPO.id / "refs.json", facts.REFS, {TAG: COMMIT})
    with pytest.raises(ValueError, match="stale"):
        shards.load(root, configured, [raw])


def test_known_behavior_is_part_of_the_unacknowledged_verdict(root: Path, tmp_path: Path) -> None:
    _release(root)
    tagged = E(b"terms", path=b"LICENSE")
    wheel = E(b"terms", path=b"pkg-1.0.dist-info/licenses/LICENSE")
    facts.write(facts.tree_path(root, REPO.id, COMMIT), indexer.format_lines([tagged]).encode())
    facts.write(facts.index_path(root, SHA), indexer.format_lines([wheel]).encode())
    configured: shards.Configured = [REPO, PROJECT.model_copy(update={"known_behavior": "license-only-wheel"})]
    raw = _raw(root, tmp_path / "raw", configured)
    loaded = shards.load(root, configured, [raw])
    assert loaded == verify.verify(root, configured) and loaded[0][1].known_behavior is not None
    with pytest.raises(ValueError, match="stale"):
        shards.load(root, [REPO, PROJECT], [raw])


def test_link_farm_and_checkout_have_the_same_logical_inputs(root: Path, tmp_path: Path) -> None:
    _release(root)
    configured: shards.Configured = [REPO, PROJECT]
    farm = tmp_path / "slice"
    for target in (
        root / f"{PROJECT.id}.json",
        facts.index_path(root, SHA),
        facts.tree_path(root, REPO.id, COMMIT),
        root / REPO.id / "blobs",
    ):
        link = farm / target.relative_to(root)
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target)
    (farm / REPO.id / "refs.json").write_text(json.dumps({TAG: COMMIT}))
    raw = _raw(farm, tmp_path / "raw", configured)
    facts.write_json(root / REPO.id / "refs.json", facts.REFS, {"refs/heads/main": "d" * 40, TAG: COMMIT})
    facts.write(facts.tree_path(root, REPO.id, "d" * 40), b"unrelated tree")
    facts.write(facts.index_path(root, "f" * 64), b"unrelated index")
    with pypi_listing(root, "solo") as files:
        files["solo-1.0.zip"] = pypi_file()
    assert shards.load(root, configured, [raw]) == verify.verify(root, configured)
    with pytest.raises(ValueError, match="stale"):
        shards.load(root, [REPO, PROJECT.model_copy(update={"generated": ["**/*.py"]})], [raw])
    with pytest.raises(ValueError, match="stale"):
        shards.load(root, [REPO.model_copy(update={"url": "https://example.org/other"}), PROJECT], [raw])


@pytest.mark.parametrize("change", ["listing", "tag", "tree", "blob", "index", "missing tree", "missing index"])
def test_each_input_matters_even_without_a_version_change(root: Path, tmp_path: Path, change: str) -> None:
    _release(root)
    configured: shards.Configured = [REPO, PROJECT]
    raw = _raw(root, tmp_path / "raw", configured)
    tree, artifact = facts.tree_path(root, REPO.id, COMMIT), facts.index_path(root, SHA)
    if change == "listing":
        with pypi_listing(root) as files:
            files[WHEEL] = pypi_file(yanked=True)
    elif change == "tag":
        facts.write_json(root / REPO.id / "refs.json", facts.REFS, {TAG: COMMIT, TAG + "^{}": "c" * 40})
    elif change.startswith("missing"):
        (tree if change == "missing tree" else artifact).unlink()
    else:
        {"tree": tree, "index": artifact, "blob": facts.blob_path(root, REPO.id, BLOB)}[change].write_bytes(b"")
    with pytest.raises(ValueError, match="stale.*pypi/pkg"):
        shards.load(root, configured, [raw])
    current = _raw(root, tmp_path / "current", configured)
    assert shards.load(root, configured, [current]) == verify.verify(root, configured)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("duplicate", "duplicate result"),
        ("omitted", "missing results"),
        ("source", "unexpected result"),
        ("version", "unexpected result"),
        ("acknowledged", "already acknowledged"),
        ("stale_acknowledgment", "already acknowledged"),
        ("verdict", "invalid verdict"),
        ("findings", "invalid findings"),
        ("known_behavior", "altered results"),
        ("shared", "valid integer"),
        ("nested", "valid integer"),
        ("missing field", "artifacts"),
    ],
)
def test_bad_results_are_rejected(root: Path, tmp_path: Path, change: str, message: str) -> None:
    _release(root)
    configured: shards.Configured = [REPO, PROJECT]
    raw = _raw(root, tmp_path / "raw", configured)
    shard = json.loads(raw.read_text())
    rows = shard["results"]
    if change == "omitted":
        rows.clear()
    elif change == "duplicate":
        rows *= 2
    elif change == "missing field":
        del rows[0]["artifacts"]
    elif change == "nested":
        rows[0]["artifacts"][0]["same"] = False
    else:
        rows[0][change] = "wrong"
    raw.write_text(json.dumps(shard))
    with pytest.raises(ValueError, match=message):
        shards.load(root, configured, [raw])


@pytest.mark.parametrize(
    "data", ["[]", "not json", '{"groups":{},"groups":{}}', '{"format":"v0","groups":{},"results":[]}']
)
def test_legacy_unversioned_and_malformed_shards_are_not_accepted(root: Path, tmp_path: Path, data: str) -> None:
    facts.write_json(root / "pypi/empty.json", facts.PYPI, {})
    raw = tmp_path / "raw"
    raw.write_text(data)
    with pytest.raises(ValueError, match="invalid raw verdicts"):
        shards.load(root, [EMPTY], [raw])


def test_raw_bundle_rejects_changed_inputs_during_verification(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _release(root)
    original = verify.verify

    def changed(path: Path, configured: shards.Configured) -> shards.Results:
        rows = original(path, configured)
        with pypi_listing(root) as files:
            files[WHEEL] = files[WHEEL].model_copy(update={"yanked": True})
        return rows

    monkeypatch.setattr(verify, "verify", changed)
    with pytest.raises(ValueError, match="inputs changed"):
        shards.dump(root, [REPO, PROJECT])


def test_an_unavailable_marker_is_an_input_only_until_the_artifact_is_indexed(root: Path, tmp_path: Path) -> None:
    _release(root)
    inputs: shards.Configured = [REPO, PROJECT]
    artifact = facts.index_path(root, SHA)
    content = artifact.read_bytes()
    artifact.unlink()
    raw = _raw(root, tmp_path / "pending", inputs)
    [(_, pending)] = shards.load(root, inputs, [raw])
    assert pending.unindexed == [verify.IndexGap(WHEEL, SHA, "pending")]
    marker = facts.unavailable_path(root, SHA)
    facts.write_json(marker, facts.UNAVAILABLE, {"observed": "2026-12-30T00:00:00Z", "error": "HTTP 404"})
    with pytest.raises(ValueError, match="stale"):
        shards.load(root, inputs, [raw])
    unavailable = _raw(root, tmp_path / "unavailable", inputs)
    [(_, gone)] = shards.load(root, inputs, [unavailable])
    assert gone.unindexed[0].state == "unavailable" and "404" in (gone.unindexed[0].detail or "")
    assert gone.findings != pending.findings and verify.fails(gone)
    artifact.write_bytes(content)
    restored = _raw(root, tmp_path / "restored", inputs)
    marker.unlink()
    [(_, back)] = shards.load(root, inputs, [restored])
    assert not back.unindexed and back.verdict == "pass"
