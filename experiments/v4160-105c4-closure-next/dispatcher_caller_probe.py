#!/usr/bin/env python3
"""Offline two-section source-entry diagnostic, not a dispatcher or flashable image."""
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
CALLER = '.text.tsl9_incoming_block_8a36'
ENTRY = '.tsl9_ota_entry'
OWNER = 'tsl9_ota_entry_14056'
ALIAS = 'tsl9_incoming_external_14056'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def command(args):
    result = subprocess.run([str(x) for x in args], capture_output=True, text=True)
    if result.returncode:
        raise ValueError('command failed: ' + result.stderr[:2000])
    return result


def verify(tool_dir, mode, work):
    reference = BIN.read_bytes()
    need(len(reference) == 76800, 'BIN length mismatch')
    need(hashlib.sha256(reference).hexdigest() ==
         '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN SHA-256 mismatch')
    need(mode in ('c', 'cpp'), 'invalid mode')
    support = runpy.run_path(str(ROOT / 'scripts/source-build-support.py'))
    metadata = support['metadata']()
    ELF = runpy.run_path(str(support['PARSER']))['ELF']
    tools = {n: tool_dir / (n + '.exe' if (tool_dir / (n + '.exe')).is_file() else n)
             for n in ('clang', 'ld.lld')}
    need(all(p.is_file() for p in tools.values()), 'compiler or linker missing')
    resource = Path(command([tools['clang'], '-print-resource-dir']).stdout.strip()).resolve()
    unit = next(x for x in metadata['native_units'] if x['name'] == 'incoming-protocol')
    cf = work / 'caller'
    cf.mkdir()
    command(support['command'](tools, unit, mode, 'curated', cf))
    support['dependencies'](cf, 'curated', resource)
    entry_obj = work / 'entry.o'
    command([tools['clang'], '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32',
             '-ffreestanding', '-Os', '-x', 'c' if mode == 'c' else 'c++', '-c',
             ROOT / 'src/native/receive/ota_entry_14056.inc', '-o', entry_obj])
    caller, entry = ELF(cf / 'unit.o'), ELF(entry_obj)
    need(caller.kind == entry.kind == 1 and CALLER in caller.byname and ENTRY in entry.byname, 'input sections')
    sec = entry.byname[ENTRY]
    owners = [s for s in entry.symbols if s['name'] == OWNER]
    need(len(owners) == 1 and owners[0]['index'] == sec['index'] and owners[0]['value'] == 0 and
         owners[0]['size'] == sec['size'] == 66, 'entry owner object')
    rows = [r for r in caller.relocations if r['owner'] == CALLER and r['offset'] == 0x12]
    need(len(rows) == 1 and rows[0]['type'] == 17 and rows[0]['addend'] == 0 and
         rows[0]['symbol']['name'] == ALIAS and rows[0]['symbol']['index'] == 0, 'caller JAL relocation')
    script = work / 'selected.ld'
    script.write_text('OUTPUT_ARCH(riscv)\nPHDRS { evidence PT_NULL FLAGS(0); }\nSECTIONS {\n'
                      ' .caller 0x8a36 : { KEEP(*(' + CALLER + ')) } :NONE\n'
                      ' .entry 0x14056 : { KEEP(*(' + ENTRY + ')) } :NONE\n'
                      ' /DISCARD/ : { *(.text*) *(.tsl9*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }\n}\n', encoding='ascii')
    output = work / 'NOT-FLASHABLE.elf'
    command([tools['ld.lld'], '--no-undefined', '--no-relax', '-T', script, cf / 'unit.o', entry_obj,
             '--defsym=' + ALIAS + '=' + OWNER, '--defsym=tsl9_ota_entry_9c4a=0x9c4a', '-o', output])
    elf = ELF(output)
    symbols = {s['name']: s for s in elf.symbols if s['name']}
    a, o = symbols[ALIAS], symbols[OWNER]
    cs, es = elf.byname['.caller'], elf.byname['.entry']
    need(cs['address'] == 0x8a36 and cs['size'] == 0x16 and
         es['address'] == 0x14056 and es['size'] == 66, 'placed section bounds')
    need(o['index'] == es['index'] and o['value'] == 0x14056 and o['size'] == 66 and
         a['index'] == o['index'] and a['index'] not in (0, 0xfff1) and a['value'] == o['value'],
         'placed section-backed alias')
    # Undefined symbols from discarded sections may remain in the symbol table;
    # --no-undefined enforces resolution for the retained sections.
    need(all(not (s['flags'] & 2) or s['name'] in ('.caller', '.entry') for s in elf.sections),
         'unexpected allocated section')
    code, provider = elf.data(cs), elf.data(es)
    insn = struct.unpack_from('<I', code, 0x12)[0]
    need(insn & 0xfff == 0xef, 'caller is not jal ra')
    imm = ((insn >> 31) << 20) | (((insn >> 12) & 0xff) << 12) | (((insn >> 20) & 1) << 11) | (((insn >> 21) & 0x3ff) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    need(0x8a48 + imm == 0x14056, 'decoded JAL target')
    need(code == reference[0x8a36 - 0x8000:0x8a4c - 0x8000], 'caller BIN mismatch')
    need(provider == reference[0x14056 - 0x8000:0x14098 - 0x8000], 'entry BIN mismatch')
    phoff = struct.unpack_from('<I', elf.raw, 28)[0]
    phsize, phnum = struct.unpack_from('<HH', elf.raw, 42)
    need(phsize >= 32 and phoff + phsize * phnum <= len(elf.raw) and
         all(struct.unpack_from('<I', elf.raw, phoff + i * phsize)[0] != 1 for i in range(phnum)), 'PT_LOAD present')
    return {'mode': mode, 'alias_section_backed': True, 'jal_pc': '0x8a48', 'target': '0x14056',
            'caller_bytes': code.hex(), 'entry_bytes': provider.hex(), 'zero_pt_load': True}


def run(tool_dir):
    need(not Path(tempfile.gettempdir()).resolve().is_relative_to(ROOT), 'temporary directory inside worktree')
    with tempfile.TemporaryDirectory(prefix='dispatcher-caller-') as tmp:
        work = Path(tmp)
        results = []
        for mode in ('c', 'cpp'):
            folder = work / mode
            folder.mkdir()
            results.append(verify(Path(tool_dir).resolve(), mode, folder))
        return {'status': 'SOURCE_ENTRY_LINK_PASS', 'passed': True, 'flashable': False,
                'scope': 'source entry only; other dispatcher paths not proven', 'results': results}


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
