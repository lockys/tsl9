"""Offline evidence checks and a bounded data predicate, not an ISA emulator."""
import hashlib
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SPANS = {
    0x14056: '317122dd26db4ad906df4ed793075005aa84328436896381f50263ebb70293075004638bf50063eff5029387e5fa93f7f70f05476368f702',
    0x14098: 'fa506a54da544a59ba59296182809307800a638cf50663e7b702',
    0x1411a: '2685eff0bfe4a5bf9147e39af6f6b7674262938717143ed8938741059043914681473307f400b305f6000347070083c5c500638ce5000c18be9583c505006386e50001469305800a65bf8507e39bd7fc85452685eff01fca0145eff01fc605b7',
}


def check_image(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('unexpected firmware identity')
    check_spans(data)


def check_spans(data):
    required = {0x14056: 0x38, 0x14098: 0x1a, 0x1411a: 0x60}
    if {pc: len(bytes.fromhex(raw)) for pc, raw in SPANS.items()} != required:
        raise ValueError('unexpected instruction span coverage')
    for pc, expected in SPANS.items():
        expected = bytes.fromhex(expected)
        if data[pc - 0x8000:pc - 0x8000 + len(expected)] != expected:
            raise ValueError('instruction span mismatch')


def outcome(length, payload, reference):
    """Model the comparison with only the actually reached bytes readable."""
    if length != 4:
        return 'return'
    alternate = bytes.fromhex('41614262')  # little-endian 0x62426141
    for i in range(4):
        if i >= len(payload) or i >= len(reference):
            raise ValueError('outside readable-memory precondition')
        if payload[i] != reference[i] and payload[i] != alternate[i]:
            return 'reply-zero'
    return 'calls'


class RouterA8(unittest.TestCase):
    def test_original_and_corruption(self):
        data = IMAGE.read_bytes()
        check_image(data)
        for offset in (0, 0x140aa - 0x8000, 0x14158 - 0x8000):
            altered = bytearray(data)
            altered[offset] ^= 1
            with self.assertRaises(ValueError):
                check_image(altered)
        with self.assertRaises(ValueError):
            check_image(data[:-1])

    def test_span_checks_without_hash_gate(self):
        data = IMAGE.read_bytes()
        check_spans(data)
        with patch.dict(SPANS, {0x14056: SPANS[0x14056][:-2]}):
            with self.assertRaises(ValueError):
                check_spans(data)
        with patch.dict(SPANS, {pc: raw for pc, raw in SPANS.items() if pc != 0x14056}, clear=True):
            with self.assertRaises(ValueError):
                check_spans(data)
        for pc in (0x14056, 0x14098, 0x140aa, 0x1411a, 0x14158):
            altered = bytearray(data)
            altered[pc - 0x8000] ^= 1
            with self.subTest(pc=hex(pc)), self.assertRaises(ValueError):
                check_spans(altered)
        last_pc = max(SPANS)
        with self.assertRaises(ValueError):
            check_spans(data[:last_pc - 0x8000 + len(bytes.fromhex(SPANS[last_pc])) - 1])

    def test_model_positive_and_negative(self):
        ref = bytes.fromhex('10203040')
        alt = bytes.fromhex('41614262')
        for mask in range(16):
            payload = bytes(alt[i] if mask & (1 << i) else ref[i] for i in range(4))
            self.assertEqual(outcome(4, payload, ref), 'calls')
        for i in range(4):
            payload = bytearray(ref)
            payload[i] = next(x for x in range(256) if x not in (ref[i], alt[i]))
            self.assertEqual(outcome(4, payload, ref), 'reply-zero')
        for length in (0, 3, 5, 0x104):
            self.assertEqual(outcome(length, b'', b''), 'return')
        with self.assertRaises(ValueError):
            outcome(4, ref[:3], ref)
        with self.assertRaises(ValueError):
            outcome(4, ref, ref[:3])

    def test_model_stops_at_first_mismatch(self):
        ref = bytes.fromhex('10203040')
        for i in range(4):
            payload = bytearray(ref[:i + 1])
            payload[i] = 0xff
            with self.subTest(position=i):
                self.assertEqual(outcome(4, payload, ref[:i + 1]), 'reply-zero')
                if i < 3:
                    with self.assertRaises(ValueError):
                        outcome(4, ref[:i + 1], ref[:i + 1])


if __name__ == '__main__':
    unittest.main()
