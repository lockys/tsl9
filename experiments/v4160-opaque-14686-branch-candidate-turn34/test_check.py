import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import check as subject


class StaticChecks(unittest.TestCase):
    def test_01_real_inputs(self):
        result = subject.check()
        self.assertTrue(result['bounded_passed'], result)
        self.assertFalse(result['passed'])
        self.assertEqual(tuple(result['instructions']), subject.EXPECTED)

    def test_02_each_instruction_mutation_rejected_by_decoder_check(self):
        original = subject.BIN.read_bytes()
        for instruction in subject.EXPECTED:
            with self.subTest(pc=hex(instruction[0])):
                altered = bytearray(original)
                altered[instruction[0] - 0x8000] ^= 4
                with self.assertRaises(ValueError):
                    subject.verify_instructions(altered)

    def test_03_actual_modified_files_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            binary, source = Path(directory) / 'bin', Path(directory) / 'source'
            original_bin, original_source = subject.BIN.read_bytes(), subject.SOURCE.read_bytes()
            for which in ('bin', 'source'):
                with self.subTest(which=which):
                    b, s = bytearray(original_bin), bytearray(original_source)
                    (b if which == 'bin' else s)[0] ^= 1
                    binary.write_bytes(b)
                    source.write_bytes(s)
                    result = subject.check(binary, source)
                    self.assertFalse(result['bounded_passed'])
                    self.assertFalse(result['passed'])
                    self.assertNotIn('instructions', result)

    def test_04_post_read_failure_suppresses_result(self):
        with patch.object(subject, 'hashes', return_value=('changed', *subject.PINS[1:])):
            result = subject.check()
        self.assertFalse(result['bounded_passed'])
        self.assertNotIn('instructions', result)
        self.assertEqual(result['error'], 'post-pin mismatch')

    def test_05_candidate_guard_mutations(self):
        original = subject.CANDIDATE.read_bytes()
        mutations = {
            'removed': original.replace(subject.GUARD, b'', 1),
            'condition': original.replace(b'CHAR_BIT != 8', b'CHAR_BIT == 8', 1),
            'error': original.replace(b'#error ', b'//error ', 1),
            'include': original.replace(b'#include <limits.h>', b'//include <limits.h>', 1),
            'commented': b'/*\n' + subject.GUARD + b'*/\n' + original[len(subject.GUARD):],
            'disabled': b'#if 0\n' + subject.GUARD + b'#endif\n' + original[len(subject.GUARD):],
        }
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory) / 'candidate.c'
            for name, data in mutations.items():
                with self.subTest(mutation=name):
                    self.assertNotEqual(data, original)
                    candidate.write_bytes(data)
                    result = subject.check(candidate_path=candidate)
                    self.assertFalse(result['bounded_passed'])
                    self.assertNotIn('instructions', result)
                    # Bypass only the pin to exercise the independent lexical check.
                    pins = (*subject.PINS[:2], hashlib.sha256(data).hexdigest())
                    with patch.object(subject, 'PINS', pins):
                        result = subject.check(candidate_path=candidate)
                    self.assertFalse(result['bounded_passed'])
                    self.assertFalse(result['passed'])
                    self.assertNotIn('instructions', result)
                    self.assertEqual(result['error'], 'candidate CHAR_BIT guard mismatch')

    def test_06_cli_both_modes(self):
        for options in ([], ['-O']):
            with self.subTest(options=options):
                run = subprocess.run([sys.executable, *options, str(Path(subject.__file__))], capture_output=True, text=True)
                self.assertEqual(run.returncode, 1)
                output = json.loads(run.stdout)
                self.assertTrue(output['bounded_passed'])
                self.assertFalse(output['passed'])


if __name__ == '__main__':
    unittest.main()
