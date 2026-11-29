"""Test helpers: a real HTTP server on localhost whose responses a test sets, real upstream git repositories, index
entries and published wheels, and the data a few tests share."""

import hashlib
import http.server
import json
import os
import socket
import struct
import subprocess
import threading
import zipfile
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel
from released_bot import facts, indexer, observe, sources, verify
from released_bot import http as http_mod


@dataclass
class Route:
    body: bytes = b""
    status: int = 200
    headers: dict[str, str] = field(default_factory=dict[str, str])
    short: bool = False  # send a Content-Length longer than the body, then close: a truncated download
    reset: bool = False  # answer nothing and reset the connection (RST)


@dataclass
class Server:
    base: str
    routes: dict[str, Route]
    requests: list[tuple[str, str]]
    on_request: Callable[[], None] | None = None  # called before each request is answered
    posted: list[tuple[str, bytes]] = field(default_factory=list[tuple[str, bytes]])  # each POST's path and body

    def serve(self, path: str, body: bytes, etag: str | None = "md5", **kw: object) -> None:
        """Serve a body. etag "md5" sends NVIDIA's form ("<md5>:<time>"); None sends none; anything else as is."""
        headers = (
            {"ETag": f'"{http_mod.md5(body)}:1700000000.5"'} if etag == "md5" else ({"ETag": etag} if etag else {})
        )
        self.routes[path] = Route(body, headers=headers, **kw)  # type: ignore[arg-type]


@contextmanager
def server() -> Generator[Server]:
    srv = Server("", {}, [])

    class Handler(http.server.BaseHTTPRequestHandler):
        def _answer(self, with_body: bool) -> None:
            srv.requests.append((self.command, self.path))
            if srv.on_request is not None:
                srv.on_request()
            route = srv.routes.get(self.path, Route(status=404))
            if route.reset:
                self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
                self.close_connection = True
                self.connection.close()
                return
            self.send_response(route.status)
            for k, v in route.headers.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(route.body) + (100 if route.short else 0)))
            self.end_headers()
            if with_body:
                self.wfile.write(route.body)
                if route.short:
                    self.wfile.flush()
                    self.close_connection = True

        def do_GET(self) -> None:  # http.server's naming
            self._answer(True)

        def do_HEAD(self) -> None:
            self._answer(False)

        def do_POST(self) -> None:  # the route's answer, whatever the body; the body is kept in srv.posted
            srv.posted.append((self.path, self.rfile.read(int(self.headers.get("Content-Length", "0")))))
            self._answer(True)

        def log_message(self, format: str, *args: object) -> None:
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        srv.base = f"http://127.0.0.1:{httpd.server_address[1]}"
        yield srv
    finally:
        httpd.shutdown()


class Upstream:
    """A git repository standing in for a remote."""

    def __init__(self, path: Path) -> None:
        self.path = path
        sh("git", "init", "-q", "-b", "main", path)
        self.n = 0

    def commit(self, branch: str = "main") -> str:
        self.n += 1
        sh("git", "-C", self.path, "checkout", "-q", "-B", branch)
        (self.path / "f").write_text(f"{self.n}\n")
        sh("git", "-C", self.path, "add", "f")
        sh("git", "-C", self.path, "commit", "-q", "-m", f"c{self.n}")
        return self.rev("HEAD")

    def commit_files(self, files: dict[str, str], tag: str | None = None) -> str:
        """Commit these files (path -> text) on the current branch, tagging the commit if `tag` is given."""
        for rel, text in files.items():
            (self.path / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.path / rel).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", tag or "files")
        if tag is not None:
            self.tag(tag)
        return self.rev("HEAD")

    def tag(self, name: str, target: str = "HEAD", annotated: bool = False) -> None:
        sh("git", "-C", self.path, "tag", "-f", *(["-a", "-m", name] if annotated else []), name, target)

    def rev(self, what: str) -> str:
        return sh("git", "-C", self.path, "rev-parse", what).decode().strip()

    def git(self, *args: str) -> bytes:
        return sh("git", "-C", self.path, *args)

    def source(self, ident: str = "github/o/r", release_tags: str | None = None) -> sources.GitSource:
        # model_construct: a local repository's file:// URL is not one sources.json would accept (https only).
        return sources.GitSource.model_construct(
            id=ident, kind="git", url=f"file://{self.path}", releaseTags=release_tags
        )


IDENTITY = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}


def sh(*args: str | Path, cwd: Path | None = None, stdin: bytes | None = None) -> bytes:
    """Run a command; its stdout. Fails the test on a non-zero exit."""
    env = {**os.environ, **IDENTITY, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    result = subprocess.run([str(a) for a in args], cwd=cwd, input=stdin, capture_output=True, env=env, check=False)
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    return result.stdout


LISTING = "/cuda/redist/"


def manifest(version: str, sha: str = "a" * 64) -> bytes:
    """Served bytes, with a layout of NVIDIA's (spaces, key order) that canonical JSON would not keep."""
    body = {
        "release_date": "2026-01-01",
        "lib": {
            "version": version,
            "linux-x86_64": {"relative_path": f"lib/l-{version}.tar.xz", "sha256": sha, "md5": "0" * 32, "size": "10"},
        },
    }
    return json.dumps(body, indent=4).encode()


def cuda(floor: str = "1.0") -> sources.RedistSource:
    return sources.RedistSource(id="redist/nvidia/cuda", kind="redist", product="cuda", floor=floor)


def publish(cdn: Server, *versions: str, listed: tuple[str, ...] | None = None) -> None:
    page = "".join(
        f'<a href="redistrib_{v}.json">redistrib_{v}.json</a>\n' for v in (listed if listed is not None else versions)
    )
    cdn.serve(LISTING, page.encode(), etag=None)
    for v in versions:
        cdn.serve(f"/cuda/redist/redistrib_{v}.json", manifest(v))


def path(root: Path, version: str) -> Path:
    return root / "redist/nvidia/cuda" / version / "manifest.json"


def tagged(path: Path, files: dict[str, str], tag: str = "v1.0") -> Upstream:
    """An upstream whose main branch is one commit holding these files (path -> text), tagged."""
    up = Upstream(path)
    up.commit_files(files, tag)
    return up


def pypi(floor: str = "1.0") -> sources.PypiSource:
    return sources.PypiSource(
        id="pypi/pkg", kind="pypi", project="pkg", repo="github/o/r", tag=["v{version}"], floor=floor
    )


def sources_json(tmp: Path, *configured: BaseModel | Mapping[str, object]) -> Path:
    """tmp/sources.json, holding these sources."""
    config = tmp / "sources.json"
    config.write_text(json.dumps([s.model_dump() if isinstance(s, BaseModel) else s for s in configured]))
    return config


# delvewheel's block (1.13.0's template), as it patches a Windows wheel's __init__.py.
PATCH = b"# start delvewheel patch\ndef _delvewheel_patch_1_13_0():\n    import os\n    if os.path.isdir(libs_dir := os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, 'pkg.libs'))):\n        os.add_dll_directory(libs_dir)\n\n\n_delvewheel_patch_1_13_0()\ndel _delvewheel_patch_1_13_0\n# end delvewheel patch\n"


def E(content: bytes, mode: str = "100644", path: bytes = b"") -> indexer.Entry:
    """An index entry holding this content (a symlink's target for mode 120000)."""
    return indexer.Entry(mode, indexer.blob_id(content), path)


def pypi_file(
    sha256: str = "a" * 64, uploaded: str = "2026-01-01T00:00:00Z", yanked: bool | str = False
) -> facts.PypiFile:
    return facts.PypiFile(sha256=sha256, size=1, uploaded=uploaded, yanked=yanked, url="https://files.example/x")


@contextmanager
def pypi_listing(root: Path, project: str = "pkg") -> Generator[dict[str, facts.PypiFile]]:
    """The files PyPI lists for the project, to change: what the block leaves is written back."""
    listing = facts.read_json(root / f"pypi/{project}.json", facts.PYPI, {})
    yield listing
    facts.write_json(root / f"pypi/{project}.json", facts.PYPI, listing)


def wheel_of(path: Path, files: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return path


def list_wheels(root: Path, tmp: Path, project: str, wheels: dict[str, dict[str, bytes]]) -> None:
    """Index each wheel (name -> its files) into root, and have PyPI list exactly these as the project's files."""
    listing: dict[str, facts.PypiFile] = {}
    for name, files in wheels.items():
        wheel = wheel_of(tmp / name, files)
        listing[name] = pypi_file(hashlib.sha256(wheel.read_bytes()).hexdigest())
        facts.write(facts.index_path(root, listing[name].sha256), indexer.format_lines(indexer.index(wheel)).encode())
    facts.write_json(root / f"pypi/{project}.json", facts.PYPI, listing)


def published(
    tmp_path: Path, upstream: Upstream, wheels: dict[str, dict[str, bytes]]
) -> tuple[Path, sources.PypiSource, sources.GitSource]:
    """A data root (tmp_path/data) that has observed the upstream, and pypi/pkg, which lists these wheels."""
    root = tmp_path / "data"
    root.mkdir(parents=True, exist_ok=True)
    repo = upstream.source()
    observe.observe(root, [repo])
    list_wheels(root, tmp_path, "pkg", wheels)
    return root, pypi(), repo


def verified(
    root: Path, source: sources.PypiSource, repo: sources.GitSource | None = None
) -> list[verify.VersionResult]:
    """Record the trees observe would (what it could), then verify."""
    configured: list[sources.GitSource | sources.RedistSource | sources.PypiSource] = (
        [repo, source] if repo else [source]
    )
    observe.observe_releases(observe.Run(root), configured)
    return [r for _, r in verify.verify(root, configured)]
