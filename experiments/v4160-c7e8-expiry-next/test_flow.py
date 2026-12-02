"""Bounded single-instruction differential checks against live rasm2 output."""
import hashlib
import itertools
import unittest

import oracle
import test_rasm2

BRANCHES = {0xc7b2, 0xc7c8, 0xc7d8, 0xc7f0, 0xc80a, 0xc82a,
            0xc830, 0xc854, 0xc85e, 0xc882}
DIRECT = {0xc7b8, 0xc7d0, 0xc7dc, 0xc82c, 0xc886, 0xc888}
REGISTERS = {'a0': 10, 'a3': 13, 'a5': 15, 's0': 8}
CASE = (1, 0, 4, 1, 1, 0xa5)
RECORD = bytes(range(12))


class StopReplay(Exception):
    pass


class FlowMismatch(RuntimeError):
    pass


def compare(pc, row, registers, actual, actual_registers):
    width, _, mnemonic, operands = row
    parts = operands.split(',')
    if mnemonic in ('beqz', 'bnez'):
        if len(parts) != 2 or parts[0] not in REGISTERS:
            raise RuntimeError('unsupported rasm2 branch operands at %#x: %s' % (pc, operands))
        zero = registers[REGISTERS[parts[0]]] == 0
        expected = int(parts[1], 16) if zero == (mnemonic == 'beqz') else pc + width
    elif mnemonic in ('j', 'jal'):
        expected = int(parts[-1], 16)
    else:
        raise RuntimeError('unsupported control flow at %#x: %s' % (pc, mnemonic))
    if actual != expected:
        raise FlowMismatch('next PC at %#x: actual %#x expected %#x' % (pc, actual, expected))
    if mnemonic == 'jal':
        if len(parts) == 1:
            link = 1  # rasm2's compressed jal has an implicit ra destination.
        elif len(parts) == 2 and parts[0] == 'ra':
            link = 1
        else:
            raise RuntimeError('unsupported rasm2 jal operands at %#x: %s' % (pc, operands))
        expected_link = (pc + width) & 0xffffffff
        if actual_registers[link] != expected_link:
            raise FlowMismatch('link register at %#x: actual %#x expected %#x' %
                               (pc, actual_registers[link], expected_link))


def replay(image, snapshot, row, value=None, mutation=None):
    pc, registers, ram = snapshot
    registers = list(registers)
    if value is not None:
        registers[REGISTERS[row[3].split(',')[0]]] = value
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


class FlowDifferential(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = test_rasm2.IMAGE.read_bytes()
        if hashlib.sha256(cls.image).hexdigest() != test_rasm2.SHA256:
            raise RuntimeError('firmware SHA-256 mismatch')
        ledger = test_rasm2.parse(test_rasm2.LEDGER.read_text(encoding='utf-8'))
        cls.rows = {}
        for start, end in test_rasm2.WINDOWS:
            data = cls.image[start-0x8000:end-0x8000]
            cls.rows.update(test_rasm2.check_window(start, end, data, ledger))
        cls.snapshots = {}

        def observe(phase, pc, state, extra):
            if phase == 'before' and pc in BRANCHES | DIRECT:
                cls.snapshots.setdefault(pc, (pc, state, extra))

        for config, byte2, count in itertools.product((0, 4), (0, 1, 255), (1, 2)):
            record = bytes([0x31, 0x42, byte2]) + bytes(range(9))
            oracle.run(cls.image, (1, 0, config, 1, count, 0xa5), record, observer=observe)
        for change, byte2 in itertools.product((0, 4), (0, 1)):
            record = bytes([0x31, 0x42, byte2]) + bytes(range(9))
            oracle.run(cls.image, CASE, record, change, observer=observe)
        if set(cls.snapshots) != BRANCHES | DIRECT:
            raise RuntimeError('observed control-flow coverage changed: %r' % sorted(cls.snapshots))

    def test_both_directions_and_direct_targets(self):
        for pc in sorted(BRANCHES):
            for value in (0, 1, 0xffffffff):
                with self.subTest(pc=hex(pc), value=value):
                    replay(self.image, self.snapshots[pc], self.rows[pc], value)
        for pc in sorted(DIRECT):
            with self.subTest(pc=hex(pc)):
                replay(self.image, self.snapshots[pc], self.rows[pc])

    def test_decoder_mutations_are_caught_by_same_comparator(self):
        for pc in sorted(BRANCHES):
            for value in (0, 1):
                with self.subTest(pc=hex(pc), mutation='invert', value=value):
                    with self.assertRaises(FlowMismatch):
                        replay(self.image, self.snapshots[pc], self.rows[pc], value, ('invert', pc))
            # Select the taken direction from the independently disassembled mnemonic.
            value = 0 if self.rows[pc][2] == 'beqz' else 1
            with self.subTest(pc=hex(pc), mutation='target'):
                with self.assertRaises(FlowMismatch):
                    replay(self.image, self.snapshots[pc], self.rows[pc], value, ('target', pc))
        for pc in sorted(DIRECT):
            with self.subTest(pc=hex(pc), mutation='target'):
                with self.assertRaises(FlowMismatch):
                    replay(self.image, self.snapshots[pc], self.rows[pc], mutation=('target', pc))
        calls = {pc for pc in DIRECT if self.rows[pc][2] == 'jal'}
        self.assertEqual(calls, DIRECT - {0xc888})
        for pc in sorted(calls):
            with self.subTest(pc=hex(pc), mutation='link'):
                with self.assertRaisesRegex(FlowMismatch, 'link register'):
                    replay(self.image, self.snapshots[pc], self.rows[pc], mutation=('link', pc))


if __name__ == '__main__':
    unittest.main()
