#!/usr/bin/env python3
import tempfile
import unittest
from pathlib import Path
import baseline


class BaselineTests(unittest.TestCase):
    def test_baseline_and_ordinary_tampering(self):
        with tempfile.TemporaryDirectory(prefix='a968-stage-') as tmp:
            tmp = Path(tmp)
            tree = tmp / 'tree'
            g = baseline.stage(tree)
            baseline.verify(tree, tmp / 'baseline.json')
            source, _, _ = g.load_inputs()
            record = next(x for x in source['files'] if x['destination'] != 'src/native/receive/state_leaf_reads.c')
            for key in ('origin', 'destination'):
                path = tree / record[key]
                raw = path.read_bytes()
                try:
                    path.write_bytes(raw + b'\n/* tampered */\n')
                    out = tmp / (key + '.json')
                    with self.assertRaisesRegex(ValueError, 'Source hash: ' + record['destination'].replace('.', r'\.')):
                        baseline.verify(tree, out)
                    self.assertFalse(out.exists())
                finally:
                    path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, 'candidate generator not implemented; fail closed'):
                baseline.candidate()

    def test_duplicate_json_rejected(self):
        g = baseline.load_guard()
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key: x'):
            g.parse(b'{"x":1,"x":2}', 'test')


if __name__ == '__main__':
    unittest.main()
