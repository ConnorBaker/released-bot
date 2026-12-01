"""The files inside an archive, listed as `git ls-tree -r` lists a commit's files.

One line per file, `<mode> blob <id>\\t<path>`, in git's order (paths compared as bytes). The mode is 100644, 100755 or
120000 (a symlink); as in git, a file is 100755 when its owner may execute it, whatever its other bits. The id is the
git blob id of the content, or of the target for a symlink. A path is quoted the way git quotes it by default
(core.quotePath): in double quotes, with C escapes, when it holds a control character, a quote, a backslash or a byte
above 0x7f. Directories are implied by the paths, so an empty one does not appear, as in
git.

A text file holding CRLF line endings also gets a second line, `<mode> lf <id>\t<path>`, right after its own: the blob
id of its content with every CRLF made LF. That is the content git would have stored for a file a Windows checkout
(core.autocrlf) wrote with CRLF, so a file in a wheel built on Windows can still be matched with its repository. Text
is git's test: no NUL in the first 8000 bytes. Files over 64 MiB are not converted.

Members are read from the archive and never extracted, so no file system, locale or umask decides what a name or a
mode becomes. The listing of an archive is therefore directly comparable with a git tree: a file shipped in a wheel
has the blob id the same file has in the repository it came from.

Only the standard library is used: Nix runs this file by itself to index an archive (index.nix, beside it), and the
package imports it to read indexes.
"""

import dataclasses
import hashlib
import re
import stat
import sys
import tarfile
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import IO

REGULAR = "100644"
EXECUTABLE = "100755"
SYMLINK = "120000"
_OID = re.compile(r"[0-9a-f]{40}")
_CHUNK = 1 << 20
_TEXT_LIMIT = 64 << 20


class IndexError_(ValueError):
    """An archive whose contents git could not represent, or that is not an archive this module reads."""


@dataclass(frozen=True)
class Entry:
    mode: str
    blob: str  # git blob id, 40 hex digits
    path: bytes
    lf: str | None = None  # the blob id with CRLF line endings made LF, for a text file that has them
    # Other ids the file is held equal to. For an artifact's file that delvewheel patched (Windows wheels: its own
    # block, which loads the bundled DLLs, written into __init__.py), the ids it may have had before (_undelvewheeled);
    # verify also gives a tag's followed symlink its link's own id here.
    alt: tuple[str, ...] = ()


def blob_id(data: bytes) -> str:
    """The id git gives a blob with this content."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


# delvewheel's block as its versions 1.8.2 to 1.13.3 write it (_patch_py_template, with `encoding=` from 1.13.2, for a
# wheel for Pythons before 3.10; _patch_py_template_v2 otherwise): a function that adds the wheel's DLL directory (or,
# before Python 3.8 and on conda's, loads the DLLs a load-order file lists), called once and deleted. What delvewheel
# fills in: its version, `os.pardir, ` once per directory above the patched file, the libraries' directory and the
# load-order file. At the start of a file, the block follows an empty docstring.
_DELVEWHEEL_TEMPLATES = [
    """# start delvewheel patch
def _delvewheel_patch_@VERSION@():
    import ctypes
    import os
    import platform
    import sys
    libs_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), @PARDIRS@@LIBS@))
    is_conda_cpython = platform.python_implementation() == 'CPython' and (hasattr(ctypes.pythonapi, 'Anaconda_GetVersion') or 'packaged by conda-forge' in sys.version)
    if sys.version_info[:2] >= (3, 8) and not is_conda_cpython or sys.version_info[:2] >= (3, 10):
        if os.path.isdir(libs_dir):
            os.add_dll_directory(libs_dir)
    else:
        load_order_filepath = os.path.join(libs_dir, @LOAD_ORDER@)
        if os.path.isfile(load_order_filepath):
            import ctypes.wintypes
            with open(os.path.join(libs_dir, @LOAD_ORDER@)@ENCODING@) as file:
                load_order = file.read().split()
            kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel32.LoadLibraryExW.restype = ctypes.wintypes.HMODULE
            kernel32.LoadLibraryExW.argtypes = ctypes.wintypes.LPCWSTR, ctypes.wintypes.HANDLE, ctypes.wintypes.DWORD
            for lib in load_order:
                lib_path = os.path.join(os.path.join(libs_dir, lib))
                if os.path.isfile(lib_path) and not kernel32.LoadLibraryExW(lib_path, None, 8):
                    raise OSError('Error loading {}; {}'.format(lib, ctypes.FormatError(ctypes.get_last_error())))


_delvewheel_patch_@VERSION@()
del _delvewheel_patch_@VERSION@
# end delvewheel patch
""",
    """# start delvewheel patch
def _delvewheel_patch_@VERSION@():
    import os
    if os.path.isdir(libs_dir := os.path.abspath(os.path.join(os.path.dirname(__file__), @PARDIRS@@LIBS@))):
        os.add_dll_directory(libs_dir)


_delvewheel_patch_@VERSION@()
del _delvewheel_patch_@VERSION@
# end delvewheel patch
""",
]


def _delvewheel(template: str) -> re.Pattern[bytes]:
    pattern = re.escape(template)
    for token, first, again in [
        ("@VERSION@", r"(?P<version>[0-9]+(?:_[0-9]+)*)", "(?P=version)"),
        ("@LOAD_ORDER@", r"(?P<order>'\.load-order-[\w.+-]+')", "(?P=order)"),
    ]:
        pattern = pattern.replace(token, first, 1).replace(token, again)
    pattern = pattern.replace("@PARDIRS@", r"(?:os\.pardir, )*").replace("@LIBS@", r"'[\w.+-]+'")
    return re.compile(('(?:"""""" )?' + pattern.replace("@ENCODING@", "(?:, encoding='utf-8')?")).encode())


_DELVEWHEEL = [_delvewheel(t) for t in _DELVEWHEEL_TEMPLATES]


def _undelvewheeled(data: bytes) -> tuple[str, ...]:
    """The ids the file may have had before delvewheel patched it, if it holds delvewheel's own block (see
    _DELVEWHEEL_TEMPLATES; any other text between its start and end lines is the file's own, and stays): for each way
    delvewheel writes its block, in place of a `# delvewheel: patch` line the source has for it, or inserted with a
    newline before it, after it, both or neither (its versions differ). In id order: a set's order would depend on
    the interpreter's hash seed, and an index on nothing but the archive."""
    if b"# start delvewheel patch\n" not in data:
        return ()
    found = next((match for pattern in _DELVEWHEEL if (match := pattern.search(data))), None)
    if found is None:
        return ()
    before, after = data[: found.start()], data[found.end() :]
    ways = [before + b"# delvewheel: patch\n" + after]
    for head in (before, before.removesuffix(b"\n")):
        for tail in (after, after.removeprefix(b"\n")):
            ways.append(head + tail)
    return tuple(sorted({blob_id(w) for w in ways}))


def _ids(stream: IO[bytes], size: int) -> tuple[str, str | None, tuple[str, ...]]:
    """A member's blob id; for a text file with CRLF line endings, the id of its content with them made LF; and for a
    file delvewheel patched, the ids it may have had before (_undelvewheeled)."""
    if size > _TEXT_LIMIT:
        return _blob_id_of_stream(stream, size), None, ()
    data = stream.read()
    if len(data) != size:
        raise IndexError_(f"member declares {size} bytes but holds {len(data)}")
    text = b"\0" not in data[:8000]
    crlf = text and b"\r\n" in data
    as_lf = data.replace(b"\r\n", b"\n") if crlf else data
    # A Windows wheel's patched file may have CRLF line endings too: unpatched, with them made LF, is the source's.
    alt = tuple(sorted({*_undelvewheeled(data), *(_undelvewheeled(as_lf) if crlf else ())})) if text else ()
    return blob_id(data), blob_id(as_lf) if crlf else None, alt


def _blob_id_of_stream(stream: IO[bytes], size: int) -> str:
    digest = hashlib.sha1(b"blob %d\0" % size, usedforsecurity=False)
    read = 0
    while chunk := stream.read(_CHUNK):
        digest.update(chunk)
        read += len(chunk)
    if read != size:
        raise IndexError_(f"member declares {size} bytes but holds {read}")
    return digest.hexdigest()


def _clean(raw: bytes) -> bytes:
    """A member's path as git would store it: relative, '/'-separated, no '.' or '..' components, no NUL."""
    parts = [p for p in raw.split(b"/") if p not in (b"", b".")]
    if raw.startswith(b"/") or b".." in parts or not parts or b"\0" in raw:
        raise IndexError_(f"member path cannot be stored: {raw!r}")
    return b"/".join(parts)


def _zip_entries(path: Path) -> Iterator[tuple[bytes, str, str, str | None, tuple[str, ...]]]:
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            # The name's bytes as stored: UTF-8 when the zip says so (flag bit 11), else code page 437. When the entry
            # has a Unicode Path extra field (0x7075), zipfile names it by that field's UTF-8 name, which is what
            # extraction writes; it keeps the stored name in orig_filename, otherwise cutting filename at a NUL only.
            unicode = info.flag_bits & 0x800 or info.filename != info.orig_filename.partition("\0")[0]
            raw = info.filename.encode("utf-8" if unicode else "cp437")
            unix = info.external_attr >> 16 if info.create_system == 3 else 0
            with archive.open(info) as member:
                if stat.S_ISLNK(unix):
                    yield raw, SYMLINK, blob_id(member.read()), None, ()
                elif stat.S_IFMT(unix) in (0, stat.S_IFREG):  # some zips store permissions without a file type
                    mode = EXECUTABLE if unix & 0o100 else REGULAR  # git keeps the owner's execute bit only
                    yield raw, mode, *_ids(member, info.file_size)
                else:
                    raise IndexError_(f"member is not a file or symlink: {raw!r}")


def _tar_entries(path: Path) -> Iterator[tuple[bytes, str, str, str | None, tuple[str, ...]]]:
    # surrogateescape keeps a name's bytes as they are, whatever their encoding.
    with tarfile.open(path, mode="r:*", encoding="utf-8", errors="surrogateescape") as archive:
        regular: dict[bytes, tarfile.TarInfo] = {}  # by cleaned path: what a hard link to that path holds
        for member in archive:
            raw = member.name.encode("utf-8", "surrogateescape")
            if member.isfile():
                regular[_clean(raw)] = member
            if member.isdir():
                continue
            if member.issym():
                yield raw, SYMLINK, blob_id(member.linkname.encode("utf-8", "surrogateescape")), None, ()
            elif member.isfile() or member.islnk():
                # A hard link has the content of the file it links to, however its name is spelled (./a, a), and a link
                # to a link is a link to that link's file. Its mode is its own.
                target = member
                if member.islnk():
                    linked = regular.get(_clean(member.linkname.encode("utf-8", "surrogateescape")))
                    if linked is None:
                        raise IndexError_(f"hard link to a file the archive does not hold before it: {raw!r}")
                    target = linked
                    regular[_clean(raw)] = linked
                stream = archive.extractfile(target)
                if stream is None:
                    raise IndexError_(f"member has no content: {raw!r}")
                mode = EXECUTABLE if member.mode & 0o100 else REGULAR
                yield raw, mode, *_ids(stream, target.size)
            else:
                raise IndexError_(f"member is not a file or symlink: {raw!r}")


_SLASH = re.compile(rb"/")


def _file_above(path: bytes, files: dict[bytes, Entry]) -> bytes | None:
    """The first of the directories a path is under that `files` has as a file, if one is."""
    return next((path[: s.start()] for s in _SLASH.finditer(path) if path[: s.start()] in files), None)


def index(path: Path) -> list[Entry]:
    """The files of a zip (wheels included) or tar (any compression tarfile reads) archive, in git's order.

    A path that appears more than once takes its last member, as extraction would. A path that is both a file and a
    directory, or that escapes the archive, cannot be represented and raises IndexError_.
    """
    if zipfile.is_zipfile(path):
        entries = _zip_entries(path)
    elif tarfile.is_tarfile(path):
        entries = _tar_entries(path)
    else:
        raise IndexError_(f"not a zip or tar archive: {path}")
    files: dict[bytes, Entry] = {}
    for raw, mode, blob, lf, alt in entries:
        clean = _clean(raw)
        files[clean] = Entry(mode, blob, clean, lf, alt)
    for clean in files:
        if (above := _file_above(clean, files)) is not None:
            raise IndexError_(f"path is both a file and a directory: {above!r}")
    return [files[p] for p in sorted(files)]


_ESCAPES = {7: "a", 8: "b", 9: "t", 10: "n", 11: "v", 12: "f", 13: "r", 34: '"', 92: "\\"}
# Each byte as it stands in a quoted path: a C escape, an octal one for any other control byte or one above 0x7e, or
# itself. A path holding none of the bytes that need one is printed bare.
_QUOTED = [f"\\{_ESCAPES[b]}" if b in _ESCAPES else chr(b) if 0x20 <= b < 0x7F else f"\\{b:03o}" for b in range(256)]
_NEEDS_QUOTES = re.compile(rb'[\x00-\x1f"\\\x7f-\xff]')


def quote(path: bytes) -> str:
    """A path as git prints it with core.quotePath (its default): bare, or in double quotes with C escapes."""
    if _NEEDS_QUOTES.search(path) is None:
        return path.decode("ascii")
    return '"' + "".join(map(_QUOTED.__getitem__, path)) + '"'


_UNESCAPES = {ord(c): b for b, c in _ESCAPES.items()}


def unquote(text: str) -> bytes:
    """The bytes of a path printed by `quote` (or by git)."""
    if not text.startswith('"'):
        return text.encode("ascii")
    if len(text) < 2 or not text.endswith('"'):
        raise ValueError(f"unterminated quoted path: {text!r}")
    body, out, i = text[1:-1].encode("ascii"), bytearray(), 0
    while i < len(body):
        if body[i] != 92:
            out.append(body[i])
            i += 1
        elif re.fullmatch(rb"[0-3][0-7]{2}", body[i + 1 : i + 4]):
            out.append(int(body[i + 1 : i + 4], 8))
            i += 4
        elif body[i + 1 : i + 2] and body[i + 1] in _UNESCAPES:
            out.append(_UNESCAPES[body[i + 1]])
            i += 2
        else:
            raise ValueError(f"bad escape in quoted path: {text!r}")
    return bytes(out)


def format_lines(entries: list[Entry]) -> str:
    lines: list[str] = []
    for e in entries:
        lines.append(f"{e.mode} blob {e.blob}\t{quote(e.path)}\n")
        if e.lf is not None:
            lines.append(f"{e.mode} lf {e.lf}\t{quote(e.path)}\n")
        lines += [f"{e.mode} delvewheel {d}\t{quote(e.path)}\n" for d in e.alt]
    return "".join(lines)


def blob_at(text: str, path: bytes) -> str | None:
    """The blob of `path` in an index `format_lines` wrote, or None, without parsing the rest: a tab ends a line's meta
    and is quoted in a path, so the line's `\\t<path>\\n` is found as is, and a file's own line comes before its others."""
    end = text.find(f"\t{quote(path)}\n")
    if end < 0:
        return None
    _, kind, blob = text[text.rfind("\n", 0, end) + 1 : end].split(" ")
    if kind != "blob":
        raise ValueError(f"{path!r}: its first line is not its own")
    return blob


def parse(text: str) -> dict[bytes, Entry]:
    """An index (or `git ls-tree -r` output) by path. Raises ValueError on anything `format_lines` would not write for
    files git can hold: a line not of that form or not ended by LF alone; a path not quoted as git quotes it, or not
    one git stores (empty, absolute, a NUL, or an empty, `.` or `..` component); paths repeated or out of git's order;
    a path that is a file and also another's directory; and an `lf` or `delvewheel` line that does not follow its
    file's own line (or its other such lines) or has another mode."""
    if text and not text.endswith("\n"):
        raise ValueError(f"last line not ended by LF: {text[-80:]!r}")
    files: dict[bytes, Entry] = {}
    previous: bytes | None = None
    for line in text.split("\n")[:-1]:
        meta, sep, quoted = line.partition("\t")
        mode, kind, blob = meta.split(" ") if sep and meta.count(" ") == 2 else ("", "", "")
        if (
            kind not in ("blob", "lf", "delvewheel")
            or mode not in (REGULAR, EXECUTABLE, SYMLINK)
            or not _OID.fullmatch(blob)
        ):
            raise ValueError(f"not an index line: {line!r}")
        path = unquote(quoted)
        if quote(path) != quoted:  # a CR, too, is quoted
            raise ValueError(f"path not quoted as git quotes it: {line!r}")
        if kind == "blob":
            if previous is not None and path <= previous:
                raise ValueError(f"path repeated or out of git's order: {line!r}")
            if b"\0" in path or any(part in (b"", b".", b"..") for part in path.split(b"/")):
                raise ValueError(f"path git cannot store: {line!r}")
            # In git's order a directory's files follow any file of its name, so looking back is enough.
            if _file_above(path, files) is not None:
                raise ValueError(f"path is below a file: {line!r}")
            files[path] = Entry(mode, blob, path)
            previous = path
            continue
        entry = files[path] if path == previous else None
        if entry is None or entry.mode != mode or blob in entry.alt or (kind == "lf" and (entry.lf or entry.alt)):
            raise ValueError(f"{kind} line without its file's line, of its mode, before it: {line!r}")
        if kind == "lf":
            files[path] = dataclasses.replace(entry, lf=blob)
        else:
            files[path] = dataclasses.replace(entry, alt=(*entry.alt, blob))
    return files


if __name__ == "__main__":
    sys.stdout.write(format_lines(index(Path(sys.argv[1]))))
