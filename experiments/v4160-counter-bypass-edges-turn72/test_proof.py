import sys
if not sys.flags.isolated:
    sys.stderr.write('Run with python -I -B test_proof.py\n')
    raise SystemExit(2)

import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().with_name('proof.py')
spec = importlib.util.spec_from_file_location('local_proof', SCRIPT)
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)


def reference_fields(raw, pc):
    bits = format(int.from_bytes(raw, 'little'), '032b')
    immediate = int(bits[0] + bits[24] + bits[1:7] + bits[20:24] + '0', 2)
    displacement = immediate if immediate < 4096 else immediate - 8192
    return {'opcode': int(bits[25:32], 2), 'funct3': int(bits[17:20], 2),
            'rs1': int(bits[12:17], 2), 'rs2': int(bits[7:12], 2),
            'immediate_bits': immediate, 'signed_displacement': displacement,
            'target': pc + displacement}


class ProofTests(unittest.TestCase):
    def test_fields_and_direct_mutations(self):
        data = proof.DEFAULT_BIN.read_bytes()
        for edge in proof.EDGES:
            pc = edge[0]
            raw = data[pc - proof.BASE:pc - proof.BASE + 4]
            original = proof.decode_branch(raw, pc)
            self.assertEqual(original, reference_fields(raw, pc))
            self.assertTrue(proof.check_edge(data, edge)['passed'])
            for bit in range(32):
                altered = bytearray(raw)
                altered[bit // 8] ^= 1 << (bit % 8)
                with self.subTest(pc=pc, bit=bit):
                    if bit < 7:
                        with self.assertRaisesRegex(ValueError, 'unsupported opcode'):
                            proof.decode_branch(altered, pc)
                    else:
                        decoded = proof.decode_branch(altered, pc)
                        self.assertEqual(decoded, reference_fields(altered, pc))
                        field = ('immediate_bits' if bit in (7, *range(8, 12), *range(25, 32))
                                 else 'funct3' if bit < 15 else 'rs1' if bit < 20 else 'rs2')
                        self.assertNotEqual(decoded[field], original[field])
        decoded = [proof.decode_branch(data[e[0] - proof.BASE:e[0] - proof.BASE + 4], e[0])
                   for e in proof.EDGES]
        for field in ('immediate_bits', 'rs2', 'funct3'):
            self.assertNotEqual(decoded[0][field], decoded[1][field])
        self.assertEqual([proof.check_edge(data, e)['condition'] for e in proof.EDGES],
                         ['equal', 'not_equal'])

    def test_real_cli_global_failure_and_success(self):
        data = bytearray(proof.DEFAULT_BIN.read_bytes())
        data[0] ^= 1  # Outside both instructions: local fields still pass.
        with tempfile.TemporaryDirectory() as directory:
            changed = Path(directory) / 'changed.bin'
            changed.write_bytes(data)
            for flags in (('-I', '-B'), ('-I', '-OB')):
                for path, expected in ((proof.DEFAULT_BIN, True), (changed, False),
                                       (Path(directory) / 'missing.bin', False)):
                    with self.subTest(flags=flags, path=path):
                        proc = subprocess.run([sys.executable, *flags, str(SCRIPT), '--bin', str(path)],
                                              capture_output=True, text=True, check=False)
                        report = json.loads(proc.stdout)
                        self.assertEqual(proc.returncode, 1)
                        self.assertEqual(proc.stderr, '')
                        self.assertEqual(proc.stdout, json.dumps(proof.run(path), indent=2) + '\n')
                        self.assertIs(report['passed'], False)
                        self.assertEqual(report['local_checks_passed'], expected)
                        self.assertEqual(set(report['snapshots']), {'pre', 'actual', 'post'})
                        if path == changed:
                            self.assertTrue(all(e['passed'] for e in report['edges']))
                            for snap in report['snapshots'].values():
                                self.assertEqual(len(snap['windows']), 2)
                                for window in snap['windows'].values():
                                    self.assertEqual(set(window), {'pre', 'actual', 'post'})
                        if not path.exists():
                            self.assertEqual(len(report['errors']), 3)


if __name__ == '__main__':
    unittest.main()
