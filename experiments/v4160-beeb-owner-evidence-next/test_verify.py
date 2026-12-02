import hashlib
import importlib
import os
import py_compile
import sys
import tempfile
import types
import unittest
from pathlib import Path


VERIFY_PATH = Path(__file__).resolve().with_name('verify.py')
VERIFY_SHA256 = '5a6c762e1b65a828480bdf94b775e1e38ccdc155da30533f0ab3060180cddcfd'


def load_verified_source(path):
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != VERIFY_SHA256:
        raise ValueError('verify.py source hash mismatch')
    module = types.ModuleType('verified_source')
    module.__file__ = str(path)
    exec(compile(source, str(path), 'exec'), module.__dict__)
    return module


v = load_verified_source(VERIFY_PATH)


class EvidenceTests(unittest.TestCase):
    def test_stale_timestamp_cache_control(self):
        # Compile stale code into a temporary copy's cache for this optimization level.
        source = VERIFY_PATH.read_bytes()
        old = b'BASE, TARGET = 0x8000, 0x2000beeb'
        stale = b'BASE, TARGET = 0x8000, 0x2000beec'
        self.assertEqual(source.count(old), 1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'verify.py'
            path.write_bytes(source.replace(old, stale))
            timestamp = 1700000000
            os.utime(path, (timestamp, timestamp))
            cache = py_compile.compile(str(path), doraise=True, optimize=sys.flags.optimize,
                                       invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
            path.write_bytes(source)
            os.utime(path, (timestamp, timestamp))
            self.assertEqual(path.stat().st_size, len(source))
            header = Path(cache).read_bytes()[:16]
            self.assertEqual(int.from_bytes(header[4:8], 'little'), 0)
            self.assertEqual(int.from_bytes(header[8:12], 'little'), int(path.stat().st_mtime))
            self.assertEqual(int.from_bytes(header[12:16], 'little'), path.stat().st_size)
            previous = sys.modules.pop('verify', None)
            sys.path.insert(0, directory)
            try:
                importlib.invalidate_caches()
                imported = importlib.import_module('verify')
                self.assertEqual(Path(imported.__file__), path)
                self.assertEqual(imported.TARGET, 0x2000beec)  # ordinary import used stale pyc
            finally:
                sys.path.remove(directory)
                sys.modules.pop('verify', None)
                if previous is not None:
                    sys.modules['verify'] = previous
            self.assertEqual(load_verified_source(path).TARGET, 0x2000beeb)
            path.write_bytes(source.replace(old, stale))
            with self.assertRaisesRegex(ValueError, 'source hash mismatch'):
                load_verified_source(path)

    @classmethod
    def setUpClass(cls):
        cls.image = (v.ROOT / v.BIN).read_bytes()

    def test_pins_manifests_and_real_scan(self):
        v.verify_sources()
        self.assertEqual(v.verify_image(self.image), [
            (0xaeb4, v.TARGET, 1, 0), (0xb0b0, v.TARGET, 1, 10)])
        self.assertEqual(list(v.scan_jumps(self.image)), [])
        for idx in (0, len(self.image) - 1):
            bad = bytearray(self.image)
            bad[idx] ^= 1
            with self.assertRaisesRegex(ValueError, 'pin:'):
                v.verify_image(bad)
        with self.assertRaises(ValueError):
            v.verify_image(self.image[:-1])
        with self.assertRaises(ValueError):
            v.pin('src/native/startup/reset_data.c', b'not the source')

    def test_windows_independent_of_hash(self):
        for pc, expected in ((0x186aa, v.RESET), (0xb0b0, v.LEAF), (0xae98, v.OTHER)):
            v.window(self.image, pc, expected)
            for i in range(len(expected)):
                bad = bytearray(self.image)
                bad[pc - v.BASE + i] ^= 1
                with self.assertRaisesRegex(ValueError, 'window mismatch'):
                    v.window(bad, pc, expected)
            for size in range(len(expected)):
                with self.assertRaises(ValueError):
                    v.window(self.image[:pc - v.BASE + size], pc, expected)
            with self.assertRaises(ValueError):
                v.window(self.image, pc + 2, expected)
        with self.assertRaises(ValueError):
            v.window(self.image, v.BASE - 1, b'x')

    def test_addresses_and_negative_cases(self):
        self.assertEqual(v.store_pair(0xb0b0, v.LEAF[:8]), (v.TARGET, 1, 10))
        self.assertEqual(v.store_pair(0xaeb4, v.OTHER[28:36]), (v.TARGET, 1, 0))
        self.assertEqual(v.load_pair(0xae9e, v.OTHER[6:14]), v.TARGET)
        self.assertNotEqual(v.store_pair(0xb0b2, v.LEAF[:8])[0], v.TARGET)
        self.assertNotEqual(v.load_pair(0xaea0, v.OTHER[6:14]), v.TARGET)
        bad = bytearray(v.LEAF[:8]); bad[4] ^= 0x80
        self.assertNotEqual(v.store_pair(0xb0b0, bad)[0], v.TARGET)
        for end in range(8):
            self.assertIsNone(v.store_pair(0xb0b0, v.LEAF[:end]))
        bad = bytearray(v.OTHER[6:14]); bad[5] ^= 0x10
        with self.assertRaises(ValueError):
            v.load_pair(0xae9e, bad)

    def test_lui_lbu_negative_immediate(self):
        # LUI x15,0x2000c; LBU x15,-277(x15), synthetic reviewer example.
        raw = bytes.fromhex('b7c7002083c7b7ee')
        self.assertEqual(v.load_pair(0x1234, raw), 0x2000beeb)
        self.assertNotEqual(v.load_pair(0x1234, raw), 0x2000ceeb)  # unsigned immediate
        # Change the immediate from -277 to -276, not the instruction's PC.
        wrong_displacement = bytearray(raw)
        wrong_displacement[6] += 0x10
        self.assertEqual(v.load_pair(0x1234, wrong_displacement), 0x2000beec)
        self.assertNotEqual(v.load_pair(0x1234, wrong_displacement), v.TARGET)

    def test_range_boundaries_and_raw_scan(self):
        for a, result in ((v.RAM - 1, False), (v.RAM, True),
                          (v.RAM + v.RAM_SIZE - 1, True), (v.RAM + v.RAM_SIZE, False)):
            self.assertEqual(v.in_ram(a), result)
        for a, width, result in ((v.TARGET, 1, True), (v.TARGET - 3, 4, True),
                                 (v.TARGET - 4, 4, False), (v.TARGET + 1, 1, False),
                                 (0xffffffff, 4, False), (v.TARGET, 0, False)):
            self.assertEqual(v.overlaps(a, width), result)
        self.assertEqual(list(v.scan(v.LEAF[:8], 0xb0b0)), [(0xb0b0, v.TARGET, 1, 10)])
        self.assertEqual(list(v.scan(v.LEAF[:7], 0xb0b0)), [])
        self.assertEqual(list(v.scan(v.LEAF[:8], 0xb0b2)), [])
        with self.assertRaises(ValueError):
            list(v.scan(b'', 1))

    def test_adjacent_jalr_candidates(self):
        # AUIPC x15,0; JALR x1,3(x15): odd target is cleared to 0xb0b0.
        first = 0x00000797
        second = (3 << 20) | (15 << 15) | (1 << 7) | 0x67
        raw = first.to_bytes(4, 'little') + second.to_bytes(4, 'little')
        self.assertEqual(v.jump_pair(0xb0ae, raw), (0xb0b0, 1))
        self.assertEqual(list(v.scan_jumps(raw, 0xb0ae)), [(0xb0ae, 1)])
        self.assertEqual(list(v.scan_jumps(raw, 0xb0b0)), [])
        self.assertEqual(list(v.scan_jumps(raw[:-1], 0xb0ae)), [])
        wrong_base = first.to_bytes(4, 'little') + (second ^ (1 << 15)).to_bytes(4, 'little')
        self.assertIsNone(v.jump_pair(0xb0ae, wrong_base))
        self.assertIsNone(v.jump_pair(0xb0ae, raw[:-1]))
        with self.assertRaises(ValueError):
            list(v.scan_jumps(b'', 1))

    def test_reset_pairs(self):
        for pc, expected in ((0x186aa, v.RAM), (0x186b2, 0x20010000),
                             (0x186ba, 0x1ab60), (0x186e2, 0x2000c958)):
            raw = v.RESET[pc - 0x186aa:pc - 0x186aa + 8]
            a, b = int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:], 'little')
            self.assertEqual(v.materialize(pc, a, b), expected)
            self.assertNotEqual(v.materialize(pc + 2, a, b), expected)
            with self.assertRaises(ValueError):
                v.materialize(pc, a, b ^ (1 << 15))


if __name__ == '__main__':
    unittest.main(verbosity=2)
