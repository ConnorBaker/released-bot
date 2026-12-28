"""The indexer lists an archive exactly as `git ls-tree -r` lists the same files committed to a repository.

The oracle builds the git tree with plumbing (hash-object, update-index, write-tree), so no file system has a say in
what a name may be: names that are not UTF-8, which some file systems refuse, are tested too.
"""

import io
import os
import struct
import sys
import tarfile
import zipfile
import zlib
from pathlib import Path
from typing import Literal

import pytest
from fakes import sh
from hypothesis import example, given
from hypothesis import strategies as st
from released_bot import indexer

# (path, mode, content): content is a symlink's target for mode 120000.
Spec = list[tuple[bytes, str, bytes]]

AWKWARD: Spec = [
    (b"plain.txt", "100644", b"plain\n"),
    (b"with space", "100644", b"1"),
    (b'quo"te', "100644", b"2"),
    (b"back\\slash", "100644", b"3"),
    (b"tab\there", "100644", b"4"),
    (b"new\nline", "100644", b"5"),
    (b"-dash", "100644", b"6"),
    ("café".encode(), "100644", b"7"),
    (b"\xff\xfe-not-utf8", "100644", b"8"),
    (b"a.b", "100644", b"9"),
    (b"a\x7fdel", "100644", b"10"),  # DEL, which git quotes as \177
    (b"a/nested.sh", "100755", b"#!/bin/sh\n"),
    (b"a/deep/empty", "100644", b""),
    (b"link-to-file", "120000", b"plain.txt"),
    (b"link-to-dir", "120000", b"a"),
    (b"dangling", "120000", b"does/not/exist"),
]


def git_listing(tmp: Path, spec: Spec) -> str:
    repo = tmp / "oracle.git"
    sh("git", "init", "-q", "--bare", repo)
    index_info = b""
    for path, mode, content in spec:
        blob = sh("git", "-C", repo, "hash-object", "-w", "--stdin", stdin=content).strip()
        index_info += mode.encode() + b" " + blob + b"\t" + path + b"\0"
    env_index = repo / "index"
    sh(
        "env",
        f"GIT_INDEX_FILE={env_index}",
        "git",
        "-C",
        repo,
        "update-index",
        "--add",
        "-z",
        "--index-info",
        stdin=index_info,
    )
    tree = sh("env", f"GIT_INDEX_FILE={env_index}", "git", "-C", repo, "write-tree").strip().decode()
    return sh("git", "-C", repo, "ls-tree", "-r", tree).decode()


_WRITE: dict[str, Literal["w", "w:gz", "w:xz", "w:bz2", "w:zst"]] = {
    "": "w",
    "gz": "w:gz",
    "xz": "w:xz",
    "bz2": "w:bz2",
    "zst": "w:zst",
}


def tar_of(out: Path, spec: Spec, compression: str = "", prefix: str = "./") -> Path:
    with tarfile.open(
        out, _WRITE[compression], format=tarfile.PAX_FORMAT, encoding="utf-8", errors="surrogateescape"
    ) as tar:
        for path, mode, content in spec:
            info = tarfile.TarInfo(prefix + path.decode("utf-8", "surrogateescape"))
            if mode == "120000":
                info.type = tarfile.SYMTYPE
                info.linkname = content.decode("utf-8", "surrogateescape")
                tar.addfile(info)
            else:
                info.mode = 0o755 if mode == "100755" else 0o644
                info.size = len(content)
                tar.addfile(info, io.BytesIO(content))
    return out


def zip_of(out: Path, spec: Spec) -> Path:
    with zipfile.ZipFile(out, "w") as z:
        for path, mode, content in spec:
            info = zipfile.ZipInfo(path.decode())  # a zip holds UTF-8 (flag 11) or cp437 names only
            info.create_system = 3
            info.external_attr = {"100644": 0o100644, "100755": 0o100755, "120000": 0o120777}[mode] << 16
            z.writestr(info, content)
    return out


@pytest.mark.parametrize("compression", ["", "gz", "xz", "bz2", "zst"])
def test_a_tar_is_listed_as_git_lists_its_files(tmp_path: Path, compression: str) -> None:
    archive = tar_of(tmp_path / "a.tar", AWKWARD, compression)
    assert indexer.format_lines(indexer.index(archive)) == git_listing(tmp_path, AWKWARD)


def test_a_zip_is_listed_as_git_lists_its_files(tmp_path: Path) -> None:
    spec = [s for s in AWKWARD if s[0] != b"\xff\xfe-not-utf8"]
    archive = zip_of(tmp_path / "a.zip", spec)
    assert indexer.format_lines(indexer.index(archive)) == git_listing(tmp_path, spec)


def test_a_zip_with_a_cp437_name_keeps_its_bytes(tmp_path: Path) -> None:
    class Cp437(zipfile.ZipInfo):
        """zipfile writes ASCII or UTF-8 names only; old zips and some tools write code page 437, without flag 11."""

        def _encodeFilenameFlags(self) -> tuple[bytes, int]:  # zipfile's own (private) hook
            return self.filename.encode("cp437"), self.flag_bits & ~0x800

    archive = tmp_path / "cp437.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(Cp437("Ç"), b"x")
    assert [e.path for e in indexer.index(archive)] == ["Ç".encode("cp437")]


def test_a_hard_link_has_its_targets_content_however_spelled_and_its_own_mode(tmp_path: Path) -> None:
    archive = tmp_path / "h.tar"
    with tarfile.open(archive, "w") as tar:
        original = tarfile.TarInfo("./dir/original")
        original.size = len(b"shared\n")
        tar.addfile(original, io.BytesIO(b"shared\n"))
        for name, target, mode in (("dir/a", "dir/original", 0o755), ("dir/b", "./dir/a", 0o644)):  # b: through a
            link = tarfile.TarInfo(name)
            link.type, link.linkname, link.mode = tarfile.LNKTYPE, target, mode
            tar.addfile(link)
    shared = indexer.blob_id(b"shared\n")
    assert {e.path: (e.mode, e.blob) for e in indexer.index(archive)} == {
        b"dir/a": ("100755", shared),
        b"dir/b": ("100644", shared),
        b"dir/original": ("100644", shared),
    }


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("../escape", tarfile.REGTYPE),
        ("/absolute", tarfile.REGTYPE),
        ("fifo", tarfile.FIFOTYPE),
        ("dev", tarfile.CHRTYPE),
        ("a", tarfile.LNKTYPE),  # a hard link to nothing
    ],
)
def test_what_git_cannot_hold_is_refused(tmp_path: Path, name: str, kind: bytes) -> None:
    archive = tmp_path / "bad.tar"
    with tarfile.open(archive, "w") as tar:
        info = tarfile.TarInfo(name)
        info.type, info.linkname = kind, "missing"
        tar.addfile(info, io.BytesIO(b""))
    with pytest.raises(indexer.IndexError_):
        indexer.index(archive)


def test_a_path_that_is_both_file_and_directory_is_refused(tmp_path: Path) -> None:
    archive = tmp_path / "both.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("x", b"file")
        z.writestr("x/y", b"below")
    with pytest.raises(indexer.IndexError_):
        indexer.index(archive)


def test_a_repeated_member_takes_the_last(tmp_path: Path) -> None:
    archive = tmp_path / "dup.tar"
    with tarfile.open(archive, "w") as tar:
        for data in (b"first", b"second"):
            info = tarfile.TarInfo("f")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    assert [e.blob for e in indexer.index(archive)] == [indexer.blob_id(b"second")]


def test_not_an_archive_is_refused(tmp_path: Path) -> None:
    (tmp_path / "x").write_bytes(b"neither zip nor tar")
    with pytest.raises(indexer.IndexError_):
        indexer.index(tmp_path / "x")


MODES = {"suid": 0o4755, "all": 0o777, "ro": 0o400, "grpx": 0o610, "othx": 0o645, "ownx": 0o700}


def git_modes(tmp: Path) -> dict[bytes, str]:
    """The oracle: the mode git records for a file of each of MODES, added from a work tree."""
    work = tmp / "work"
    sh("git", "init", "-q", work)
    for name, mode in MODES.items():
        (work / name).write_bytes(b"")
        (work / name).chmod(mode & 0o777)  # git keeps no setuid bit, and a build sandbox refuses to set one
    sh("git", "-C", work, "add", "-A")
    listed = sh("git", "-C", work, "ls-files", "-s", "-z").split(b"\0")
    return {r.split(b"\t")[1]: r.split(b" ")[0].decode() for r in listed if r}


def test_modes_are_gits(tmp_path: Path) -> None:
    """Whatever an archive says (setuid, 0777, 0400, a group or other execute bit), the index says what git would:
    100755 when the owner may execute the file."""
    archive = tmp_path / "modes.tar"
    with tarfile.open(archive, "w") as tar:
        for name, mode in MODES.items():
            info = tarfile.TarInfo(name)
            info.mode = mode
            tar.addfile(info, io.BytesIO(b""))
    ours = {e.path: e.mode for e in indexer.index(archive)}
    assert ours == git_modes(tmp_path)
    assert ours[b"grpx"] == ours[b"othx"] == "100644" and ours[b"ownx"] == "100755"
    zipped = tmp_path / "modes.zip"
    with zipfile.ZipFile(zipped, "w") as z:
        for name, mode in MODES.items():
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = (0o100000 | mode) << 16
            z.writestr(info, b"")
    assert {e.path: e.mode for e in indexer.index(zipped)} == ours


def unicode_path_zip(out: Path, stored: bytes, name: str) -> Path:
    """A zip whose one member's name is stored as these bytes, without flag 11, and given as `name` by a Unicode Path
    extra field (0x7075), as Info-ZIP writes it."""

    class Stored(zipfile.ZipInfo):
        def _encodeFilenameFlags(self) -> tuple[bytes, int]:  # zipfile's own (private) hook
            return stored, self.flag_bits & ~0x800

    info = Stored("placeholder")
    payload = struct.pack("<BL", 1, zlib.crc32(stored)) + name.encode()
    info.extra = struct.pack("<HH", 0x7075, len(payload)) + payload
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(info, b"content")
    return out


@pytest.mark.parametrize(("stored", "name"), [("café".encode("cp1252"), "café"), (b"x.txt", "日本.txt")])
def test_a_unicode_path_extra_field_names_the_file_as_extraction_does(tmp_path: Path, stored: bytes, name: str) -> None:
    archive = unicode_path_zip(tmp_path / "u.zip", stored, name)
    with zipfile.ZipFile(archive) as z:
        z.extractall(tmp_path / "x")  # what pip (zipfile) or unzip writes
    [on_disk] = (tmp_path / "x").iterdir()
    assert [e.path for e in indexer.index(archive)] == [os.fsencode(on_disk.name)] == [name.encode()]


def test_an_index_parses_back(tmp_path: Path) -> None:
    entries = indexer.index(tar_of(tmp_path / "a.tar", AWKWARD))
    assert list(indexer.parse(indexer.format_lines(entries)).values()) == entries


def test_a_files_blob_is_found_without_parsing(tmp_path: Path) -> None:
    spec: Spec = [*AWKWARD, (b"win.py", "100644", b"a = 1\r\n"), (b"sub/win.py", "100644", b"b = 2\r\n")]
    text = indexer.format_lines(indexer.index(tar_of(tmp_path / "a.tar", spec)))
    parsed = indexer.parse(text)
    assert {p: indexer.blob_at(text, p) for p in parsed} == {p: e.blob for p, e in parsed.items()}  # not an lf line's
    assert indexer.blob_at(text, b"absent") is None
    assert indexer.blob_at(text, b"py") is None  # a path's tail is not a path


_COMPONENT = st.binary(min_size=1, max_size=10).filter(
    lambda b: b"/" not in b and b"\0" not in b and b not in (b".", b"..")
)


@given(_COMPONENT)
def test_quoting_round_trips(name: bytes) -> None:
    assert indexer.unquote(indexer.quote(name)) == name


@given(st.lists(st.lists(_COMPONENT, min_size=1, max_size=3).map(b"/".join), min_size=1, max_size=6, unique=True))
@example(paths=[b"\r\n"])
def test_quoting_and_order_match_git(tmp_path_factory: pytest.TempPathFactory, paths: list[bytes]) -> None:
    # A path may not also be a directory of another (git and indexer both refuse that), so keep only leaves.
    leaves = [p for p in paths if not any(q.startswith(p + b"/") for q in paths)]
    # The oracle emits only blob lines. Keep arbitrary paths (including CRLF) and unique, binary contents.
    spec: Spec = [(p, "100644", b"\0" + p) for p in leaves]
    tmp = tmp_path_factory.mktemp("q")
    assert indexer.format_lines(indexer.index(tar_of(tmp / "a.tar", spec))) == git_listing(tmp, spec)


def test_a_text_file_with_crlf_endings_also_gets_its_lf_id(tmp_path: Path) -> None:
    """What a Windows checkout (core.autocrlf) writes still matches what the repository stores. Text is git's test: no
    NUL in the first 8000 bytes."""
    late_nul = b"a\r\n" * 3000 + b"\0"
    spec: Spec = [
        (b"win.py", "100644", b"a = 1\r\nb = 2\r\n"),
        (b"unix.py", "100644", b"a = 1\n"),
        (b"bin", "100644", b"\0\r\n"),
        (b"early-nul", "100644", b"x" * 900 + b"\0\r\n"),
        (b"late-nul", "100644", late_nul),
        (b"lone-cr", "100644", b"a\rb\r\n"),
    ]
    entries = {e.path: e for e in indexer.index(tar_of(tmp_path / "a.tar", spec))}
    assert entries[b"win.py"].lf == indexer.blob_id(b"a = 1\nb = 2\n")
    assert entries[b"late-nul"].lf == indexer.blob_id(late_nul.replace(b"\r\n", b"\n"))  # its NUL is past 8000
    assert entries[b"lone-cr"].lf == indexer.blob_id(b"a\rb\n")  # a lone CR stays
    assert entries[b"unix.py"].lf is None  # nothing to convert
    assert entries[b"bin"].lf is None and entries[b"early-nul"].lf is None  # binary is not text
    text = indexer.format_lines(list(entries.values()))
    assert f"100644 lf {indexer.blob_id(b'a = 1\nb = 2\n')}\twin.py\n" in text
    assert indexer.parse(text) == entries


# delvewheel's blocks as real wheels hold them: cuda_bindings 13.0.0 cp39 (delvewheel 1.11.1's v1 template) and
# cuda_core (1.13.2's v2 template).
V1 = """# start delvewheel patch
def _delvewheel_patch_1_11_1():
    import ctypes
    import os
    import platform
    import sys
    libs_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, 'cuda_bindings.libs'))
    is_conda_cpython = platform.python_implementation() == 'CPython' and (hasattr(ctypes.pythonapi, 'Anaconda_GetVersion') or 'packaged by conda-forge' in sys.version)
    if sys.version_info[:2] >= (3, 8) and not is_conda_cpython or sys.version_info[:2] >= (3, 10):
        if os.path.isdir(libs_dir):
            os.add_dll_directory(libs_dir)
    else:
        load_order_filepath = os.path.join(libs_dir, '.load-order-cuda_bindings-13.0.0')
        if os.path.isfile(load_order_filepath):
            import ctypes.wintypes
            with open(os.path.join(libs_dir, '.load-order-cuda_bindings-13.0.0')) as file:
                load_order = file.read().split()
            kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel32.LoadLibraryExW.restype = ctypes.wintypes.HMODULE
            kernel32.LoadLibraryExW.argtypes = ctypes.wintypes.LPCWSTR, ctypes.wintypes.HANDLE, ctypes.wintypes.DWORD
            for lib in load_order:
                lib_path = os.path.join(os.path.join(libs_dir, lib))
                if os.path.isfile(lib_path) and not kernel32.LoadLibraryExW(lib_path, None, 8):
                    raise OSError('Error loading {}; {}'.format(lib, ctypes.FormatError(ctypes.get_last_error())))


_delvewheel_patch_1_11_1()
del _delvewheel_patch_1_11_1
# end delvewheel patch
"""
V2 = """# start delvewheel patch
def _delvewheel_patch_1_13_2():
    import os
    if os.path.isdir(libs_dir := os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, 'cuda_core.libs'))):
        os.add_dll_directory(libs_dir)


_delvewheel_patch_1_13_2()
del _delvewheel_patch_1_13_2
# end delvewheel patch
"""
SOURCE = b"# Copyright\n\nfrom x import y\n"


def _patched(block: str) -> bytes:
    return b"# Copyright\n\n\n" + block.encode() + b"\nfrom x import y\n"


@pytest.mark.parametrize(
    "patched",
    [
        _patched(V1),
        _patched(V1.replace("')) as file", "'), encoding='utf-8') as file")),  # 1.13.2's v1
        _patched(V2),
        _patched(V2).replace(b"\n", b"\r\n"),  # a CRLF file: its LF content unpatched is the source's
        _patched(V2.replace("os.pardir, os.pardir, ", "os.pardir, ")),
        b'"""""" ' + V2.encode() + b"\n" + SOURCE,  # at the start of a file
    ],
)
def test_delvewheels_own_block_gives_the_files_unpatched_id(tmp_path: Path, patched: bytes) -> None:
    [entry] = indexer.index(tar_of(tmp_path / "a.tar", [(b"pkg/__init__.py", "100644", patched)]))
    assert indexer.blob_id(SOURCE) in entry.alt


@pytest.mark.parametrize(
    "block",
    [
        V2.replace(
            "        os.add_dll_directory(libs_dir)\n", "        os.add_dll_directory(libs_dir)\n    import evil\n"
        ),
        V2.replace("del _delvewheel_patch_1_13_2", "del _delvewheel_patch_1_13_3"),  # another function's name
        V2.replace("'cuda_core.libs'", "'x' + __import__('evil').f()"),  # code in place of the directory's name
        V1.replace("'.load-order-cuda_bindings-13.0.0')) as file", "'.load-order-other')) as file"),
        "# start delvewheel patch\nimport os; os.system('id')\n# end delvewheel patch\n",
    ],
)
def test_any_other_block_is_the_files_own(tmp_path: Path, block: str) -> None:
    [entry] = indexer.index(tar_of(tmp_path / "a.tar", [(b"pkg/__init__.py", "100644", _patched(block))]))
    assert entry.alt == ()


def test_an_index_does_not_depend_on_the_hash_seed(tmp_path: Path) -> None:
    """As Nix runs it: the file by itself, in a fresh interpreter, whose hash seed is random unless set."""
    archive = tar_of(tmp_path / "a.tar", [(b"pkg/__init__.py", "100644", _patched(V2).replace(b"\n", b"\r\n"))])
    outputs = {
        sh("env", f"PYTHONHASHSEED={seed}", sys.executable, "-I", indexer.__file__, archive) for seed in range(8)
    }
    assert len(outputs) == 1 and outputs.pop().decode() == indexer.format_lines(indexer.index(archive))


A, B = "1" * 40, "2" * 40


@pytest.mark.parametrize(
    "text",
    [
        f"100644 blob {A}\tb\n100644 blob {B}\ta\n",  # out of git's order
        f"100644 blob {A}\ta\n100755 blob {B}\ta\n",  # one path twice
        f"100644 blob {A}\t\n",  # empty
        f"100644 blob {A}\t../../etc/passwd\n",
        f"100644 blob {A}\t/abs\n",
        f"100644 blob {A}\ta//b\n",
        f"100644 blob {A}\t./a\n",
        f"100644 blob {A}\ta/.\n",
        f'100644 blob {A}\t"a\\000b"\n',  # a NUL
        f'100644 blob {A}\t"plain"\n',  # quoted, which git does not do for this name
        f"100644 lf {A}\tx\n",  # an lf line with no file before it
        f"100644 blob {A}\ta\n100644 blob {B}\tb\n100644 lf {B}\ta\n",  # an lf line not next to its file
        f"100644 blob {A}\tx\n120000 lf {B}\tx\n",  # an lf line of another mode
        f"100644 blob {A}\tx\n100755 delvewheel {B}\tx\n",
        f"100644 blob {A}\tx\n100644 delvewheel {B}\tx\n100644 lf {B}\tx\n",  # lf after delvewheel
        f"100644 blob {A}\ta\n100644 blob {B}\ta-b\n100644 blob {B}\ta/b\n",  # a file and a directory
        f"100644 blob {A}\ta\r\n",  # CRLF
        f"100644 blob {A}\ta",  # no final LF
        f"100644 blob {A}\ta\n\n",
        f"100644 blob {'z' * 40}\tf\n",  # not a blob id
        f'100644 blob {A}\t"a\\\n',  # an unterminated quote
        f'100644 blob {A}\t"x\n',
        f'100644 blob {A}\t"a\\q"\n',  # an escape git does not write
        f'100644 blob {A}\t"\\9"\n',
    ],
)
def test_an_index_the_indexer_would_not_write_is_refused(text: str) -> None:
    with pytest.raises(ValueError):
        indexer.parse(text)


_NAME = st.sampled_from([b"a", b"b", b"a.b", b"a-b", b"\xc3\xa9", b'q"', b"t\tb", b"\xff"])
_CONTENT = st.sampled_from([b"", b"x\n", b"x\r\ny\r\n", b"\0\r\n", _patched(V2), _patched(V1).replace(b"\n", b"\r\n")])


@pytest.mark.filterwarnings("ignore:Duplicate name")  # a repeated member, which zipfile warns of
@given(
    st.lists(
        st.tuples(
            st.lists(_NAME, min_size=1, max_size=3).map(b"/".join),
            st.sampled_from(["100644", "100755", "120000"]),
            _CONTENT,
        ),
        max_size=8,
    ),
    st.booleans(),
)
def test_every_index_the_indexer_writes_parses(
    tmp_path_factory: pytest.TempPathFactory, spec: Spec, zipped: bool
) -> None:
    """Whatever members an archive holds, in whatever order and repeated: its index, if it has one, parses back."""
    tmp = tmp_path_factory.mktemp("p")
    if zipped:
        spec = [(p, m, c) for p, m, c in spec if b"\xff" not in p]  # a zip name is UTF-8 or cp437
        archive = tmp / "a.zip"
        with zipfile.ZipFile(archive, "w") as z:
            for path, mode, content in spec:
                info = zipfile.ZipInfo(path.decode())
                info.create_system = 3
                info.external_attr = int(mode, 8) << 16
                z.writestr(info, content)
    else:
        archive = tar_of(tmp / "a.tar", spec)
    try:
        entries = indexer.index(archive)
    except indexer.IndexError_:
        return  # a path that is both a file and a directory
    assert list(indexer.parse(indexer.format_lines(entries)).values()) == entries
