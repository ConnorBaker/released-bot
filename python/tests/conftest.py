from collections.abc import Iterator
from pathlib import Path

import pytest
from fakes import IDENTITY, Server, Upstream, server, tagged
from hypothesis import settings
from released_bot import config


@pytest.fixture(autouse=True)
def git_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)


# Property tests run the same examples on every build: a Nix check must not change between runs, and the examples
# database is not writable in the build sandbox.
settings.register_profile("nix", derandomize=True, database=None, deadline=None)
settings.load_profile("nix")


@pytest.fixture
def cdn(monkeypatch: pytest.MonkeyPatch) -> Iterator[Server]:
    with server() as s:
        monkeypatch.setenv("RELEASED_BOT_CDN", s.base)
        monkeypatch.setenv("RELEASED_BOT_PYPI", s.base + "/simple")
        monkeypatch.setattr(config, "TIMEOUT", 10)
        monkeypatch.setattr(config, "RETRY_DELAY", 0)
        yield s


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "data").mkdir()
    return tmp_path / "data"


@pytest.fixture
def released(tmp_path: Path) -> Upstream:
    up = tagged(tmp_path / "up", {"python/pkg/a.py": "release = True\n", "include/h.h": "#define V 1\n"})
    up.commit_files({"python/pkg/a.py": "release = False  # develop\n"}, "v1.1")  # a tag cut from develop
    return up
