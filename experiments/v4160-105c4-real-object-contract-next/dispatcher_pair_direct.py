#!/usr/bin/env python3
"""Directly co-place two dispatcher ET_REL fragments; offline diagnostic only."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess
import tempfile

import aggregate_insert_probe as aggregate

ROOT = Path(__file__).resolve().parents[2]
SOURCES = (ROOT / 'scripts/source-ota-epilogue.py',
           ROOT / 'src/native/receive/ota_dispatch_141d6.inc',
           ROOT / 'src/native/receive/ota_dispatch_14230.inc', aggregate.PARSER)
TOOL_DIR = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CLANG = TOOL_DIR / 'clang.exe'
LINKER = TOOL_DIR / 'ld.lld.exe'
WITNESSES = {'tsl9_dispatch_provider_13ba6': 0x13ba6,
             'tsl9_dispatch2_queue_81aa': 0x81aa,
             'tsl9_dispatch2_scheduler_9124': 0x9124}
SECTIONS = (('.tsl9_ota_dispatch', 0x141d6, 90), ('.tsl9_ota_dispatch2', 0x14230, 88))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def experiment():
    require = aggregate.require
    pinned = {str(p): digest(p) for p in (*SOURCES, CLANG, LINKER)}
    require(pinned[str(CLANG)] == '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'compiler identity')
    require(pinned[str(LINKER)] == 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f', 'linker identity')
    reference = aggregate.survey.load_helper().snapshot()['bin']
    require(hashlib.sha256(reference).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'reference identity')
    ELF = runpy.run_path(str(aggregate.PARSER))['ELF']
    helpers = runpy.run_path(str(SOURCES[0]))
    rows = {}
    with tempfile.TemporaryDirectory(prefix='tsl9-direct-dispatch-') as tmp:
        out = Path(tmp)
        script = out / 'pair.ld'
        script.write_text('OUTPUT_ARCH(riscv)\nPHDRS { evidence PT_NULL FLAGS(0); }\nSECTIONS {\n'
                          ' .pair1 0x141d6 : { KEEP(*(.tsl9_ota_dispatch)) } :NONE\n'
                          ' .pair2 0x14230 : { KEEP(*(.tsl9_ota_dispatch2)) } :NONE\n'
                          ' /DISCARD/ : { *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }\n}\n', encoding='ascii')
        def link(mode, objects, witnesses, tag):
            output = out / (mode + '-' + tag + '.elf')
            cmd = [str(LINKER), '--no-undefined', '--no-relax', '-T', str(script),
                   *map(str, objects), *['--defsym=' + n + '=' + hex(v) for n, v in witnesses.items()], '-o', str(output)]
            return subprocess.run(cmd, capture_output=True, text=True, timeout=120), output
        def sections(path):
            e = ELF(path)
            raw = path.read_bytes()
            require(raw[:6] == b'\x7fELF\x01\x01', 'ELF32 LE')
            phoff = struct.unpack_from('<I', raw, 28)[0]
            entsize, count = struct.unpack_from('<HH', raw, 42)
            require(entsize >= 32 and phoff + entsize * count <= len(raw), 'program header bounds')
            require(all(struct.unpack_from('<I', raw, phoff + i * entsize)[0] != 1 for i in range(count)), 'PT_LOAD')
            result = []
            for index, (_, address, size) in enumerate(SECTIONS, 1):
                s = e.byname.get('.pair%d' % index)
                require(s is not None and s['address'] == address and s['size'] == size and s['flags'] & 6 == 6,
                        'pair section placement')
                result.append(e.data(s))
            return result
        for mode in ('c', 'cpp'):
            independent = [helpers['compile_dispatch'](TOOL_DIR, out, mode, ELF),
                           helpers['compile_dispatch2'](TOOL_DIR, out, mode, ELF)]
            objects = [out / ('ota-dispatch-' + mode + '.o'), out / ('ota-dispatch2-' + mode + '.o')]
            for obj, (name, _, size) in zip(objects, SECTIONS):
                e = ELF(obj)
                require(e.byname[name]['size'] == size and len(e.relocations) > 0, 'ET_REL input')
            strict, _ = link(mode, objects, {}, 'missing')
            missing = set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)', strict.stderr))
            require(strict.returncode != 0 and missing == set(WITNESSES), 'missing provider control')
            proc, path = link(mode, objects, WITNESSES, 'pair')
            require(proc.returncode == 0, 'direct pair link: ' + proc.stderr[:1000])
            actual = sections(path)
            require(actual == independent, 'direct pair differs from independent links')
            for data, (_, address, size) in zip(actual, SECTIONS):
                require(data == reference[address-0x8000:address-0x8000+size], 'reference mismatch')
            missing_obj, partial = link(mode, objects[:1], WITNESSES, 'missing-object')
            require(missing_obj.returncode == 0, 'missing object link unexpected failure')
            try:
                sections(partial)
            except ValueError:
                pass
            else:
                raise ValueError('missing fragment not detected')
            changed = dict(WITNESSES)
            changed['tsl9_dispatch_provider_13ba6'] += 2
            proc, changed_elf = link(mode, objects, changed, 'wrong-provider')
            require(proc.returncode == 0 and sections(changed_elf) != actual, 'wrong provider not detected')
            e = ELF(objects[0])
            mutated = bytearray(e.raw)
            mutated[e.byname[SECTIONS[0][0]]['offset']] ^= 1
            altered = out / (mode + '-mutated.o')
            altered.write_bytes(mutated)
            proc, changed_elf = link(mode, [altered, objects[1]], WITNESSES, 'changed-opcode')
            require(proc.returncode == 0 and sections(changed_elf) != actual, 'altered byte not detected')
            rows[mode] = {'direct_fragment_objects': 2, 'bytes': sum(map(len, actual)),
                          'reference_equal': True, 'independent_links_equal': True,
                          'missing_providers_detected': sorted(missing),
                          'missing_fragment_detected': True, 'wrong_provider_detected': True,
                          'changed_object_byte_detected': True, 'zero_pt_load': True}
    require(all(digest(Path(p)) == h for p, h in pinned.items()), 'source or tool changed during run')
    return {'isolated_checks_passed': True, 'passed': False, 'cases': rows,
            'assumed_addresses': WITNESSES,
            'limitations': ['local branch offsets are not symbolic cross-fragment ownership',
                            'provider addresses are numerical witnesses', 'not a complete dispatcher link',
                            'original frame required; no target execution or hardware validation',
                            'source and transitive compiler dependencies not fully pinned']}


if __name__ == '__main__':
    try:
        print(json.dumps(experiment(), indent=2))
    except (OSError, ValueError, KeyError, struct.error, subprocess.SubprocessError) as e:
        print(json.dumps({'passed': False, 'error': str(e)}))
    raise SystemExit(1)
