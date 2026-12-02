import json
import subprocess
import sys
import unittest

import closure


class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = {'receipt': (closure.BASE / 'measurement.json').read_bytes(), 'source': closure.SOURCE.read_bytes(), 'formal': closure.FORMAL.read_bytes(), 'header': closure.HEADER.read_bytes(), 'c_dep': (closure.BASE / 'c/unit.d').read_bytes(), 'cpp_dep': (closure.BASE / 'cpp/unit.d').read_bytes()}

    def test_baseline(self):
        result = closure.analyze(self.snap)
        self.assertEqual(len(result['pins']), 6)
        self.assertTrue(all(x['match'] for x in result['pins'].values()))
        self.assertEqual(self.snap['source'], self.snap['formal'])
        self.assertEqual(result['analysis'], 'snapshot_matched')
        self.assertFalse(result['passed'])
        self.assertEqual(result['header_branch']['status'], 'unresolved')
        self.assertEqual(closure.analyze_semantics(self.snap)['analysis'], 'snapshot_matched')

    def test_mutations(self):
        cases = [
            ('source', b'#include <stdint.h>', b'#include <stddef.h>', 'source include layout differs'),
            ('header', b'# include_next <stdint.h>', b'# include_next <stddef.h>', 'header include_next layout differs'),
            ('header', b'__STDC_HOSTED__ && __has_include_next', b'__STDC_HOSTED__ || __has_include_next', 'header include_next guard differs'),
            ('source', b'#include <stdint.h>', b'#im\\\nport <stdint.h>', 'unsupported directive: import'),
            ('source', b'#include <stdint.h>', b'#include HEADER', 'macro or unsupported include operand'),
            ('source', b'#include <stdint.h>', b'#include_other <stdint.h>', 'unsupported directive: include_other'),
            ('receipt', b'-ffreestanding', b'-fhosted', 'c compile record differs'),
            ('receipt', b'-Oz', b'-O2', 'c compile record differs'),
            ('receipt', b'7ce5540d5fb6e8da', b'8ce5540d5fb6e8da', 'input record differs'),
        ]
        for mode in ('c', 'cpp'):
            dep = self.snap[mode + '_dep']
            header = b'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/lib/clang/18/include/stdint.h'
            self.assertIn(header, dep)
            cases.extend([(mode + '_dep', header, b'C:/unexpected.h', mode + ' depfile paths differ'),
                          (mode + '_dep', header, b'', mode + ' depfile paths differ')])
        for name, old, new, message in cases:
            with self.subTest(name=name, message=message, new=new):
                self.assertIn(old, self.snap[name])
                altered = dict(self.snap)
                altered[name] = altered[name].replace(old, new, 1)
                outer = closure.analyze(altered)
                self.assertFalse(outer['pins'][name]['match'])
                self.assertEqual(outer['analysis'], 'unavailable')
                result = closure.analyze_semantics(altered)
                self.assertIn(message, result['analysis'])
                self.assertTrue(result['analysis'].startswith('invalid:'))
                self.assertFalse(result['passed'])

    def test_cli_exit_even_optimized(self):
        for flags in ([], ['-O']):
            p = subprocess.run([sys.executable, *flags, '-B', str(closure.Path(closure.__file__))], capture_output=True, text=True, check=False)
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertFalse(json.loads(p.stdout)['passed'])


if __name__ == '__main__':
    unittest.main()
