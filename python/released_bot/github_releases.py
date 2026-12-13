"""Published GitHub releases and their uploaded files, as listed by the public REST API."""

import itertools
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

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


def observe(base: Path, source: sources.GitSource, since: str) -> None:
    """Replace the releases listing only after all pages have been read successfully."""
    path = base / "releases.json"
    old: dict[str, facts.GitHubRelease] = facts.read_json(path, facts.GITHUB_RELEASES, {})
    releases: dict[str, facts.GitHubRelease] = {}
    repo = source.id.removeprefix("github/")
    url = f"{config.github_api_base()}/repos/{repo}/releases"
    for page in itertools.count(1):
        response = http.request(
            f"{url}?per_page={_RELEASES_PER_PAGE}&page={page}",
            headers={"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"},
        )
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
    facts.write_json(path, facts.GITHUB_RELEASES, releases)
