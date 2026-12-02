import copy
import unittest
import adapter


def fixture(side):
    names = ['', '.text.caller', adapter.TARGET_SECTION if side == 'original' else '.unused', '.text.other']
    sections = [(0, 0, 0, 0, 0, size, 0, 0, 0, 0) for size in (0, 64, 12, 64)]
    sections[2] = (0, 1, 6, 0, 0, 12, 0, 0, 2, 0)
    def sym(index, name, binding, kind, section, value=0, size=0):
        return dict(table=5, index=index, name=name, binding=binding, type=kind, other=0, section=section, value=value, size=size)
    syms = [sym(0, '', 0, 0, 0), sym(1, adapter.TARGET, 1, 2 if side == 'original' else 0, 2 if side == 'original' else 0, size=12 if side == 'original' else 0), sym(2, 'label', 0, 0, 3, 4)]
    if side == 'original':
        syms.append(sym(3, '$x.13', 0, 0, 2))
    def rel(source, offset, typ, target):
        return dict(source=source, offset=offset, type=typ, addend=0, target_table=5, target_index=target, target=syms[target])
    return dict(section_names=names, symbols=syms, relocations=[rel(1, 0, 23, 1), rel(1, 4, 24, 2)]), sections


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.a, self.sa = fixture('original')
        self.b, self.sb = fixture('split')

    def project(self, obj, sections=None, side='split'):
        return adapter.project(obj, sections or self.sb, side)

    def test_reorder_and_multiplicity(self):
        a, errors = self.project(self.a, self.sa, 'original')
        self.assertFalse(errors)
        b = copy.deepcopy(self.b)
        b['symbols'][1]['index'], b['symbols'][2]['index'] = 2, 1
        for r in b['relocations']:
            r['target_index'] = r['target']['index']
        b['symbols'].reverse()
        b['section_names'][1], b['section_names'][3] = b['section_names'][3], b['section_names'][1]
        sections = list(self.sb)
        sections[1], sections[3] = sections[3], sections[1]
        for s in b['symbols']:
            if s['section'] in (1, 3): s['section'] = 4 - s['section']
        for r in b['relocations']:
            r['source'] = 4 - r['source']
        self.assertEqual((a, {}), self.project(b, sections))
        b['relocations'].append(copy.deepcopy(b['relocations'][0]))
        self.assertNotEqual(a, self.project(b)[0])

    def test_changes(self):
        baseline = self.project(self.b)[0]
        for field, value in [('source', 3), ('offset', 8), ('type', 17), ('addend', 1)]:
            b = copy.deepcopy(self.b)
            b['relocations'][1][field] = value
            result, errors = self.project(b)
            self.assertTrue(errors or result != baseline, field)
        b = copy.deepcopy(self.b)
        b['symbols'][2]['value'] = 5
        self.assertNotEqual(baseline, self.project(b)[0])
        b = copy.deepcopy(self.b)
        b['relocations'][1]['target_index'] = 1
        b['relocations'][1]['target'] = b['symbols'][1]
        self.assertTrue(self.project(b)[1])

    def test_unsupported(self):
        for mutation, category in [
            (lambda b: b['relocations'][1].update(target_index=0, target=b['symbols'][0]), 'null_relocation_targets'),
            (lambda b: b['symbols'][2].update(section=0xfff1), 'unsupported_abs_symbols'),
            (lambda b: b['section_names'].__setitem__(3, b['section_names'][1]), 'ambiguous_source_names'),
            (lambda b: b['relocations'][1].update(type=255), 'unsupported_relocation_type'),
            (lambda b: b['relocations'][1].update(offset=63), 'relocation_bounds'),
            (lambda b: b['symbols'][2].update(other=1), 'unsupported_symbol_metadata'),
            (lambda b: b['symbols'][1].update(type=2), 'target_metadata'),
        ]:
            b = copy.deepcopy(self.b)
            mutation(b)
            self.assertGreater(self.project(b)[1][category], 0, category)

    def test_section_header_mutations(self):
        baseline = self.project(self.b)[0]
        for section in (1, 3):  # referenced source and defined target
            for field in (1, 2, 8, 5, 6, 7, 9):
                sections = list(self.sb)
                h = list(sections[section])
                h[field] += 1
                sections[section] = tuple(h)
                result, errors = self.project(self.b, sections)
                self.assertTrue(errors or result != baseline, (section, field))

    def test_nonzero_section_addresses_rejected(self):
        for side, obj, original_sections in (('original', self.a, self.sa), ('split', self.b, self.sb)):
            for index in range(len(original_sections)):
                sections = list(original_sections)
                header = list(sections[index])
                header[3] = 4  # Aligned, so alignment checks alone cannot reject it.
                sections[index] = tuple(header)
                self.assertEqual(1, self.project(obj, sections, side)[1]['unsupported_section_addresses'], (side, index))

    def test_unmodeled_groups_and_flags(self):
        # Unreferenced group headers must fail regardless of signature, membership,
        # or inconsistent flags; none are represented by the projection.
        for signature, membership, flags in ((1, 1, 0), (2, 1, 0), (1, 3, 0), (1, 3, 0x200)):
            b = copy.deepcopy(self.b)
            b['section_names'].append('.group')
            sections = list(self.sb) + [(0, 17, flags, 0, 0, membership * 4, 5, signature, 4, 4)]
            self.assertGreater(self.project(b, sections)[1]['unsupported_group_sections'], 0)
        # Neither an unreferenced section nor a relocation section is visited
        # through section_identity; both must still be rejected.
        for kind in (1, 4):
            b = copy.deepcopy(self.b)
            b['section_names'].append('.unreferenced' if kind == 1 else '.rela.caller')
            sections = list(self.sb) + [(0, kind, 0x200, 0, 0, 0, 0, 0, 4, 0)]
            self.assertEqual(1, self.project(b, sections)[1]['unsupported_group_flags'])
        for index in (1, 3):  # relocation source and symbol's defined section
            sections = list(self.sb)
            header = list(sections[index])
            header[2] |= 0x200
            sections[index] = tuple(header)
            self.assertGreater(self.project(self.b, sections)[1]['unsupported_group_flags'], 0)

    def test_run_all_requires_every_suite_in_both_modes(self):
        import contextlib
        import io
        from unittest import mock
        import run_all
        for failure in (None, 0, 1, 2, 3):
            results = [mock.Mock(returncode=int(i == failure)) for i in range(4)]
            with mock.patch.object(run_all.subprocess, 'run', side_effect=results) as run, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(int(failure is not None), run_all.main())
            commands = [call.args[0] for call in run.call_args_list]
            self.assertEqual(['test_adapter', 'integration', 'test_adapter', 'integration'],
                             [command[-1] for command in commands])
            self.assertEqual([False, False, True, True], ['-O' in command for command in commands])
            self.assertTrue(all('-E' in command for command in commands))
        with mock.patch.object(run_all.subprocess, 'run', side_effect=FileNotFoundError('missing')), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(1, run_all.main())

    def test_run_all_actual_interpreter_modes_ignore_environment(self):
        import contextlib
        import io
        import os
        import subprocess
        from unittest import mock
        import run_all
        real_run = subprocess.run
        modes = []
        def probe(command, **kwargs):
            flags = command[1:command.index('-m')]
            result = real_run([command[0], *flags, '-c',
                               'import sys; print(sys.flags.optimize)'],
                              cwd=kwargs['cwd'], check=False, capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            modes.append(int(result.stdout.strip()))
            return result
        with mock.patch.dict(os.environ, {'PYTHONOPTIMIZE': '1'}), \
             mock.patch.object(run_all.subprocess, 'run', side_effect=probe), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, run_all.main())
        self.assertEqual([0, 0, 1, 1], modes)

    def test_duplicate_identity_redirection_and_sites(self):
        b = copy.deepcopy(self.b)
        alias = copy.deepcopy(b['symbols'][2])
        alias['index'] = 3
        b['symbols'].append(alias)
        b['relocations'][1].update(target_index=3, target=alias)
        self.assertGreater(self.project(b)[1]['duplicate_symbol_identity'], 0)
        b = copy.deepcopy(self.b)
        b['relocations'].append(copy.deepcopy(b['relocations'][1]))
        b['relocations'][-1]['type'] = 17
        self.assertGreater(self.project(b)[1]['duplicate_relocation_sites'], 0)

    def test_overlapping_ranges_in_both_orders(self):
        for reverse in (False, True):
            b = copy.deepcopy(self.b)
            b['relocations'][1]['offset'] = 2
            if reverse:
                b['relocations'].reverse()
            self.assertGreater(self.project(b)[1]['overlapping_relocation_ranges'], 0)
        b = copy.deepcopy(self.b)
        b['relocations'][1]['source'] = 3
        b['relocations'][1]['offset'] = 2
        self.assertFalse(self.project(b)[1]['overlapping_relocation_ranges'])

    def test_provider_transition(self):
        a = copy.deepcopy(self.a)
        a['symbols'].pop()
        self.assertGreater(self.project(a, self.sa, 'original')[1]['provider_mapping_count_mismatch'], 0)
        a = copy.deepcopy(self.a)
        a['symbols'].append(copy.deepcopy(a['symbols'][-1]))
        a['symbols'][-1]['index'] = 4
        self.assertGreater(self.project(a, self.sa, 'original')[1]['provider_mapping_count_mismatch'], 0)
        b = copy.deepcopy(self.b)
        b['section_names'][2] = adapter.TARGET_SECTION
        self.assertGreater(self.project(b)[1]['provider_section_count_mismatch'], 0)
        a = copy.deepcopy(self.a)
        a['symbols'][1].update(section=0, type=0, size=0)
        self.assertGreater(self.project(a, self.sa, 'original')[1]['target_metadata'], 0)

    def test_required_integration_missing_and_count(self):
        from unittest import mock
        import contextlib
        import io
        import integration
        with mock.patch.object(adapter, 'SNAPSHOTS', adapter.ROOT / 'missing-snapshots'), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(1, adapter.main())
            result = unittest.TestResult()
            integration.PinnedIntegration('test_pins_and_sanitized_report').run(result)
            self.assertFalse(result.wasSuccessful())
        import json
        def make_pair(count):
            pair = []
            for side in ('original', 'split'):
                obj, sections = fixture(side)
                h = list(sections[1])
                h[5] = 4 * count
                sections[1] = tuple(h)
                while len(obj['relocations']) < count:
                    r = copy.deepcopy(obj['relocations'][1])
                    r['offset'] = 4 * len(obj['relocations'])
                    obj['relocations'].append(r)
                self.assertFalse(adapter.project(obj, sections, side)[1])
                pair.append((obj, sections))
            return pair
        for count, expected in ((114, 1), (115, 0)):
            pair = make_pair(count)
            output = io.StringIO()
            with mock.patch.object(adapter, 'load_decoder'), mock.patch.object(adapter, 'read_pinned', return_value=b'x'), mock.patch.object(adapter, 'adapt', side_effect=pair * 2), contextlib.redirect_stdout(output):
                self.assertEqual(expected, adapter.main())
            report = json.loads(output.getvalue())
            self.assertEqual('INCOMPLETE' if expected else 'MATCH', report['c']['status'])
            self.assertEqual('INCOMPLETE' if expected else 'MATCH', report['cpp']['status'])


if __name__ == '__main__':
    unittest.main()
