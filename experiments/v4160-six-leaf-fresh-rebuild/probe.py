#!/usr/bin/env python3
"""Rebuild only in a temporary copy; compare exact image-pinned objects."""
import argparse
import hashlib
import json
import os
import stat
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(os.path.abspath(__file__)).parent
ROOT = HERE.parents[1]
OLD = ROOT / 'experiments/v4160-six-leaf-aggregate/run-01'
PINS = {
 'candidate-aliases-c': '9a5368213d2e66aa87b9d79de0915808d4c372925b5ed3691f341b36d888a19e',
 'candidate-aliases-cpp': '206ff24c6a2a6f85cb701391f7b6860cad70d3896cb3417f701864b8d0f50000',
 'unplaced-c': '23487ceb83acf8b34a9748d6731e55c332dc0de347e03849e2023d49b14f961e',
 'unplaced-cpp': 'f082f6664f0bf544cb139f6a2aff2fdf741a305c5d542b1923e5005e680b705f',
}
TOOLS = {'clang': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
         'ld.lld': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f',
         'llvm-objcopy': 'e5590a8f45e93f322f0829b91dbddb74e8c1eb91436d13161abc773aebf64469'}
READELF_PIN = '5bb69ac14e2e14d26516249f84ab94bf520812c156ae30618e0b094208d79a39'
def sha(b): return hashlib.sha256(b).hexdigest()

def checked_kind(p):
    info = p.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400):
        raise ValueError('symlink or reparse point rejected: ' + str(p))
    if stat.S_ISDIR(info.st_mode): return 'dir'
    if stat.S_ISREG(info.st_mode): return 'file'
    raise ValueError('special file rejected: ' + str(p))

def check_ancestors(root, boundary):
    # Lexical containment also rejects cross-drive paths; do not resolve links.
    root, boundary = Path(os.path.abspath(root)), Path(os.path.abspath(boundary))
    try: relative = root.relative_to(boundary)
    except ValueError: raise ValueError('tree outside boundary or on another drive')
    p = boundary
    for part in ('', *relative.parts):
        if part: p = p / part
        if checked_kind(p) != 'dir': raise ValueError('not a directory: ' + str(p))

def inventory(root, boundary):
    check_ancestors(root, boundary)
    files = {}
    def visit(directory):
        for p in sorted(directory.iterdir()):
            kind = checked_kind(p)
            if kind == 'dir': visit(p)
            else: files[p.relative_to(root).as_posix()] = sha(p.read_bytes())
    visit(root)
    return files

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--tool-dir', type=Path, required=True)
    a = p.parse_args()
    inventory_bytes = (HERE / 'tree-inventory.json').read_bytes()
    if sha(inventory_bytes) != '8fe4edb18296e11b7400159c6688a2133a42b5623ae4c514d3e62e6d030b776c':
        raise ValueError('inventory pin changed')
    expected = json.loads(inventory_bytes)
    if inventory(OLD / 'tree', ROOT) != expected: raise ValueError('input tree inventory differs')
    for name, pin in TOOLS.items():
        path = a.tool_dir / (name + '.exe' if (a.tool_dir / (name + '.exe')).is_file() else name)
        if sha(path.read_bytes()) != pin: raise ValueError('tool pin: ' + name)
    # The nested TX build explicitly executes llvm-readelf.exe on Windows.
    readelf = a.tool_dir / 'llvm-readelf'
    if readelf.with_suffix('.exe').is_file(): readelf = readelf.with_suffix('.exe')
    if sha(readelf.read_bytes()) != READELF_PIN: raise ValueError('tool pin: llvm-readelf')
    for name, pin in PINS.items():
        if sha((OLD / 'aggregate' / ('NOT-FLASHABLE-' + name + '.o')).read_bytes()) != pin:
            raise ValueError('image object pin: ' + name)
    with tempfile.TemporaryDirectory(prefix='six-fresh-') as td:
        tmp = Path(td).resolve()
        tree, out = tmp / 'tree', tmp / 'out'
        check_ancestors(tmp, tmp)
        if inventory(OLD / 'tree', ROOT) != expected: raise ValueError('input tree inventory differs before copy')
        shutil.copytree(OLD / 'tree', tree)
        if inventory(OLD / 'tree', ROOT) != expected: raise ValueError('input tree inventory differs after copy')
        if inventory(tree, tmp) != expected: raise ValueError('copied tree inventory differs')
        cmd = [sys.executable, '-B', str(tree / 'scripts/verify-source-aggregate.py'), '--tool-dir', str(a.tool_dir.resolve()), '--out', str(out), '--compact-map', '--source-tx']
        r = subprocess.run(cmd, cwd=tree, capture_output=True, text=True)
        if r.returncode: raise ValueError('fresh build failed: ' + r.stdout + r.stderr)
        result = {'build': json.loads(r.stdout), 'objects': {}, 'tree_unchanged': inventory(tree, tmp) == expected}
        for name, pin in PINS.items():
            old = (OLD / 'aggregate' / ('NOT-FLASHABLE-' + name + '.o')).read_bytes()
            new = (out / ('NOT-FLASHABLE-' + name + '.o')).read_bytes()
            changes = sum(a != b for a, b in zip(old, new)) + abs(len(old)-len(new))
            result['objects'][name] = {'pinned_sha256': pin, 'fresh_sha256': sha(new), 'pinned_size': len(old), 'fresh_size': len(new), 'different_bytes': changes, 'exact': old == new}
        result['passed'] = result['tree_unchanged'] and all(x['exact'] for x in result['objects'].values())
        print(json.dumps(result, indent=2))
        return 0 if result['passed'] else 1
if __name__ == '__main__':
    sys.exit(main())
