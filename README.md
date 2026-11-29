# released-bot data

What upstream sources said, recorded by [released-bot](../../tree/main). This branch holds only data. After the first
commit (the state on 2026-11-29), each commit is one observation pass or one batch of indexes, and its body lists each
changed file as `added`, `changed` or `removed`. `git log -- <path>` is that file's history.

| Path | What it holds |
|---|---|
| `github/<o>/<r>/refs.json` | what `git ls-remote --heads --tags` lists: ref → object id (`<tag>^{}` → peeled object) |
| `github/<o>/<r>/objects.json` | facts about each object `refs.json` has named, by id: commit tree and dates, tag target and date, a release commit's narHash. Keys are append-only; a fact only gains a narHash it lacked. |
| `redist/nvidia/<product>/<version>/manifest.json` | NVIDIA's manifest, the bytes as served |
| `pypi/<project>.json` | PyPI's files for the project: sha256, size, upload time, yanked, URL |
| `indexes/<aa>/<sha256>` | the files inside the artifact with that sha256, in `git ls-tree -r` format, with `lf` (CRLF made LF) and `delvewheel` (delvewheel's patch taken out) alternative ids |
