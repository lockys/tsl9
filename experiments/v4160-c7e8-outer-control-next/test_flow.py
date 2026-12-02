"""Single-step the actual local decoder, compared with fixed/live static rows."""
import importlib.util
from pathlib import Path
import unittest

import test_rasm2 as static

ORACLE = Path(__file__).resolve().parents[1] / 'v4160-c7e8-outer-expiry-next/oracle.py'
spec = importlib.util.spec_from_file_location('outer_oracle', ORACLE)
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
CASE = (1, 0, 4, 1, 1, 0xa5)
RECORD = bytes(range(12))
SITES = {0xc838, 0xc840, 0xc848, 0xc84e}


class StopReplay(Exception):
    pass


class FlowMismatch(RuntimeError):
    pass


def compare(pc, row, before, next_pc, after):
    width, _, mnemonic, operands = row
    parts = operands.split(',')
    if mnemonic == 'beqz' and parts[0] == 'a5' and len(parts) == 2:
        expected = int(parts[1], 16) if before[15] == 0 else pc + width
    elif mnemonic == 'jal' and len(parts) == 2 and parts[0] == 'ra':
        expected = int(parts[1], 16)
    else:
        raise RuntimeError('unsupported control instruction at %#x' % pc)
    if next_pc != expected:
        raise FlowMismatch('next PC at %#x: actual %#x expected %#x' % (pc, next_pc, expected))
    if mnemonic == 'jal' and after[1] != pc + width:
        raise FlowMismatch('link register at %#x: actual %#x expected %#x' % (pc, after[1], pc + width))


def replay(image, snapshot, row, value=None, mutation=None):
    pc, registers, ram = snapshot
    registers = list(registers)
    if value is not None:
        registers[15] = value
    seen = []

    def observe(phase, address, state, extra):
        if phase == 'after':
            seen.append((address, state, extra))
            raise StopReplay()

    try:
        oracle.run(image, CASE, RECORD, observer=observe,
                   replay=(pc, registers, ram), decoder_mutation=mutation)
    except StopReplay:
        pass
    if len(seen) != 1 or seen[0][0] != pc:
        raise RuntimeError('replay did not execute exactly the requested instruction')
    compare(pc, row, registers, seen[0][1], seen[0][2])


class FlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = static.image_bytes()
        cls.rows = static.checked_rows(cls.image)
        cls.snapshots = {}

        def observe(phase, pc, state, extra):
            if phase == 'before' and pc in SITES:
                cls.snapshots.setdefault(pc, (pc, state, extra))

        for byte in (0, 1):
            outer = bytes((0x31, 0x42, byte)) + bytes(range(9))
            oracle.run(cls.image, CASE, RECORD, observer=observe, outer_record=outer, ret8202=0)
        if set(cls.snapshots) != SITES:
            raise RuntimeError('missing observed sites: %r' % sorted(SITES - set(cls.snapshots)))

    def test_natural_branch_for_each_outer_record(self):
        for byte, expected_pc in ((0, 0xc852), (1, 0xc842)):
            with self.subTest(outer_byte=byte):
                observed = []

                def observe(phase, pc, state, extra):
                    if pc == 0xc840:
                        observed.append((phase, state))

                outer = bytes((0x31, 0x42, byte)) + bytes(range(9))
                oracle.run(self.image, CASE, RECORD, observer=observe,
                           outer_record=outer, ret8202=0)
                self.assertEqual(len(observed), 2)
                self.assertEqual(observed[0][0], 'before')
                self.assertEqual(observed[0][1][15], byte)
                self.assertEqual(observed[1], ('after', expected_pc))

    def test_branch_both_directions_and_calls(self):
        for value in (0, 1, 0xffffffff):
            with self.subTest(value=value):
                replay(self.image, self.snapshots[0xc840], self.rows[0xc840], value)
        for pc in sorted(SITES - {0xc840}):
            with self.subTest(pc=hex(pc)):
                replay(self.image, self.snapshots[pc], self.rows[pc])

    def test_precise_decoder_mutations(self):
        pc = 0xc840
        for value in (0, 1):
            with self.subTest(mutation='invert', value=value):
                with self.assertRaisesRegex(FlowMismatch, 'next PC at 0xc840:'):
                    replay(self.image, self.snapshots[pc], self.rows[pc], value, ('invert', pc))
        with self.assertRaisesRegex(FlowMismatch, 'next PC at 0xc840:'):
            replay(self.image, self.snapshots[pc], self.rows[pc], 0, ('target', pc))
        for pc in sorted(SITES - {0xc840}):
            for mutation, message in (('target', 'next PC'), ('link', 'link register')):
                with self.subTest(pc=hex(pc), mutation=mutation):
                    with self.assertRaisesRegex(FlowMismatch, '%s at %#x:' % (message, pc)):
                        replay(self.image, self.snapshots[pc], self.rows[pc], mutation=(mutation, pc))


if __name__ == '__main__':
    unittest.main()
