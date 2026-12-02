#!/usr/bin/env python3
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPT = Path(__file__).with_name('dispatcher_caller_probe.py')
TOOLS = Path(os.environ.get('TSL9_TOOL_DIR',
    'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'))


class DispatcherCallerProbe(unittest.TestCase):
    def test_real_c_and_cpp(self):
        proc = subprocess.run([sys.executable, '-B', str(SCRIPT), '--tool-dir', str(TOOLS)],
                              capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertTrue(report['passed'])
        self.assertFalse(report['flashable'])
        self.assertIn('other dispatcher paths not proven', report['scope'])
        self.assertEqual([r['mode'] for r in report['results']], ['c', 'cpp'])
        for result in report['results']:
            self.assertTrue(result['alias_section_backed'])
            self.assertTrue(result['zero_pt_load'])
            self.assertEqual(result['jal_pc'], '0x8a48')
            self.assertEqual(result['target'], '0x14056')
            self.assertEqual(len(bytes.fromhex(result['caller_bytes'])), 0x16)
            self.assertEqual(len(bytes.fromhex(result['entry_bytes'])), 66)

    def test_negative_selection(self):
        probe = runpy.run_path(str(SCRIPT))
        verify = probe['verify']
        env = verify.__globals__
        original_command = env['command']
        support = runpy.run_path(str(env['ROOT'] / 'scripts/source-build-support.py'))
        ELF = runpy.run_path(str(support['PARSER']))['ELF']

        for case in ('missing', 'alias', 'entry', 'caller', 'outside', 'length'):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                reference = env['BIN'].read_bytes()
                calls = []

                def command(args):
                    args = list(args)
                    if Path(args[0]).name.lower() in ('ld.lld', 'ld.lld.exe'):
                        calls.append('link')
                        if case == 'missing':
                            entry = work / 'entry.o'
                            self.assertIn(entry, args)
                            args.remove(entry)
                            result = subprocess.run([str(x) for x in args], capture_output=True, text=True)
                            self.assertNotEqual(result.returncode, 0)
                            self.assertIn(env['OWNER'], result.stderr)
                            calls.append('command failed: ' + result.stderr[:2000])
                            return original_command(args)
                        if case == 'alias':
                            old = '--defsym=' + env['ALIAS'] + '=' + env['OWNER']
                            self.assertIn(old, args)
                            args[args.index(old)] = old + '+2'
                        result = original_command(args)
                        if case in ('entry', 'caller'):
                            output = work / 'NOT-FLASHABLE.elf'
                            elf = ELF(output)
                            section = elf.byname['.' + case]
                            raw = bytearray(output.read_bytes())
                            offset = section['offset']
                            before = bytes(raw[offset:offset + section['size']])
                            raw[offset] ^= 1
                            output.write_bytes(raw)
                            after = ELF(output).data(section)
                            self.assertEqual(sum(a != b for a, b in zip(before, after)), 1)
                        return result
                    return original_command(args)

                changes = {'command': command}
                if case in ('outside', 'length'):
                    altered = bytearray(reference)
                    if case == 'outside':
                        altered[0] ^= 1
                        self.assertEqual(altered[0x8a36 - 0x8000:0x8a4c - 0x8000],
                                         reference[0x8a36 - 0x8000:0x8a4c - 0x8000])
                        self.assertEqual(altered[0x14056 - 0x8000:0x14098 - 0x8000],
                                         reference[0x14056 - 0x8000:0x14098 - 0x8000])
                    else:
                        altered.pop()
                    alternate = work / 'reference.bin'
                    alternate.write_bytes(altered)
                    changes['BIN'] = alternate
                with mock.patch.dict(env, changes):
                    with self.assertRaises(ValueError) as error:
                        verify(TOOLS, 'c', work)
                expected = {'alias': 'placed section-backed alias',
                            'entry': 'entry BIN mismatch', 'caller': 'caller BIN mismatch',
                            'outside': 'BIN SHA-256 mismatch', 'length': 'BIN length mismatch'}
                self.assertEqual(str(error.exception), calls[-1] if case == 'missing' else expected[case])
                self.assertEqual(bool(calls), case not in ('outside', 'length'))


if __name__ == '__main__':
    unittest.main()
