import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('proof', Path(__file__).with_name('audit.py'))
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)


class Tests(unittest.TestCase):
    def test_real_snapshot_and_no_process(self):
        with mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('process launched')):
            result = proof.report()
        self.assertNotIn('error', result)
        self.assertIs(result['passed'], False)
        self.assertIs(result['dependency_closure'], False)
        self.assertIs(result['compiler_invoked'], False)
        self.assertEqual(result['snapshot_subset']['host_test_macro_direct_options'],
                         {'c': 'unspecified', 'cpp': 'unspecified'})
        self.assertIn('both branches possible', result['branch'])

    def test_bad_pilot_pin_fails_closed(self):
        with mock.patch.object(proof, 'PIN', '0' * 64), mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('process launched')):
            result = proof.report()
        self.assertEqual(result['error'], 'pilot pin mismatch')
        self.assertIs(result['passed'], False)

    def test_literal_observation_tracks_alternatives_and_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resource, sysroot = root / 'resource', root / 'sysroot'
            resource.mkdir(); sysroot.mkdir()
            (resource / 'stdint.h').write_bytes(b'#if UNKNOWN\n#include_next <stdint.h>\n#endif\n#include UNKNOWN\n')
            (sysroot / 'stdint.h').write_bytes(b'#include <nested.h>\n#include <missing.h>\n')
            (sysroot / 'nested.h').write_bytes(b'/* bytes */\n')
            graph = proof.observe(resource, sysroot)
            self.assertEqual(len(graph['files']), 3)
            self.assertEqual(graph['files'][str((sysroot / 'nested.h').resolve())]['sha256'], proof.digest(b'/* bytes */\n'))
            missing = [e for e in graph['literal_edges'] if e['operand'] == '<missing.h>'][0]
            self.assertEqual(missing['candidates'], [])
            self.assertEqual([e for e in graph['literal_edges'] if e['operand'] == 'UNKNOWN'][0]['candidates'], [])
            with self.assertRaisesRegex(ValueError, 'limit'):
                proof.observe(resource, sysroot, limit=1)

    def test_spliced_literal_observation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resource, sysroot = root / 'resource', root / 'sysroot'
            resource.mkdir(); sysroot.mkdir()
            (resource / 'stdint.h').write_bytes(
                b'#include \\\n<nested.h>\n#include \\\r\n<crlf.h>\n'
                b'#include \n<not-continuation.h>\n/*\n#include <comment.h>\n*/\n')
            for name in ('nested.h', 'crlf.h', 'not-continuation.h', 'comment.h'):
                (resource / name).write_bytes(b'')
            graph = proof.observe(resource, sysroot)
            operands = [edge['operand'] for edge in graph['literal_edges']]
            self.assertIn('<nested.h>', operands)
            self.assertIn('<crlf.h>', operands)
            self.assertNotIn('<not-continuation.h>', operands)
            self.assertIn(str((resource / 'nested.h').resolve()), graph['files'])
            self.assertIn(str((resource / 'crlf.h').resolve()), graph['files'])
            # Regex scanning does not remove comments and can report false positives.
            self.assertIn('<comment.h>', operands)

    def test_missing_resource_fails_not_closed(self):
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(
                subprocess, 'Popen', side_effect=AssertionError('process launched')):
            result = proof.report(_resource=Path(temp) / 'missing')
        self.assertNotIn('error', result)
        self.assertIn('resource_error', result['observation_not_historical'])
        self.assertIs(result['passed'], False)
        self.assertIs(result['dependency_closure'], False)
        self.assertIs(result['compiler_invoked'], False)


if __name__ == '__main__':
    unittest.main()
