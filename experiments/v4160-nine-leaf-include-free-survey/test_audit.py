import contextlib
import io
import json
import unittest
from unittest import mock
import audit


class SurveyTest(unittest.TestCase):
    def test_real_source_mutations_are_scoped(self):
        base = audit.ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree'
        paths = ['src/reference/v4100/general_ble.c', 'src/native/tx_candidate/entry.c']
        tree = {p: (base / p).read_bytes() for p in paths}
        mapping = {'target': paths[0], 'control': paths[1]}
        baseline = audit.survey(tree, mapping)
        for suffix in (b'\n"unterminated\n#include "extra.h"\n"\n',
                       b"\n'unterminated\n#include <extra.h>\n'\n",
                       b'\n"escaped\\"\n#include <extra.h>\n',
                       b'\n/* unterminated\n#include "extra.h"\n'):
            with self.subTest(suffix=suffix):
                mutated = dict(tree)
                mutated[paths[0]] += suffix
                rows = audit.survey(mutated, mapping)
                target = next(r for r in rows if r['name'] == 'target')
                self.assertIn('unknown', target['other_directives'])
                self.assertFalse(target['lexically_include_free'])
                self.assertFalse(target['independent'])
                self.assertEqual(next(r for r in rows if r['name'] == 'control'),
                                 next(r for r in baseline if r['name'] == 'control'))

    def test_block_comment_boundaries(self):
        for raw in (b'/*', b'code /* open\n#include "x"\n', b'/\\\n* open'):
            with self.subTest(raw=raw):
                self.assertIn(('unknown', 'unterminated comment'), audit.directives(raw))
                row = audit.survey({'unit.c': raw}, {'unit': 'unit.c'})[0]
                self.assertFalse(row['lexically_include_free'])
        for raw in (b'const char *s = "/*";\n', b"char c = '/'; // /*\n",
                    b'/* closed */\n', b'/* one */ /* two */\n'):
            with self.subTest(raw=raw):
                self.assertEqual(audit.directives(raw), [])
                self.assertTrue(audit.survey({'unit.c': raw}, {'unit': 'unit.c'})[0]['lexically_include_free'])

    def test_unknown_syntax(self):
        self.assertEqual(audit.directives(b'/* #include "x" */\n// #include <x>\n'), [])
        for raw in (b'??=include <x>\n', b'#include HEADER\n', b'#include "unterminated\n',
                    b'# "include"\n', b'#define HEADER "x"\n', b'%: 123\n',
                    b'#ifdef MACRO\n', b'#if "string"\n'):
            with self.subTest(raw=raw):
                self.assertIn('unknown', [op for op, _ in audit.directives(raw)])
        self.assertIn(('include', '"extra.h"'),
                      audit.directives(b'"bad\n#include "extra.h"\n"\n'))
        self.assertEqual(audit.directives(b'#inc\\\nlude "extra.h"\n'),
                         [('include', '"extra.h"')])

    def test_import_closure_blocks_helper_execution(self):
        with mock.patch.object(audit, 'exec', create=True) as execute, \
             mock.patch.object(audit.HELPER.__class__, 'read_bytes', side_effect=AssertionError('helper read')):
            with self.assertRaisesRegex(ValueError, 'import closure unresolved'):
                audit.snapshot()
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(audit.main(), 1)
            result = json.loads(output.getvalue())
            self.assertFalse(result['passed'])
            self.assertIn('import closure unresolved', result['reason'])
            execute.assert_not_called()

if __name__ == '__main__':
    unittest.main()
