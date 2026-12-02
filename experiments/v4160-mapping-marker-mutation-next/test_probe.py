import copy
from pathlib import Path
import subprocess
import tempfile
import unittest

import probe


class Experiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = probe.run()
        cls.tmp = tempfile.TemporaryDirectory(dir=probe.HERE)
        d = Path(cls.tmp.name)
        src, obj = d/'tiny.c', d/'tiny.o'
        src.write_text(probe.origin.TINY, encoding='ascii')
        subprocess.run([str(probe.origin.TOOL/'clang.exe'), *probe.origin.FLAGS, '-x', 'c', '-c', str(src), '-o', str(obj)], check=True, capture_output=True)
        cls.raw = obj.read_bytes()
        src.write_text(probe.origin.MIXED, encoding='ascii')
        subprocess.run([str(probe.origin.TOOL/'clang.exe'), *probe.origin.FLAGS, '-x', 'c', '-c', str(src), '-o', str(obj)], check=True, capture_output=True)
        cls.mixed_raw = obj.read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_links(self):
        probe.validate(self.result)
        self.assertEqual(len(self.result['commands']), 12)
        self.assertTrue(all(c['returncode'] == 0 for c in self.result['commands']))

    def test_negative_result_controls(self):
        for kind in ('missing', 'extra', 'text', 'renamed', 'preexisting', 'copy_symbol', 'copy_relocation', 'copy_bytes'):
            bad = copy.deepcopy(self.result)
            out = bad['outputs']['mixed_mutated']
            if kind == 'missing': out['mapping'].pop()
            elif kind == 'extra': out['mapping'].append(copy.deepcopy(out['mapping'][0]))
            elif kind == 'text': next(r for r in out['mapping'] if r['name'] == '$d.1' and r['owner'] == '.text.mixed')['value'] = 3
            elif kind == 'renamed': out['abs'] = [r for r in out['abs'] if r['name'] != bad['mutation']['after']]
            elif kind == 'preexisting': bad['outputs']['mixed']['abs'].append(copy.deepcopy(next(r for r in out['abs'] if r['name'] == bad['mutation']['after'])))
            elif kind == 'copy_symbol': bad['outputs']['copy']['inventory']['symbols'][0]['value'] = 1
            elif kind == 'copy_relocation': bad['outputs']['copy']['inventory']['relocations'].append({'symbol': 0})
            else: bad['outputs']['copy']['inventory']['contents'][1] += '00'
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                probe.validate(bad)

    def test_mutation_guards(self):
        modified, change = probe.mutation(self.raw)
        probe.verify(self.raw, modified, change['offset'], change['index'])
        with self.assertRaises(ValueError):
            probe.mutation(modified)
        broken = bytearray(modified)
        broken[0] ^= 1
        with self.assertRaises(ValueError):
            probe.verify(self.raw, bytes(broken), change['offset'], change['index'])
        # Reject malformed and alternate marker identities on the attribute section.
        for replacement in (b'$d.\0', b'$d.a', b'$d\0', b'$x\0', b'$x.2'):
            bad = bytearray(self.raw)
            bad[change['offset']:change['offset'] + len(replacement)] = replacement
            with self.subTest(name=replacement), self.assertRaises(ValueError):
                probe.mutation(bytes(bad))
        # An additional $x marker on the attribute section also violates uniqueness.
        sections, symbols, _, _, _, sym, _ = probe.layout(self.mixed_raw)
        other = next(s for s in symbols if s['name'].startswith('$x.'))
        bad = bytearray(self.mixed_raw)
        struct_offset = sym[4] + 16 * other['index'] + 14
        import struct
        struct.pack_into('<H', bad, struct_offset, next(s['index'] for s in sections if s['name'] == '.riscv.attributes'))
        with self.assertRaises(ValueError):
            probe.mutation(bytes(bad))
        # Force a second symbol to share the targeted string offset.
        _, _, _, _, _, sym, _ = probe.layout(self.raw)
        import struct
        shared = bytearray(self.raw)
        off = struct.unpack_from('<I', shared, sym[4] + 16*change['index'])[0]
        struct.pack_into('<I', shared, sym[4] + 16, off)
        with self.assertRaises(ValueError):
            probe.mutation(bytes(shared))


if __name__ == '__main__':
    unittest.main()
