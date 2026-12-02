#!/usr/bin/env python3
"""Mutate actual ET_REL bytes in temporary copies; never modify input objects."""
import importlib.util
from pathlib import Path
import runpy
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('audit_saved', HERE / 'audit_saved.py')
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
ROOT = HERE.parents[1]
EIGHT = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-fresh-audit-20261115-01'
SEVEN = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal'
ELF = runpy.run_path(str(EIGHT / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']


class RealObjectMutationTest(unittest.TestCase):
    def test_actual_bytes(self):
        with tempfile.TemporaryDirectory(prefix='tsl9-10408-elf-mutations-') as tmp:
            for language in ('c', 'cpp'):
                for stage in ('unplaced', 'candidate-aliases'):
                    name = f'NOT-FLASHABLE-{stage}-{language}.o'
                    path = EIGHT / 'aggregate' / name
                    baseline = ELF(SEVEN / 'aggregate' / name)
                    original = path.read_bytes()
                    obj = ELF(path)
                    linked = stage == 'candidate-aliases'
                    a.check(obj, baseline, linked)
                    leaf = next(s for s in obj.sections if s['name'] == a.SECTION)
                    rel = next(s for s in obj.sections if s['name'] == '.rela' + a.SECTION)
                    nonleaf = next(s for s in obj.sections if s['name'] == '.text.tsl9_events_139a6')
                    symtab = next(s for s in obj.sections if s['type'] == 2)
                    shoff = int.from_bytes(original[32:36], 'little')
                    mutations = ((leaf['offset'], 'leaf bytes'),
                                 (rel['offset'] + 8, 'leaf relocation inventory'),
                                 (nonleaf['offset'], 'nonleaf alloc section mismatch'),
                                 (36, 'ELF flags mismatch'),
                                 (shoff + symtab['index'] * 40 + 28, 'invalid symtab local boundary'),
                                 # ELF32 section-header sh_flags, sh_addr and sh_addralign.
                                 (shoff + rel['index'] * 40 + 8, 'leaf relocation section'),
                                 (shoff + rel['index'] * 40 + 12, 'leaf relocation section'),
                                 (shoff + rel['index'] * 40 + 32, 'leaf relocation section'))
                    for offset, reason in mutations:
                        with self.subTest(language=language, stage=stage, offset=offset):
                            raw = bytearray(original)
                            raw[offset] ^= 1
                            candidate = Path(tmp) / 'mutant.o'
                            candidate.write_bytes(raw)
                            with self.assertRaisesRegex(ValueError, reason):
                                a.check(ELF(candidate), baseline, linked)
                    self.assertEqual(path.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
