import subprocess
from pathlib import Path
import unittest

import verify


SOURCE = Path('leaf.c').resolve()
LAYOUT = Path('layout.ld').resolve()
TYPE = (f'{SOURCE}:17:16: error: static assertion failed: b3ee type\n'
        '   17 | _Static_assert(__builtin_types_compatible_p(__typeof__(&witness_b3ee), volatile uint16_t *), "b3ee type");\n'
        '      |                ^~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~\n'
        '1 error generated.\n')
OVERLAP = ('ld.lld: error: section .b3ee file range overlaps with .b3f8\n'
           '>>> .b3ee range is [0x3EE, 0x3F9]\n>>> .b3f8 range is [0x3F8, 0x401]\n\n'
           'ld.lld: error: section .b3ee virtual address range overlaps with .b3f8\n'
           '>>> .b3ee range is [0xB3EE, 0xB3F9]\n>>> .b3f8 range is [0xB3F8, 0xB401]\n\n'
           'ld.lld: error: section .b3ee load address range overlaps with .b3f8\n'
           '>>> .b3ee range is [0xB3EE, 0xB3F9]\n>>> .b3f8 range is [0xB3F8, 0xB401]\n')


class RejectionTests(unittest.TestCase):
    def result(self, stderr, code=1):
        return subprocess.CompletedProcess([], code, '', stderr)

    def test_structured_rejections_do_not_swallow_other_errors(self):
        for error in (ValueError('unrelated'),
                      verify.VerificationError('byte-mismatch', 'b3f8', 'wrong leaf'),
                      verify.VerificationError('section-size', (0xb3ee, 12), 'wrong code')):
            def fail(error=error):
                raise error
            with self.assertRaises(type(error)):
                verify.reject('test', fail, 'byte-mismatch', 'b3ee')
        with self.assertRaises(ValueError):
            verify.reject('test', lambda: None, 'byte-mismatch', 'b3ee')

    def test_tool_diagnostics_are_specific(self):
        cases = [
            ('type', 'b3ee', 'clang: error: static assertion failed: b3f8 type'),
            ('type', 'b3ee', 'clang: error: static assertion failed: other'),
            ('undefined', 'b3ee', 'clang: error: undefined symbol: leaf_b3ee'),
            ('undefined', 'b3ee', 'ld.lld: error: disk full'),
            ('overlap', None, 'ld.lld: error: section .other file range overlaps with .b3f8'),
            ('overlap', None, 'ld.lld: error: section .b3ee file range overlaps with .b3f8\nld.lld: error: disk full'),
        ]
        for kind, expected, stderr in cases:
            with self.subTest(stderr=stderr), self.assertRaises(ValueError):
                verify.check_tool_failure(kind, self.result(stderr), expected, SOURCE if kind == 'type' else LAYOUT)
        with self.assertRaises(ValueError):
            verify.check_tool_failure('type', self.result('error: static assertion failed: b3ee type', 0), 'b3ee', SOURCE)

    def test_diagnostic_structure_mutations(self):
        for kind, expected, text, path in [('type', 'b3ee', TYPE, SOURCE), ('overlap', None, OVERLAP, LAYOUT)]:
            lines = text.splitlines()
            mutations = [lines[:1], lines[:-1], lines + [lines[-1]],
                         [lines[0], lines[2], lines[1]] + lines[3:]]
            if kind == 'type':
                mutations += [lines[:1] + lines[2:], lines[:2] + lines[3:],
                              [lines[0], lines[1].replace('17 |', '18 |')] + lines[2:]]
            else:
                mutations += [[line.replace('0x3F9', '0x3F7') for line in lines],
                              [line.replace('0x3F8, 0x401', '0x400, 0x409') for line in lines],
                              [line.replace('0xB3F9', '0xB3FA') for line in lines]]
            for mutation in mutations:
                with self.subTest(kind=kind, mutation=mutation), self.assertRaises(ValueError):
                    verify.check_tool_failure(kind, self.result('\n'.join(mutation) + '\n'), expected, path)

    def test_unknown_stderr_lines_fail_closed(self):
        valid = [
            ('type', 'b3ee', TYPE),
            ('undefined', 'b3ee', f'ld.lld: error: {LAYOUT}:3: symbol not found: leaf_b3ee\nld.lld: error: {LAYOUT}:4: symbol not found: leaf_b3f8\n'),
            ('overlap', None, OVERLAP),
        ]
        for kind, expected, stderr in valid:
            verify.check_tool_failure(kind, self.result(stderr), expected, SOURCE if kind == 'type' else LAYOUT)
            for extra in ('LLVM ERROR: out of memory', 'fatal: disk full',
                          'warning: unexpected', 'segmentation fault',
                          '>>> unrelated linker output'):
                with self.subTest(kind=kind, extra=extra), self.assertRaises(ValueError):
                    verify.check_tool_failure(kind, self.result(stderr + extra + '\n'), expected, SOURCE if kind == 'type' else LAYOUT)
            for code in (0, -11, 2, 134):
                with self.subTest(kind=kind, code=code), self.assertRaises(ValueError):
                    verify.check_tool_failure(kind, self.result(stderr, code), expected, SOURCE if kind == 'type' else LAYOUT)
            if kind in ('type', 'undefined'):
                path = SOURCE if kind == 'type' else LAYOUT
                mixed = stderr.replace(str(path), 'LLVM ERROR: out of memory ' + str(path))
                with self.subTest(kind=kind, mixed=mixed), self.assertRaises(ValueError):
                    verify.check_tool_failure(kind, self.result(mixed), expected, path)
        for kind in ('compile', 'link'):
            verify.check_tool_success(kind, self.result('', 0))
            with self.assertRaises(ValueError):
                verify.check_tool_success(kind, self.result('LLVM ERROR: out of memory\n', 0))
        verify.check_tool_success('link', self.result('ld.lld: warning: cannot find entry symbol _start; not setting start address\n', 0))


if __name__ == '__main__':
    unittest.main()
