import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import rv32_late_disassembly as late


class LateDisassembly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = late.run()  # Missing tools are errors, not skips.

    def test_real_profiles_and_coverage(self):
        r = self.report
        self.assertEqual(len(r['reference']), 25)
        self.assertEqual(sum(len(bytes.fromhex(x['bytes'])) for x in r['reference']), 68)
        for lang in ('c', 'cpp'):
            obj = r['results'][lang]
            self.assertEqual(obj['bytes'], late.EXPECTED.hex())
            self.assertEqual(sum(len(bytes.fromhex(x['bytes'])) for x in obj['instructions']), 80)
            self.assertEqual(obj['candidate_relocations'], [])
            self.assertTrue(obj['sections'])
        self.assertEqual(r['results']['c']['bytes'], r['results']['cpp']['bytes'])

    def test_actual_elf_corruption(self):
        ref = late.probe.original(late.probe.BIN.read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'candidate.c').write_bytes((late.HERE/'late_candidate.c').read_bytes())
            old = late.probe.HERE
            try:
                late.probe.HERE = root
                obj = root/'real.o'
                late.probe.compile_one('c', obj)
                raw = obj.read_bytes()
                self.assertEqual(late.inspect(obj, ref)['bytes'], late.EXPECTED.hex())
                for bad in (raw[:40], b'NOPE'+raw[4:], raw[:18]+b'\x00\x00'+raw[20:]):
                    obj.write_bytes(bad)
                    with self.assertRaises((ValueError, UnicodeError, struct.error)):
                        late.inspect(obj, ref)
                altered = bytearray(raw)
                elf = late.probe.elf_class()(raw)
                sym = next(s for s in elf.symbols if s['name'] == 'candidate')
                sec = elf.sections[sym['section']]
                altered[sec['offset']+sym['value']] ^= 1
                obj.write_bytes(altered)
                with self.assertRaises(ValueError): late.inspect(obj, ref)
            finally:
                late.probe.HERE = old

    def test_instruction_and_decoder_fail_closed(self):
        for raw in (b'', b'\x01', b'\x03\x00', b'\x1f\x00\x00\x00'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): late.decode(raw)
        with self.assertRaises(ValueError): late.decode(b'\x01\x00', 1)
        class Output:
            stdout = 'invalid\n'
        with patch.object(late.subprocess, 'run', return_value=Output()):
            with self.assertRaises(ValueError): late.decode(b'\x01\x00')
        with patch.object(late, 'RASM', Path('missing-decoder')):
            with self.assertRaises(ValueError): late.decode(b'\x01\x00')

    def test_fixed_ledger_rejects_plausible_wrong_text_and_bytes(self):
        rows = [dict(r) for r in self.report['results']['c']['instructions']]
        rows[0]['instruction'] = 'addi sp, sp, -16'
        with self.assertRaisesRegex(ValueError, 'ledger'): late.check_ledger(rows, late.CANDIDATE_LEDGER)
        rows[0]['instruction'] = 'addi sp, sp, -32'
        rows[0]['bytes'] = '0501'
        with self.assertRaisesRegex(ValueError, 'ledger'): late.check_ledger(rows, late.CANDIDATE_LEDGER)
        rows[0]['bytes'] = '0111'
        rows[0]['address'] = 2
        with self.assertRaisesRegex(ValueError, 'ledger'): late.check_ledger(rows, late.CANDIDATE_LEDGER)

    def test_relocation_mapping_synthetic(self):
        rows = self.report['results']['c']['instructions']
        def rel(offset, width): return {'symbol_relative_offset': offset, 'width': width}
        # Synthetic width 4 spans two actual 2-byte instructions.
        mapped = late.map_relocations(rows, [rel(0, 4)], 80)
        self.assertEqual(mapped[0]['instructions'], [0, 2])
        for offset, width in ((0, None), (1, 4), (-2, 4), (78, 4), (80, 2)):
            with self.subTest(offset=offset, width=width), self.assertRaises(ValueError):
                late.map_relocations(rows, [rel(offset, width)], 80)

    def test_relocation_selection_on_real_elf_with_synthetic_records(self):
        ref = late.probe.original(late.probe.BIN.read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'candidate.c').write_bytes((late.HERE/'late_candidate.c').read_bytes())
            old = late.probe.HERE
            try:
                late.probe.HERE = root
                obj = root/'real.o'
                late.probe.compile_one('c', obj)
                elf = late.probe.elf_class()(obj)
                sym = next(s for s in elf.symbols if s['name'] == 'candidate')
                section = sym['section']
                start = sym['value']
                # Synthetic records exercise probe selection and mapper; no claim they occur in ELF.
                def run(offset, kind):
                    elf.relocations = [dict(section=section, offset=offset, type=kind, symbol=0, addend=0)]
                    with patch.object(late.probe, 'elf_class', return_value=lambda _: elf):
                        return late.inspect(obj, ref)
                self.assertEqual(run(start, 1)['candidate_relocations'][0]['instructions'], [0, 2])
                with self.assertRaises(ValueError): run(start, 255)
                with self.assertRaises(ValueError): run(start+78, 1)
                # Other section is outside the symbol, including an unknown type.
                other = next(s for s in elf.sections if s['index'] != section and s['size'] >= 4)
                elf.relocations = [dict(section=other['index'], offset=0, type=255, symbol=0, addend=0)]
                with patch.object(late.probe, 'elf_class', return_value=lambda _: elf):
                    self.assertEqual(late.inspect(obj, ref)['candidate_relocations'], [])
            finally:
                late.probe.HERE = old

    def test_branch_targets(self):
        original = next(r for r in self.report['reference'] if r['address'] == 0x90d6)
        candidate = next(r for r in self.report['results']['c']['instructions'] if r['address'] == 0x22)
        self.assertEqual(late.compressed_branch_target(original), 0x90e0)
        self.assertEqual(late.compressed_branch_target(candidate), 0x26)
        with self.assertRaises(ValueError): late.compressed_branch_target(self.report['reference'][0])

    def test_reference_identity(self):
        raw = bytearray(late.probe.BIN.read_bytes())
        raw[0] ^= 1
        with self.assertRaises(ValueError): late.probe.original(raw)


if __name__ == '__main__':
    unittest.main()
