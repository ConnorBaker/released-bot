"""Where upstream lives, and how long to wait for it. The environment can point every host at a mock (the tests do), so
nothing else in the tool names a host."""

import os

# Seconds before a network call or a subprocess that talks to the network is abandoned. One hung server must not stall a
# pass: the call fails, the source is reported, and the pass goes on.
TIMEOUT = int(os.environ.get("RELEASED_BOT_TIMEOUT", "300"))
# Seconds before the first retry of a transient HTTP failure; each later retry waits four times longer.
RETRY_DELAY = float(os.environ.get("RELEASED_BOT_RETRY_DELAY", "2"))


def cdn_base() -> str:
    """Root of NVIDIA's compute CDN: <base>/<product>/redist/ holds a product's manifests and archives."""
    return os.environ.get("RELEASED_BOT_CDN", "https://developer.download.nvidia.com/compute").rstrip("/")


def pypi_base() -> str:
    """Root of PyPI's simple index (PEP 503, served as JSON per PEP 691)."""
    return os.environ.get("RELEASED_BOT_PYPI", "https://pypi.org/simple").rstrip("/")


def github_api_base() -> str:
    """Root of GitHub's public REST API."""
    return os.environ.get("RELEASED_BOT_GITHUB_API", "https://api.github.com").rstrip("/")
