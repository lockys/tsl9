import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import probe

BASELINE = Path(os.environ.get('TX_BRIDGE_BASELINE', r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))
TOOLS = Path(os.environ.get('TX_BRIDGE_TOOLS', r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'))


class IdentityTest(unittest.TestCase):
    def test_identity_is_not_self_authenticating(self):
        probe.identity('trusted', 'trusted')
        with self.assertRaisesRegex(ValueError, '^provider identity mismatch$'):
            probe.identity('alternate', 'trusted')

    def test_competing_section_and_definition_rejected(self):
        for sections, symbols, message in [
            ([{'name': probe.SECTION}], [], 'competing storage section'),
            ([], [{'name': probe.NAME, 'index': 1}], 'competing RAM definition'),
        ]:
            with self.subTest(message=message), patch.object(probe, 'ELF', return_value=SimpleNamespace(kind=1, sections=sections, symbols=symbols)):
                with self.assertRaisesRegex(ValueError, message):
                    probe.no_competitor('input.o')
        with patch.object(probe, 'ELF', return_value=SimpleNamespace(kind=1, sections=[], symbols=[{'name': probe.NAME, 'index': 0}])):
            probe.no_competitor('input.o')

    def test_mutations_at_real_link_boundaries(self):
        real_run = subprocess.run
        real_digest = probe.digest
        for boundary in ('alternate-provider-pre', 'alternate-provider-post', 'alternate-combined-pre', 'alternate-combined-post', 'combined-post'):
            with self.subTest(boundary=boundary):
                changed = []
                alt_digest_count = [0]

                def mutate(path):
                    path = Path(path)
                    path.write_bytes(path.read_bytes() + b'\x00mutation')
                    changed.append(str(path))

                def observed_run(args, *a, **kw):
                    cmd = list(map(str, args))
                    result = real_run(args, *a, **kw)
                    if not changed and '-r' in cmd and '-o' in cmd:
                        out = Path(cmd[-1])
                        if boundary == 'alternate-provider-post' and out.name == 'c.baseline-combined.o':
                            mutate(cmd[4])
                    if not changed and '--no-undefined' in cmd and '-o' in cmd:
                        if boundary == 'alternate-combined-post' and Path(cmd[-1]).name == 'c.baseline-final.elf':
                            mutate(next(p for p in cmd if p.endswith('c.baseline-combined.o')))
                        if boundary == 'combined-post' and Path(cmd[-1]).name != 'c.baseline-final.elf':
                            candidates = [p for p in cmd if p.endswith('baseline-combined.o') and Path(p).is_file()]
                            if candidates:
                                mutate(candidates[0])
                    return result

                def observed_digest(path):
                    name = Path(path).name
                    if boundary == 'alternate-provider-pre' and not changed and name == 'c-alternate.o':
                        # First digest is the compile receipt; mutate on the partial-link check.
                        alt_digest_count[0] += 1
                        if alt_digest_count[0] == 2:
                            mutate(path)
                    if boundary == 'alternate-combined-pre' and not changed and name == 'c.baseline-combined.o':
                        alt_digest_count[0] += 1
                        if alt_digest_count[0] == 2:
                            mutate(path)
                    return real_digest(path)

                expected = {'alternate-provider-pre': 'alternate partial inputs changed',
                            'alternate-provider-post': 'alternate partial inputs changed',
                            'alternate-combined-pre': 'alternate combined handoff mismatch',
                            'alternate-combined-post': 'alternate combined handoff mismatch',
                            'combined-post': 'combined handoff mismatch'}[boundary]
                with patch.object(subprocess, 'run', side_effect=observed_run), patch.object(probe, 'digest', side_effect=observed_digest):
                    with self.assertRaisesRegex(ValueError, '^' + expected + '$'):
                        probe.run(BASELINE, TOOLS)
                self.assertTrue(changed)

    def test_parent_status_and_cli_error(self):
        real_parent = probe.bridge.run
        def changed_parent(*args):
            result = real_parent(*args)
            result['status'] = 'UNEXPECTED_PASS'
            return result
        with patch.object(probe.bridge, 'run', side_effect=changed_parent):
            with self.assertRaisesRegex(ValueError, '^parent not informational fail closed$'):
                probe.run(BASELINE, TOOLS)
        output = io.StringIO()
        with patch.object(probe, 'run', side_effect=ValueError('boundary failure')), patch.object(sys, 'argv', ['probe.py', '--baseline', 'x', '--tool-dir', 'y']), redirect_stdout(output):
            self.assertEqual(probe.main(), 1)
        self.assertEqual(json.loads(output.getvalue()), {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'flashable': False, 'error': 'boundary failure', 'error_type': 'ValueError'})

    def test_real_links(self):
        result = probe.run(BASELINE, TOOLS)
        self.assertEqual(result['status'], 'INFORMATIONAL_FAIL_CLOSED')
        self.assertFalse(result['passed'])
        self.assertFalse(result['flashable'])
        self.assertEqual(len(result['parent_comparison_failures']), 6)
        for mode in ('c', 'cpp'):
            c = result['provider_compiles'][mode]
            self.assertNotEqual(c['sha256'], c['alternate_sha256'])
            for label in ('baseline', 'candidate'):
                key = mode + '.' + label
                receipt = result['partial_links'][key]
                self.assertEqual(receipt['input_sha256'][2], c['sha256'])
                self.assertEqual(receipt['identity_rejection'], 'provider identity mismatch')
                self.assertTrue(result['alternate_final_links'][key]['ram_structural_pass'])


if __name__ == '__main__':
    unittest.main()
