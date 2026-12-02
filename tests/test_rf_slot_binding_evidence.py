"""Cross-check pinned offline sources, not an installed-provider assertion."""
import hashlib
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


start = load('start_slot', 'scripts/verify-tx-tail-40058.py')
stop = load('stop_slot', 'scripts/verify-rf-tx-slot-4005c.py')
gate = load('version_gate', 'analysis/resident-version-gate-static/verify.py')


class BindingEvidenceTests(unittest.TestCase):
    def test_existing_pinned_callsite_checks(self):
        app, sdk = stop.APP.read_bytes(), stop.SDK.read_bytes()
        stop.verify(app, sdk)
        start.verify(app, sdk, start.HEADER.read_bytes())
        gate.check_app(app)

    def test_two_candidate_profiles_and_gate(self):
        for name, path, digest, ptr, marker in gate.CANDIDATES:
            with self.subTest(name=name):
                data = (ROOT / path).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
                self.assertEqual(gate.check_candidate(data, ptr, marker), name == 'v131')
                expected = (0x43728, 0x439a8) if name == 'v131' else (0x437b4, 0x43a34)
                self.assertEqual(tuple(int.from_bytes(data[i:i+4], 'little') for i in (0x58, 0x5c)), expected)
                for offset in (0x34, 0x3c, ptr - 0x40000 + 20):
                    changed = bytearray(data)
                    changed[offset] ^= 1
                    with self.assertRaises(ValueError):
                        gate.check_candidate(changed, ptr, marker)

    def test_candidate_slots_are_not_app_runtime_evidence(self):
        sdk = stop.SDK.read_bytes()
        for offset, expected in stop.SDK_WINDOWS[:1]:
            for i in range(len(expected)):
                changed = bytearray(sdk)
                changed[offset + i] ^= 1
                with self.assertRaises(ValueError):
                    stop.check_windows(stop.APP.read_bytes(), changed)
        changed = bytearray(start.SDK.read_bytes())
        changed[0x58] ^= 1
        with self.assertRaises(ValueError):
            start.check_windows(start.APP.read_bytes(), changed, start.HEADER.read_bytes())


if __name__ == '__main__':
    unittest.main()
