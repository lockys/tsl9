import sys
if not sys.flags.isolated:
    raise RuntimeError('tests require python -I -B')

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('verify', Path(__file__).with_name('verify.py'))
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class IndexedTests(unittest.TestCase):
    def test_01_fields(self):
        data = verify.BIN.read_bytes()
        verify.verify_bin(data)
        for pc, expected in verify.EXPECTED.items():
            with self.subTest(pc=hex(pc)):
                self.assertEqual(verify.decode(data, pc), expected)

    def test_02_instruction_mutations_without_hash(self):
        data = verify.BIN.read_bytes()
        for pc, expected in verify.EXPECTED.items():
            bits = {'jal': (2,7,12,21,31), 'bne': (2,7,12,15,20,25,31),
                    'c.bnez': (2,7,10,12,13), 'auipc': (2,7,12,31),
                    'addi': (2,7,12,15,20,31)}[expected[0]]
            for bit in bits:
                with self.subTest(pc=hex(pc), bit=bit):
                    changed = bytearray(data)
                    changed[pc-verify.BASE+bit//8] ^= 1 << (bit%8)
                    with self.assertRaises(ValueError):
                        verify.verify_bin(changed)

    def test_03_candidate_mutations_without_hash(self):
        raw = verify.CANDIDATE.read_bytes()
        verify.verify_c(raw)
        for old, new in [(b'returned_a0 != 0u', b'returned_a0 == 0u'),
                         (b's->phase = READY_90B0;', b's->phase = READY_FINAL;'),
                         (b'target == UINT32_C(0x92f2)', b'target == UINT32_C(0x92f4)'),
                         (b's->phase == WAIT_92F2', b's->phase == WAIT_90B0'),
                         (b'e->target = UINT32_C(0x90b0)', b'e->target = UINT32_C(0x90b2)')]:
            with self.subTest(old=old):
                self.assertIn(old, raw)
                with self.assertRaises(ValueError):
                    verify.verify_c(raw.replace(old, new, 1))

    def test_04_missing_inputs_all_attempted(self):
        paths = {'bin': Path('missing-bin-66'), 'candidate': Path('missing-candidate-66')}
        result = verify.run(paths, [])
        self.assertFalse(result['passed'])
        for phase in ('input_before', 'input_analyzed', 'input_after'):
            self.assertTrue(all('error' in result[phase][k] for k in paths))

    def test_05_post_read_failure(self):
        original = verify.snapshot
        count = [0]
        def snapshot(path):
            count[0] += 1
            if count[0] == 3:
                return {'error': 'post failure'}
            return original(path)
        with patch.object(verify, 'snapshot', side_effect=snapshot):
            result = verify.run(argv=[])
        self.assertTrue(result['checks']['fields_and_windows'])
        self.assertFalse(result['passed'])
        self.assertEqual(count[0], 4)

    def test_06_cli_real_normal_and_optimized(self):
        script = str(Path(verify.__file__).resolve())
        for flag in ([], ['-O']):
            for args, local_passed in (([], True), (['unexpected'], False)):
                with self.subTest(flag=flag, args=args):
                    proc = subprocess.run([sys.executable, '-I', '-B', *flag, script, *args], capture_output=True, text=True)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    result = json.loads(proc.stdout)
                    self.assertIs(result['passed'], False)
                    self.assertIs(result['local_checks_passed'], local_passed)

    def test_07_shadow_and_pythonpath(self):
        script = Path(verify.__file__).resolve()
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            marker = temp / 'executed'
            for name in ('json', 'hashlib'):
                (temp / (name + '.py')).write_text(
                    'open(%r, "w").write("executed")\n' % str(marker), encoding='utf-8')
            copy = temp / 'verify.py'
            copy.write_bytes(script.read_bytes())
            env = dict(os.environ, PYTHONPATH=str(temp))
            for flags in (['-B'], ['-I', '-B'], ['-I', '-B', '-O']):
                for target in (copy, script):
                    with self.subTest(flags=flags, target=target):
                        proc = subprocess.run([sys.executable, *flags, str(target), 'unexpected'],
                                              cwd=temp, env=env, capture_output=True, text=True)
                        self.assertEqual(proc.returncode, 1, proc.stderr)
                        self.assertFalse(json.loads(proc.stdout)['passed'])
                        self.assertFalse(marker.exists())
            # Importing without isolation must stop before importing shadow modules.
            code = 'import importlib.util; s=importlib.util.spec_from_file_location("v", %r); s.loader.exec_module(importlib.util.module_from_spec(s))' % str(copy)
            proc = subprocess.run([sys.executable, '-B', '-c', code], cwd=temp, env=env,
                                  capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn('requires python -I -B', proc.stderr)
            self.assertFalse(marker.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
