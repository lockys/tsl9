"""Offline ET_REL snapshot feasibility; never runs the historical image probes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile

ROOT = Path(__file__).absolute().parents[2]
BASE = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/aggregate'
PINS = {
    'NOT-FLASHABLE-candidate-aliases-c.o': 'b141de29dccd8af198d4cbe38af122130926e6cf5c2d1539af34177c9e79fee8',
    'NOT-FLASHABLE-candidate-aliases-cpp.o': 'ac8428cb0fec3108a8953bb383ac4de58d9025b184a6de782a0a6d56d9ed505f',
    'NOT-FLASHABLE-unplaced-c.o': '4b030344c9d14a8f1ebc0854740f1741054446e5c90b06b83180b5a7ee5f60c5',
    'NOT-FLASHABLE-unplaced-cpp.o': '60805a406e263e18be992acd21e04b6c3a953f3b1ae5c2e87c897265b28f794c',
}
GROUPS = {
 'v4160-six-leaf-aggregate/run-01': ['9a5368213d2e66aa87b9d79de0915808d4c372925b5ed3691f341b36d888a19e','206ff24c6a2a6f85cb701391f7b6860cad70d3896cb3417f701864b8d0f50000','23487ceb83acf8b34a9748d6731e55c332dc0de347e03849e2023d49b14f961e','f082f6664f0bf544cb139f6a2aff2fdf741a305c5d542b1923e5005e680b705f'],
 'v4160-four-leaf-pic-aggregate/run-01': ['3120c2b0d8fd51939cb478e1f229bbf51e929153bb192c935ce8119d61ad6dc2','48c18b1137f37078c288fbd76d12ef6cd56c7ed9e4b0aa240d7884b61bd73d17','9257daa74aa374e6389b10c8d1027733f71e2b08bd69e7d47504564e3a99ce24','3be9b3029457a92797186b4a3f3f568c96ff3f4abc30bbfff3639b88c48a3ba0'],
 'v4160-seven-leaf-aggregate/run-normal': ['13510b3a3f28de73aaacdaa7d8d23eb962b1a9d7dd2dc20aabcc0e1b1de87058','8b498700ff23f42d10383a87b4cef562b08b5c6db8c81c31077f395672be507f','e74f1a46c80c3454b88105c1a127b3b1795144d1b0d8ae029a8523abec166eb6','b376e8f29d5872ae4590c24e661b5a093be4dcb140470c093ef197120df91502'],
 'v4160-eight-leaf-aggregate/run-work-01': list(PINS.values()),
}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def checked(path, directory=False):
    path = Path(path).absolute()
    for p in reversed((path, *path.parents)):
        s = p.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400:
            raise ValueError('symlink/reparse: ' + str(p))
        if p != path and not stat.S_ISDIR(s.st_mode):
            raise ValueError('not directory: ' + str(p))
    if not (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)):
        raise ValueError('wrong file type: ' + str(path))
    return path

def relative(name):
    p = Path(name)
    if p.is_absolute() or p.drive or len(p.parts) != 1 or name in ('.', '..') or '/' in name or '\\' in name:
        raise ValueError('relative escape')
    return name

def snapshot(base, entries, dest):
    checked(base, True)
    checked(dest, True)
    seen = set()
    result = []
    for name, pin in entries:
        relative(name)
        key = os.path.normcase(name)
        if key in seen:
            raise ValueError('duplicate input')
        seen.add(key)
        source = checked(base / name)
        data = source.read_bytes()
        if digest(data) != pin:
            raise ValueError('pin mismatch: ' + name)
        if len(data) < 18 or data[:4] != b'\x7fELF' or data[5] != 1 or data[16:18] != b'\x01\x00':
            raise ValueError('not little-endian ET_REL: ' + name)
        target = dest / name
        with target.open('xb') as f:
            f.write(data)
        verify(target, data)
        result.append((target, data))
    return result

def verify(path, data):
    if checked(path).read_bytes() != data:
        raise ValueError('snapshot differs')

def run(tool, args):
    argv = [str(tool), *map(str, args)]
    p = subprocess.run(argv, capture_output=True, text=True, timeout=120)
    receipt = {'argv': argv, 'returncode': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr}
    print(json.dumps(receipt), flush=True)
    if p.returncode:
        raise ValueError('tool failed: ' + json.dumps(receipt))
    return receipt

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool-dir', required=True, type=Path)
    args = parser.parse_args()
    tool_dir = checked(args.tool_dir, True)
    tool = checked(tool_dir / ('ld.lld.exe' if os.name == 'nt' else 'ld.lld'))
    print(json.dumps({'tool': str(tool), 'sha256': digest(tool.read_bytes())}), flush=True)
    run(tool, ['--version'])
    with tempfile.TemporaryDirectory(prefix='eight-snapshot-') as td:
        dest = checked(Path(td), True)
        for group_index, (group, pins) in enumerate(GROUPS.items()):
            base = ROOT / 'experiments' / group / 'aggregate'
            group_dest = dest / str(group_index)
            group_dest.mkdir()
            snapshots = snapshot(base, list(zip(PINS.keys(), pins)), group_dest)
            for index, (path, data) in enumerate(snapshots):
                verify(path, data)
                print(json.dumps({'source': str(base / path.name), 'snapshot': str(path), 'sha256': digest(data)}), flush=True)
                output = group_dest / ('test-%d.o' % index)
                run(tool, ['-r', str(path), '-o', str(output)])
                verify(path, data)
                print(json.dumps({'output_sha256': digest(checked(output).read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
