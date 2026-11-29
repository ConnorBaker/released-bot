"""HTTP, standard library only. Every failure (a reset, a short body, a timeout, a status of 400 or more) raises, but
for the 404 that `request` returns as an answer."""

import hashlib
import http.client
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from email.message import Message

from . import config

USER_AGENT = "released-bot"


@dataclass(frozen=True)
class Response:
    status: int
    headers: Message
    body: bytes


_ATTEMPTS = 3


def _transient(error: BaseException) -> bool:
    """A failure worth another try: the connection, not the answer (a reset, a truncated body, a timeout, a 5xx)."""
    if isinstance(error, urllib.error.HTTPError):
        return error.code >= 500
    return isinstance(error, (urllib.error.URLError, ConnectionError, TimeoutError, http.client.HTTPException))


def _tried[T](req: urllib.request.Request, read: Callable[[http.client.HTTPResponse], T]) -> T:
    """`read` of the response to `req`, tried up to three times while the failure is transient; a failure that is
    not, or that persists, raises."""
    for attempt in range(1, _ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(req, timeout=config.TIMEOUT) as response:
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
    req = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        return _tried(req, lambda response: Response(response.status, response.headers, response.read()))
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return Response(404, error.headers, b"")
        raise


_CHUNK = 1 << 20


def stream(url: str, start: Callable[[], Callable[[bytes], None]], headers: dict[str, str] | None = None) -> None:
    """A GET whose body is never held whole: each attempt calls `start` for a fresh consumer, then feeds it the body
    chunk by chunk. Retried as `request` is, and a body shorter than its Content-Length is transient too. Any status
    but 200 raises, a 404 included; so does whatever the consumer raises."""

    def read(response: http.client.HTTPResponse) -> None:
        if response.status != 200:
            raise RuntimeError(f"GET {url}: HTTP {response.status}")
        consume = start()
        length = response.headers.get("Content-Length")
        received = 0
        while chunk := response.read(_CHUNK):
            consume(chunk)
            received += len(chunk)
        if length is not None and received != int(length):
            raise http.client.IncompleteRead(b"", int(length) - received)

    _tried(urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})}), read)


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
