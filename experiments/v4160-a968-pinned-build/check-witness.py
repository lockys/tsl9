#!/usr/bin/env python3
"""Offline isolated A968 link and exact address negative control; no target execution."""
import json, runpy, subprocess, sys
from pathlib import Path

work = Path(sys.argv[1]).resolve()
tools = Path(sys.argv[2]).resolve()
out = Path(sys.argv[3]).absolute()
if out.exists() or out.is_symlink() or out.parent.resolve() != Path(__file__).resolve().parent:
    raise SystemExit('output must be a new direct child of this experiment')
out.mkdir()
reader = runpy.run_path(str(work / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
source = work / 'output/baseline/selected/build/source'
results = []
for mode in ('c', 'cpp'):
    obj = source / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o')
    elf = reader(obj)
    symbols = [s for s in elf.symbols if s['name'] == 'state_byte']
    if len(symbols) != 1 or symbols[0]['index'] != 0:
        raise ValueError('state_byte must be undefined exactly once')
    rel = [r for r in elf.relocations if r['symbol']['name'] == 'state_byte']
    if len(rel) != 2:
        raise ValueError('state_byte relocation count mismatch')
    def check(path, mutation=None):
        e = reader(path)
        sym = [s for s in e.symbols if s['name'] == 'state_byte']
        if len(sym) != 1 or sym[0]['index'] != 0xfff1 or sym[0]['value'] != 0x2000bed1:
            raise ValueError('absolute state_byte address mismatch')
        sec = e.byname['.text']
        b = e.data(sec)
        hi, lo = int.from_bytes(b[:4], 'little'), int.from_bytes(b[4:8], 'little')
        if mutation == 'base':
            lo ^= 1 << 15
        elif mutation == 'immediate':
            lo ^= 1 << 20
        rd, rs1 = (hi >> 7) & 31, (lo >> 15) & 31
        signed = (lo >> 20); signed -= 4096 if signed & 2048 else 0
        if hi & 0x7f != 0x37 or lo & 0x707f != 0x4003 or rd == 0 or rs1 != rd or ((hi & 0xfffff000) + signed) & 0xffffffff != 0x2000bed1:
            raise ValueError('encoded address mismatch')
    for address, name in [(0x2000bed1, 'positive'), (0x2000bed2, 'mutation')]:
        dest = out / (name + '-' + mode + '.elf')
        cmd = [str(tools / 'ld.lld.exe'), '--no-relax', '--gc-sections', '-Ttext=0xa968', '-e', 'tsl9_state_leaf_entry_a968', '--defsym=state_byte=' + hex(address), str(obj), '-o', str(dest)]
        subprocess.run(cmd, check=True, capture_output=True)
        if name == 'positive':
            check(dest)
            for mutation in ('base', 'immediate'):
                try:
                    check(dest, mutation)
                except ValueError as exc:
                    if str(exc) != 'encoded address mismatch':
                        raise
                else:
                    raise AssertionError(mutation + ' mutation accepted')
        else:
            try:
                check(dest)
            except ValueError as exc:
                if str(exc) != 'absolute state_byte address mismatch':
                    raise
            else:
                raise AssertionError('wrong symbol address accepted')
    results.append({'mode': mode, 'undefined': True, 'relocations': len(rel), 'exact_address_passed': True, 'wrong_address_rejected': True, 'base_mutation_rejected': True, 'immediate_mutation_rejected': True})
(out / 'witness-checks.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
print(json.dumps(results, indent=2))
