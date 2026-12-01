# The VM tests' helpers for the client. nix/vm-tests.nix runs this after a header of constants (ROOT, ENV, NIXPKGS,
# CACHE, the imports) and before one test's own file, in the test driver's namespace, where `client` is a machine. The driver lints the combined script; ruff here sees this file alone, so the names the header and the
# driver define are undefined to it.
# ruff: noqa: F821


def q(*args):
    return " ".join(shlex.quote(str(a)) for a in args)


def read(path):
    """A file of the data root, by its path in the root."""
    return client.succeed(f"cat {q(ROOT + '/' + path)}")


def read_json(path):
    return json.loads(read(path))


def head():
    """The data root's HEAD, or "" before the first commit."""
    return client.succeed(f"git -C {ROOT} rev-parse --verify --quiet HEAD || true").strip()


def commit_body():
    """The lines of the last commit's body."""
    return client.succeed(f"git -C {ROOT} log -1 --format=%b").rstrip("\n").split("\n")


def show_file(rev, path):
    return client.succeed(f"git -C {ROOT} show {q(rev + ':' + path)}")


def index_file(sha256):
    return f"indexes/{sha256[:2]}/{sha256}"


def write_sources(name, sources):
    """A sources file outside the data root (sources live with the tool, not the data)."""
    path = f"/root/sources-{name}.json"
    client.succeed(f"printf '%s' {q(json.dumps(sources))} > {path}")
    return path


def bot(sources, *args):
    """The installed CLI over the data root. Returns (status, stdout, stderr)."""
    status, out = client.execute(
        f"{ENV} released-bot --data {ROOT} --sources {sources} {q(*args)} 2>/tmp/released-bot.err"
    )
    err = client.succeed("cat /tmp/released-bot.err")
    print(f"released-bot {' '.join(args)}: exit {status}\n--- stdout\n{out}--- stderr\n{err}---")
    return status, out, err


def untimed(out):
    """observe's stdout lines, its summary without the times it ends with (which vary)."""
    return [line.split("; ")[0] for line in out.splitlines()]


def observe_ok(sources, changes):
    """A pass that succeeds and commits exactly these changes ("added <path>", ...). Returns its stdout lines."""
    before = head()
    status, out, err = bot(sources, "observe", "--commit")
    assert status == 0 and err == "", (status, out, err)
    assert head() != before, "nothing was committed"
    assert commit_body() == sorted(changes) + ["tool: vm-test"], commit_body()
    return untimed(out)


def observe_unchanged(sources):
    """A pass that succeeds and commits nothing. Returns its stdout lines."""
    before = head()
    status, out, err = bot(sources, "observe", "--commit")
    assert status == 0 and err == "", (status, out, err)
    assert head() == before, commit_body()
    assert out.splitlines()[-1] == "nothing to commit", out
    return untimed(out)


def check_ok():
    status, out, err = bot("/dev/null", "check")
    assert (status, out, err) == (0, "check: 0 problem(s)\n", ""), (status, out, err)


def index_ok(sources, sha256s):
    """`index --commit` builds and commits exactly the indexes of these artifacts, saying of each as it finishes."""
    n = len(sha256s)
    status, out, err = bot(sources, "index", "--commit")
    assert status == 0 and [line.split(" (")[0] for line in err.splitlines()] == ["indexed"] * n, (status, out, err)
    assert out.splitlines() == [f"index: {n} written, 0 not", f"committed {n} changed file(s)"], out
    assert commit_body() == sorted(f"added {index_file(s)}" for s in sha256s) + ["tool: vm-test"], commit_body()


def snapshot():
    """Everything a pass could change: HEAD, the work tree's status and every file's content."""
    return client.succeed(
        f"cd {ROOT} && git rev-parse HEAD && git status --porcelain --ignored && "
        "find . -path ./.git -prune -o -type f -print0 | sort -z | xargs -0 sha256sum"
    )


def init_client():
    client.wait_for_unit("multi-user.target")
    print("binary cache: " + client.succeed(f"du -sh --apparent-size {CACHE} && ls {CACHE} | grep -c narinfo"))
    client.succeed(
        "git config --global user.name released-bot",
        "git config --global user.email released-bot@example.com",
        f"git init -q -b data {ROOT}",
    )
