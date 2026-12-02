import importlib.util
import hashlib
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('ota_check', ROOT / 'scripts/check-ota-byte-identical-offline.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class OfflineContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.boot = (ROOT / 'apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin').read_bytes()
        cls.app = (ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
        cls.resident = (ROOT / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin').read_bytes()

    def test_positive(self):
        self.assertEqual(checker.check(self.boot, self.app, self.app, self.resident), 31872)

    def test_reject_each_mutated_or_truncated_input(self):
        original = [self.boot, self.app, self.app, self.resident]
        for i, data in enumerate(original):
            for bad in (data[:-1], data[:56] + bytes([data[56] ^ 1]) + data[57:]):
                inputs = original.copy(); inputs[i] = bad
                with self.subTest(input=i, length=len(bad)), self.assertRaises(ValueError):
                    checker.check(*inputs)

    def test_entry_rejects_link_register(self):
        entry = bytearray(self.app[:4])
        entry[0] |= 0x80  # JAL x1 has the same target but writes ra
        with self.assertRaises(ValueError):
            checker.jal_target(entry, 0x8000)

    def test_checksum_collision_rejected(self):
        altered = bytearray(self.app)
        i = next(i for i in range(len(altered) - 1) if altered[i] < 255 and altered[i + 1] > 0)
        altered[i] += 1
        altered[i + 1] -= 1
        self.assertEqual(sum(altered), sum(self.app))
        with self.assertRaises(ValueError):
            checker.check(self.boot, self.app, bytes(altered), self.resident)

    def test_saved_build_artifact_rejected(self):
        artifact = (ROOT / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin').read_bytes()
        self.assertEqual(hashlib.sha256(artifact).hexdigest(),
                         '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89')
        with self.assertRaises(ValueError):
            checker.check(self.boot, self.app, artifact, self.resident)

    def test_cli_real_files_and_missing_replacement(self):
        paths = [ROOT / 'apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin',
                 ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin',
                 ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin',
                 ROOT / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin']
        def run(values):
            args = [arg for name, path in zip(('boot', 'reference', 'replacement', 'resident'), values)
                    for arg in ('--' + name, str(path))]
            return subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/check-ota-byte-identical-offline.py'), *args],
                                  capture_output=True, text=True)
        self.assertEqual(run(paths).returncode, 0)
        paths[2] = ROOT / 'nonexistent-ota-replacement.bin'
        self.assertNotEqual(run(paths).returncode, 0)

    def test_missing_files_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = str(Path(directory) / 'missing')
            self.assertEqual(checker.main(sum(([f'--{n}', missing] for n in
                                              ('boot', 'reference', 'replacement', 'resident')), [])), 1)


if __name__ == '__main__':
    unittest.main()
