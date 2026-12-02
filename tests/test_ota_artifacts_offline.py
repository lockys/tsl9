"""Offline artifact generation only; no device is contacted or authorized."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

api = load('artifacts', 'scripts/ota_artifacts_offline.py')
verified = load('verified', 'scripts/ota_verified_bytes_offline.py')
profile = load('profile', 'tests/test_ota_full_image_contract.py')


class OfflineArtifactsTests(unittest.TestCase):
    def test_snapshot_frames_and_rejections(self):
        sources = [ROOT / 'apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin',
                   profile.OFFICIAL, profile.OFFICIAL,
                   ROOT / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin']
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / str(i) for i in range(4)]
            for source, path in zip(sources, paths):
                path.write_bytes(source.read_bytes())
            snapshot = verified.verify_and_read(*paths)
            frames = api.generate(snapshot)
            replacement = Path(tmp) / 'replacement'
            replacement.write_bytes(b'changed')
            replacement.replace(paths[2])
            self.assertEqual(api.generate(snapshot), frames)
            self.assertEqual(api.reassemble(frames, snapshot), snapshot)
            self.assertEqual(len(frames), 75)
            self.assertEqual(frames, tuple(profile.frame(87, p) for p in profile.pages(snapshot)))
            changed = bytearray(frames[0]); changed[7] ^= 1
            # Preserve frame checksum to ensure exact-content validation matters.
            changed[-1] = sum(changed[2:-1]) & 255
            for bad in (frames[:-1], frames + frames[:1], (frames[0][:-1],) + frames[1:],
                        (frames[1], frames[0]) + frames[2:], (bytes(changed),) + frames[1:]):
                with self.assertRaises(ValueError):
                    api.reassemble(bad, snapshot)
            for bad in (snapshot[:-1], bytes([snapshot[0] ^ 1]) + snapshot[1:], bytearray(snapshot)):
                with self.assertRaises(ValueError):
                    api.generate(bad)
            with self.assertRaises(ValueError):
                verified.verify_and_read(*paths)


if __name__ == '__main__':
    unittest.main()
