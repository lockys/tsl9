import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/extract_v131_sparse.py'
REF = Path('analysis/wch-resident-candidate-2026-10-21/carrier-dec2023')
HEX = Path('analysis/v131-startup-source/wchble_rom.hex')


class ExtractTests(unittest.TestCase):
    def test_cli_normal_and_optimized(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / HEX).parent.mkdir(parents=True)
            shutil.copyfile(ROOT / HEX, root / HEX)
            shutil.copytree(ROOT / REF, root / REF)
            ref = root / REF
            segment = next(ref.glob('*.bin'))
            for optimized in (False, True):
                flags = ['-O'] if optimized else []
                def run(name):
                    return subprocess.run([sys.executable, *flags, str(SCRIPT), '--root', str(root),
                                           '--output', str(root / name)], capture_output=True, text=True)
                result = run('valid' + str(optimized))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)['segments'], 17)
                extracted = root / ('valid' + str(optimized))
                for source in ref.glob('*.bin'):
                    self.assertEqual((extracted / source.name).read_bytes(), source.read_bytes())
                for i, path in enumerate((root / HEX, ref / 'source-map.json', segment, ref / 'intel_hex.py')):
                    original = path.read_bytes()
                    try:
                        path.write_bytes(original + b'corruption')
                        name = f'bad{optimized}-{i}'
                        result = run(name)
                        self.assertNotEqual(result.returncode, 0, (path, result.stdout))
                        self.assertFalse((root / name).exists())
                    finally:
                        path.write_bytes(original)
                self.assertNotEqual(run('valid' + str(optimized)).returncode, 0)


if __name__ == '__main__':
    unittest.main()
