# released-bot data

What upstream sources said, recorded by [released-bot](../../tree/main). This branch holds only data, and one report
derived from it: [`PROVENANCE.md`](PROVENANCE.md), every PyPI release checked file by file against the tag it claims.
After the first commit (the state on 2026-11-29), a pass makes an observation commit, an index commit when indexes were
built, and a provenance commit when the report changed.
Each commit's body lists each changed file as `added`, `changed` or `removed`. `git log -- <path>` is that file's
history.

| Path | What it holds |
|---|---|
| `github/<o>/<r>/refs.json` | what `git ls-remote --heads --tags` lists: ref → object id (`<tag>^{}` → peeled object) |
| `github/<o>/<r>/objects.json` | facts about each object `refs.json` has named, by id: commit tree and dates, tag target and date, a release commit's narHash. Keys are append-only; a fact only gains a narHash it lacked. |
| `github/<o>/<r>/trees/<commit>` | a release commit's files as a build from a full checkout sees them (submodules included, Git LFS objects resolved), in `git ls-tree -r` format; recorded once, at first sight, for each commit a release may be verified against |
| `github/<o>/<r>/blobs/<id>` | a blob's content, by git blob id: the targets of those commits' own symlinks, and the file a `declared` source reads |
| `redist/nvidia/<product>/<version>/manifest.json` | NVIDIA's manifest, the bytes as served |
| `pypi/<project>.json` | PyPI's files for the project: sha256, size, upload time, yanked, URL. A file PyPI stopped listing is kept, with `removed` (when that was first seen); `previous` holds the sha256s a file was listed with before. |
| `indexes/<aa>/<sha256>` | the files inside the artifact with that sha256, in `git ls-tree -r` format, with `lf` (CRLF made LF) and `delvewheel` (delvewheel's patch taken out) alternative ids |
| `PROVENANCE.md` | the `verify` report: each version's verdict, and each finding with the files it names, the tag and commit, and the acknowledgment that accepts it. Derived, with no time in it: it changes only when a verdict does. |
| `indexes/<aa>/<sha256>.unavailable` | instead of an index, for an artifact that could not be fetched for good (HTTP 403, 404 or 410, or a hash mismatch): when, and the error. Not tried again unless asked. |
