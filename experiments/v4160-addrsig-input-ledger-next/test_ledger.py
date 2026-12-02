import contextlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('ledger', Path(__file__).with_name('ledger.py'))
ledger = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ledger)
probe = ledger.load_probe()


class Fixture:
    def __init__(self, raw=b'\x05', name='one', link=2):
        self.raw = b'fixture' + raw + name.encode()
        self.kind = 1
        self.sections = [dict(name='', type=0), dict(name='.text', type=1),
                         dict(name='.symtab', type=2, link=4),
                         dict(name='.llvm_addrsig', type=0x6fff4c03, link=link),
                         dict(name='.strtab', type=3)]
        self.symbol_tables = {2: [dict(name='', index=0, value=0, size=0, info=0, other=0) for _ in range(6)]}
        self.symbol_tables[2][5] = dict(name=name, index=1, value=0, size=4, info=0, other=0)
        self.data = lambda section: raw


class LedgerTests(unittest.TestCase):
    def test_same_raw_different_symtabs(self):
        a = ledger.ledger(Fixture(name='one'), 'a', probe)
        b = ledger.ledger(Fixture(name='two'), 'b', probe)
        self.assertEqual(a['raw_hex'], b['raw_hex'])
        self.assertNotEqual(a['identities'], b['identities'])
        self.assertEqual(len(ledger.trace([a, b], b'\x05\x05')), 2)

    def test_unlinked_never_guesses(self):
        a = ledger.ledger(Fixture(link=0), 'localized', probe)
        self.assertEqual(a['identities'], 'UNKNOWN')
        self.assertEqual(ledger.trace([a], b'\x05')[0]['input_identities'], 'UNKNOWN')

    def test_bad_encodings_and_links(self):
        for raw in (b'\x80', b'\x85\x00', b'\xff\xff\xff\xff\x10', b'\x06'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                ledger.ledger(Fixture(raw=raw), 'x', probe)
        with self.assertRaises(ValueError):
            ledger.ledger(Fixture(link=1), 'x', probe)

    def test_ambiguous_sections(self):
        fixture = Fixture()
        fixture.sections.append(dict(name='.text', type=1))
        with self.assertRaises(ValueError):
            ledger.ledger(fixture, 'x', probe)

    def test_local_collision(self):
        fixture = Fixture(raw=b'\x05\x06')
        fixture.symbol_tables[2].append(dict(fixture.symbol_tables[2][5]))
        self.assertTrue(ledger.ledger(fixture, 'x', probe)['projection_collision'])

    def test_trace_mismatch_and_truncation(self):
        a = ledger.ledger(Fixture(), 'a', probe)
        for raw in (b'', b'\x06', b'\x05\x00'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                ledger.trace([a], raw)

    def test_order_and_capture_limits(self):
        a = ledger.ledger(Fixture(raw=b'\x05', name='a'), 'a', probe)
        b = ledger.ledger(Fixture(raw=b'\x04', name='b'), 'b', probe)
        with self.assertRaises(ValueError):
            ledger.trace([b, a], b'\x05\x04')
        # Byte equality alone cannot authenticate source labels.
        other = ledger.ledger(Fixture(name='other'), 'b', probe)
        forged = dict(other, source='a')
        self.assertEqual(ledger.trace([forged], b'\x05')[0]['source'], 'a')
        self.assertNotEqual(a['identities'], forged['identities'])

    def test_forged_multibyte_boundary_rejected(self):
        fixture = Fixture(raw=b'\x85\x01')
        fixture.symbol_tables[2].extend([dict(fixture.symbol_tables[2][5]) for _ in range(128)])
        original = ledger.ledger(fixture, 'a', probe)
        forged = dict(original, raw_hex='85', entries=[dict(original['entries'][0], encoding='85')])
        with self.assertRaises(ValueError):
            ledger.trace([forged, {'source': 'b', 'raw_hex': '01', 'status': 'unlinked',
                                   'identities': 'UNKNOWN'}], b'\x85\x01')

    def test_wrong_but_valid_symtab_requires_trusted_capture(self):
        fixture = Fixture()
        fixture.sections.append(dict(name='.other_symtab', type=2, link=4))
        alternative = [dict(s) for s in fixture.symbol_tables[2]]
        alternative[5]['name'] = 'wrong'
        fixture.symbol_tables[5] = alternative
        correct = ledger.ledger(fixture, 'source', probe)
        fixture.sections[3]['link'] = 5
        wrong = ledger.ledger(fixture, 'source', probe)
        self.assertEqual(correct['raw_hex'], wrong['raw_hex'])
        self.assertNotEqual(correct['identities'], wrong['identities'])
        # Structurally valid links alone cannot prove intended table provenance.
        self.assertEqual(wrong['status'], 'linked')

    def test_duplicate_entries_and_addrsig_section(self):
        fixture = Fixture(raw=b'\x05\x05')
        observed = ledger.ledger(fixture, 'x', probe)
        self.assertEqual(len(observed['entries']), 2)
        self.assertEqual(observed['identities'][0]['count'], 2)
        fixture.sections.append(dict(fixture.sections[3]))
        with self.assertRaises(ValueError):
            ledger.ledger(fixture, 'x', probe)

    def test_sanitized_system_exit_and_subprocess_output(self):
        out, err = io.StringIO(), io.StringIO()
        def failure():
            print('private-looking-path')
            print('private-looking-path', file=sys.stderr)
            subprocess.run([sys.executable, '-c', "import sys; print('private-looking-path'); print('private-looking-path', file=sys.stderr)"])
            raise SystemExit('private-looking-path')
        with patch.object(ledger, '_run', failure), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = ledger.run()
        self.assertEqual(result, {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False})
        self.assertEqual(out.getvalue(), '')
        self.assertEqual(err.getvalue(), '')

    def test_missing_localappdata_fails_closed(self):
        with patch.dict('os.environ', {'LOCALAPPDATA': ''}):
            self.assertEqual(ledger.run(), {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False})

    def test_absent_baseline_fails_closed(self):
        # Pass real root validation, then use an empty directory under that root
        # as the validated baseline parent so its exact expected name is absent.
        try:
            root = ledger.checked_temp_root()
        except (OSError, ValueError, KeyError):
            self.skipTest('approved local temp root unavailable')
        with ledger.tempfile.TemporaryDirectory(prefix='ledger-missing-', dir=root) as empty:
            out, err = io.StringIO(), io.StringIO()
            with patch.object(ledger, 'checked_temp_root', return_value=Path(empty)) as checked:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    result = ledger.run()
            checked.assert_called_once_with()
            self.assertEqual(result, {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False})
            self.assertEqual(out.getvalue(), '')
            self.assertEqual(err.getvalue(), '')

    def test_redirected_temp_fails_closed(self):
        with patch.object(ledger.tempfile, 'gettempdir', return_value=str(Path.cwd())):
            self.assertEqual(ledger.run(), {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False})

    def test_alias_corruption_fails_closed_through_observer(self):
        # Real profile path, only temporary alias output is mutated. Skip when
        # the approved local baseline is not available.
        try:
            temp = ledger.checked_temp_root()
            available = (temp / 'tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db').is_dir()
        except Exception:
            available = False
        if not available:
            self.skipTest('approved local baseline unavailable')
        for change in ('changed', 'truncated'):
            with self.subTest(change=change):
                actual = ledger.load_probe()
                real_experiment = actual.experiment
                def wrapped(baseline, placed_observer):
                    def corrupt(mode, alias_base, alias_candidate, directory, elf_class, ld, compact):
                        elf = elf_class(alias_base)
                        section = elf.byname['.llvm_addrsig']
                        data = bytearray(alias_base.read_bytes())
                        if change == 'changed':
                            data[section['offset']] ^= 1
                        else:
                            # Retain a valid ELF but shorten the recorded section.
                            import struct
                            shoff = struct.unpack_from('<I', data, 32)[0]
                            struct.pack_into('<I', data, shoff + 40 * section['index'] + 20, section['size'] - 1)
                        alias_base.write_bytes(data)
                        return placed_observer(mode, alias_base, alias_candidate, directory, elf_class, ld, compact)
                    return real_experiment(baseline, placed_observer=corrupt)
                actual.experiment = wrapped
                with patch.object(ledger, 'load_probe', return_value=actual):
                    self.assertEqual(ledger.run(), {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False})


if __name__ == '__main__':
    unittest.main()
