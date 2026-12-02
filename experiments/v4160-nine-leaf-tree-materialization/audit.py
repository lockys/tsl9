"""Synthetic-only filesystem exercise; not a repository materializer or sandbox."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile


_RESERVED = re.compile(r"^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]) *(?:\..*)?$", re.I)
_MAX_COMPONENT = 240
_MAX_PATH = 240


def validate(entries):
    """Freeze and validate an iterable of (relative POSIX path, bytes) pairs."""
    files = {}
    names = {}  # case-insensitive path -> (original spelling, kind)
    for path, data in entries:
        if not isinstance(path, str) or not isinstance(data, bytes):
            raise ValueError("paths must be strings and contents immutable bytes")
        if not path or not path.isascii() or path.startswith('/') or '\\' in path:
            raise ValueError("invalid relative ASCII POSIX path")
        parts = path.split('/')
        for part in parts:
            if len(part) > _MAX_COMPONENT:
                raise ValueError("path component exceeds 240 characters")
            if (not part or part in ('.', '..') or part[-1] in '. '
                    or any(ord(c) < 32 or ord(c) == 127 or c in '<>:"|?*' for c in part)
                    or _RESERVED.fullmatch(part)):
                raise ValueError("invalid path component")
        for i in range(1, len(parts) + 1):
            name = '/'.join(parts[:i])
            key = name.casefold()
            kind = 'file' if i == len(parts) else 'dir'
            if key in names:
                old_name, old_kind = names[key]
                if old_name != name or old_kind != kind or kind == 'file':
                    raise ValueError("duplicate, case or file/directory collision")
            else:
                names[key] = (name, kind)
        files[path] = data
    return files


def _check_component(path, directory):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400):
        raise ValueError("symlink or reparse point")
    if directory and not stat.S_ISDIR(info.st_mode):
        raise ValueError("expected directory")
    if not directory and not stat.S_ISREG(info.st_mode):
        raise ValueError("expected regular file")


def _check_root(root):
    root = root.absolute()
    for component in reversed((root, *root.parents)):
        _check_component(component, True)


def verify(root, expected):
    """Compare all files and directories, rejecting links and unexpected entries."""
    expected = validate(expected)
    dirs = {str(Path(*p.split('/')[:i])).replace(os.sep, '/')
            for p in expected for i in range(1, len(p.split('/')))}
    seen_files, seen_dirs = set(), set()
    root = Path(root)
    _check_root(root)

    def walk(directory, prefix=''):
        for child in directory.iterdir():
            rel = prefix + child.name
            info = child.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400):
                raise ValueError("symlink or reparse point")
            if stat.S_ISDIR(info.st_mode):
                _check_component(child, True)
                seen_dirs.add(rel)
                walk(child, rel + '/')
            else:
                _check_component(child, False)
                seen_files.add(rel)
                if rel not in expected or child.read_bytes() != expected[rel]:
                    raise ValueError("unexpected or changed file")
    walk(root)
    if seen_files != set(expected) or seen_dirs != dirs:
        raise ValueError("inventory mismatch")


def materialize(root, entries):
    """Write a fresh tree exclusively, then compare with frozen original bytes.

    Caller owns cleanup. Not safe against concurrent filesystem mutation.
    """
    expected = validate(entries)
    root = Path(root).absolute()
    # Count UTF-16 code units, including the absolute root and separators.
    for name in expected:
        full = root.joinpath(*name.split('/'))
        if len(str(full).encode('utf-16-le', errors='surrogatepass')) // 2 > _MAX_PATH:
            raise ValueError("full path exceeds 240 UTF-16 code units")
    _check_root(root)
    if any(root.iterdir()):
        raise ValueError("destination must be empty")
    for name, data in expected.items():
        current = root
        for component in name.split('/')[:-1]:
            current = current / component
            try:
                current.mkdir()
            except FileExistsError:
                pass
            _check_component(current, True)
        with (current / name.split('/')[-1]).open('xb') as out:
            out.write(data)
    verify(root, expected.items())
    return expected


def main():
    synthetic = [('alpha.txt', b'synthetic alpha\n'), ('sub/beta.bin', b'\x00\xff')]
    with tempfile.TemporaryDirectory(prefix='synthetic-tree-') as tmp:
        expected = materialize(tmp, synthetic)
        print(json.dumps({'synthetic_checks_passed': True, 'files': len(expected),
                          'sha256': {p: hashlib.sha256(b).hexdigest() for p, b in expected.items()},
                          'passed': False,
                          'limitation': 'Synthetic only; connect a verified pinned snapshot before any 442-file claim. No concurrency, TOCTOU or OS sandbox guarantee.'}, indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
