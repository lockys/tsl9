import unittest
from pathlib import Path
from probe import check_diagnostic


HEADER = 'ld.lld: error: undefined hidden symbol: tsl9_witness_10402\n'
REFERENCE = ('>>> referenced by leaf.c\n'
             '>>>               <OBJECT>:(tsl9_state_leaf_entry_10402)\n')
# Fixed policy: this tool emits exactly two references, not one or three.
EXPECTED = HEADER + REFERENCE + REFERENCE


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.obj = Path.cwd().resolve() / 'c11.o'
        self.text = EXPECTED.replace('<OBJECT>', str(self.obj))

    def test_exact(self):
        self.assertEqual(EXPECTED, check_diagnostic(1, '', self.text, self.obj))

    def test_reject_mutations(self):
        cases = [
            ('symbol', 1, '', self.text.replace('tsl9_witness_10402', 'wrong_symbol'),
             EXPECTED.replace('tsl9_witness_10402', 'wrong_symbol')),
            ('witness', 1, '', self.text.replace('undefined hidden symbol', 'undefined symbol'),
             EXPECTED.replace('undefined hidden symbol', 'undefined symbol')),
            ('object', 1, '', self.text.replace(str(self.obj), str(self.obj) + '.other'),
             EXPECTED.replace('<OBJECT>', '<OBJECT>.other')),
            ('source', 1, '', self.text.replace('leaf.c', 'other.c'),
             EXPECTED.replace('leaf.c', 'other.c')),
            ('section', 1, '', self.text.replace(':(tsl9_state_leaf_entry_10402)', ':(.text.other)'),
             EXPECTED.replace(':(tsl9_state_leaf_entry_10402)', ':(.text.other)')),
            ('caller', 1, '', self.text.replace('tsl9_state_leaf_entry_10402', 'other_caller'),
             EXPECTED.replace('tsl9_state_leaf_entry_10402', 'other_caller')),
            ('missing references', 1, '', HEADER, HEADER),
            ('one reference', 1, '', (HEADER + REFERENCE).replace('<OBJECT>', str(self.obj)), HEADER + REFERENCE),
            ('extra reference', 1, '', (EXPECTED + REFERENCE).replace('<OBJECT>', str(self.obj)), EXPECTED + REFERENCE),
            ('duplicate diagnostic', 1, '', self.text * 2, EXPECTED * 2),
            ('warning', 1, '', self.text + 'ld.lld: warning: extra warning\n', EXPECTED + 'ld.lld: warning: extra warning\n'),
            ('error', 1, '', self.text + 'ld.lld: error: another error\n', EXPECTED + 'ld.lld: error: another error\n'),
            ('returncode', 0, '', self.text, EXPECTED),
            ('stdout', 1, 'unexpected', self.text, EXPECTED),
            ('extra output', 1, '', self.text + 'unexpected\n', EXPECTED + 'unexpected\n'),
        ]
        for name, code, out, err, normalized in cases:
            with self.subTest(name=name):
                with self.assertRaises(ValueError) as raised:
                    check_diagnostic(code, out, err, self.obj)
                self.assertEqual(
                    f'unexpected diagnostic: exit={code}, stdout={out!r}, stderr={normalized!r}',
                    str(raised.exception))

    def test_relative_object(self):
        with self.assertRaises(ValueError) as raised:
            check_diagnostic(1, '', self.text, Path('c11.o'))
        self.assertEqual('object path not absolute', str(raised.exception))


if __name__ == '__main__':
    unittest.main()
