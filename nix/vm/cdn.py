# vm-cdn: redist observation against an NVIDIA-shaped CDN on nginx. Runs after nix/vm/common.py and a header giving
# REDIST_SOURCE and FIXTURES (fixture name -> store path; see nix/vm-tests.nix).
# ruff: noqa: F821

BASE = "/compute/cuda/redist"
# nginx's combined log format: the request's method and path, and the user agent.
LOG_LINE = re.compile(r'^\S+ \S+ \S+ \[[^\]]*\] "(\S+) (\S+) [^"]*" [0-9]{3} \S+ "[^"]*" "([^"]*)"$')


def manifest(version):
    return f"redist/nvidia/cuda/{version}/manifest.json"


def fixture_file(name, path):
    """A file of a fixture tree, read on the CDN (which holds the fixtures)."""
    return cdn.succeed(f"cat {FIXTURES[name]}/{path}")


def served(name, version):
    return fixture_file(name, f"compute/cuda/redist/redistrib_{version}.json")


def archive(text):
    """The manifest's one archive."""
    return json.loads(text)["libfoo"]["linux-x86_64"]


def publish(*names):
    """Copy fixture trees onto the CDN, and wait until nginx serves every file with its ETag."""
    for name in names:
        cdn.succeed(f"cp -rf --no-preserve=mode {FIXTURES[name]}/compute/. /srv/compute/")
    cdn.succeed("cdn-publish")
    cdn.wait_until_succeeds("cdn-served")


def bot_requests():
    """How many requests the tool (its user agent) has made, by (method, path), from nginx's access log."""
    counts: dict[tuple[str, str], int] = {}
    for line in cdn.succeed("cat /var/log/nginx/access.log").splitlines():
        match = LOG_LINE.match(line)
        assert match is not None, line
        if match.group(3) == "released-bot":
            key = (match.group(1), match.group(2))
            counts[key] = counts.get(key, 0) + 1
    return counts


SOURCES = write_sources("redist", [REDIST_SOURCE])
start_all()
cdn.wait_for_unit("nginx.service")
cdn.wait_for_open_port(443)
init_client()

with subtest("versions at or above the floor are discovered, and one below it is ignored"):
    publish("v1291", "v1300", "v1310")
    out = observe_ok(SOURCES, ["added " + manifest("13.0.0"), "added " + manifest("13.1.0")])
    assert out == [
        "observe: 2 downloaded, 0 unchanged (by ETag), 0 tree(s) recorded, 0 failed",
        "committed 2 changed file(s)",
    ], out
    assert read(manifest("13.0.0")) == served("v1300", "13.0.0")
    assert read(manifest("13.1.0")) == served("v1310", "13.1.0")
    client.succeed(f"test ! -e {ROOT}/redist/nvidia/cuda/12.9.1")
    requests = bot_requests()
    assert ("GET", f"{BASE}/redistrib_12.9.1.json") not in requests, requests
    assert ("HEAD", f"{BASE}/redistrib_12.9.1.json") not in requests, requests
    check_ok()

with subtest("an unchanged manifest is only HEAD-requested"):
    before = bot_requests()
    out = observe_unchanged(SOURCES)
    assert out == [
        "observe: 0 downloaded, 2 unchanged (by ETag), 0 tree(s) recorded, 0 failed",
        "nothing to commit",
    ], out
    after = bot_requests()
    for version in ("13.0.0", "13.1.0"):
        path = f"{BASE}/redistrib_{version}.json"
        assert after[("HEAD", path)] == before[("HEAD", path)] + 1, (path, before, after)
        assert after[("GET", path)] == before[("GET", path)], (path, before, after)
    assert after[("GET", BASE + "/")] == before[("GET", BASE + "/")] + 1, (before, after)

with subtest("the archives are indexed through Nix in the guest"):
    first = {v: archive(read(manifest(v))) for v in ("13.0.0", "13.1.0")}
    index_ok(SOURCES, [a["sha256"] for a in first.values()])
    assert read(index_file(first["13.0.0"]["sha256"])) == fixture_file("v1300", "expected-index")
    assert read(index_file(first["13.1.0"]["sha256"])) == fixture_file("v1310", "expected-index")
    check_ok()
    first_rev = head()

with subtest("a corrupt version fails alone, and a later version is still observed"):
    publish("v1320Corrupt", "v1330")
    status, out, err = bot(SOURCES, "observe", "--commit")
    assert status == 1, (status, out, err)
    assert out.splitlines() == [
        "observe: 1 downloaded, 2 unchanged (by ETag), 0 tree(s) recorded, 1 failed",
        "committed 1 changed file(s)",
    ], out
    body = commit_body()
    assert body[0] == "added " + manifest("13.3.0") and body[-1] == "tool: vm-test", body
    failure = "\n".join(body[1:-1])
    assert failure.startswith("failed redist/nvidia/cuda/13.2.0: ValidationError: "), body
    assert err == failure + "\n", (err, failure)
    client.succeed(f"test ! -e {ROOT}/redist/nvidia/cuda/13.2.0")
    assert read(manifest("13.3.0")) == served("v1330", "13.3.0")

    publish("v1320")
    observe_ok(SOURCES, ["added " + manifest("13.2.0")])
    assert read(manifest("13.2.0")) == served("v1320", "13.2.0")

with subtest("a version neither listed nor served is removed"):
    cdn.succeed(f"rm /srv{BASE}/redistrib_13.1.0.json")
    publish()
    cdn.succeed(f"curl -s -o /dev/null -w '%{{http_code}}' http://localhost{BASE}/redistrib_13.1.0.json | grep -Fx 404")
    observe_ok(SOURCES, ["removed " + manifest("13.1.0")])
    client.succeed(f"test ! -e {ROOT}/redist/nvidia/cuda/13.1.0")
    check_ok()

with subtest("a re-published archive is indexed through Nix, and the diff names the changed file"):
    publish("v1300Republished")
    observe_ok(SOURCES, ["changed " + manifest("13.0.0")])
    assert read(manifest("13.0.0")) == served("v1300Republished", "13.0.0")
    old, new = first["13.0.0"], archive(read(manifest("13.0.0")))
    assert new["relative_path"] == old["relative_path"] and new["sha256"] != old["sha256"], (old, new)
    index_ok(SOURCES, [new["sha256"]] + [archive(read(manifest(v)))["sha256"] for v in ("13.2.0", "13.3.0")])
    assert read(index_file(new["sha256"])) == fixture_file("v1300Republished", "expected-index")
    path = manifest("13.0.0")
    status, out, err = bot(SOURCES, "diff", f"{first_rev}:{path}", f"{head()}:{path}")
    assert status == 0 and err == "", (status, out, err)
    assert json.loads(out) == {
        "summary": {"added": 0, "removed": 0, "changed": 1, "unchanged": 0},
        "changes": {
            "libfoo/linux-x86_64": {
                "status": "changed",
                "old": old["relative_path"],
                "new": new["relative_path"],
                "sha256": {"old": old["sha256"], "new": new["sha256"]},
                "files": {"added": [], "removed": [], "changed": ["lib/libfoo.so"]},
            }
        },
    }, out
    check_ok()
