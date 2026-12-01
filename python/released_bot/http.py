"""HTTP, through requests. Each thread keeps a session, so a pass reuses its connection to a host rather than opening one
per request. Every failure (a reset, a short body, a timeout, a status of 400 or more) raises, but for the 404 that
`request` returns as an answer."""

import hashlib
import re
import ssl
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

import requests
from requests.adapters import HTTPAdapter

from . import config

USER_AGENT = "released-bot"


@dataclass(frozen=True)
class Response:
    status: int
    headers: Mapping[str, str]  # looked up without regard to case
    body: bytes


_ATTEMPTS = 3
_THREAD = threading.local()


class _SystemTrust(HTTPAdapter):
    """Certificates checked against the system's trust store, as the standard library checks them. requests trusts
    certifi's bundle alone, which knows no local or company certificate authority."""

    def init_poolmanager(self, connections: int, maxsize: int, block: bool = False, **pool_kwargs: Any) -> None:
        super().init_poolmanager(connections, maxsize, block, ssl_context=ssl.create_default_context(), **pool_kwargs)


def _session() -> requests.Session:
    """This thread's session: requests does not promise a session is safe to share between threads."""
    session: requests.Session | None = getattr(_THREAD, "session", None)
    if session is None:
        session = _THREAD.session = requests.Session()
        session.mount("https://", _SystemTrust())
        # The body as served, never compressed: what is read is what the server's Content-Length and ETag describe.
        session.headers.update({"User-Agent": USER_AGENT, "Accept-Encoding": "identity"})
    return session


def _transient(error: BaseException) -> bool:
    """A failure worth another try: the connection, not the answer (a reset, a truncated body, a timeout, a 5xx)."""
    if isinstance(error, requests.HTTPError):
        return error.response is not None and error.response.status_code >= 500
    return isinstance(error, (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError))


def _tried[T](
    method: str, url: str, headers: dict[str, str] | None, data: bytes | None, read: Callable[[requests.Response], T]
) -> T:
    """`read` of the response, tried up to three times while the failure is transient; a failure that is not, or that
    persists, raises. A body shorter than its Content-Length raises as it is read."""
    for attempt in range(1, _ATTEMPTS + 1):
        try:
            with _session().request(
                method, url, headers=headers, data=data, timeout=config.TIMEOUT, stream=True
            ) as response:
                response.raise_for_status()
                return read(response)
        except Exception as error:
            if not _transient(error) or attempt == _ATTEMPTS:
                raise
        time.sleep(config.RETRY_DELAY * 4 ** (attempt - 1))
    raise AssertionError("unreachable")


def request(
    url: str, method: str = "GET", headers: dict[str, str] | None = None, data: bytes | None = None
) -> Response:
    """A request, tried up to three times when the failure is transient. A 404 is returned (it is an answer: the thing
    is not there); any other error status, and a failure that persists, raises. `data` is the request's body."""
    try:
        return _tried(method, url, headers, data, lambda r: Response(r.status_code, r.headers, r.content))
    except requests.HTTPError as error:
        if error.response is not None and error.response.status_code == 404:
            return Response(404, error.response.headers, b"")
        raise


_CHUNK = 1 << 20


def stream(url: str, start: Callable[[], Callable[[bytes], None]], headers: dict[str, str] | None = None) -> None:
    """A GET whose body is never held whole: each attempt calls `start` for a fresh consumer, then feeds it the body
    chunk by chunk. Retried as `request` is, a truncated body included. Any status but 200 raises, a 404 included; so
    does whatever the consumer raises."""

    def read(response: requests.Response) -> None:
        if response.status_code != 200:
            raise RuntimeError(f"GET {url}: HTTP {response.status_code}")
        consume = start()
        for chunk in response.iter_content(_CHUNK):
            consume(chunk)

    _tried("GET", url, headers, None, read)


def get(url: str, headers: dict[str, str] | None = None) -> bytes:
    response = request(url, headers=headers)
    if response.status != 200:
        raise RuntimeError(f"GET {url}: HTTP {response.status}")
    return response.body


# NVIDIA's CDN (Akamai NetStorage) sends ETags of the form "<md5 of the body>:<upload time>". Only that form is trusted;
# a weak, multipart or other ETag says nothing about the body.
_MD5_ETAG = re.compile(r'^"([0-9a-f]{32})(:[0-9.]+)?"$')


def etag_md5(etag: str | None) -> str | None:
    """The body's md5, if the ETag is one that carries it."""
    match = _MD5_ETAG.match(etag or "")
    return match.group(1) if match else None


def md5(data: bytes) -> str:
    return hashlib.md5(data, usedforsecurity=False).hexdigest()
