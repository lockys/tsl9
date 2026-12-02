import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('verified_bytes', ROOT / 'scripts/ota_verified_bytes_offline.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class VerifiedBytesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        sources = [ROOT / 'apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin',
                   ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin',
                   ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin',
                   ROOT / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin']
        self.paths = [Path(self.temp.name) / str(i) for i in range(4)]
        for source, path in zip(sources, self.paths):
            path.write_bytes(source.read_bytes())
        self.original = self.paths[2].read_bytes()

    def test_handoff_survives_path_changes_after_verification(self):
        for action in ('replace', 'delete', 'mutate'):
            with self.subTest(action=action):
                self.paths[2].write_bytes(self.original)
                # Change the file immediately after the actual validation and before
                # the API returns: a path-based handoff would now be unsafe.
                check = api._contract.check
                def check_then_change(*snapshots):
                    result = check(*snapshots)
                    if action == 'replace':
                        other = Path(self.temp.name) / 'other'
                        other.write_bytes(b'wrong')
                        other.replace(self.paths[2])
                    elif action == 'delete':
                        self.paths[2].unlink()
                    else:
                        with self.paths[2].open('r+b') as f:
                            f.write(b'wrong')
                    return result
                with patch.object(api._contract, 'check', side_effect=check_then_change):
                    result = api.verify_and_read(*self.paths)
                self.assertIs(type(result), bytes)
                self.assertEqual(result, self.original)

    def test_invalid_or_missing_inputs_never_return_bytes(self):
        for i in range(4):
            original = self.paths[i].read_bytes()
            for invalid in (original[:-1], bytes([original[0] ^ 1]) + original[1:], None):
                with self.subTest(input=i, missing=invalid is None, size=None if invalid is None else len(invalid)):
                    if invalid is None:
                        self.paths[i].unlink()
                    else:
                        self.paths[i].write_bytes(invalid)
                    with self.assertRaises((ValueError, OSError)):
                        api.verify_and_read(*self.paths)
                    self.paths[i].write_bytes(original)


if __name__ == '__main__':
    unittest.main()
