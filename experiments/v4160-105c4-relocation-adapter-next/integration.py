"""Explicit pinned integration; intentionally not discovered by synthetic unittest."""
import contextlib
import io
import json
import unittest
import adapter


class PinnedIntegration(unittest.TestCase):
    def test_pins_and_sanitized_report(self):
        # Direct checks make missing/changed inputs a test failure, never a skip.
        adapter.read_pinned(adapter.HELPER, adapter.HELPER_HASH)
        for name, digest in adapter.PINS.items():
            adapter.read_pinned(adapter.SNAPSHOTS / name, digest)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = adapter.main()
        self.assertEqual('', err.getvalue())
        report = json.loads(out.getvalue())
        expected = {name: {'relocations': 115, 'projected': 115, 'unsupported': {}}
                    for name in adapter.PINS}
        expected.update({p: {'status': 'MATCH', 'differences': {'original_only': 0, 'split_only': 0}}
                         for p in ('c', 'cpp')})
        self.assertEqual(expected, report)
        self.assertEqual(0, code)
        # Exact serialization also excludes extra output or leaked object data.
        self.assertEqual(json.dumps(expected, indent=2, sort_keys=True) + '\n', out.getvalue())


if __name__ == '__main__':
    unittest.main()
