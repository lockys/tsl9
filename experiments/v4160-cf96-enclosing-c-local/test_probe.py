import contextlib
import io
import json
import os
from pathlib import Path
import unittest
import types
import probe


class ProbeTests(unittest.TestCase):
    def test_reference_and_mutation(self):
        image = bytearray(76800)
        image[0xcff4-0x8000:0xd000-0x8000] = probe.REF
        self.assertEqual(probe.reference(image), 0xa00c)
        image[0xcff4-0x8000] ^= 1
        with self.assertRaises(ValueError):
            probe.reference(image)
        with self.assertRaises(ValueError):
            probe.reference(image[:-1])

    def test_call_decode_and_negative_controls(self):
        code = bytes.fromhex('97d0ffffe78080ff')
        self.assertEqual(probe.decode_call(code, 0, 0xd014), 0xa00c)
        self.assertEqual(probe.decode_call(bytes.fromhex('97000000e7801000'), 0, 0x1000), 0x1000)
        for bad in (b'', bytes.fromhex('96d0ffffe78080ff'), bytes.fromhex('97d0ffffe78180ff')):
            with self.assertRaises(ValueError):
                probe.decode_call(bad, 0, 0xd014)
        with self.assertRaises(ValueError):
            probe.decode_call(code, -1, 0xd014)
        self.assertNotEqual(probe.decode_call(code, 0, 0xd016), 0xa00c)

    def test_lbu_decode(self):
        self.assertEqual(probe.decode_lbu(bytes.fromhex('03c57400')), (10, 9, 7))
        self.assertEqual(probe.decode_lbu(bytes.fromhex('03c5f4ff')), (10, 9, -1))
        for raw in (b'', bytes.fromhex('03a57400'), bytes.fromhex('23c57400')):
            with self.assertRaises(ValueError):
                probe.decode_lbu(raw)
        self.assertNotEqual(probe.decode_lbu(bytes.fromhex('03c58400')), (10, 9, 7))

    def test_lbu_immediate_and_register_fields(self):
        # Synthetic encoding tests exercise field extraction; they are not an independent ISA oracle.
        for bits in range(4096):
            word = (bits << 20) | (9 << 15) | (4 << 12) | (10 << 7) | 3
            expected = bits if bits < 2048 else bits - 4096
            self.assertEqual(probe.decode_lbu(word.to_bytes(4, 'little')), (10, 9, expected))
        for rd in range(32):
            for rs1 in range(32):
                word = (7 << 20) | (rs1 << 15) | (4 << 12) | (rd << 7) | 3
                self.assertEqual(probe.decode_lbu(word.to_bytes(4, 'little')), (rd, rs1, 7))

    def test_seam_load_mutations(self):
        code = bytes.fromhex('03c5740097d0ffffe78080ff03c57400')
        self.assertIsNone(probe.validate_seam_loads(code, 4))
        for prefix in (1, 122):
            prefixed = b'\xa5' * prefix + code
            self.assertIsNone(probe.validate_seam_loads(prefixed, prefix + 4))
            self.assertIsNone(probe.validate_seam_loads(prefixed + b'\x5a', prefix + 4))
        for start in (0, 12):
            for bit in range(32):
                mutated = bytearray(code)
                mutated[start + bit // 8] ^= 1 << (bit % 8)
                with self.subTest(start=start, bit=bit):
                    with self.assertRaises(ValueError):
                        probe.validate_seam_loads(mutated, 4)
        for offset in (-1, 3, 5):
            with self.assertRaises(ValueError):
                probe.validate_seam_loads(code, offset)
        for size in (1, 2, 3, 5):
            with self.assertRaises(ValueError):
                probe.decode_lbu(bytes(size))

    def test_relocation_guards(self):
        fn = {'value': 0, 'section': 1, 'size': 32}
        reloc = {'symbol': 0, 'section': 1, 'offset': 8, 'type': 19, 'addend': 0}
        elf = types.SimpleNamespace(symbols=[{'name': 'p_a00c'}], relocations=[reloc])
        self.assertEqual(probe.call_relocation(elf, fn), 8)
        for key, value in [('section', 2), ('offset', 2), ('offset', 24), ('type', 18), ('addend', 1)]:
            bad = dict(reloc, **{key: value})
            with self.assertRaises(ValueError):
                probe.call_relocation(types.SimpleNamespace(symbols=elf.symbols, relocations=[bad]), fn)
        with self.assertRaises(ValueError):
            probe.call_relocation(types.SimpleNamespace(symbols=elf.symbols, relocations=[reloc, reloc]), fn)

    @unittest.skipUnless(os.environ.get('CF96_INTEGRATION') == '1', 'requires pinned local toolchain')
    def test_fresh_observation_matches_snapshot(self):
        directory = Path(__file__).resolve().parent
        snapshot = json.loads((directory / 'output.json').read_text(encoding='utf-8'))
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            probe.main()
        fresh = json.loads(stdout.getvalue())
        fields = ('status', 'reference_start', 'reference_hex', 'reference_call', 'reference_target',
                  'reference_return', 'function_start', 'function_size', 'function_hex',
                  'call_offset', 'call_address', 'call_target', 'return_address',
                  'candidate_call_relative_window_hex', 'object_call_hex', 'linked_call_hex',
                  'same_offset_differences_first_12', 'all_object_relocations', 'removed_flags',
                  'negative_controls')
        for field in fields:
            with self.subTest(field=field):
                self.assertEqual(fresh[field], snapshot[field])

    def test_hash_guard(self):
        with self.assertRaises(ValueError):
            probe.check(b'changed', '0' * 64)


if __name__ == '__main__':
    unittest.main()
