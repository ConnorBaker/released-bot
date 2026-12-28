"""Published GitHub releases and their uploaded files, as listed by the public REST API."""

import itertools
import re
import time
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Annotated

import requests
from pydantic import BaseModel, ConfigDict, PositiveInt, StringConstraints, TypeAdapter

from . import config, facts, http, sources

_NEXT = re.compile(r'<[^>]+>;\s*rel="next"')
_RELEASES_PER_PAGE = 100


class _ApiAsset(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)
    id: PositiveInt
    name: str
    browser_download_url: facts.ReleaseDownloadUrl
    state: str
    size: int
    digest: Annotated[str, StringConstraints(pattern=r"^sha256:[0-9a-f]{64}$")] | None = None
    created_at: facts.Timestamp
    updated_at: facts.Timestamp

    def fact(self) -> facts.GitHubAsset:
        return facts.GitHubAsset(
            name=self.name,
            url=self.browser_download_url,
            size=self.size,
            sha256=self.digest.removeprefix("sha256:") if self.digest is not None else None,
            created=self.created_at,
            updated=self.updated_at,
        )


class _ApiRelease(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)
    id: PositiveInt
    tag_name: str
    published_at: facts.Timestamp | None
    draft: bool
    prerelease: bool
    assets: list[_ApiAsset]


_RELEASES: TypeAdapter[list[_ApiRelease]] = TypeAdapter(list[_ApiRelease])


def _integer(value: str) -> int | None:
    # Bound the timestamp before converting to a UTC date, even for malformed headers.
    return int(value) if re.fullmatch(r"[0-9]{1,11}", value.strip()) else None


def _retry_after(value: str, now: int) -> int | None:
    """Retry-After is a delay in seconds or an HTTP date."""
    if not value:
        return None
    if (seconds := _integer(value)) is not None:
        return seconds
    try:
        date = parsedate_to_datetime(value)
        return int(date.timestamp()) - now if date.tzinfo is not None else None
    except ValueError, OverflowError, OSError:
        return None


@dataclass
class _RateBudget:
    """Share both bounds across the whole listing, even for repeated zero or stale delays."""

    waits: int = 2
    seconds: int = 10

    def wait(self, url: str, status: int, headers: Mapping[str, str]) -> bool:
        """False for a non-quota response. Otherwise wait as directed or fail without retrying early."""
        now = int(time.time())
        retry = _retry_after(headers.get("Retry-After", ""), now)
        remaining = _integer(headers.get("X-RateLimit-Remaining", ""))
        # Reset alone isn't evidence of exhaustion: even permission errors carry the primary quota headers.
        limited = status == 429 or (status == 403 and retry is not None)
        if remaining != 0 and not limited:
            return False
        context = "before next page" if status == 200 else f"HTTP {status}"
        message = f"GET {url}: {context}, GitHub rate limit"
        reset = _integer(headers.get("X-RateLimit-Reset", ""))
        if reset is not None and (remaining == 0 or (remaining is None and retry is None)):
            retry = max(retry or 0, reset - now)
            message += f" resets at {datetime.fromtimestamp(reset, UTC):%Y-%m-%dT%H:%M:%SZ}"
        if retry is None:
            raise RuntimeError(f"{message}; no usable retry time, wait at least 60 seconds")
        delay = max(1, retry)
        if not self.waits or delay > self.seconds:
            raise RuntimeError(f"{message}; retry in {delay} s")
        self.waits -= 1
        self.seconds -= delay
        time.sleep(delay)
        return True

    def page(self, url: str) -> http.Response:
        while True:
            try:
                return http.request(
                    url, headers={"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
                )
            except requests.HTTPError as error:
                response = error.response
                if response is None or response.status_code not in (403, 429):
                    raise
                if not self.wait(url, response.status_code, response.headers):
                    raise


def observe(base: Path, source: sources.GitSource, since: str) -> None:
    """Replace the releases listing only after all pages have been read successfully."""
    path = base / "releases.json"
    old: dict[str, facts.GitHubRelease] = facts.read_json(path, facts.GITHUB_RELEASES, {})
    releases: dict[str, facts.GitHubRelease] = {}
    repo = source.id.removeprefix("github/")
    url = f"{config.github_api_base()}/repos/{repo}/releases"
    budget = _RateBudget()
    for page in itertools.count(1):
        response = budget.page(f"{url}?per_page={_RELEASES_PER_PAGE}&page={page}")
        if response.status != 200:
            raise RuntimeError(f"GET {url}: HTTP {response.status}")
        for release in _RELEASES.validate_json(response.body):
            published = release.published_at
            if release.draft or published is None:
                continue
            key = str(release.id)
            if key not in old and datetime.fromisoformat(published).astimezone(UTC).date().isoformat() < since:
                continue
            if key in releases:
                raise ValueError(f"duplicate GitHub release ID {key} across release pages")
            releases[key] = facts.GitHubRelease(
                tag=release.tag_name,
                published=published,
                prerelease=release.prerelease,
                assets={str(asset.id): asset.fact() for asset in release.assets if asset.state == "uploaded"},
            )
        if not _NEXT.search(response.headers.get("Link", "")):
            break
        budget.wait(url, response.status, response.headers)
    facts.write_json(path, facts.GITHUB_RELEASES, releases)
