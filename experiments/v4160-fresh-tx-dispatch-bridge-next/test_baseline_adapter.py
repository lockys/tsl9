from contextlib import contextmanager, redirect_stdout
import io
import json
import os
import sys
from unittest import mock
from pathlib import Path
import subprocess
import struct
import tempfile
import unittest

import baseline_adapter as adapter

BASELINE = Path(os.environ.get('TX_BRIDGE_BASELINE', r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))
TOOLS = Path(os.environ.get('TX_BRIDGE_TOOLS', r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'))


class ActualBaselineTest(unittest.TestCase):
    def test_capture_negatives_and_lifetime(self):
        paths = []
        original_check = adapter.check_stripped
        mutations = []
        observed = {}
        def record(mode, baseline_obj, candidate_obj, work):
            for label, input_obj in (('baseline', baseline_obj), ('candidate', candidate_obj)):
                observed[mode, label] = (Path(input_obj).read_bytes(),
                                         (work / (label + '-combined.o')).read_bytes())
        def check_with_mutations(source, stripped, report, parent):
            original_check(source, stripped, report, parent)
            with tempfile.TemporaryDirectory() as tmp:
                bad = Path(tmp) / 'stripped.o'
                sec = next(s for s in stripped.sections if s['flags'] & 2 and s['type'] == 1 and s['size'])
                raw = bytearray(stripped.raw)
                raw[sec['offset']] ^= 1
                bad.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, 'allocated section changed'):
                    original_check(source, type(stripped)(bad), report, parent)
                names = {r['name'] for r in report['sections']}
                projected = report['projected_symbols']
                parent['P']['mutate_relocation'](stripped, bad, lambda owner, offset, kind, sym:
                    owner not in names and not (sym['index'] == 0 and sym['name'] in projected), 'addend')
                with self.assertRaisesRegex(ValueError, 'non-TX relocation changed'):
                    original_check(source, type(stripped)(bad), report, parent)
                mutations.append(True)
        with mock.patch.object(adapter, 'check_stripped', side_effect=check_with_mutations), adapter.capture(BASELINE, TOOLS, observer_record=record) as (items, result, parent):
            self.assertEqual(set(items), {'c', 'cpp'})
            self.assertEqual(set(observed), {(m, label) for m in ('c', 'cpp') for label in ('baseline', 'candidate')})
            for mode, item in items.items():
                self.assertTrue(item['diagnostic_only'])
                self.assertEqual(item['parent_assessment']['status'], 'PARENT_MISMATCH_FAIL_CLOSED')
                for label in ('baseline', 'candidate'):
                    captured = item if label == 'baseline' else item['candidate']
                    source, combined = observed[mode, label]
                    self.assertEqual(captured['path'].read_bytes(), combined)
                    self.assertEqual(captured['inventory']['input_sha256'], adapter.sha(source))
                    other_label = 'candidate' if label == 'baseline' else 'baseline'
                    other_mode = 'cpp' if mode == 'c' else 'c'
                    self.assertNotEqual((source, combined), observed[mode, other_label])
                    self.assertNotEqual((source, combined), observed[other_mode, label])
                candidate = item['candidate']
                self.assertNotEqual(item['path'], candidate['path'])
                self.assertNotEqual(item['stripped_path'], candidate['stripped_path'])
                self.assertNotEqual(item['inventory']['sha256'], candidate['inventory']['sha256'])
                with self.assertRaisesRegex(ValueError, 'combined SHA-256 mismatch'):
                    adapter.validate(candidate['path'], item['inventory']['sha256'], candidate['report'], candidate['ELF'], parent)
                for item in (item, candidate):
                    path, inventory, report, ELF = (item[k] for k in ('path', 'inventory', 'report', 'ELF'))
                    paths.extend([path, item['stripped_path']])
                    self.assertEqual(adapter.sha(item['stripped_path'].read_bytes()), inventory['stripped_sha256'])
                    self.assertEqual(len(inventory['incoming']), 8)
                    self.assertEqual(len(inventory['removed_tx_sections']), 13)
                    self.assertEqual(adapter.sha(path.read_bytes()), inventory['sha256'])
                    with tempfile.TemporaryDirectory() as tmp:
                        tmp = Path(tmp)
                        # Recheck both digests just before handing the path to the linker.
                        adapter.verify_captured(item, parent)
                        linked = tmp / 'relinked.o'
                        proc = subprocess.run([str(TOOLS / 'ld.lld.exe'), '-r', str(path), '-o', str(linked)], capture_output=True, text=True)
                        self.assertEqual(proc.returncode, 0, proc.stderr)
                        self.assertEqual(ELF(linked).kind, 1)
                        bad = tmp / 'bad.o'
                        obj = ELF(path)
                        raw = bytearray(path.read_bytes())
                        raw[obj.byname['.text.tx']['offset']] ^= 1
                        bad.write_bytes(raw)
                        with self.assertRaisesRegex(ValueError, 'combined SHA-256 mismatch'):
                            adapter.validate(bad, inventory['sha256'], report, ELF, parent)
                        # Even when the outer digest is recomputed, incoming corruption is rejected.
                        tx_index = obj.byname['.text.tx']['index']
                        parent['P']['mutate_relocation'](obj, bad, lambda owner, offset, kind, sym: owner != '.text.tx' and sym['index'] == tx_index, 'addend')
                        with self.assertRaisesRegex(ValueError, 'incoming relocation changed'):
                            adapter.validate(bad, adapter.sha(bad.read_bytes()), report, ELF, parent)
                        # Corrupt the real TX section header with a recomputed digest.
                        raw = bytearray(path.read_bytes())
                        shoff = struct.unpack_from('<I', raw, 32)[0]
                        struct.pack_into('<I', raw, shoff + obj.byname['.text.tx']['index'] * 40 + 20, 279)
                        bad.write_bytes(raw)
                        with self.assertRaisesRegex(ValueError, 'TX section inventory mismatch'):
                            adapter.validate(bad, adapter.sha(bad.read_bytes()), report, ELF, parent)
                        # A changed TX byte with its own digest passes the structural checks:
                        # that digest is not a trusted identity or semantic oracle.
                        raw = bytearray(path.read_bytes())
                        raw[obj.byname['.text.tx']['offset']] ^= 1
                        bad.write_bytes(raw)
                        adapter.validate(bad, adapter.sha(raw), report, ELF, parent)
                        # The real stripped ELF is a different object, not an arbitrary digest.
                        replacement = item['stripped_path']
                        with self.assertRaisesRegex(ValueError, 'combined SHA-256 mismatch'):
                            adapter.validate(replacement, inventory['sha256'], report, ELF, parent)
                        with self.assertRaises((ValueError, KeyError)):
                            adapter.validate(replacement, inventory['stripped_sha256'], report, ELF, parent)
                        original = replacement.read_bytes()
                        try:
                            replacement.write_bytes(original + b'changed')
                            with self.assertRaisesRegex(ValueError, 'stripped SHA-256 mismatch'):
                                adapter.verify_captured(item, parent)
                        finally:
                            replacement.write_bytes(original)
            self.assertEqual(len(mutations), 4)
            status = __import__('runpy').run_path(str(adapter.HERE / 'preflight.py'))['assess'](result)
            self.assertEqual(set(status['comparison_failures']), {
                mode + '.' + key for mode in ('c', 'cpp') for key in
                ('symbol_projections_equal', 'alias_symbol_projections_equal', 'owner_equals_split_plus_leaf')})
        for path in paths:
            self.assertFalse(path.exists(), 'capture temp leaked after context')


class SupplierForwardingTest(unittest.TestCase):
    def test_supplier_is_opt_in_and_restores_parent_on_failure(self):
        from types import SimpleNamespace
        for supplier in (None, lambda mode, original, typed, leaf: {}):
            calls = []
            def original(*args, **kwargs):
                calls.append((args, kwargs))
                raise ValueError('aggregate rejected')
            aggregate = SimpleNamespace(experiment=original)
            def execute(baseline, tools):
                return aggregate.experiment(baseline, lambda *args: None)
            with mock.patch.object(adapter.runpy, 'run_path', return_value={
                    'aggregate': aggregate, 'execute': execute}):
                with self.assertRaisesRegex(ValueError, 'aggregate rejected'):
                    with adapter.capture(Path('base'), Path('tools'), object_supplier=supplier):
                        self.fail('capture unexpectedly succeeded')
            self.assertIs(aggregate.experiment, original)
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][1], {} if supplier is None else {'object_supplier': supplier})


class CliTest(unittest.TestCase):
    def run_cli(self, capture):
        output = io.StringIO()
        with mock.patch.object(adapter, 'capture', capture), mock.patch.object(sys, 'argv',
                ['baseline_adapter.py', '--baseline', 'base', '--tool-dir', 'tools']), redirect_stdout(output):
            code = adapter.main()
        result = json.loads(output.getvalue())
        self.assertEqual(code, 1)
        self.assertIs(result['passed'], False)
        self.assertIs(result['flashable'], False)
        self.assertIs(result['co_link_performed'], False)
        return result

    def test_parent_exception_and_incomplete_result(self):
        @contextmanager
        def broken(*args):
            raise RuntimeError('parent failed')
            yield
        result = self.run_cli(broken)
        self.assertEqual((result['status'], result['error_type']), ('INCOMPLETE_FAIL_CLOSED', 'RuntimeError'))
        @contextmanager
        def incomplete(*args):
            yield {}, {}, {}
        result = self.run_cli(incomplete)
        self.assertEqual(result['status'], 'INCOMPLETE_FAIL_CLOSED')
        self.assertEqual(len(result['parent_comparison_failures']), 50)

    def test_parent_comparison_failures(self):
        import preflight
        cases = {mode: {**{k: True for k in preflight.PARENT_KEYS},
                 'placed_observation': {'comparison': {k: True for k in preflight.TX_KEYS}}}
                 for mode in ('c', 'cpp')}
        cases['c']['symbol_projections_equal'] = False
        items = {mode: {'inventory': {'label': mode + '-baseline'},
                        'candidate': {'inventory': {'label': mode + '-candidate'}}}
                 for mode in ('c', 'cpp')}
        @contextmanager
        def parent_result(*args):
            yield items, {'cases': cases}, {}
        result = self.run_cli(parent_result)
        self.assertEqual(result['status'], 'PARENT_MISMATCH_FAIL_CLOSED')
        self.assertTrue(result['diagnostic_only'])
        self.assertEqual(result['parent_comparison_failures'], ['c.symbol_projections_equal'])
        for mode in ('c', 'cpp'):
            self.assertEqual(result['baseline'][mode], items[mode]['inventory'])
            self.assertEqual(result['candidate'][mode], items[mode]['candidate']['inventory'])


if __name__ == '__main__':
    unittest.main()
