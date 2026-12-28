# vm-forge: git observation against Gitea, and PyPI provenance against the same forge. Runs after nix/vm/common.py and
# a header giving USER, PASSWORD, WORK, GIT_SOURCE, PYPI_SOURCE (see nix/vm-tests.nix).
# ruff: noqa: F821

URL = GIT_SOURCE["url"]
REFS = GIT_SOURCE["id"] + "/refs.json"
OBJECTS = GIT_SOURCE["id"] + "/objects.json"
RELEASES = ("refs/tags/v1.0.0", "refs/tags/v1.1.0")  # the tags GIT_SOURCE's releaseTags matches
RELEASES_NIX = "/etc/released-bot/releases.nix"
ARCHIVAL = "node: $Format:%H$\ndescribe-name: $Format:%(describe:tags=true)$\nref-names: $Format:%D$\n"
ATTRIBUTES = ".git_archival.txt export-subst\nignored.txt export-ignore\n"


def work(command):
    """git in the upstream checkout, with fixed dates in two different offsets."""
    return client.succeed(
        f"cd {WORK} && GIT_AUTHOR_DATE='1700000000 -0700' GIT_COMMITTER_DATE='1700000100 +0530' git {command}"
    )


def ls_remote(url):
    out = client.succeed(f"git ls-remote --heads --tags {url}")
    return {name: oid for oid, name in (line.split("\t") for line in out.splitlines())}


def fact(oid):
    """What objects.json must say about an object, from git in the upstream checkout."""
    kind = work(f"cat-file -t {oid}").strip()
    if kind == "commit":
        tree, authored, committed = work(f"show -s --format='%T %aI %cI' {oid}").split()
        return {"type": "commit", "tree": tree, "authored": authored, "committed": committed}
    assert kind == "tag", (oid, kind)
    work(f"update-ref refs/oracle/tag {oid}")
    target, target_type, tagged = work(
        "for-each-ref --format='%(object) %(type) %(taggerdate:iso-strict)' refs/oracle/tag"
    ).split()
    work("update-ref -d refs/oracle/tag")
    return {"type": "tag", "object": target, "objectType": target_type, "tagged": tagged}


def release_expr(tag):
    """The release of a tag as nix/releases.nix makes it from the data root and the sources: the fetchzip of the
    commit's archive, with the recorded narHash and its export-subst files put back."""
    return (
        f"(import {RELEASES_NIX} {{ pkgs = import {json.dumps(NIXPKGS)} {{ }}; "
        f"sources = builtins.fromJSON (builtins.readFile {json.dumps(GIT)}); data = {ROOT}; }})"
        f".{json.dumps(GIT_SOURCE['id'])}.{json.dumps(tag)}"
    )


def build_release(tag):
    """Build a tag's release in the guest (the fetch checks the recorded hash). Returns its store path."""
    return client.succeed(f"nix build --impure --no-link --print-out-paths --expr {q(release_expr(tag))}").strip()


def assert_release(out):
    """A release's output: the export-subst file as committed, the export-ignore'd file absent."""
    assert client.succeed(f"cat {out}/.git_archival.txt") == ARCHIVAL
    client.succeed(f"test ! -e {out}/ignored.txt")


def raw_hash(url):
    """The narHash of an archive as served, nothing put back: what fetchzip alone would need."""
    out = client.succeed(f"nix store prefetch-file --option tarball-ttl 0 --unpack --json {url}")
    return json.loads(out)["hash"]


def expect_objects(expected, refs, objects):
    """Add to `expected` the facts of objects `refs` names for the first time, and for each release commit that has
    no narHash yet: its export-subst file as committed (from the upstream checkout), and the narHash of its release,
    which nix/releases.nix builds in the guest from what objects.json records."""
    for oid in sorted(set(refs.values()) - set(expected)):
        expected[oid] = fact(oid)
    for ref in RELEASES:
        commit = refs.get(ref + "^{}")
        if commit is not None and "narHash" not in expected[commit]:
            committed = work(f"show {commit}:.git_archival.txt")
            assert committed == ARCHIVAL, committed
            expected[commit]["exportSubst"] = {".git_archival.txt": committed}
            assert objects[commit].get("exportSubst") == expected[commit]["exportSubst"], objects[commit]
            out = build_release(ref.removeprefix("refs/tags/"))
            assert_release(out)
            expected[commit]["narHash"] = client.succeed(f"nix hash path {out}").strip()
            # The hazard is real here: the archive as served does not have the recorded hash.
            assert raw_hash(f"{URL}/archive/{commit}.tar.gz") != expected[commit]["narHash"]


def assert_recorded(expected):
    """refs.json is the forge's listing, objects.json is exactly the expected facts, and `check` passes."""
    refs = read_json(REFS)
    assert refs == ls_remote(URL), (refs, ls_remote(URL))
    objects = read_json(OBJECTS)
    expect_objects(expected, refs, objects)
    assert objects == expected, (objects, expected)
    check_ok()
    return refs


def start_forge():
    start_all()
    forge.wait_for_unit("gitea.service")
    forge.wait_for_unit("nginx.service")
    forge.wait_for_open_port(443)
    forge.wait_until_succeeds("curl -sf http://localhost:3000/api/v1/version")
    forge.succeed(
        "su -l gitea -c 'GITEA_WORK_DIR=/var/lib/gitea gitea admin user create "
        f"--username {USER} --password {PASSWORD} --email {USER}@example.com --must-change-password=false'"
    )
    forge.succeed(
        f"curl -sf -u {USER}:{PASSWORD} -H 'Content-Type: application/json' "
        """-d '{"name":"tool","private":false}' http://localhost:3000/api/v1/user/repos"""
    )
    init_client()
    # The operator pushes with credentials, which the client's git configuration holds: the tool must not use them.
    client.succeed(f"git config --global url.https://{USER}:{PASSWORD}@forge/.insteadOf https://forge/")
    client.succeed(
        f"mkdir -p {WORK}/python/tool",
        f"printf 'from .core import VALUE\\n' > {WORK}/python/tool/__init__.py",
        f"printf 'VALUE = 1\\n' > {WORK}/python/tool/core.py",
        f"printf 'tool\\n' > {WORK}/README.md",
        # What setuptools-scm projects (cuda-bindings, nccl, ...) commit: git archive fills it in.
        f"printf '%s' {q(ARCHIVAL)} > {WORK}/.git_archival.txt",
        f"printf '%s' {q(ATTRIBUTES)} > {WORK}/.gitattributes",
        f"printf 'not in archives\\n' > {WORK}/ignored.txt",
    )
    work("init -q -b main")
    work("add -A")
    work("commit -q -m one")
    work("tag -a v1.0.0 -m 'release 1.0.0'")
    work("tag snap")
    work("tag -a old -m old")
    work("branch dev")
    work(f"remote add origin {URL}")
    work("push -q origin main dev --tags")


GIT = write_sources("git", [GIT_SOURCE])
ALL = write_sources("all", [GIT_SOURCE, PYPI_SOURCE])
start_forge()
expected: dict = {}

with subtest("the first pass records the listing and a fact for every object"):
    observe_ok(GIT, ["added " + OBJECTS, "added " + REFS])
    refs = assert_recorded(expected)  # objects.json has exactly the facts of the objects refs.json names
    assert "narHash" in expected[refs["refs/tags/v1.0.0^{}"]]
    observe_unchanged(GIT)

with subtest("Gitea serves a commit's source archive at /archive/<commit>.tar.gz"):
    release = refs["refs/tags/v1.0.0^{}"]
    listing = client.succeed(f"curl -sf {URL}/archive/{release}.tar.gz | tar -tzf - | grep -v '/$'").split()
    files = work(f"ls-tree -r --name-only {release}").split()
    assert "ignored.txt" in files, files
    assert sorted(listing) == sorted("tool/" + f for f in files if f != "ignored.txt"), (listing, files)
    # ...and fills in the export-subst file as git archive does, so it differs from what was committed.
    archived = client.succeed(f"curl -sf {URL}/archive/{release}.tar.gz | tar -xzOf - tool/.git_archival.txt")
    assert archived.splitlines()[0] == f"node: {release}", archived

with subtest("a force-pushed branch"):
    client.succeed(f"printf 'VALUE = 2\\n' > {WORK}/python/tool/core.py")
    work("commit -q -a --amend -m one-amended")
    work("push -q -f origin main")
    observe_ok(GIT, ["changed " + OBJECTS, "changed " + REFS])
    refs = assert_recorded(expected)
    assert refs["refs/heads/main"] == work("rev-parse main").strip()
    assert refs["refs/heads/dev"] != refs["refs/heads/main"]

with subtest("a moved release tag gets the narHash of its new commit"):
    first_release = refs["refs/tags/v1.0.0^{}"]
    work("tag -f -a v1.0.0 -m moved")
    work("push -q -f origin v1.0.0")
    observe_ok(GIT, ["changed " + OBJECTS, "changed " + REFS])
    refs = assert_recorded(expected)
    moved = refs["refs/tags/v1.0.0^{}"]
    assert moved == work("rev-parse main").strip() and moved != first_release, (moved, first_release)
    objects = read_json(OBJECTS)
    assert objects[moved]["narHash"] != objects[first_release]["narHash"], objects

with subtest("a deleted tag"):
    before_objects = read(OBJECTS)
    work("push -q origin :refs/tags/old")
    observe_ok(GIT, ["changed " + REFS])
    refs = assert_recorded(expected)
    assert "refs/tags/old" not in refs
    assert read(OBJECTS) == before_objects

with subtest("a restored tag"):
    work("push -q origin refs/tags/old")
    observe_ok(GIT, ["changed " + REFS])
    refs = assert_recorded(expected)
    assert read(REFS) == show_file("HEAD~2", REFS), "the restored listing is not the one before the deletion"
    assert read(OBJECTS) == before_objects

with subtest("a forge outage fails the pass and changes no file"):
    before = snapshot()
    forge.succeed("systemctl stop gitea.service")
    status, out, err = bot(GIT, "observe", "--commit")
    forge.succeed("systemctl start gitea.service")
    assert status == 1, (status, out, err)
    assert untimed(out) == [
        "observe: 0 downloaded, 0 unchanged (by ETag), 0 tree(s) recorded, 1 failed",
        "nothing to commit",
    ], out
    assert err == (
        "failed github/alice/tool: RuntimeError: git ls-remote --heads --tags failed: "
        f"fatal: unable to access '{URL}/': The requested URL returned error: 502\n"
    ), err
    assert snapshot() == before, "the outage changed the data root"
    forge.wait_until_succeeds("curl -sf http://localhost:3000/api/v1/version")

with subtest("the next pass recovers"):
    client.succeed(f"printf 'VALUE = 3\\n' > {WORK}/python/tool/core.py")
    work("commit -q -a -m three")
    work("tag -a v1.1.0 -m 'release 1.1.0'")
    work("push -q origin main v1.1.0")
    observe_ok(GIT, ["changed " + OBJECTS, "changed " + REFS])
    refs = assert_recorded(expected)
    assert "narHash" in expected[refs["refs/tags/v1.1.0^{}"]]

with subtest("a release keeps its hash when git archive fills in its export-subst file differently"):
    commit = refs["refs/tags/v1.1.0^{}"]
    url = f"{URL}/archive/{commit}.tar.gz"
    recorded = read_json(OBJECTS)[commit]["narHash"]
    assert read_json(OBJECTS)[commit]["exportSubst"] == {".git_archival.txt": ARCHIVAL}
    before_objects = read(OBJECTS)
    raw_before = raw_hash(url)
    # A new branch and a second tag at the commit change what %D (and possibly %(describe)) becomes.
    work(f"push -q origin {commit}:refs/heads/stable {commit}:refs/tags/nightly")
    # Gitea streams each archive from git archive, as the repository is at the request (STREAM_ARCHIVES), as GitHub does.
    raw_after = raw_hash(url)
    assert raw_after != raw_before, (raw_before, raw_after)
    lines = client.succeed(f"curl -sf {url} | tar -xzOf - tool/.git_archival.txt").splitlines()
    assert [line.split(": ", 1)[0] for line in lines] == ["node", "describe-name", "ref-names"], lines
    assert lines[0] == f"node: {commit}", lines

    # The release, fetched afresh from the archive as it is now, still has the recorded hash.
    out = build_release("v1.1.0")
    client.succeed(f"nix store delete {out}")
    client.succeed(f"test ! -e {out}")
    assert build_release("v1.1.0") == out
    assert_release(out)
    assert client.succeed(f"nix hash path {out}").strip() == recorded

    # The next pass records the new refs, and no fact changes.
    observe_ok(GIT, ["changed " + REFS])
    refs = assert_recorded(expected)
    assert refs["refs/heads/stable"] == commit and refs["refs/tags/nightly"] == commit, refs
    assert read(OBJECTS) == before_objects

with subtest("PyPI files are indexed through Nix and verified against their tags"):
    forge.succeed("pypi-publish wheel v1.0.0 1.0.0")
    forge.succeed("pypi-publish wheel v1.1.0 1.1.0 tool/core.py")
    forge.succeed("pypi-publish index")
    served = json.loads(forge.succeed("cat /srv/pypi/simple/tool/index.json"))["files"]
    # The first pass that sees the versions records the trees of their tags: verify reads nothing else of the forge.
    trees = [f"added {GIT_SOURCE['id']}/trees/{refs[f'refs/tags/v{v}^{{}}']}" for v in ("1.0.0", "1.1.0")]
    out = observe_ok(ALL, ["added pypi/tool.json", *trees])
    assert out[0] == "observe: 1 downloaded, 0 unchanged (by ETag), 2 tree(s) recorded, 0 failed", out
    assert read_json("pypi/tool.json") == {
        f["filename"]: {
            "sha256": f["hashes"]["sha256"],
            "size": f["size"],
            "uploaded": "2026-01-02T03:04:05Z",
            "yanked": False,
            "url": f["url"],
        }
        for f in served
    }, read("pypi/tool.json")
    index_ok(ALL, [f["hashes"]["sha256"] for f in served])

    passing, failing = refs["refs/tags/v1.0.0^{}"], refs["refs/tags/v1.1.0^{}"]

    def verdict(version, commit, kind, same, differs, findings=None):
        dist = f"tool-{version}.dist-info"
        return {
            "source": "pypi/tool",
            "version": version,
            "tag": f"v{version}",
            "verdict": kind,
            "commit": commit,
            "artifacts": [
                {
                    "name": f"tool-{version}-py3-none-any.whl",
                    "same": same,
                    "crlf": 0,
                    "delvewheel": 0,  # no Windows wheel
                    "licenses": 0,  # the wheel ships none
                    "differs": differs,
                    "not_in_tag": [],
                    "missing": [],  # the wheel holds every file of python/tool/
                    "unshipped": [],  # the source excuses nothing
                    "generated": [],
                    "metadata": 3,
                    "without_tree": 0,
                    "transformed": {},
                    "license_findings": [],
                    "unverifiable": [f"{dist}/METADATA", f"{dist}/RECORD", f"{dist}/WHEEL"],
                    "path_map": {"tool/": "python/tool/"},
                }
            ],
            "tried": [],  # tags come from `tag`, not `declared`
            "disagreements": [],
            "conflicting_paths": [],
            "unindexed": [],
            "problems": [],  # nothing yanked, late or rebuilt
            "shared": 0,  # one artifact per version: nothing to agree on
            "findings": findings,
            "acknowledged": None,
            "stale_acknowledgment": None,
            "known_behavior": None,
        }

    status, out, err = bot(ALL, "verify", "--json")
    assert status == 1 and err == "", (status, out, err)
    findings = json.loads(out)[1]["findings"]  # the digest of the failure: what an acknowledgment of it would name
    assert re.fullmatch("[0-9a-f]{64}", findings), out
    assert json.loads(out) == [
        verdict("1.0.0", passing, "pass", 2, []),
        verdict("1.1.0", failing, "fail", 1, ["tool/core.py"], findings),
    ], out
    status, out, err = bot(ALL, "verify")
    assert status == 1 and err == "", (status, out, err)
    assert (
        out.splitlines()
        == [
            f"pypi/tool 1.0.0 [v1.0.0 {passing[:10]}]: PASS 2 same, 3 metadata",  # counts that are zero are left out
            f"pypi/tool 1.1.0 [v1.1.0 {failing[:10]}]: FAIL 1 same, 1 differ, 3 metadata",
            f"  findings {findings}",
        ]
    ), out
    check_ok()

with subtest("no credentials reach the data"):
    observe_unchanged(ALL)
    # A source naming credentials is refused before anything is read or written, and the refusal does not echo them.
    before = snapshot()
    leaky = write_sources("credentials", [dict(GIT_SOURCE, url=f"https://{USER}:{PASSWORD}@forge/{USER}/tool")])
    status, out, err = bot(leaky, "observe", "--commit")
    assert status == 1, (status, out, err)
    assert PASSWORD not in out + err, (out, err)
    assert snapshot() == before
    # Nothing under the data root, .git included, and nothing in its history (whose objects are compressed) holds
    # the password.
    status, out = client.execute(f"grep -rlF {q(PASSWORD)} {ROOT}")
    assert status == 1, (status, out)
    history = client.succeed(f"git -C {ROOT} log --all -p --format=%H%n%B")
    assert PASSWORD not in history
