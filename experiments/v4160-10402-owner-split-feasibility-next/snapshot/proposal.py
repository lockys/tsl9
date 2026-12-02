#!/usr/bin/env python3
"""Offline bounded in-memory proposal; no source generation or target execution."""
import hashlib
import json
import stat
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SNAP = HERE / 'snapshot'
REF = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {
 'src/native/receive/state_leaf_reads.c': '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
 'src/native/receive/record_field_transitions.c': '857edc12c65cd1090dca7ac2e0536b30d46277d7784ba771c894a31450f01c6a',
 'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
 'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
 'src/compact-layout.json': 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b',
 'leaf-witness.c': '38f1490653e1d6452e647e5982bfc9a7a05e2742318d96d80842394b669e3ce9',
 'leaf.c': '1738aa9c65a2520f21b0d545f7422a21263962c421b6b54a06b0d308e38b6623',
}
OLD = b'''REGION void tsl9_state_leaf_entry_10402(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nlhu a0, 80(gp)\\n.option pop\\n");
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
NEW = b'ENTRY int tsl9_state_leaf_entry_10402(void);'
BEFORE = b'/* Original 10402..10408 */\n'
AFTER = b'''\n\n/* Original 10408..1040E */
REGION void tsl9_state_leaf_entry_10408(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nlbu a0, 82(gp)\\n.option pop\\n");
    CALL_PORT("ret");
    __builtin_unreachable();
}'''

def sha(b): return hashlib.sha256(b).hexdigest()
def require(ok, msg):
    if not ok: raise ValueError(msg)

def locate(raw):
    require(raw.count(OLD) == 1, 'exact 10402 block count != 1')
    require(raw.count(BEFORE) == 1 and raw.count(AFTER) == 1, 'adjacent anchor count != 1')
    require(raw.count(b'tsl9_state_leaf_entry_10402') == 1 and raw.count(b'tsl9_state_leaf_entry_10408') == 1, 'entry symbol count != 1')
    i = raw.index(OLD)
    require(i >= len(BEFORE) and raw[i-len(BEFORE):i] == BEFORE and raw[i+len(OLD):i+len(OLD)+len(AFTER)] == AFTER, 'blocks not exactly adjacent')
    require(sha(raw) == PINS['src/native/receive/state_leaf_reads.c'], 'source hash mismatch')
    return i

def caller_jal(call, pc):
    require(len(call) == 4, 'caller JAL')
    w = int.from_bytes(call, 'little')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20): imm -= 1 << 21
    require(w & 127 == 0x6f and (w >> 7) & 31 == 1 and pc + imm == 0x10402, 'caller JAL')

def reference(ref):
    require(len(ref) == 76800 and sha(ref) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'reference identity')
    def at(addr, n): return ref[addr-0x8000:addr-0x8000+n]
    require(at(0x10402, 6).hex() == '03d501058280', 'reference leaf')
    call = at(0x10470, 4); require(call.hex() == 'eff03ff9', 'reference caller bytes')
    caller_jal(call, 0x10470)
    require(at(0x186aa, 8).hex() == '97c1fe1f93816195', 'startup witness bytes')

def absent_path(root, relative):
    # lstat every component, including dangling links and Windows reparse points.
    current = root
    for part in Path(relative).parts:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            return
        require(not stat.S_ISLNK(info.st_mode) and not (getattr(info, 'st_file_attributes', 0) & 0x400), 'symlink/reparse path: '+str(current))
    raise ValueError('proposed leaf path already exists: '+str(current))

def read_input(path):
    try:
        return path.read_bytes()
    except OSError as e:
        raise ValueError('missing/unreadable path: '+str(path)) from e

def main(*, _root=ROOT, _snap=SNAP, _ref=REF):
    result = {'passed': False, 'python_optimize': sys.flags.optimize, 'status': 'diagnostic', 'candidate': None}
    try:
        # Freeze every input before deriving anything; only the final stability check rereads it.
        paths = [_snap/name for name in PINS]
        formal = list(PINS)[:5]
        paths += [_root/name for name in formal] + [_ref]
        frozen = {path: read_input(path) for path in paths}
        data = {name: frozen[_snap/name] for name in PINS}
        for name, expected in PINS.items():
            require(sha(data[name]) == expected, 'snapshot hash mismatch: '+str(_snap/name))
        for name in formal:
            require(frozen[_root/name] == data[name], 'actual path changed: '+str(_root/name))
        raw = frozen[_root/formal[0]]; i = locate(raw)
        try:
            reference(frozen[_ref])
        except ValueError as e:
            raise ValueError(str(e)+': '+str(_ref)) from e
        caller = data['src/native/receive/record_field_transitions.c']
        anchor = b'.Lrecord_field_transitions_edge_10470:\\n.option push\\n.option norvc\\njal ra,.Lrecord_field_transitions_edge_10470\\n.option pop\\n.reloc .-4,R_RISCV_JAL,tsl9_state_leaf_entry_10402\\n'
        require(caller.count(anchor) == 1, 'caller source anchor count != 1')
        proposed = 'src/native/receive/state_leaf_10402.c'
        absent_path(_root, proposed)
        for path in paths:
            require(read_input(path) == frozen[path], 'input changed during probe: '+str(path))
        absent_path(_root, proposed)
        derived = raw[:i] + NEW + raw[i+len(OLD):]
        leaf = data['leaf.c']
        result.update(status='link-proposal', source_sha256=sha(raw), derived_sha256=sha(derived),
          candidate={'files': [
            {'path': 'src/native/receive/state_leaf_reads.c', 'offset': i, 'removed_hex': OLD.hex(), 'added_hex': NEW.hex(), 'before_size': len(raw), 'after_size': len(derived)},
            {'path': 'src/native/receive/state_leaf_10402.c', 'offset': 0, 'removed_hex': '', 'added_hex': leaf.hex(), 'before': 'absent (must be verified before any application)', 'after_sha256': sha(leaf)}]},
          reference={'leaf': '03d501058280', 'caller_pc': '0x10470', 'caller': 'eff03ff9', 'jal_rd': 1, 'jal_target': '0x10402'},
          gp_witness='link proposal only: gp=0x20004000, witness=0x20004050; not live gp or provenance',
          unresolved=['source-manifest origin/curated hashes and mappings', 'source-build-manifest unit inventory, hashes and build flags', 'generator and guard provenance/approval', 'linker witness definition, placement and relaxation', 'aggregate/image and runtime validation'])
    except (ValueError, OSError) as e:
        result['error'] = str(e)
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__': sys.exit(main())
