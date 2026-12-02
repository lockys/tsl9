import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('observe', Path(__file__).with_name('observe.py'))
o = importlib.util.module_from_spec(spec)
spec.loader.exec_module(o)


@unittest.skipUnless(all(p.exists() for p in (o.CLANG, o.HEADER, o.SOURCE, o.RECEIPT)), 'pinned compiler inputs unavailable')
class FreshPairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        root = Path(cls.temp.name)
        inc = root / 'include'
        inc.mkdir()
        (inc / 'stdint.h').write_bytes(o.HEADER.read_bytes())
        source = o.SOURCE.read_bytes()
        receipt = json.loads(o.RECEIPT.read_bytes())
        cls.pairs = {}
        for mode in ('c', 'cpp'):
            pair = []
            for variant, content in (('original', source), ('split', o.split_source(source)[0])):
                src, obj = root / (variant + '.c'), root / (mode + variant + '.o')
                src.write_bytes(content)
                subprocess.run([str(o.CLANG), *receipt['modes'][mode]['commands'][0]['argv'][1:-9],
                                '-nostdinc', '-isystem', str(inc), '-c', str(src), '-o', str(obj)],
                               check=True, capture_output=True)
                pair.append(obj.read_bytes())
            cls.pairs[mode] = pair

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_independent_actual_checks(self):
        for mode, (original, split) in self.pairs.items():
            with self.subTest(mode=mode):
                guard, symbols, caller = o.symbol_and_caller_checks(original, split)
                self.assertEqual(guard['status'], 'failed')
                self.assertEqual(guard['error'], 'target alias detected')
                self.assertIsNone(symbols)
                self.assertTrue(caller['passed'])
                for variant in ('original', 'split'):
                    self.assertEqual(len(caller['mutations'][variant]), 27)
                    self.assertTrue(all(x['rejection'] for x in caller['mutations'][variant]))
                parsed = o.parse(original, 'def')
                rel = next(r for r in parsed['relocs'] if r['canonical'][0] == o.A and r['canonical'][2] == 23)
                changed = bytearray(original)
                struct.pack_into('<i', changed, rel['entry_offset'] + 8, 1)
                guard, _, caller = o.symbol_and_caller_checks(bytes(changed), split)
                self.assertEqual(guard['error'], 'target alias detected')
                self.assertEqual(caller['status'], 'failed')
                self.assertEqual(caller['error'], 'caller relocation mismatch')

    def test_run_and_posthash_fail_closed(self):
        record = o.run_split()
        self.assertFalse(record['passed'])
        self.assertFalse(record['symbol_check'])
        self.assertEqual(record['target_alias_status'], 'unapproved')
        self.assertTrue(record['actual_split_caller_reloc_checks_passed'], record.get('error'))
        read = Path.read_bytes
        calls = 0
        def changed(path):
            nonlocal calls
            data = read(path)
            if path == o.SOURCE:
                calls += 1
                if calls > 1:
                    return data + b'changed'
            return data
        with mock.patch.object(Path, 'read_bytes', changed):
            record = o.run_split()
        self.assertEqual(record['error'], 'input changed during observation')
        self.assertFalse(record['actual_split_caller_reloc_checks_passed'])
        self.assertFalse(record['passed'])
        self.assertEqual(record['modes'], {})

    def test_prior_log_posthash_fail_closed(self):
        read = Path.read_bytes
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                log = o.ROOT / 'experiments/tsl9-feature-state-records/build/native-v1' / mode / 'read.log'
                calls = 0
                def changed(path):
                    nonlocal calls
                    data = read(path)
                    if path == log:
                        calls += 1
                        if calls > 1:
                            return data + b'changed'
                    return data
                with mock.patch.object(Path, 'read_bytes', changed):
                    record = o.run_split()
                self.assertGreaterEqual(calls, 2)
                self.assertEqual(record['error'], 'input changed during observation')
                self.assertNotEqual(record['pre']['prior_log_' + mode], record['post']['prior_log_' + mode])
                self.assertEqual(record['modes'], {})
                self.assertNotIn('replacement', record)
                self.assertNotIn('prior_relocation_section_counts', record)
                for flag in ('passed', 'all_relocation_checks_passed', 'actual_split_caller_reloc_checks_passed',
                             'split_compile_succeeded', 'non_target_alloc_match', 'symbol_check'):
                    self.assertFalse(record[flag], flag)


class Isolation(unittest.TestCase):
    def test_both_errors_reported(self):
        with mock.patch.object(o, 'compare_symbols', side_effect=ValueError('symbol error')), \
             mock.patch.object(o, 'compare', side_effect=ValueError('caller error')):
            guard, symbols, caller = o.symbol_and_caller_checks(b'a', b'b')
        self.assertEqual(guard['error'], 'symbol error')
        self.assertIsNone(symbols)
        self.assertEqual(caller['error'], 'caller error')
        self.assertEqual(caller['status'], 'failed')


if __name__ == '__main__':
    unittest.main()
