import hashlib
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LocalContractTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        shutil.copytree(ROOT / 'src', self.root / 'src')
        (self.root / 'scripts').mkdir()
        snapshot = json.loads((ROOT / 'scripts/local-candidate-input-snapshot.json').read_text(encoding='utf-8'))
        paths = set(snapshot['tools_and_configuration']) | {
            'scripts/check-local-candidate-contract.py', 'scripts/local-candidate-input-snapshot.json'}
        for name in paths:
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, dest)

    def run_check(self):
        return subprocess.run([sys.executable, '-B', str(self.root / 'scripts/check-local-candidate-contract.py')],
                              capture_output=True, text=True)

    def test_current_inputs(self):
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data['source_files'], 173)
        self.assertEqual(data['opaque_payload_bytes'], 3128)
        self.assertFalse(data['firmware_ready_proved'])
        self.assertFalse(data['historical_replay'])

    def test_fragment_inventory_matches_compiler_references(self):
        snapshot = json.loads((ROOT / 'scripts/local-candidate-input-snapshot.json').read_text(encoding='utf-8'))
        text = (ROOT / 'scripts/source-ota-epilogue.py').read_text(encoding='utf-8')
        references = set(re.findall(r'src/native/receive/[\w]+\.inc', text))
        self.assertEqual(references, set(snapshot['fragments']))
        self.assertEqual(len(references), 85)

    def test_all_snapshot_inputs_reject_tampering_and_missing(self):
        snapshot = json.loads((self.root / 'scripts/local-candidate-input-snapshot.json').read_text(encoding='utf-8'))
        for group in ('fragments', 'tools_and_configuration'):
            for name in snapshot[group]:
                with self.subTest(path=name):
                    path = self.root / name
                    original = path.read_bytes()
                    try:
                        path.write_bytes(original + b'\n')
                        result = self.run_check()
                        self.assertNotEqual(result.returncode, 0, name)
                        self.assertIn(name, result.stderr)
                        path.unlink()
                        result = self.run_check()
                        self.assertNotEqual(result.returncode, 0, name)
                        self.assertIn(path.name, result.stderr)
                    finally:
                        path.write_bytes(original)

    def test_snapshot_tampering_rejected(self):
        path = self.root / 'scripts/local-candidate-input-snapshot.json'
        path.write_bytes(path.read_bytes() + b' ')
        result = self.run_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Local input snapshot changed', result.stderr)

    def test_changed_source_rejected(self):
        manifest = json.loads((self.root / 'src/source-build-manifest.json').read_text(encoding='utf-8'))
        path = self.root / manifest['files'][0]['destination']
        path.write_bytes(path.read_bytes() + b'\n')
        result = self.run_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Source hash changed', result.stderr)

    def test_changed_payload_rejected(self):
        path = self.root / 'src/native/tx_candidate/full-image-payload.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        old = data['ranges'][0]['hex']
        data['ranges'][0]['hex'] = f'{int(old[:2], 16) ^ 1:02x}' + old[2:]
        path.write_text(json.dumps(data), encoding='utf-8')
        result = self.run_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Payload length or digest mismatch', result.stderr)

    def test_payload_with_recomputed_inner_hash_rejected(self):
        path = self.root / 'src/native/tx_candidate/full-image-payload.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        item = data['ranges'][0]
        raw = bytearray.fromhex(item['hex'])
        raw[0] ^= 1
        item['hex'] = raw.hex()
        item['sha256'] = hashlib.sha256(raw).hexdigest()
        path.write_text(json.dumps(data), encoding='utf-8')
        result = self.run_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Pinned payload file changed', result.stderr)

    def test_manifest_drift_rejected(self):
        path = self.root / 'src/source-build-manifest.json'
        path.write_bytes(path.read_bytes() + b' ')
        result = self.run_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Pinned source build manifest changed', result.stderr)


if __name__ == '__main__':
    unittest.main()
