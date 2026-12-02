import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

D = runpy.run_path(str(Path(__file__).with_name('diagnose.py')))


class ProvenanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = D['report']()

    def test_six_multiset_rows_and_ambiguity(self):
        for mode in ('c', 'cpp'):
            rows = self.data['modes'][mode]['six_delta_rows']
            self.assertEqual([(r['direction'], r['occurrences'][0]['name'], r['count'], len(r['occurrences'])) for r in rows],
                             [('removed', '$d.45', 1, 2), ('removed', '$d.46', 1, 2),
                              ('added', '$d.1', 1, 22), ('added', '$d.2', 1, 25),
                              ('added', '$d.44', 1, 1), ('added', '$d.45', 1, 1)])
            expected_keys = [
                ('$d.45', 'SECTION:.comment', 0, 0, 0, 0),
                ('$d.46', 'SPECIAL:ABS', 0, 0, 0, 0),
                ('$d.1', 'SECTION:.comment', 0, 0, 0, 0),
                ('$d.2', 'SPECIAL:ABS', 0, 0, 0, 0),
                ('$d.44', 'SECTION:.comment', 0, 0, 0, 0),
                ('$d.45', 'SPECIAL:ABS', 0, 0, 0, 0),
            ]
            for row, expected in zip(rows, expected_keys):
                self.assertTrue(all(D['key'](occurrence) == expected for occurrence in row['occurrences']))
            self.assertTrue(all(r['constituent_object'] is None for r in rows))

    def test_constituent_and_aggregate_sections(self):
        for mode in ('c', 'cpp'):
            data = self.data['modes'][mode]
            for unit, names in [('state-leaf-a968-pic', ('$d.1', '$d.2')), ('state-leaf-reads', ('$d.44', '$d.45'))]:
                obj = next(o for o in data['saved_constituents'] if '/' + unit + '/' in o['object'])
                rows = obj['mappings'][-2:]
                self.assertEqual([r['name'] for r in rows], list(names))
                self.assertEqual([r['section'] for r in rows], ['SECTION:.comment', 'SECTION:.riscv.attributes'])
                for aggregate in data['objects'][1:]:
                    matching = [r for r in aggregate['mapping_order'] if r['preceding_file'] == rows[0]['preceding_file'] and r['name'] in names]
                    self.assertEqual([r['section'] for r in matching], ['SECTION:.comment', 'SPECIAL:ABS'])

    def test_changed_parser_rejected_before_exec(self):
        path = D['PARSER']
        original = Path.read_bytes
        with patch.object(Path, 'read_bytes', lambda p: original(p) + b'changed' if p == path else original(p)), patch('builtins.exec') as execute:
            with self.assertRaisesRegex(ValueError, 'parser pin mismatch'):
                D['load_parser']()
            execute.assert_not_called()

    def test_aggregate_hash_pin_mismatches(self):
        # Exercise each aggregate independently using only temporary objects and a fake parser.
        for mode in ('c', 'cpp'):
            for changed_side in ('baseline', 'candidate'):
                with self.subTest(mode=mode, changed_side=changed_side), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, run = root / 'base', root / 'run'
                    base.mkdir()
                    run.mkdir()
                    expected = {}
                    for m in ('c', 'cpp'):
                        name = 'NOT-FLASHABLE-candidate-aliases-' + m + '.o'
                        baseline, candidate = b'baseline-' + m.encode(), b'candidate-' + m.encode()
                        expected[m] = (D['digest'](baseline), D['digest'](candidate))
                        (base / name).write_bytes(baseline + (b'changed' if m == mode and changed_side == 'baseline' else b''))
                        (run / name).write_bytes(candidate + (b'changed' if m == mode and changed_side == 'candidate' else b''))
                        (run / ('NOT-FLASHABLE-unplaced-' + m + '.o')).write_bytes(b'unplaced')

                    class FakeELF:
                        def __init__(self, path):
                            self.raw = path.read_bytes()
                            self.symbols = []

                    # Avoid processing an earlier mode when targeting cpp.
                    if mode == 'cpp':
                        (run / 'c').mkdir()
                        (run / 'NOT-FLASHABLE-tx-composite-c.o').write_bytes(b'composite')
                    globals_ = D['report'].__globals__
                    with patch.dict(globals_, BASE=base, RUN=run, ROOT=root, EXPECTED=expected, load_parser=lambda: FakeELF):
                        with self.assertRaisesRegex(ValueError, '^aggregate hash mismatch: ' + mode + '$'):
                            D['report']()

    def test_invalid_section_not_abs(self):
        class E:
            sections = [None]
        with self.assertRaises(ValueError):
            D['section'](E(), {'index': 0xffff})
        self.assertEqual(D['section'](E(), {'index': 0xfff1}), 'SPECIAL:ABS')


if __name__ == '__main__':
    unittest.main()
