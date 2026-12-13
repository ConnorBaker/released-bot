"""Published GitHub releases flow from observation to validation and the index plan."""

from pathlib import Path

import pytest
from fakes import Route, Server, Upstream
from released_bot import check, facts, index, observe

FIRST = "/repos/o/r/releases?per_page=100&page=1"
SECOND = "/repos/o/r/releases?per_page=100&page=2"
NEXT = {"Link": '<https://api.github.com/repositories/99/releases?page=2>; rel="next"'}
PUBLISHED = "2026-11-08T12:00:00Z"
SHA256 = "a" * 64


def _release(ident: int, date: str = PUBLISHED, *, draft: bool = False) -> dict[str, object]:
    return {
        "id": ident,
        "tag_name": f"v1.0.{ident}",
        "published_at": None if draft else date,
        "prerelease": False,
        "draft": draft,
        "assets": [],
    }


def _asset(ident: int, name: str, *, digest: str | None = SHA256) -> dict[str, object]:
    return {
        "id": ident,
        "name": name,
        "browser_download_url": f"https://github.com/moved/r/releases/download/v1.0.2/{name}",
        "size": 45,
        "digest": f"sha256:{digest}" if digest is not None else None,
        "created_at": PUBLISHED,
        "updated_at": PUBLISHED,
        "state": "uploaded",
        "download_count": 3,
    }


def test_observe_records_release_assets_and_only_digest_backed_archives_are_planned(
    root: Path, released: Upstream, cdn: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RELEASED_BOT_GITHUB_API", cdn.base)
    source = released.source().model_copy(update={"releaseAssetsSince": "2026-11-01"})
    archive = _asset(31, "linux.tar.gz")
    recent = {
        **_release(2),
        "assets": [archive, _asset(32, "SHA256SUMS.txt"), _asset(33, "old.zip", digest=None)],
    }
    cdn.routes[FIRST] = Route(facts.dump([_release(1, "2026-10-01T12:00:00Z")]).encode(), headers=NEXT)
    cdn.serve(SECOND, facts.dump([recent, _release(3, draft=True)]).encode())
    assert not observe.observe(root, [source]).failures
    assert cdn.requests == [("GET", FIRST), ("GET", SECOND)]
    path = root / source.id / "releases.json"
    first = path.read_bytes()
    releases = facts.GITHUB_RELEASES.validate_json(first)
    assert set(releases) == {"2"} and set(releases["2"].assets) == {"31", "32", "33"}
    assert releases["2"].assets["33"].sha256 is None
    assert not check.check(root)
    assert index.wanted(root, [source]) == (
        [index.Wanted(str(archive["browser_download_url"]), SHA256, 45, f"{source.id}/releases.json", "1.0.2")],
        [],
    )

    archive["download_count"] = 99
    cdn.serve(SECOND, facts.dump([recent]).encode())
    later_floor = source.model_copy(update={"releaseAssetsSince": "2026-12-01"})
    assert not observe.observe(root, [later_floor]).failures
    assert path.read_bytes() == first


def test_failed_release_page_preserves_the_listing_and_still_records_git_refs(
    root: Path, released: Upstream, cdn: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RELEASED_BOT_GITHUB_API", cdn.base)
    source = released.source().model_copy(update={"releaseAssetsSince": "2026-11-01"})
    cdn.serve(FIRST, facts.dump([_release(2)]).encode())
    assert not observe.observe(root, [source]).failures
    base = root / source.id
    first = (base / "releases.json").read_bytes()
    commit = released.commit()
    cdn.routes[FIRST] = Route(facts.dump([_release(3)]).encode(), headers=NEXT)

    run = observe.observe(root, [source])
    assert len(run.failures) == 1 and f"failed {source.id} release assets" in run.failures[0]
    assert (base / "releases.json").read_bytes() == first
    assert facts.REFS.validate_json((base / "refs.json").read_bytes())["refs/heads/main"] == commit


def test_git_failure_still_records_release_assets(root: Path, cdn: Server, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELEASED_BOT_GITHUB_API", cdn.base)
    source = (
        Upstream(root / "upstream")
        .source()
        .model_copy(update={"releaseAssetsSince": "2026-11-01", "url": f"file://{root / 'missing'}"})
    )
    cdn.serve(FIRST, facts.dump([_release(2)]).encode())

    run = observe.observe(root, [source])
    assert len(run.failures) == 1 and run.failures[0].startswith(f"failed {source.id}:")
    assert (root / source.id / "releases.json").is_file()
