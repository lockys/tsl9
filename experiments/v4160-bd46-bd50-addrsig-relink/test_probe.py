#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
import uuid

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('probe', HERE/'probe.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class Tests(unittest.TestCase):
    def test_uleb_resolution(self):
        syms = [{'index': i, 'name': str(i)} for i in range(130)]
        rows = p.decode_addrsig(bytes.fromhex('008101'), syms)
        self.assertEqual([(r['index'], r['bytes'], r['symbol']['name']) for r in rows], [(0, '00', '0'), (129, '8101', '129')])

    def test_bad_indices_and_encodings(self):
        syms = [{'index': 0}]
        for raw in (b'\x01', b'\x80', b'\xff\xff\xff\xff\x10', b'\x80\x80\x80\x80\x80\x00'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                p.decode_addrsig(raw, syms)
        with self.assertRaises(ValueError):
            p.decode_addrsig(b'\x00', [{'index': 1}])

    def test_mutated_bytes_fail_hash(self):
        path = HERE/('synthetic-'+uuid.uuid4().hex)
        try:
            path.write_bytes(b'correct')
            digest = p.sha(b'correct')
            self.assertEqual(p.pinned(path, digest), b'correct')
            path.write_bytes(b'corrupt')
            with self.assertRaises(ValueError):
                p.pinned(path, digest)
        finally:
            path.unlink(missing_ok=True)

    def test_real_compilation_and_partial_links(self):
        name = 'test-run-'+uuid.uuid4().hex
        output = HERE/name
        try:
            cmd = [sys.executable, '-B'] + (['-O'] if sys.flags.optimize else []) + [str(HERE/'probe.py'), name]
            result = subprocess.run(cmd, capture_output=True, timeout=300)
            self.assertNotEqual(result.returncode, 0)
            report = json.loads((output/'report.json').read_text(encoding='utf-8'))
            self.assertFalse(report['passed'])
            self.assertTrue(report['complete'], report.get('error'))
            self.assertIsNone(report['error'])
            self.assertEqual(report['optimize'], sys.flags.optimize)
            for mode in ('c','cpp'):
                for item in ('original','split','bd46','bd50','original-linked','split-linked'):
                    self.assertIn(mode+'/'+item, report['objects'])
                inv = json.loads((output/mode/'split-linked.json').read_text(encoding='utf-8'))
                self.assertIn('.text.candidate_bd46', [s['name'] for s in inv['sections']])
                self.assertIn('.text.candidate_bd50', [s['name'] for s in inv['sections']])
                self.assertEqual(inv['elf_header'][0], 1)
                self.assertFalse(inv['program_headers'])
            reader = p.pinned(p.ROOT/'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py', '2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15')
            ns = {'__name__': 'test_reader'}
            exec(compile(reader, 'reader', 'exec'), ns)
            raw = (output/'c'/'original.o').read_bytes()
            section = ns['ELF'](raw).section('.llvm_addrsig')
            for offset, value in ((section['offset'], 127), (section['offset']+section['size']-1, 128)):
                mutated = bytearray(raw)
                mutated[offset] = value
                with self.assertRaises(ValueError):
                    p.inventory(mutated, ns['ELF'])
            copy = output/'mutated.o'
            copy.write_bytes(raw[:-1]+bytes([raw[-1] ^ 1]))
            with self.assertRaises(ValueError):
                p.pinned(copy, p.sha(raw))
        finally:
            if output.exists():
                shutil.rmtree(output)


if __name__ == '__main__':
    unittest.main()
