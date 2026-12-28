"""Published GitHub releases flow from observation to validation and the index plan."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from fakes import Route, Server, Upstream
from released_bot import check, facts, github_releases, index, observe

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


@pytest.fixture
def waits(cdn: Server, monkeypatch: pytest.MonkeyPatch) -> list[int]:
    monkeypatch.setenv("RELEASED_BOT_GITHUB_API", cdn.base)
    delays: list[int] = []
    clock = SimpleNamespace(time=lambda: 1_800_000_000 + sum(delays), sleep=delays.append)
    monkeypatch.setattr(github_releases, "time", clock)
    return delays


@pytest.mark.parametrize(
    ("status", "headers"),
    [
        (403, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1800000003"}),
        (403, {"Retry-After": "3"}),
        (429, {"Retry-After": "1", "X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1800000003"}),
        (429, {"retry-after": "3", "X-RateLimit-Remaining": "7", "X-RateLimit-Reset": "1800003600"}),
        (429, {"Retry-After": "Fri, 15 Jan 2027 08:00:03 GMT"}),
    ],
)
def test_short_rate_limit_retries_only_the_affected_page(
    root: Path, released: Upstream, cdn: Server, waits: list[int], status: int, headers: dict[str, str]
) -> None:
    source = released.source().model_copy(update={"releaseAssetsSince": "2026-11-01"})
    cdn.routes[FIRST] = Route(facts.dump([_release(1)]).encode(), headers=NEXT)
    cdn.routes[SECOND] = Route(status=status, headers=headers)

    def heal() -> None:
        if cdn.requests.count(("GET", SECOND)) == 2:
            # Using the last quota unit on the final page needs no further wait.
            cdn.routes[SECOND] = Route(facts.dump([_release(2)]).encode(), headers={"X-RateLimit-Remaining": "0"})

    cdn.on_request = heal
    assert not observe.observe(root, [source]).failures
    assert waits == [3]
    assert cdn.requests == [("GET", FIRST), ("GET", SECOND), ("GET", SECOND)]
    assert set(facts.GITHUB_RELEASES.validate_json((root / source.id / "releases.json").read_bytes())) == {"1", "2"}


@pytest.mark.parametrize(
    ("status", "headers", "message"),
    [
        (403, {"X-RateLimit-Remaining": "1", "X-RateLimit-Reset": "1800000001"}, "HTTPError: 403"),
        (403, {"Retry-After": "bad"}, "HTTPError: 403"),
        (
            403,
            {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1800003600"},
            "rate limit resets at 2027-01-15T09:00:00Z",
        ),
        (403, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "9" * 100}, "rate limit; no usable retry time"),
        (429, {"Retry-After": "300"}, "rate limit; retry in 300 s"),
        (429, {"Retry-After": "bad"}, "rate limit; no usable retry time"),
    ],
)
def test_denied_or_long_rate_limit_fails_without_waiting_or_replacing_listing(
    root: Path, released: Upstream, cdn: Server, waits: list[int], status: int, headers: dict[str, str], message: str
) -> None:
    source = released.source().model_copy(update={"releaseAssetsSince": "2026-11-01"})
    cdn.serve(FIRST, facts.dump([_release(1)]).encode())
    assert not observe.observe(root, [source]).failures
    path = root / source.id / "releases.json"
    before = path.read_bytes()
    cdn.routes[FIRST] = Route(facts.dump([_release(2)]).encode(), headers=NEXT)
    cdn.routes[SECOND] = Route(status=status, headers=headers)
    run = observe.observe(root, [source])
    assert len(run.failures) == 1 and message in run.failures[0]
    assert not waits and cdn.requests == [("GET", FIRST), ("GET", FIRST), ("GET", SECOND)]
    assert path.read_bytes() == before


@pytest.mark.parametrize(("delay", "expected"), [("0", [3, 1]), ("8", [3])])
def test_rate_limit_count_and_time_budgets_are_shared_across_pages(
    root: Path, released: Upstream, cdn: Server, waits: list[int], delay: str, expected: list[int]
) -> None:
    source = released.source().model_copy(update={"releaseAssetsSince": "2026-11-01"})
    exhausted = {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1800000003"}
    cdn.routes[FIRST] = Route(b"[]", headers={**NEXT, **exhausted})
    cdn.routes[SECOND] = Route(status=429, headers={"Retry-After": delay})
    run = observe.observe(root, [source])
    assert len(run.failures) == 1 and "HTTP 429, GitHub rate limit" in run.failures[0]
    assert waits == expected
    assert cdn.requests == [("GET", FIRST)] + [("GET", SECOND)] * len(expected)
    assert not (root / source.id / "releases.json").exists()
