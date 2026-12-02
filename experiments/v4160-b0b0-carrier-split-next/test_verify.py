"""Replay real compilation/link probes, including negative mutations; never run target."""
import hashlib, json, subprocess, sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHA = '8a3ba45b4fe49999bc22271840756bd1e905002e8d21e52431765eabc030c5a0'
NAME = 'tsl9_record_dispatch_provider_b0b0'

class Replay(unittest.TestCase):
    def test_complete_but_fail_closed(self):
        path = HERE/'verify.py'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), SHA)
        flags = ['-I', '-B', '-X', 'utf8'] + (['-O'] if sys.flags.optimize else [])
        p = subprocess.run([sys.executable, *flags, str(path)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=240, check=False)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), SHA)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(p.stderr, b'')
        marker = '\nINCOMPLETE_FAIL_CLOSED: bounded static witness; formal ABI and integration unproved\n'
        text = p.stdout.decode('utf8').replace('\r\n', '\n')
        self.assertTrue(text.endswith(marker))
        rows = json.loads(text[:-len(marker)])
        self.assertEqual([r['mode'] for r in rows], ['c', 'cpp'])
        for row in rows:
            self.assertEqual(row['owner_functions'], 68)
            self.assertEqual(row['removed_relocations'], [])
            self.assertEqual(row['input_addrsig_symbols']['leaf'], ['destination'])
            self.assertEqual(row['input_addrsig_symbols']['data'], ['tsl9_runtime_reset_initializer', 'tsl9_runtime_reset_ram', 'tsl9_runtime_reset_stack'])
            self.assertEqual([x for x in row['input_addrsig_symbols']['owner'] if x != NAME], row['input_addrsig_symbols']['split'])
            self.assertEqual(row['input_addrsig_symbols']['owner'].count(NAME), 1)
            self.assertEqual(len(row['undefined_combined']), 19)
            self.assertIn('destination', row['undefined_combined'])
            self.assertEqual([i for i,_ in row['pinned_caller_source_lines']['src/native/receive/action_dispatch.c']], [3141, 3155, 3169])
            self.assertEqual([i for i,_ in row['pinned_caller_source_lines']['src/native/receive/record_field_transitions.c']], [2848])
            for m in row['metadata'].values(): self.assertEqual(m['groups'], [])
            for label in ('selected', 'combined'):
                sigs = row['metadata'][label]['addrsig']
                self.assertEqual(len(sigs), 1)
                self.assertEqual(sigs[0][0], '.llvm_addrsig')
                self.assertTrue(bytes.fromhex(sigs[0][1]))
                self.assertEqual(sigs[0][2], 0)

if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Replay)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped or result.testsRun != 1:
        sys.exit(1)
