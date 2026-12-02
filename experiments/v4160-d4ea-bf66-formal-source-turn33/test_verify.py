import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('verify', Path(__file__).with_name('verify.py'))
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class SnapshotTests(unittest.TestCase):
    def test_decode_failure_and_bin_change_are_both_reported(self):
        source, binary = b'source', b'binary'
        pins = {'source': verify.digest(source), 'bin': verify.digest(binary)}
        reads = {verify.SOURCE: [source, source], verify.BIN: [binary, b'changed']}
        def read(path):
            return reads[path].pop(0)
        with patch.object(verify, 'PINS', pins), patch.object(Path, 'read_bytes', read), \
                patch.object(verify, 'source_guard'), \
                patch.object(verify, 'decode', side_effect=ValueError('secret path')):
            result = verify.run()
        self.assertFalse(result['checks_passed'])
        self.assertEqual(result['error']['type'], 'ValueError')
        self.assertFalse(result['inputs']['post']['bin']['ok'])
        self.assertFalse(result['inputs']['post']['bin']['unchanged'])
        self.assertTrue(result['inputs']['post']['source']['unchanged'])
        self.assertNotIn('witnesses', result)
        self.assertNotIn('secret path', str(result))

    def test_both_missing_are_independently_read_before_and_after(self):
        calls = []
        def missing(path):
            calls.append(path)
            raise FileNotFoundError(str(path))
        with patch.object(Path, 'read_bytes', missing):
            result = verify.run()
        self.assertEqual(calls, [verify.SOURCE, verify.BIN, verify.SOURCE, verify.BIN])
        for stage in ('pre', 'post'):
            for name in ('source', 'bin'):
                self.assertEqual(result['inputs'][stage][name]['error'], 'FileNotFoundError')
        self.assertFalse(result['checks_passed'])
        self.assertNotIn('witnesses', result)


if __name__ == '__main__':
    unittest.main()
