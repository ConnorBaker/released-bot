# released-bot

Watches upstream sources and records what they say, as files in git:
- git repositories: their branches and tags, plus published GitHub releases and uploaded assets for selected repos;
- NVIDIA's CUDA redistributable manifests;
- PyPI projects: the files each release publishes.

Each observation pass is one commit (and one more for the indexes it built), and its body lists the changed files.
`git log` therefore answers "what changed upstream, and when". On top of the record:
- `diff` says which archives, and which files inside them, a re-publish changed;
- `verify` says whether a project's published files hold what its release tag holds.

The code lives on `main`. The record lives on the `data` branch, which holds only data. The tool runs against a
checkout of `data`, given as `--data`.

## What is recorded, and why only this

Only what upstream says, and could stop saying, is stored. Facts about immutable things are keyed by immutable IDs, so
they never go stale: a key, once written, is never removed or rewritten, and a fact only ever gains what was not known
when it was written (a release commit's narHash, when its tag appears later or a first attempt failed). Everything else
is derived from these files, by Nix or by the tool, and is not stored, but for one file kept for reading:
`PROVENANCE.md`, the `verify` report, which the record job commits whenever it changes.

| File (on `data`) | What it holds | Key |
|---|---|---|
| `github/<o>/<r>/refs.json` | exactly what `git ls-remote --heads --tags` lists: ref → object ID, plus `<tag>^{}` → the peeled object for an annotated tag | ref name (changes) |
| `github/<o>/<r>/releases.json` | published GitHub releases and their uploaded assets, including the download URL, size and SHA-256 when GitHub supplies it | GitHub release and asset IDs |
| `github/<o>/<r>/objects.json` | a fact for every object `refs.json` has named: a commit's tree and its author and commit dates; a tag's target and date (a date git holds but a timestamp cannot is null); for a release commit, the narHash fetchzip verifies, and the export-subst files it was taken with (below) | object ID (keys append-only) |
| `github/<o>/<r>/trees/<commit>` | a release commit's files as a build from a full checkout sees them (submodules included, Git LFS objects resolved), in index format; recorded at first sight for each commit `verify` may read (`verify.release_tags`) | commit ID (never changes) |
| `github/<o>/<r>/blobs/<oid>` | a blob's content: the commits’ own symlink targets and the source files used by version and transformation checks | blob ID (never changes) |
| `redist/nvidia/<product>/<version>/manifest.json` | NVIDIA's manifest, the bytes as served | URL (changes) |
| `pypi/<project>.json` | the files PyPI's simple index lists: sha256, size, upload time, yanked, URL; and those it listed before, kept with `removed` (when first seen gone); a file listed before with other sha256s keeps them in `previous` | file name (PyPI never reuses one) |
| `indexes/<aa>/<sha256>` | the files inside the artifact with that sha256, in `git ls-tree -r` format, plus alternative IDs | artifact sha256 (never changes) |
| `indexes/<aa>/<sha256>.unavailable` | instead of an index, for an artifact that could not be fetched for good (HTTP 403, 404 or 410, or a hash mismatch): when, and the error. Not tried again unless asked. | artifact sha256 (never changes) |

An index lists one file per line, `<mode> blob <git blob id>\t<path>`, exactly as `git ls-tree -r` would list the same
files committed (git's order, git's quoting, and git's modes: executable when the owner may execute). So a file in a
wheel can be compared with the file at its tag without downloading either again. Two kinds of line follow a file's,
with the same mode and path:
- `<mode> lf <id>`: for a text file with CRLF line endings, the ID of its content with LF line endings, which is what a
  repository stores when a Windows checkout wrote CRLF;
- `<mode> delvewheel <id>`: for a file holding delvewheel's own patch (in one of the forms delvewheel 1.8 to 1.13
  writes), the ID of its content with the patch taken out.

Archives are read member by member and never extracted, so no file system or locale decides what a name or a mode
becomes. `check` refuses an index that is not exactly what the indexer writes.

## Commands

Run `released-bot --data <data checkout> --sources sources.json <command>`. Use `nix run .# --` to run it from the
flake.

| Command | What it does |
|---|---|
| `observe [--commit]` | One pass over every source in `sources.json` (see below). Exits non-zero if any source failed. Its summary ends with how long the sources and the trees took, and which source (or redist version) was slowest. |
| `index [--source ID] [--retry-unavailable] [--dry-run [--json]] [--plan FILE] [--from DIR] [--outcomes FILE] [--jobs N] [--commit]` | Builds, with Nix, the index of every artifact that has none and was not found unavailable (`--retry-unavailable`: those too). One `nix build` per artifact, `--jobs` at a time (default 4); each archive is deleted from the store right after its own build, and a line on stderr gives the artifact's size and how long its fetch and its index took. An artifact that cannot be fetched for good gets an `.unavailable` fact instead. `--dry-run --json` prints the plan; `--plan FILE` indexes exactly that plan; `--from DIR --plan FILE` checks every delivery against the original plan, keeping valid partial work. `--outcomes FILE` reports per-hash statuses. |
| `diff <rev>:<path> <rev>:<path>` (or two files) | The archives added, removed and changed between two manifests. For a changed archive whose two indexes exist, it also gives the files added, removed and changed inside it. |
| `verify [--json] [--raw] [--from FILE...] [--acknowledged FILE] [--markdown FILE] [--summary FILE] [--status FILE] [--index-outcomes FILE] [--commit]` | Checks eligible PyPI files against the selected source tree where available, shared paths across artifacts, and release metadata, including removals. It reads the data root alone: no network, no git history. Findings block the run unless they match a configured known behavior or an exact acknowledgment. Stale acknowledgments also block the run. `--json` prints the full results. `--raw` writes an input-bound bundle without acknowledgments; `--from` validates and merges complete bundles. `--summary` and `--status` are for CI (below). `--markdown` writes the verdicts and findings, along with the files, the tag and commit, and any acknowledgment or known behavior. `--commit` writes it to the data root's `PROVENANCE.md` and commits it, if it changed. |
| `check [--storage-only] [--against BASE [--incremental]]` | Validates the data root: the layout, every file's format (each manifest archive entry, each index and tree line, each `.unavailable` fact, each blob against its ID), and that every object `refs.json` names has a fact. With a local base commit, also checks append-only continuity. |

`check --storage-only` still validates every stored file, including requiring a JSON object for each NVIDIA
manifest. It leaves archive interpretation to `index` and the default full `check`. A new upstream schema can
therefore fail Indexing without preventing publication of the original bytes and unrelated observations.

`check --against BASE` compares the current checkout, including working changes, with one local commit. Use
`base=$(git -C "$data" rev-parse HEAD)` **before** the pass and supply that ID afterwards. Trees, blobs, indexes
and first `.unavailable` observations must not change or disappear. A successful retry may add the index. Object
facts can gain a `narHash` and accompanying `exportSubst` once. PyPI names and previous hashes must be retained,
including any displaced current hash. Refs, GitHub release listings, redistributable manifests and current PyPI
metadata can change. This checks the two endpoints, not intervening history or the accuracy of new observations.

Verification requires an observed PyPI listing for every configured project and recorded refs for each mapped
repository. A missing listing is an incomplete analysis (exit 2, no new report), not an observed empty project.
An empty listing yields no versions and is identified in the report. Missing trees and required source blobs
are release problems. `unindexed` details name each absent artifact and SHA-256 even when another verdict has
priority. They distinguish pending work from a permanent `.unavailable` observation (including time and reason).
`verify --index-outcomes FILE` adds run-specific failures or missing deliveries to JSON and exported Markdown;
these ephemeral diagnostics never change the offline report or acceptance digests.

`--incremental` requires `--against BASE` and assumes that baseline was already validated. It still checks the
tracked layout and append-only history between the endpoints, but parses only changed and untracked data, and
rechecks dependent refs when object facts change. It will **not** detect preexisting damage in unchanged files.
Run the default `check` on a new baseline and periodically thereafter. On the local 11,814-file snapshot
`621a97bf` → `e5e2b71b` (six files changed), incremental storage validation took 0.13–0.20 s over three runs;
full storage checks took 26–41 s. These are local measurements, not GitHub runner timings.

## How a pass works

- **git:** one `ls-remote` is the new `refs.json`.
  - Objects it names that have no fact yet are fetched by ID, with `--depth=1 --filter=tree:0`: commit and tag
    objects only, no trees or blobs.
  - Fetching by ID means the facts describe exactly the listed objects, however the refs move meanwhile.
  - A release commit (a tag matching `releaseTags`, peeled) with no narHash gets one from
    `nix store prefetch-file --unpack` of its archive, taken with its export-subst files put back (see below).
  - When `releaseAssetsSince` is set, the public GitHub Releases API also supplies published releases starting on
    that UTC date. Uploaded archives in supported formats join the index plan when GitHub provides a SHA-256.
    Other uploads, such as checksum text and package formats the indexer cannot read, are recorded as metadata.
- **redist:** the versions are those the CDN lists at or above the floor, plus every version already recorded. Any
  manifest that is a JSON object is stored as served; its archive entries are checked where they are used (`index`,
  `check`), so a change in NVIDIA's schema is still recorded.
  - For each one, a HEAD request reads the ETag. NVIDIA's ETag is `"<md5 of the body>:<upload time>"`. When that md5
    equals the md5 of the stored bytes, nothing is downloaded. Otherwise the manifest is downloaded and stored.
  - Nothing is cached, so a stale ETag or a racing CDN edge costs one download, never a missed change.
  - A recorded version is removed only when the CDN neither lists it nor serves it (404).
- **pypi:** one request to the simple index (JSON, PEP 691) gives `pypi/<project>.json`. A file it no longer lists is
  kept, marked `removed`; a file listed with another sha256 keeps the earlier ones in `previous`.
- **trees:** after the listings and refs, each commit a release may be verified against (`verify.release_tags`: each
  version's tags, or with `declared` every tag matching its `tags`) that has no tree yet gets one, once, at first
  sight, since tags move and repositories go away.
  - The tree is read as a full checkout sees it: submodules from the commit's own `.gitmodules`, Git LFS pointers
    replaced by their objects, each checked against its pointer's sha256 and size.
  - The commit’s own symlink targets, version files and transformation inputs go to `blobs/`, written
    first: a tree on disk means its record is whole. A tree recorded before its source named such a file gets that
    file's blob later: the tree names it by its id, so it is the content the tree had.
- **Writes:** every file is computed in full and written atomically (temporary file, then rename). `objects.json` is
  written before `refs.json`.
- **Concurrency:** eight things at a time: sources, and once a redist source's listing is in, each of its versions;
  each writes only its own files, and what they report is reported in `sources.json`'s order (a source's versions in
  version order). The trees come after, since the commits to record follow from the new listings and refs.
- **Isolation:** any failure in a source or a version is reported and changes no other source's files. A failed
  version changes none of its own; a git source whose narHash prefetch fails still records its refs and facts, and
  the hash is tried again next pass; a commit whose tree fails is tried again next pass. The pass then goes on.
- **Retries and timeouts:** HTTP retries transient failures (reset, truncated body, timeout, 5xx) twice. Git and
  network calls have timeouts, git never prompts, and no user or system git configuration or attributes apply.
  GitHub release pages also honor `Retry-After` and exhausted quota reset times (429 or rate-limited 403), with
  at most two waits totaling ten seconds per listing. Longer delays are reported for a later pass. An ordinary 403
  is not retried. A failed page preserves the previous listing; these requests remain anonymous.
- **The commit** (`--commit`):
  - It covers `github/`, `redist/`, `pypi/` and `indexes/` only (and not the temporary files an interrupted write
    leaves), so a person's edit elsewhere is never swept in.
  - The body lists each file as `added`, `changed` or `removed` (`--no-renames -z`), then the notes and failures,
    then the tool revision.

## Release archives and export-subst

GitHub's (and Gitea's) `/archive/<commit>.tar.gz` is `git archive` output. `git archive` fills in every file that
`.gitattributes` marks `export-subst`, replacing its `$Format:…$` placeholders. Projects using setuptools-scm ship
such a `.git_archival.txt`. What goes in depends on when the archive is made, not only on the commit:
- `%D` lists the branches and tags pointing at the commit at that moment;
- `%(describe)` and abbreviated hashes change as tags are added and the repository grows.

So the archive's narHash is not a fact about the commit. nixpkgs rewrites these files by hand for cuda-bindings,
cuda-pathfinder and nccl.

Here, the attributes are read from the commit's own `.gitattributes` (`git check-attr --source`, as `git archive`
reads them). The recorded narHash is the hash of the archive with each such file put back as committed. The commit's
fact names those files with their committed content (`exportSubst`). `lib.releases` writes them back in fetchzip's
`postFetch`, so the fetch reproduces the hash whenever it runs.

NCCL source archives are hashed starting at the 2.25 release series. Starting with 2.32.3, NCCL archives include
`bindings/nccl4py/.git_archival.txt`, whose `describe-name` comes from the nccl4py tags.

## Nix

- **Index builds:** an index is built by `python/released_bot/index.nix`: indexer.py runs over a plain `fetchurl` of
  the artifact.
  - The archive's store path is the one nixpkgs gives the same file, so an archive a CUDA package already fetched is
    not fetched again, and the other way round. `shares-nixpkgs-paths` checks this for a wheel (against
    `fetchPypi`), a redist archive (against `cudaPackages`) and a release (against `fetchFromGitHub`).
  - Nothing is fetched at evaluation time. The tool computes which artifacts are missing and hands Nix the list, and
    the fetches happen at build time, on whatever builders or farm Nix uses.
  - Each artifact is its own `nix build`, and its archive is deleted (`nix store delete`) right after: a nix build
    process keeps every path it realised alive until it exits, so one build of many would hold all their archives.
  - The nixpkgs is the one the tool was built with (`RELEASED_BOT_NIXPKGS`, set by the package's wrapper), imported by
    `index.nix` with no user config or overlays, so the derivations are the same on every machine. The tool runs the
    nix on `PATH`, and its own only when there is none.
- **Releases:** `lib.releases { pkgs; data = <data checkout>; }` gives, for each git source with `releaseTags`, every
  tag whose commit has a narHash, as a `fetchzip` source. Python alone decides which commits are releases (those of
  tags matching `releaseTags` get a narHash, prefetched under the name `source`, as fetchzip stores it). It is derived
  from `refs.json` and `objects.json` alone, so a tag that moved or disappeared is simply different or absent.
- **Verdicts:** `legacyPackages.<system>.verdicts.<release>` (a group's name, or a project's source id) and
  `.verdicts.all`, from `nix/verdicts.nix`. Each release is one derivation that runs `verify --raw` offline, in the
  sandbox, over a slice of the data: its sources, its projects' listings, its repository's tags (not its branches,
  which move every pass), the trees and blobs recorded for them, and the indexes of the files listed. The slice is
  read from the data's own JSON (`fromJSON`), and each index and tree is a store path of its own, so a derivation
  changes only when what it reads does.
  - The flake input `data` defaults to `path:./nix/no-data` for evaluation only; building verdicts requires observations. Give a checkout with
    `--override-input data git+file://<checkout>?shallow=1`.
  - `verify --raw` produces a `released-bot/verdicts-v2` object with `results` and per-release `groups` digests.
    `verify --from` requires each group (even empty) and each expected project/version exactly once. The digest
    binds raw rows to the effective source rules, listings, tags, recorded trees, blobs and indexes in that slice.
    A changed branch alone is irrelevant. The merger checks these inputs without parsing archives or repeating
    verification, rejects altered, stale or pre-acknowledged rows and restores direct verification order. It trusts
    the builder, not arbitrary third-party results. Regenerate old `--raw` bundles and bare lists; `verify --json` remains a list.
    Acknowledgments are applied only after merging, so policy-only acknowledgment edits need no new raw verdicts.
- **Checks:** `nix flake check` runs:
  - `unit-tests`: the unit tests against the installed package, a check of its own, so editing a test rebuilds
    neither the tool nor the VM tests;
  - `workflow-tests`: `tests/workflow/routing.mjs` evaluates the production GitHub Actions expressions and runs
    their gate commands; `tests/workflow/helper.sh` exercises the actual verifier and helper against a disposable
    Git checkout, including interrupted builds, missing delivery, malformed results and repeat runs. No GitHub access
    or write token is needed. Run locally with `nix build .#checks.<system>.workflow-tests`;
  - `pre-commit`: pyright (strict), and treefmt (ruff, nixfmt), nil, statix, deadnix;
  - `index-matches-git`: the index derivation against git's own listing of the same tree;
  - `releases-are-hashed-tags`: `lib.releases` against a fixture, which includes a tag whose commit has no narHash;
  - `shares-nixpkgs-paths` (above);
  - the VM tests `vm-forge` and `vm-cdn` in the x86_64-linux CI matrix (they need KVM).

On a local ARM64 Linux KVM host, run the same test definitions natively without changing the CI matrix:

```console
nix build --builders '' --no-link -L .#legacyPackages.aarch64-linux.vmTests.{vm-cdn,vm-forge}
```

This exercises the ARM64 builds and guests, not x86_64. On an x86_64 Linux KVM host, run
`nix build --builders '' --no-link -L .#checks.x86_64-linux.{vm-cdn,vm-forge}`.

## CI

Every action is pinned to a commit. `ci.yml` writes to Hestia's cache (the GitHub Actions cache), and so do
`observe.yml`'s observe and record jobs (the verdicts). They use upstream Hestia with per-workflow GC roots
([Mic92/hestia#203](https://github.com/Mic92/hestia/pull/203)). Until a release includes the change, observe builds
the binary from the pinned upstream commit once per run and shares it with record. The index jobs read the cache.

- **`ci.yml`** (pushes to `main`, pull requests, weekly): every flake check, through hestia's matrix. The flake is
  evaluated once, then each check that is not cached yet runs as its own job (GitHub's x86_64 Linux runners for public
  repositories have KVM).
  - The eval job also builds `.#released-bot`, so every run's root holds the tool: a cached check registers only its
    `.drv`, which reaches none of its outputs.
  - The weekly run keeps `main`'s root, which `observe.yml` reads the tool from, from expiring (14 days).
- **`observe.yml`**, hourly (GitHub drops some scheduled runs and delays others by hours). Data checkouts are depth 1
  and keep no credentials; the token reaches only `.github/push-data`, which pulls with rebase, then pushes.
  - **observe:** `observe --commit`, validated with `check --storage-only --incremental --against` before pushing. Then `index --dry-run --json` is the plan, uploaded as an
    artifact, and its groups (the distinct first hex digits of the sha256s: the hash spreads the work evenly) are the
    matrix. With no groups, it verifies in place (`.github/verify-provenance`, below); index and record are skipped.
  - **index:** one job per group (at most 16), each in an empty data root of its own, runs
    `index --plan group.json --jobs 4`, largest artifact first, and uploads what it built as an artifact. Its log
    names the runner's CPU and each artifact's size, fetch time and index time. `nothing-but-nix` gives `/nix` room
    for the archives in flight. These jobs never write to the cache, so no archive reaches its 10 GB.
  - **record** (when there were groups): `index --from built --plan plan.json` reconciles payloads and per-worker
    receipts against the original plan. Every SHA gets an outcome: `indexed`, `unavailable`, `fetch-failed`,
    `index-failed`, `missing` or `invalid`. Missing deliveries (even if a worker reported success), conflicting or
    unplanned results and unsuccessful builds fail Indexing. Valid partial work and first permanent failure markers are
    committed, checked against the pre-merge commit and pushed. Then `.github/verify-provenance` builds `.#legacyPackages.x86_64-linux.verdicts.all` (with
    `--override-input data git+file://...?shallow=1`) and runs `verify --from ... --acknowledged --commit` on the
    results. Changed `PROVENANCE.md` is committed and pushed. Verdicts go to the cache (`no-closure`: not the input
    data). The next run builds only verdicts whose inputs changed.
  - **Observation**, **Indexing**, **Data integrity**, **Verification** and **Provenance** are separate statuses.
    Partial collection/build failures do not discard good observations. Invalid data is not pushed. A failed
    verifier is not a completed provenance check. An analysis with outstanding findings succeeds operationally
    but fails Provenance. Publication errors remain failures of the job doing the upload or push.
  - The **provenance** artifact contains full `results.json`, `PROVENANCE.md`, `status.json` and `summary.md` for
    14 days, with `index-outcomes.json` on matrix runs. `--status` requires a fresh path. It writes the blocker count, identities and unmatched acknowledgments only after
    analysis and any requested commit complete. `--summary` compares to the prior report’s final marker:
    new, changed, outstanding and resolved blockers. Resolved means no longer blocking, including acceptance;
    a missing or legacy marker establishes a baseline. Only current blockers, not the change summary, are embedded
    in the data report, so identical runs do not generate commits.
  - Measured on the runners: NVIDIA's CDN gives about 9 MB/s per connection, and indexing is CPU-bound, about 26 MB/s
    per 4-core runner. An index job's setup takes 10 to 40 s.
- **`audit.yml`**, weekly and on demand: an independent, read-only full `check` of `data`, including unchanged
  indexes and archive interpretation. No observation, merge, or push.
- **`gc.yml`**, daily: hestia's garbage collection of its cache.

## Provenance (`verify`)

`python/released_bot/verify.py` coordinates release selection and verdicts. `mapping.py` learns source paths,
`comparison.py` compares artifact files to the recorded tree, `agreement.py` compares distributions independently
of that tree, and `policy.py` handles release problems and acceptance. `results.py` defines the shared records. A pass does
**not** establish that binaries were built from that source. Each project's table gives per-version coverage:
matching content, LF/delvewheel normalization, exactly reconstructed files, generated exclusions, compiled files,
packaging metadata and files with no tree. Unshipped paths count the opposite direction, per artifact. Shared
and differing counts are distinct paths across artifacts, not pairs of wheels. No shared paths means there is no
cross-artifact evidence. The JSON gives the file lists for exceptions and identifies reconstructed paths by rule.

- **The tag's tree** is the one observe recorded (`trees/`), as a build from a full checkout sees it: submodules
  included, Git LFS objects resolved. `verify` reads the data root alone and fetches nothing.
- **Mapping.** Each artifact file is mapped to a path in the tree by a rule learned from the tree: drop k leading
  components, then add a prefix. Each directory takes the rule most of its own files vote for. So one wheel directory
  can come from several repository directories (cccl's headers come from `cub/`, `thrust/` and `libcudacxx/`).
- **A file matches** when its git blob ID, or its ID with CRLF line endings made LF, equals the tree's. In a Windows
  wheel's `__init__.py`, it may also match with delvewheel's own patch taken out. Where its directory maps, the tag
  may lack a file and have it under another root at the whole path the rule keeps (DALI's `include/dali/util/` over
  `dali/util/`).
- **What is compared:** everything but compiled code and the packaging's own metadata (a wheel's top-level
  `.dist-info`, an sdist's `PKG-INFO` and `.egg-info`). Bytecode is compared, so a stray `.pyc` fails. A wheel's
  `.data/purelib` and `.data/platlib` are compared at the paths they are installed at, and its scripts as they are.
  An sdist's `Cargo.toml` that Cargo's packaging rewrote is set aside, and its `Cargo.toml.orig` compared instead.
- **Licenses** (a wheel's `.dist-info/licenses/`, or an sdist's top-level `LICENSE`, `COPYING`, `NOTICE` or `EULA`
  its build copies in) are compared in full. The tag must have the same bytes: under the same name where the artifact
  maps or above; else under the same name anywhere (cutlass-operators takes `python/LICENSE.txt`); else in another file
  named like a license (nvidia-cutlass-dsl's `LICENSE` is the tag's `EULA.txt`). Otherwise a file of the same name
  where the artifact maps is reported as differing, and none as not in the tag. A license alone verifies nothing of a
  build: an artifact with nothing else to compare is `unverified`.
- **Groups.** One release split across projects (Transformer Engine's) is a `group`: each version is compared against
  one tree for all of them, and a tag file one project lacks is missing only if no other project of the group holds it
  unchanged. Every member's `unshipped` globs apply to the whole group, and a project of the group without the version
  is a release problem.
- **Failures:**
  - a file differs from the tag;
  - a file is not in the tag;
  - a file is missing: the tag has it under a directory the artifact maps into, and the artifact lacks it;
  - two artifacts of the version disagree on a file, build outputs included. For agreement only, an sdist's
    exact `<name>-<version>/` wrapper is removed when it encloses every entry. No `src/` directory is guessed.
    Tag mapping and packaging globs continue to use the original paths.
- **Exact transformations** in `sources.json` (`transforms`, literal paths and a `reason`):
  - `version-header` reads a tagged `template` and the configured version file, and checks the wheel `output`
    against the five CMake substitutions for `variable`, its major/minor/patch and an empty suffix. The file may
    have its owner-execute bit set; symlinks are not headers.
  - `cargo-readme` checks the named crate `manifest` against the precise insertion of `readme = "README.md"`
    before the lints table in an sdist. The corresponding README must match the tag too.
  - `observe` backfills missing inputs by recorded blob ID. Without the evidence, a mismatch still fails. No
    upstream code is executed. These checks explain individual outputs, not unrelated findings.
- **Packaging rules** in `sources.json`: each group is `{"reason": "...", "globs": ["..."]}`. Reasons describe
  assumptions rather than proving them. Legacy plain string lists are accepted in external configurations.
  - `generated`: artifact paths the build produces, such as `_version.py`, Cython's `.cpp`, or a script whose shebang
    setuptools rewrote. Listed, not compared with the tag.
  - `varies`: of those, the ones that may differ between artifacts of a version (Cython's `.cpp` embeds the build's
    temporary paths; cuda-bindings generates its `.pyx` per platform).
  - `unshipped`: tag paths a release need not hold, such as tests or the sources of a shipped binary. Each tag file a
    glob excuses is still listed (`unshipped`), so what could not be checked is explicit.
- **Release problems** fail a version too, with or without a repository (but a version with no tag is `no-tag`):
  - a yanked file;
  - a file uploaded more than a day after the version's first;
  - a wheel with a build number (a rebuild under the same version);
  - a file PyPI no longer lists (`removed`), or listed before with another sha256 (`previous`). A version PyPI no
    longer lists at all is still verified, and fails so;
  - a tree observe could not record (`tree not recorded: ...`);
  - with `version`, a tag whose tree declares another version than its own (`v1.2.3 declares 1.2.2 in pyproject.toml`),
    or none: a repository that did not bump its version string, so a build from the tag says it is another version.
- **Which tag:** the first of `tag`'s templates that exists. With `declared` instead, every tag whose tree's file
  declares the version, for a subproject versioned on its own inside a repository tagged for another. The version
  passes if it matches one of them, and is otherwise reported against the closest.

A version's verdict is the first of these that applies:

| Verdict | Meaning |
|---|---|
| `no-tag` | PyPI has the version and the repository has none of its tags (its artifacts are still compared with each other) |
| `fail` | any failure or release problem above |
| `unindexed` | an artifact of the version has no index yet |
| `unverified` | an artifact had nothing comparable but licenses (all compiled code, metadata or generated) |
| `pass` | every artifact was compared, and everything matches |
| `no-repo` | no repository configured: the artifacts agree with each other, and the release has no problem |

**Acknowledgments.** Exact acceptance of a release's findings goes in `acknowledged.json`, grouped by reason:
`[{"reason": ..., "versions": {"<source id>": {"<version>": "<digest>"}}}]`. The digest covers everything the verdict
rests on: the files PyPI lists for the version (name and sha256) and which are unindexed, the tag and commit, each
artifact's failures, the disagreements and the release problems. `verify` prints it under each failing version. An
acknowledged version is still reported, but doesn't fail the command while its findings stay exactly those. A new
file (indexed or not), a yank, a moved tag or another failure changes the digest, and the version fails again, with
the old reason shown. So does an acknowledgment of a version that passes or no longer exists, so the file stays
current.

**Known behavior.** For sources with `known_behavior`, the report retains the verdict and finding while the run can
succeed. `license-only-wheel` accepts a single wheel consisting of standard packaging metadata and licenses that
match the tag. `warp-commit-stamp` accepts a Windows ARM64 wheel whose sole mismatch is the tagged commit written
into `warp/config.py`. The verifier hashes the expected file using the tagged blob recorded by `observe`.
The version-stamp rules accept only the tagged version mismatch and its expected artifact change.
`cuda-tile-version` checks that every wheel replaced the `9.9.99` placeholder with the published version.
`earth2studio-version` checks that each artifact's `__init__.py` changes only the prerelease suffix.
`nemo-relay-patch-version` accepts a patch release whose tagged Cargo workspace still declares that minor
release's base version and whose artifacts pass the file comparisons. All rules require a recorded tag tree,
complete indexes, and no unrelated release problems.

The current report is `PROVENANCE.md` on the `data` branch (`verify --commit`): each version's verdict, and each
finding with the files it names, the tag and commit, and the acknowledgment that accepts it. It holds no time, so its
history (`git log -p data -- PROVENANCE.md`) is the history of the verdicts. Findings on the real data (2026-11-28; 32 projects, 2,569 artifacts, 366 versions). A full `verify` takes about 20 s,
offline, and its results are byte-identical, on all 366 versions, to those of the networked `verify` it replaced. Each
finding was checked against the artifact's and the tag's actual files:
- **Built from another commit than the tag:**
  - nvidia-cudnn-frontend 1.32.1 and 1.32.2 (the tags are on `develop`);
  - nvidia-cutlass-operators 0.3.0 (matches neither tag declaring it, v4.8.0 and v4.8.1);
  - nvidia-cutlass-dsl 4.3.x and nvidia-cutlass-dsl-libs-base (hand-written files differ, and there are MLIR bindings
    no tag holds). From 4.4.0, nvidia-cutlass-dsl is a metapackage, and from 4.6.0 it also holds a `.pth` that runs at
    interpreter start, written by packaging the repository doesn't have;
  - earth2studio (code differs in 0.17.0 and 0.20.0; every version's `__init__.py` is rewritten from the tag's
    pre-release version);
  - Transformer Engine 2.14.0 to 2.17.1, except 2.16.1: the torch and jax sdists' `build_tools/wheel_utils` differs from
    the tag's, a different hand edit each release (see below).
- **Files changed or added outside the build:**
  - cuda-tile (`VERSION` rewritten outside the repository, every version);
  - sphinx-llm 0.1.4 to 0.2.1 (a stray `.vscode/settings.json`);
  - nvmath-python 0.8.0 and 0.9.0 (stale or extra Windows-wheel files);
  - nemo-relay 0.6.0 (a changed `pyproject.toml`, and files uploaded 7 and 11 days late);
  - stray bytecode: Transformer Engine's torch and jax sdists hold `build_tools/__pycache__/*.cpython-310.pyc` in
    every version from 2.10.0, and nvidia-cutlass 4.2.0.0 ships Python 3.6 bytecode
    (`cutlass_library/source/tools/library/scripts/__pycache__/`). Each was packed from a checkout an earlier build
    had run in.
- **Metapackages** (`unverified`): cuda-python 12.9.5 onward and nvidia-cutlass-dsl 4.4.0 to 4.5.3 hold only their
  license, which matches the tag's, and their metadata.
- **Files the tag has, that the release left out and loads at run time:**
  - numba-cuda 0.20.0 to 0.30.4 (`template.html`);
  - warp-lang 1.10.1 to 1.12.1 (`libdevice.10.bc`);
  - nvidia-cudnn-frontend 1.30.0 (two `.cu` kernels).
- **Release problems:** cuda-core 1.3.0 is yanked (all 28 wheels).
- **No tag:** nvidia-cudnn-frontend 1.29.1, nvmath-python 1.0.1, nccl4py 0.3.1.post1 and nvdlfw-inspect 0.2.2.
- **warp-lang 1.19.0:** the win_arm64 wheel's `config.py` has `_git_commit_hash` set to the tag's commit. Warp's GitHub
  Actions build (`ci.yml`, step "Record Git commit") writes it on every build. The other four wheels have `None`, so
  they were built elsewhere (`build_lib.py` writes the hash only for scheduled nightly pipelines).
- **Transformer Engine** is one group of five projects. The meta wheel has the Python layer; transformer-engine-cu12
  and -cu13 have `libtransformer_engine.so` and the headers; the torch and jax sdists have the framework extensions'
  sources. Judged together, every file any of them ships matches the tag, and nothing the tag has under their
  directories is missing, in every version from 2.10.0. Two limits remain:
  - **Not checkable from PyPI:** the C++ and CUDA of `transformer_engine/common` (77 files in 2.10.0, 130 in 2.21.0)
    and the submodules (cutlass, nccl-extensions, googletest) ship only compiled into the library. `verify` lists the
    former as `unshipped`.
  - **Modified checkouts:** the torch and jax sdists' `build_tools/wheel_utils` was edited outside git in 2.14.0 to
    2.17.1, except 2.16.1. 2.14.0: `epel-release` removed from both Dockerfiles, and Docker images renamed. 2.14.1: the
    same Dockerfile edit, Dockerfile.aarch's `CMD` commented out, and `launch_aarch.sh` cut down to the CUDA 13 build.
    2.15.0: `epel-release` removed. 2.16.0: `build_wheels.sh` gained a `sed` rewriting the CUDA wheels' `WHEEL` tag.
    2.17.0: the CUDA 13 build removed from `launch_x86.sh`. 2.17.1: a CUDA 13 build added to it. The library wheels
    were built by these scripts (2.16.0's edit changes how they were packaged), so their compiled code came from a
    checkout that differs from the tag in at least these files.
  - The cu12 and cu13 wheels of 2.16.1 and 2.17.0 have no aarch64 build. This is recorded, not a failure.
  - From 2.16.0 the framework sdists' `LICENSE` is copied from the repository's root by their `setup.py`. It matches
    the tag's.

These examples describe the November snapshot, not today’s policy. See [release review notes](RELEASE-REVIEW.md)
for the December decisions, including which findings remain open. For the current status, read the generated
[report on `data`](https://github.com/ConnorBaker/released-bot/blob/data/PROVENANCE.md).

## Configuration: `sources.json`

| Kind | Fields |
|---|---|
| `git` | `id` (`github/<o>/<r>`), `url` (https, with no credentials, query or fragment), optional `releaseTags` and `releaseAssetsSince` (the earliest GitHub publication date to observe, in `YYYY-MM-DD` form) |
| `redist` | `id` (`redist/nvidia/<product>`), `product`, `floor` (versions below it are not discovered) |
| `policy` | `id` (`policy/<name>`), and any of `generated`, `unshipped`, `varies`, `transforms`. Not a source to observe. |
| `pypi` | `id` (`pypi/<project>`), `project`, `floor`, and optionally: `repo` (a git source's `id`) with either `tag` (and optionally `version`) or `declared`; `generated`, `varies`, `unshipped` (explained globs), `transforms` and `known_behavior` (see Provenance); `group` (projects one release is split across, sharing `repo` and `tag`); `prereleases` (default false: a, b, rc and dev versions are not indexed or verified) |

- **`policy`:** a PyPI source may reference one named policy, e.g. `"policy": "policy/dali"`. Its rules are
  applied before the project's own lists. Policies cannot inherit or set a repository, tag, version, floor, group
  or known behavior. Nix includes only referenced definitions in each slice. To see all affected projects:
  `jq -r '.[] | select(.policy == "policy/dali") | .id' sources.json`.
- **`tag`:** the tags a version may have, tried in order (`["v{version}", "v{short}"]`). `{short}` drops one trailing
  `.0`, as Transformer Engine's and cutlass's tags do. `{padded}` pads the minor and patch components to two digits,
  as in RAPIDS tags. `{base}` drops the fourth numeric component, as in nvImageCodec's wheel versions.
- **`declared`:** `{"tags": <regex>, "file": <path>, "pattern": <regex with one group>}`. The release tags are those
  matching `tags` whose `file` declares the version.
- **`version`:** `{"file": <path>, "pattern": <regex with one group>}`, with `tag`: the file the tag's tree declares
  the version in, which must be the version. Left out where the version comes from git or the build (setuptools-scm's
  `_version.py`, which `generated` names instead): the tree declares none.

The PyPI sources include NVIDIA's Python projects packaged in nixpkgs, the wheels published alongside them, and
selected CUDA and RAPIDS libraries. Separate PyPI projects for different CUDA versions each need a source entry.
Projects without a source tag mapping still have their files recorded and indexed. For nvidia-cutlass-operators,
`declared` finds the version from the `__version__` cutlass's tree declares in
`operators/cutlass/operators/__init__.py`.

## Promises, and where each is held

| Promise | Held by |
|---|---|
| `refs.json` is the listing; every object it names has a fact | construction (observe.py writes facts, then the listing); `check`; `test_refs_json_is_the_listing_and_every_object_has_a_fact`, `test_an_interrupted_pass_leaves_no_ref_without_a_fact` |
| A fact's keys are never removed or rewritten | `check --against BASE`; `test_append_only_*` |
| A pass commits iff a data file changed; the body names each change once | `git.commit` (`--no-renames -z`); `test_a_commit_names_each_change_and_nothing_else`, `test_a_remove_and_a_similar_add_are_two_changes_and_a_staged_file_stays_out` |
| A commit touches only data paths, and no leftover temporary file | the commit's pathspec; the commit tests, `test_a_commit_leaves_out_what_an_interrupted_write_left` |
| A short-circuit never hides a change | the redist skip compares against the stored bytes, not a cached ETag; `test_a_changed_manifest_is_downloaded_even_under_a_stale_etag`, `test_an_untrusted_etag_with_the_stored_md5_still_downloads` |
| A failure changes nothing of any other source | per-source and per-version isolation; atomic writes; `test_one_bad_version_fails_alone`, `test_an_outage_changes_nothing`, through `observe()` itself |
| Releases follow refs and narHashes | derived in Nix, nothing stored; `releases-are-hashed-tags`; vm-forge's moved-tag subtest |
| Our store paths are nixpkgs' | `shares-nixpkgs-paths` |
| An index is never stale, and is what git would list | keyed by the artifact's sha256; `test_indexer.py` (git as the oracle, including modes and non-UTF-8 names); `index-matches-git`; `check` |
| An artifact gone for good is recorded, and not tried again unless asked | `index.build`, `index.missing`; `test_build_writes_valid_indexes_and_records_what_is_gone`, `test_missing_skips_what_was_found_unavailable_unless_asked` |
| What is built elsewhere is validated before it is written | `index.merge`; `test_index_plans_builds_elsewhere_and_merges` |
| A file PyPI listed stays in the record, and fails its release once gone or changed | `facts.listing`; `test_the_listing_keeps_what_pypi_listed_before`, `test_a_file_pypi_stopped_listing_fails_the_release` |
| `verify` reads only the data root, and a tree it lacks fails the release | `verify.tree_of`; `test_verify_reads_the_recorded_tree_and_fails_without_one`; vm-forge's PyPI subtest (trees recorded at first sight) |
| A verdict derivation's results are `verify`'s | `shards.load`; `test_shards.py` (input bindings, coverage and direct equivalence) |
| No credential reaches the data or a traceback | URL validation; vm-forge; `test_a_rejected_url_is_not_in_the_traceback` |
| An acknowledgment accepts only the findings it names | the digest; `test_an_acknowledgment_accepts_only_the_findings_it_names`, `test_verify_exits_non_zero_unless_every_version_passes_or_is_acknowledged` |
| A tampered release does not pass | `test_verify.py` (release verdicts), `test_verify_mapping.py` (per-artifact comparison), including an adversarial review's false passes, each now a failure |

## Status and gaps

- **Per-project globs** (`generated`, `varies`, `unshipped`) have recorded justifications, not automatic proof.
  Review them when upstream packaging changes.
  nvidia-resiliency-ext's `attribution/legacy_logsage/**` is excluded by its own `pyproject.toml` and documented as
  source-checkout-only; the shipped code imports it only behind `--enable-legacy-logsage` and handles its absence.
- **Release assets:** OpenShell and NVIDIA Container Toolkit are configured to record uploads from November 2026.
  The asset indexes record archive contents. The provenance verifier compares PyPI releases to their tags.
- **Index backlog:** use `index --dry-run` for the current count and size, or add `--retry-unavailable` to include
  failed downloads. `observe.yml` schedules every missing index not already marked unavailable.
- **Line endings:** files over 64 MiB get no LF-normalized ID.
- **Non-UTF-8 ref names** can't be held in JSON. They are left out of `refs.json`, and each pass's notes name them.
- **Known limits of `verify`:**
  - a wheel may map a whole directory onto an older copy of it elsewhere in the tag, if that copy holds every file;
  - `{short}` tags aside, a version is its file names' spelling: PyPI's `1.0` and `1.0.0` would be two versions;
  - an sdist's rewritten `Cargo.toml` is not compared with its `.orig`;
  - a license may be any file named like a license in the tag, such as a vendored project's.
