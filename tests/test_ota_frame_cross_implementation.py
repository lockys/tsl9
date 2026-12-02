"""Offline Java/Python comparison; CANDIDATE is a freshly built local artifact, never flash."""
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / 'tsl9-morphe/tsl9-updater/app/src/main/java/dev/tsl9/morphe'
REFERENCE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
EXPECTED = '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89'

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

artifacts = load('artifacts_cross', 'scripts/ota_artifacts_offline.py')
contract = load('contract_cross', 'scripts/check-ota-byte-identical-offline.py')

def validate(stream, expected):
    # Independent fixed-profile oracle: strict boundaries, order and full bytes.
    if len(stream) != 75 * 1032 or len(expected) != 75 * 1024:
        raise ValueError('size')
    pages = []
    for i in range(75):
        frame = stream[i * 1032:(i + 1) * 1032]
        if (frame[:5] != b'\x55\x7f\x57\x04\x02' or
            int.from_bytes(frame[5:7], 'big') != i or
            sum(frame[2:-1]) % 256 != frame[-1]):
            raise ValueError('framing or page index')
        pages.append(frame[7:-1])
    if b''.join(pages) != expected:
        raise ValueError('content')

class CrossImplementation(unittest.TestCase):
    def test_java_frames_and_gates(self):
        candidate_path = os.environ.get('TSL9_FRESH_CANDIDATE')
        if not candidate_path:
            self.skipTest('set TSL9_FRESH_CANDIDATE to a freshly built C image')
        candidate = Path(candidate_path).read_bytes()
        self.assertEqual(hashlib.sha256(candidate).hexdigest(), EXPECTED)
        reference = REFERENCE.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            sources = [JAVA / (name + '.java') for name in ('Protocol', 'FirmwareImage', 'UiMessage', 'UiException')]
            subprocess.run(['javac', '-d', str(tmp), *map(str, sources), str(ROOT / 'tests/OtaFrameReference.java')], check=True)
            def java_frames(path):
                output = tmp / 'frames'
                subprocess.run(['java', '-cp', str(tmp), 'dev.tsl9.morphe.OtaFrameReference', str(path), str(output)], check=True)
                return output.read_bytes()
            official_wire = java_frames(REFERENCE)
            self.assertEqual(official_wire, b''.join(artifacts.generate(reference)))
            self.assertEqual(artifacts.reassemble(tuple(official_wire[i:i+1032] for i in range(0, len(official_wire), 1032)), reference), reference)
            wire = java_frames(candidate_path)
            validate(wire, candidate)
            # Same checksum, changed bytes: neither additive checksum protects content.
            changed = bytearray(wire)
            up = next(i for i in range(7, 1031) if changed[i] < 255)
            down = next(i for i in range(7, 1031) if i != up and changed[i] > 0)
            changed[up] += 1; changed[down] -= 1
            self.assertEqual(sum(changed[2:1031]) % 256, changed[1031])
            for bad in (bytes(changed), wire[1032:2064] + wire[:1032] + wire[2064:],
                        wire[:-1], wire + wire[:1032], wire[:5] + b'\x00\x60' + wire[7:]):
                with self.assertRaises(ValueError): validate(bad, candidate)
            # Candidate must not bypass the separate byte-identical input gate.
            boot = (ROOT / 'apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin').read_bytes()
            resident = (ROOT / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin').read_bytes()
            with self.assertRaisesRegex(ValueError, 'not byte-identical'):
                contract.check(boot, reference, candidate, resident)
            with self.assertRaises(ValueError): artifacts.generate(candidate)

if __name__ == '__main__': unittest.main()
