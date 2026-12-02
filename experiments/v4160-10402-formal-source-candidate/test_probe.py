#!/usr/bin/env python3
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('probe', HERE/'probe.py')
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)

def check(ok, msg):
    if not ok: raise RuntimeError(msg)

with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp); root = base/'root'; snap = base/'snapshot'; ref = base/'ref.bin'
    shutil.copytree(p.SNAP, snap)
    for name in list(p.PINS)[:5]:
        target = root/name; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p.SNAP/name, target)
    shutil.copyfile(p.REF, ref)

    def run(error=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): code = p.main(_root=root, _snap=snap, _ref=ref)
        result = json.loads(out.getvalue())
        check(code == 1 and result['passed'] is False and result['python_optimize'] == sys.flags.optimize, 'exit/mode')
        if error is not None:
            check(result == {'passed': False, 'python_optimize': sys.flags.optimize, 'status': 'diagnostic', 'candidate': None, 'error': error}, str(result))
        else:
            check(result['status'] == 'link-proposal', 'status')
            raw = (snap/list(p.PINS)[0]).read_bytes(); i = raw.index(p.OLD)
            derived = raw[:i] + p.NEW + raw[i+len(p.OLD):]
            check(result['source_sha256'] == p.sha(raw) and result['derived_sha256'] == p.sha(derived), 'hashes')
            check(result['candidate']['files'] == [
                {'path': list(p.PINS)[0], 'offset': 14770, 'removed_hex': p.OLD.hex(), 'added_hex': p.NEW.hex(), 'before_size': len(raw), 'after_size': len(derived)},
                {'path': 'src/native/receive/state_leaf_10402.c', 'offset': 0, 'removed_hex': '', 'added_hex': (snap/'leaf.c').read_bytes().hex(), 'before': 'absent (must be verified before any application)', 'after_sha256': p.sha((snap/'leaf.c').read_bytes())}], 'exact candidate')
        return result
    expected = run()
    caller = ref.read_bytes()[0x10470-0x8000:0x10474-0x8000]
    check(caller.hex() == 'eff03ff9', 'pinned caller bytes')
    p.caller_jal(caller, 0x10470)
    word = int.from_bytes(caller, 'little')
    for label, mutated, pc in [
        ('opcode', word ^ 1, 0x10470),
        ('rd', word ^ (1 << 7), 0x10470),
        ('target', word ^ (1 << 21), 0x10470),
        ('pc', word, 0x10472),
    ]:
        try:
            p.caller_jal(mutated.to_bytes(4, 'little'), pc)
        except ValueError as e:
            check(str(e) == 'caller JAL', label + ': ' + str(e))
        else:
            raise RuntimeError(label + ': caller JAL accepted')
    for flags, optimize in [(['-B'], 0), (['-O', '-B'], 1)]:
        cli = subprocess.run([sys.executable, *flags, str(HERE/'probe.py')], cwd=p.ROOT,
                             capture_output=True, text=True)
        check(cli.returncode == 1, 'CLI exit: '+str(cli.returncode)+' '+cli.stderr)
        result = json.loads(cli.stdout)
        check(result.get('passed') is False, 'CLI passed unexpectedly')
        if result.get('status') != 'link-proposal':
            raise RuntimeError('real working tree fail-closed: '+str(result))
        check(result == dict(expected, python_optimize=optimize), 'CLI proposal mismatch: '+str(result))
    for name in list(p.PINS)[:5]:
        path = root/name; original = path.read_bytes()
        path.write_bytes(original+b'x'); run('actual path changed: '+str(path))
        path.unlink(); run('missing/unreadable path: '+str(path)); path.write_bytes(original)
    data = ref.read_bytes(); changed = bytearray(data); changed[0x10470-0x8000] ^= 1
    ref.write_bytes(changed); run('reference identity: '+str(ref)); ref.write_bytes(data)
    path = snap/'leaf.c'; data = path.read_bytes(); path.write_bytes(data+b'x')
    run('snapshot hash mismatch: '+str(path)); path.write_bytes(data)
    proposed = root/'src/native/receive/state_leaf_10402.c'
    proposed.write_bytes(b''); run('proposed leaf path already exists: '+str(proposed)); proposed.unlink()
    try:
        proposed.symlink_to(base/'missing')
    except OSError as e:
        if getattr(e, 'winerror', None) != 1314: raise
    else:
        run('symlink/reparse path: '+str(proposed)); proposed.unlink()
    # A linked ancestor must be rejected even if the proposed leaf is absent.
    parent = root/'src/native/receive'; moved = root/'src/native/receive-real'; parent.rename(moved)
    try:
        parent.symlink_to(moved, target_is_directory=True)
    except OSError as e:
        if getattr(e, 'winerror', None) != 1314: raise
    else:
        run('symlink/reparse path: '+str(parent)); parent.unlink()
print('isolated positive and negative replay OK; probe remains false / exit 1')
