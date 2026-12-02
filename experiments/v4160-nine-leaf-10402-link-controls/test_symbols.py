#!/usr/bin/env python3
"""Offline symbol mutations on freshly linked C11 and C++17 executables."""
import importlib.util
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('controls', HERE / 'probe.py')
controls = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controls)


class SymbolMutations(unittest.TestCase):
    def test_independent_mutations(self):
        data = controls.DEPENDENCY.read_bytes()
        # Separate local regression pin; this is not an external trust root.
        self.assertEqual(hashlib.sha256(data).hexdigest(), 'fbf54c096445f6d9912fc7302e4be5e0b607e460f48955184de6b6efa034b84a')
        dep = {'__file__': str(controls.DEPENDENCY), '__name__': 'dependency'}
        exec(compile(data, str(controls.DEPENDENCY), 'exec'), dep)
        reference = bytes.fromhex('03d501058280')
        bindir = Path(os.environ.get('NDK_BIN', str(controls.TOOLS)))
        suffix = '.exe' if os.name == 'nt' else ''

        def tool(name):
            candidate = bindir / (name + suffix)
            return str(candidate) if candidate.is_file() else (shutil.which(name) or str(candidate))

        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            source, script = d / 'leaf.c', d / 'layout.ld'
            source.write_bytes(dep['extract']())
            script.write_text('__global_pointer$ = 0x20004000;\ntsl9_witness_10402 = 0x20004050;\n'
                              'PHDRS { leaf PT_LOAD FLAGS(5); }\nSECTIONS { .text.tsl9_state_leaf_entry_10402 0x10402 : '
                              '{ *(.text.tsl9_state_leaf_entry_10402) } :leaf }\n', encoding='ascii')
            for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
                obj, elf = d / (std + '.o'), d / (std + '.elf')
                subprocess.run([tool('clang'), '--target=riscv32-unknown-elf', '-x', lang, '-std=' + std,
                                '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector',
                                '-Oz', '-fno-pic', '-msmall-data-limit=8', '-c', str(source), '-o', str(obj)], check=True)
                subprocess.run([tool('ld.lld'), '--relax', '--relax-gp', '-e', 'tsl9_state_leaf_entry_10402',
                                '-T', str(script), '-o', str(elf), str(obj)], check=True)
                original = elf.read_bytes()
                dep['linked'](original, reference)
                controls.check_symbols(original, 0x20004000, 0x20004050)
                h = struct.unpack_from('<16sHHIIIIIHHHHHH', original)
                sections = [struct.unpack_from('<10I', original, h[6] + i * 40) for i in range(h[12])]
                targets, spares = {}, []
                for sec in sections:
                    if sec[1] != 2:
                        continue
                    strings = sections[sec[6]]
                    names = original[strings[4]:strings[4] + strings[5]]
                    for off in range(sec[4] + 16, sec[4] + sec[5], 16):
                        n = struct.unpack_from('<I', original, off)[0]
                        name = names[n:].split(b'\0', 1)[0]
                        if name in (b'__global_pointer$', b'tsl9_witness_10402'):
                            self.assertNotIn(name, targets)
                            targets[name] = off
                        elif name != b'tsl9_state_leaf_entry_10402':
                            spares.append(off)
                self.assertEqual(len(targets), 2)
                self.assertTrue(spares, 'duplicate requires a non-target, non-leaf symbol')
                for name, off in targets.items():
                    error = '^GP symbol identity$' if name == b'__global_pointer$' else '^witness symbol identity$'
                    fields = [('value', 4, '<I'), ('size', 8, '<I'), ('info', 12, '<B'),
                              ('visibility', 13, '<B'), ('shndx', 14, '<H'), ('missing', 0, '<I'),
                              ('duplicate', None, None)]
                    for field, delta, fmt in fields:
                        with self.subTest(language=std, symbol=name, field=field):
                            mutated = bytearray(original)
                            if field == 'duplicate':
                                spare = spares[0]
                                mutated[spare:spare + 16] = original[off:off + 16]
                            else:
                                old = struct.unpack_from(fmt, mutated, off + delta)[0]
                                struct.pack_into(fmt, mutated, off + delta, 0 if field == 'missing' else old ^ 1)
                            dep['linked'](mutated, reference)
                            with self.assertRaisesRegex(ValueError, error):
                                controls.check_symbols(mutated, 0x20004000, 0x20004050)


if __name__ == '__main__':
    unittest.main()
