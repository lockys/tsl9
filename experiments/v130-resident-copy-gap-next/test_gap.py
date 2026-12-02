"""Bounded data-flow model, not RV32 execution or an architectural trap model."""
import base64
import hashlib
import json
import os
from pathlib import Path
import unittest

START, END = 0x6E928, 0x6E9B4
DST, ZERO_END = 0x20002D20, 0x200034C8
LAST = DST + END - START - 4
MRET = 0x6DD44


def project(source, read_missing):
    """Assume first copy and setup succeeded; only model second copy and zero tail."""
    memory = {LAST: 0x11223344}
    events = []
    for address in range(START, END, 4):
        try:
            data = bytes(source[address + i] for i in range(4))
        except KeyError:
            if address != END - 4 or read_missing is None:
                events.append(('read-unavailable', address, None))
                return None, memory, events
            data = read_missing
            if not isinstance(data, bytes) or len(data) != 4:
                raise ValueError('hypothetical read must supply one complete word')
        value = int.from_bytes(data, 'little')
        target = DST + address - START
        events.extend((('read', address, value), ('write', target, value)))
        memory[target] = value
    for target in range(LAST, ZERO_END, 4):
        events.append(('zero', target, 0))
        memory[target] = 0
    return MRET, memory, events


def carrier_bytes(receipt):
    obj = json.loads(Path(receipt).read_bytes())
    obj = obj.get('data', obj)
    raw = base64.b64decode(''.join(obj['content'].split()), validate=True)
    if hashlib.sha256(raw).hexdigest() != '42766be9b9aea7a819b61ee6bdb6c49c47838b2177947a460364888c4b621c57':
        raise ValueError('V1.30 Intel HEX identity mismatch')
    base = 0
    sparse = {}
    for line in raw.splitlines():
        if not line:
            continue
        row = bytes.fromhex(line[1:].decode('ascii'))
        kind = row[3]
        if kind in (2, 4):
            base = int.from_bytes(row[4:6], 'big') << (4 if kind == 2 else 16)
        elif kind == 0:
            address = base + int.from_bytes(row[1:3], 'big')
            sparse.update((address + i, b) for i, b in enumerate(row[4:-1]) if START <= address + i < END)
    return sparse


class GapTests(unittest.TestCase):
    def compare(self, data):
        self.assertEqual(set(data), set(range(START, END - 4)))
        stop, mem, trace = project(data, None)
        self.assertIsNone(stop)
        self.assertEqual(len(trace), 69)
        self.assertEqual(trace[-1], ('read-unavailable', 0x6E9B0, None))
        self.assertEqual(mem[LAST], 0x11223344)
        self.assertNotIn(LAST + 4, mem)
        self.assertFalse(any(e[0] == 'zero' for e in trace))
        results = []
        for sample in (b'\0' * 4, b'\x78\x56\x34\x12', b'\xff' * 4):
            pc, final, log = project(data, sample)
            self.assertEqual(pc, MRET)
            value = int.from_bytes(sample, 'little')
            self.assertEqual(log[:68], trace[:68])
            self.assertEqual(log[68:71], [('read', 0x6E9B0, value), ('write', LAST, value), ('zero', LAST, 0)])
            self.assertEqual(log[-1], ('zero', ZERO_END - 4, 0))
            self.assertEqual(len(log), 70 + (ZERO_END - LAST) // 4)
            results.append(final)
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[1], results[2])
        self.assertEqual(results[0][LAST], 0)

    def test_synthetic(self):
        data = {a: a & 255 for a in range(START, END - 4)}
        self.compare(data)
        del data[START]
        self.assertEqual(project(data, b'\xff' * 4)[2], [('read-unavailable', START, None)])

    def test_known_carrier(self):
        receipt = os.environ.get('V130_HEX_RECEIPT')
        if not receipt:
            self.skipTest('V130_HEX_RECEIPT not supplied')
        data = carrier_bytes(receipt)
        self.assertEqual(hashlib.sha256(bytes(data[a] for a in range(START, END - 4))).hexdigest(),
                         '6bb6e500576b4db244b9952d3717e95da192fb61e8d8dc3f28abe3676a68184a')
        self.compare(data)


if __name__ == '__main__':
    unittest.main()
