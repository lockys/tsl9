"""Offline byte-bound trace and conditional candidate model; never execute firmware."""
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
APP_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0x11a40: '31473387e702814b138ac105b7090400930a100811073a9903250a0083a7c90319465e95ca850d05138bc9038297e31e0510',
    0x1238a: '03558400832a0a008329c400034aa400050542055286ce854181ef50bffe35e1de9a83270b00a50a1146d685178500001305251f8297630b05ec',
    0x11a96: '83270b001d46d68517950000130525b18297e31e051083270b004d46d68517950000130545b0829763000514',
    0x11bfe: '83270b001546d685179500001305659c829745cd9147631cfa7e',
    0x11cc8: '83270b002d46d6851795000013054590829731c5a147',
    0x1a5a8: '6b686964000000004b52656d6f746500496e737461333630204750532052656d6f74650056432d42427800004254204b6579426f61726400',
}
CANDIDATES = [
    ('carrier/REFERENCE-CANDIDATE-ONLY-00040000-0006EC56.bin', 'b02cf8ec6829425a558887bd6bc10d28ae1f0e2e9e1850333f0bab6088e9e941', 0x406f2),
    ('carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin', '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22', 0x406b2),
]
CARRIER = ROOT / 'analysis/wch-resident-candidate-2026-10-21'

def check_windows(data):
    for pc, expected in WINDOWS.items():
        raw = bytes.fromhex(expected)
        if data[pc-0x8000:pc-0x8000+len(raw)] != raw:
            raise ValueError(hex(pc))

def candidate(data, digest, body):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('carrier hash')
    if int.from_bytes(data[0x3c:0x40], 'little') != 0x20000442:
        raise ValueError('slot')
    result = data[body-0x40000:body-0x40000+72]
    if hashlib.sha256(result).hexdigest() != 'a9dbd2b47ccefe55ab45f0b4e5a073d7aeb00f42dbe503191a75b6b66efff3aa':
        raise ValueError('body')
    return result

def conditional_route(name):
    # Only a mock of the documented candidate's non-null equality result.
    if len(name) < 19:
        raise ValueError('model requires 19 readable bytes')
    if name[:7] == b'KRemote': return 'earlier'
    if name[:19] == b'Insta360 GPS Remote': return 'earlier'
    if name[:5] == b'VC-BB': return 'vcbb'
    if name[:11] == b'BT KeyBoard': return 'later'
    return 'other'

class TraceTest(unittest.TestCase):
    def test_app(self):
        data = APP.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), APP_SHA)
        self.assertEqual(len(data), 76800)
        check_windows(data)

    def test_selected_mutations_and_truncation(self):
        original = APP.read_bytes()
        for pc in WINDOWS:
            data = bytearray(original); data[pc-0x8000] ^= 1
            with self.subTest(pc=hex(pc)), self.assertRaises(ValueError): check_windows(data)
        with self.assertRaises(ValueError): check_windows(original[:0x123c4-0x8000])

    def test_reference_candidates(self):
        bodies = []
        for path, digest, addr in CANDIDATES:
            data = (CARRIER / path).read_bytes()
            bodies.append(candidate(data, digest, addr))
            changed = bytearray(data); changed[0x3c] ^= 1
            with self.assertRaises(ValueError): candidate(changed, digest, addr)
        self.assertEqual(*bodies)

    def test_candidate_slot_and_body_guards_independently(self):
        path, _, body = CANDIDATES[0]
        original = (CARRIER / path).read_bytes()
        for offset in (0x3c, body - 0x40000, body - 0x40000 + 71):
            changed = bytearray(original)
            changed[offset] ^= 1
            # Hash the modified carrier so this tests the slot/body guards,
            # rather than being rejected by the complete carrier hash first.
            digest = hashlib.sha256(changed).hexdigest()
            with self.subTest(offset=hex(offset)), self.assertRaises(ValueError):
                candidate(changed, digest, body)

    def test_conditional_prefix_routing(self):
        pad = lambda s: s.ljust(19, b'\0')
        self.assertEqual(conditional_route(pad(b'VC-BBxyz')), 'vcbb')
        self.assertEqual(conditional_route(pad(b'VC-BC')), 'other')
        self.assertEqual(conditional_route(pad(b'KRemote')), 'earlier')
        self.assertEqual(conditional_route(pad(b'Insta360 GPS Remote')), 'earlier')
        self.assertEqual(conditional_route(pad(b'BT KeyBoard')), 'later')
        with self.assertRaises(ValueError): conditional_route(b'VC-BB')

if __name__ == '__main__': unittest.main()
