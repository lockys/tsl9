#!/usr/bin/env python3
"""Read-only exact BIN-in-ELF PT_LOAD candidate search, not device placement."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MAX_FILE = 8 * 1024 * 1024
MAX_ELFS = 256
MAX_TOTAL = 128 * 1024 * 1024
MAX_WORK = 256 * 1024 * 1024
MAX_PHDR = 256
GENERATED_ROOTS = ('build', 'candidate-bin')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def loads(data):
    """Return file-backed PT_LOADs; reject malformed/truncated ELF wholesale."""
    if len(data) > MAX_FILE or len(data) < 52 or data[:6] != b'\x7fELF\x01\x01' or data[6] != 1:
        raise ValueError('unsupported or truncated ELF32 little-endian')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    if h[2] != 243 or h[1] not in (2, 3) or h[3] != 1 or h[8] != 52 or h[9] != 32 or not 0 < h[10] <= MAX_PHDR:
        raise ValueError('unsupported ELF header')
    off, count = h[5], h[10]
    if off > len(data) or count * 32 > len(data) - off:
        raise ValueError('truncated program headers')
    result = []
    for i in range(count):
        typ, pos, va, pa, filesz, memsz, flags, align = struct.unpack_from('<IIIIIIII', data, off + 32 * i)
        if typ != 1:
            continue
        if filesz > memsz or pos > len(data) or filesz > len(data) - pos or va + memsz > 0x100000000 or pa + memsz > 0x100000000:
            raise ValueError('invalid or truncated PT_LOAD')
        result.append((pos, va, pa, filesz))
    return result


def matches(binary, data):
    if not binary:
        return []
    out = []
    for pos, va, pa, size in loads(data):
        end = pos + size
        start = pos
        while True:
            found = data.find(binary, start, end)
            if found < 0:
                break
            delta = found - pos
            out.append({'file_offset': found, 'virtual_address': va + delta, 'physical_address': pa + delta})
            if len(out) > 1:
                return out
            start = found + 1
    return out


def safe_read(root, name, limit):
    path = Path(name)
    if path.is_absolute() or '..' in path.parts or any((root.joinpath(*path.parts[:i])).is_symlink() for i in range(1, len(path.parts) + 1)):
        raise ValueError('symlink or unsafe path')
    f = root / path
    if not stat.S_ISREG(f.lstat().st_mode):
        raise ValueError('not regular')
    with f.open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError('oversize')
    return data


def discover_elfs(root):
    """Git-visible ELFs plus ignored ELFs under fixed generated roots; no symlink traversal."""
    listing = subprocess.check_output(['git', '-C', str(root), 'ls-files', '-z', '--cached', '--others', '--exclude-standard'])
    names = {os.fsdecode(x) for x in listing.split(b'\0') if x and os.fsdecode(x).lower().endswith('.elf')}
    rejected = []
    for base in GENERATED_ROOTS:
        directory = root / base
        if directory.is_symlink():
            rejected.append({'path': base, 'reason': 'symlink generated root'})
            continue
        if not directory.exists():
            continue
        def onerror(exc):
            raise ValueError(f'generated root traversal failed: {exc}')
        for current, dirs, files in os.walk(directory, followlinks=False, onerror=onerror):
            dirs.sort()
            files.sort()
            for name in dirs[:]:
                path = Path(current) / name
                if path.is_symlink():
                    dirs.remove(name)
                    rejected.append({'path': path.relative_to(root).as_posix(), 'reason': 'symlink directory skipped'})
            for name in files:
                if name.lower().endswith('.elf'):
                    names.add((Path(current) / name).relative_to(root).as_posix())
            if len(names) > MAX_ELFS:
                raise ValueError('ELF count budget exceeded')
    if len(names) > MAX_ELFS:
        raise ValueError('ELF count budget exceeded')
    return sorted(names), sorted(rejected, key=lambda item: item['path'])


def scan(root=ROOT):
    spec = importlib.util.spec_from_file_location('gap_search', ROOT / 'scripts/search_v131_gap.py')
    gap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gap)
    bins = [x for x in gap.discover(root) if x['classification'] == 'unmapped_bin']
    names, rejected = discover_elfs(root)
    elfs, total = [], 0
    for name in names:
        try:
            data = safe_read(root, name, MAX_FILE)
            total += len(data)
            if total > MAX_TOTAL:
                raise RuntimeError('ELF total budget exceeded')
            loads(data)
            elfs.append((name, digest(data), data))
        except (ValueError, OSError) as exc:
            rejected.append({'path': name, 'reason': str(exc)})
    if sum(len(d) for _, _, d in elfs) * len(bins) > MAX_WORK:
        raise ValueError('comparison budget exceeded')
    rows = []
    for b in bins:
        try:
            raw = safe_read(root, b['path'], gap.MAX_SIZE)
            if digest(raw) != b['sha256'] or len(raw) != b['size']:
                raise ValueError('BIN changed since discovery')
            found = []
            for name, sha, elf in elfs:
                for hit in matches(raw, elf):
                    found.append({'elf': name, 'elf_sha256': sha, **hit})
            rows.append({'path': b['path'], 'sha256': b['sha256'], 'size': len(raw),
                         'classification': 'unique_candidate' if len(found) == 1 and not rejected else 'ambiguous' if len(found) > 1 else 'incomplete_search' if rejected else 'missing', 'matches': found})
        except (ValueError, OSError) as exc:
            rows.append({'path': b['path'], 'sha256': b['sha256'], 'classification': 'rejected', 'reason': str(exc)})
    return {'scope': 'Git-visible .elf files plus fixed generated roots build/ and candidate-bin/; PT_LOAD file bytes only; link coordinates, not device addresses', 'discovered_elf_count': len(names), 'rejected_elfs': rejected, 'elfs': [{'path': n, 'sha256': h} for n, h, _ in elfs], 'bins': rows}


if __name__ == '__main__':
    print(json.dumps(scan(), indent=2, ensure_ascii=False))
