#!/usr/bin/env python3
"""Offline, minimal source-backed counter window link; not an aggregate link."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
OWNER = 'tsl9_input_counter_read_window_1ab48'
ALIAS = 'tsl9_input_state_decoders_static_data_1ab48'
CALLER = '.text.tsl9_input_state_decoders_block_a146'
DATA = '.rodata.' + OWNER


def need(condition, message):
    if not condition:
        raise ValueError(message)


def command(args):
    result = subprocess.run([str(x) for x in args], capture_output=True, text=True)
    if result.returncode:
        raise ValueError('command failed: ' + result.stderr[:2000])
    return result


def verify(tool_dir, mode, work, control=None):
    reference = BIN.read_bytes()
    need(len(reference) == 76800, 'BIN length mismatch')
    need(hashlib.sha256(reference).hexdigest() ==
         '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN SHA-256 mismatch')
    support = runpy.run_path(str(ROOT / 'scripts/source-build-support.py'))
    metadata = support['metadata']()
    ELF = runpy.run_path(str(support['PARSER']))['ELF']
    tools = {n: tool_dir / (n + '.exe' if (tool_dir / (n + '.exe')).is_file() else n)
             for n in ('clang', 'ld.lld')}
    need(all(p.is_file() for p in tools.values()), 'compiler or linker missing')
    resource = Path(command([tools['clang'], '-print-resource-dir']).stdout.strip()).resolve()
    code = next(x for x in metadata['native_units'] if x['name'] == 'input-state-decoders')
    data = next(x for x in metadata['native_data_units'] if x['name'] == 'input-counter-data')
    cf, df = work / 'code', work / 'data'
    cf.mkdir(); df.mkdir()
    command(support['command'](tools, code, mode, 'curated', cf))
    command([tools['clang'], *support['data_flags'](data, mode), '-c', '-MD', '-MF', df / 'unit.d',
             '-MT', 'unit.o', ROOT / data['curated_unit'], '-o', df / 'unit.o'])
    for folder in (cf, df):
        support['dependencies'](folder, 'curated', resource)
    caller, provider = ELF(cf / 'unit.o'), ELF(df / 'unit.o')
    need(caller.kind == provider.kind == 1 and CALLER in caller.byname and DATA in provider.byname, 'input sections')
    owner = next(s for s in provider.symbols if s['name'] == OWNER)
    section = provider.byname[DATA]
    need(owner['index'] == section['index'] and owner['value'] == 0 and owner['size'] == 8 and section['size'] == 8, 'owner object')
    rows = [r for r in caller.relocations if r['owner'] == CALLER]
    hi = [r for r in rows if r['offset'] == 8]
    lo = [r for r in rows if r['offset'] == 12]
    need(len(hi) == len(lo) == 1 and hi[0]['type'] == 23 and hi[0]['addend'] == 0 and
         hi[0]['symbol']['name'] == ALIAS and hi[0]['symbol']['index'] == 0 and
         lo[0]['type'] == 24 and lo[0]['addend'] == 0 and
         lo[0]['symbol']['index'] == caller.byname[CALLER]['index'] and lo[0]['symbol']['value'] == 8,
         'prelink HI/LO relocation pair')
    if control == 'tamper':
        raw = bytearray((df / 'unit.o').read_bytes())
        raw[section['offset']] ^= 1
        (df / 'unit.o').write_bytes(raw)
    script = work / 'selected.ld'
    script.write_text('OUTPUT_ARCH(riscv)\nPHDRS { evidence PT_NULL FLAGS(0); }\nSECTIONS {\n'
                      ' .caller 0xa146 : { KEEP(*(' + CALLER + ')) } :NONE\n'
                      ' .provider 0x1ab48 : { KEEP(*(' + DATA + ')) } :NONE\n'
                      ' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }\n}\n', encoding='ascii')
    output = work / 'NOT-FLASHABLE.elf'
    args = [tools['ld.lld'], '--no-undefined', '--no-relax', '-T', script, cf / 'unit.o']
    if control != 'missing':
        args.append(df / 'unit.o')
    args += ['--defsym=' + ALIAS + '=' + OWNER + ('+2' if control == 'offset' else ''), '-o', output]
    command(args)
    elf = ELF(output)
    symbols = {s['name']: s for s in elf.symbols if s['name']}
    a, o = symbols[ALIAS], symbols[OWNER]
    cs, ds = elf.byname['.caller'], elf.byname['.provider']
    need(o['index'] == ds['index'] and o['size'] == 8 and o['value'] == 0x1ab48 and
         a['index'] == o['index'] and a['index'] not in (0, 0xfff1) and a['value'] == o['value'], 'placed section-backed alias')
    need(cs['address'] == 0xa146 and cs['size'] == 0x22 and ds['address'] == 0x1ab48 and ds['size'] == 8, 'placed section bounds')
    codebytes, databytes = elf.data(cs), elf.data(ds)
    upper, lower = struct.unpack_from('<II', codebytes, 8)
    reg = (upper >> 7) & 31
    need(upper & 127 == 0x17 and reg != 0 and lower & 0x707f == 0x13 and
         (lower >> 15) & 31 == reg and (lower >> 7) & 31 == reg, 'AUIPC/ADDI forms')
    u = upper & 0xfffff000
    u = u - (1 << 32) if u & 0x80000000 else u
    l = lower >> 20
    l = l - 4096 if l & 0x800 else l
    need((0xa14e + u + l) & 0xffffffff == 0x1ab48, 'decoded HI/LO target')
    need(codebytes == reference[0xa146 - 0x8000:0xa168 - 0x8000], 'caller BIN mismatch')
    need(databytes == reference[0x1ab48 - 0x8000:0x1ab50 - 0x8000], 'provider BIN mismatch')
    phoff = struct.unpack_from('<I', elf.raw, 28)[0]
    phsize, phnum = struct.unpack_from('<HH', elf.raw, 42)
    need(phsize >= 32 and phoff + phsize * phnum <= len(elf.raw) and
         all(struct.unpack_from('<I', elf.raw, phoff + i * phsize)[0] != 1 for i in range(phnum)), 'PT_LOAD present')
    return {'mode': mode, 'owner_size': 8, 'owner_address': '0x1ab48', 'alias_section_backed': True,
            'hi_pc': '0xa14e', 'target': '0x1ab48', 'caller_bytes': codebytes.hex(),
            'provider_bytes': databytes.hex(), 'zero_pt_load': True}


def run(tool_dir):
    temp_root = Path(tempfile.gettempdir()).resolve()
    need(not temp_root.is_relative_to(ROOT), 'temporary directory inside worktree')
    with tempfile.TemporaryDirectory(prefix='source-counter-') as tmp:
        work = Path(tmp)
        results = []
        for mode in ('c', 'cpp'):
            folder = work / mode
            folder.mkdir()
            results.append(verify(Path(tool_dir).resolve(), mode, folder))
        return {'status': 'MINIMAL_SOURCE_BACKED_LINK_PASS', 'passed': True, 'flashable': False,
                'aggregate_105c4_connected': False, 'bin_address_base': '0x8000', 'results': results}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool-dir', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = run(args.tool_dir)
    except (OSError, ValueError, KeyError, StopIteration, subprocess.SubprocessError, struct.error) as exc:
        print(json.dumps({'status': 'FAIL_CLOSED', 'passed': False, 'flashable': False, 'error': str(exc)}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    sys.exit(main())
