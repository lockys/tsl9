import copy
import importlib.util
from pathlib import Path
import unittest
from unittest import mock
import tempfile
import types

spec = importlib.util.spec_from_file_location('probe', Path(__file__).with_name('probe.py'))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def sample():
    reference = '17f5ff1f035505af8280'
    return {'reference_hex': reference, 'cases': [
        {'language': lang, 'variant': variant, 'links': [
            {'witness': '0x2000bf62', 'hex': reference if variant == 'B' else '00',
             'matches_reference': variant == 'B'},
            {'witness': '0x2000bf64', 'hex': '01', 'matches_reference': False}]}
        for lang in ('c', 'cpp') for variant in ('A', 'B')]}


class Controls(unittest.TestCase):
    def test_link_inspection_rejects_non_relocatable(self):
        import combined
        class Bad:
            header = [2]
            program_headers = []
        with self.assertRaises(ValueError):
            combined.inspect(Bad(), Bad(), Bad())

    def test_link_inspection_rejects_missing_provider(self):
        import combined
        class Empty:
            header = [1]
            program_headers = []
            symbols = []
        with self.assertRaisesRegex(ValueError, 'provider count'):
            combined.inspect(Empty(), Empty(), Empty())

    def test_candidate_inspection_and_mutations(self):
        import combined
        class Elf:
            def __init__(self, candidate):
                self.header, self.program_headers, self.raw = [1], [], b'object'
                self.sections = [dict(index=0, name='', type=0, flags=0)]
                self.symbols = [dict(index=0, name='', section=0, value=0, size=0, info=0, other=0)]
                self.relocations = []
                if candidate:
                    self.sections.append(dict(index=1, name=combined.SECTION, type=1, flags=6, size=10, align=2, entsize=0, address=0, link=0, info=0))
                    self.symbols += [dict(index=1, name=combined.NAME, section=1, value=0, size=10, info=18, other=0),
                                     dict(index=2, name='$x.0', section=1, value=0, size=0, info=0, other=0),
                                     dict(index=3, name='witness', section=0, value=0, size=0, info=16, other=2)]
                    self.relocations = [dict(section=1, offset=0, type=26, addend=0, symbol=3), dict(section=1, offset=4, type=27, addend=0, symbol=3)]
            def section(self, name):
                return next(s for s in self.sections if s['name'] == name)
            def data(self, section):
                return bytes.fromhex('37050000035505008280')
        objects = [Elf(False), Elf(True), Elf(True)]
        combined.inspect(*objects)
        for mutation in ('duplicate', 'binding', 'owner', 'offset', 'type', 'mapping', 'owned', 'bytes', 'same_wrong_bytes', 'same_wrong_type', 'incoming'):
            altered = copy.deepcopy(objects)
            linked = altered[2]
            if mutation == 'duplicate': linked.sections.append(copy.deepcopy(linked.sections[1]))
            elif mutation == 'binding': linked.symbols[3]['info'] = 0
            elif mutation == 'owner': linked.symbols[3]['section'] = 1
            elif mutation == 'offset': linked.relocations[0]['offset'] = 1
            elif mutation == 'type': linked.relocations[0]['type'] = 27
            elif mutation == 'mapping': linked.symbols[2]['name'] = '$x.bad'
            elif mutation == 'owned': linked.symbols.append(dict(index=4, name='extra', section=1, value=0, size=0, info=0, other=0))
            elif mutation == 'bytes': linked.data = lambda section: bytes.fromhex('37050000035505008281')
            elif mutation == 'same_wrong_bytes':
                for obj in altered[1:]: obj.data = lambda section: bytes.fromhex('37050000035505008281')
            elif mutation == 'same_wrong_type':
                for obj in altered[1:]: obj.sections[1]['type'] = 0x70000003
            else:
                linked.sections.append(dict(index=2, name='.caller', type=1, flags=6, size=4, align=2, entsize=0, address=0, link=0, info=0))
                linked.relocations.append(dict(section=2, offset=0, type=26, addend=0, symbol=1))
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                combined.inspect(*altered)

    def test_four_byte_bounds(self):
        import combined
        combined.check_candidate_site(6, 10)
        for offset in (-1, 7, 9, 10):
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                combined.check_candidate_site(offset, 10)

    def test_orchestration_isolates_unexpected_failures(self):
        import combined
        for phase in ('command', 'parse', 'inspect', 'diagnostic'):
            with self.subTest(phase=phase), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                source = root / 'candidate.c'
                source.write_bytes(b'uint32_t leaf(void) section(".leaf")')
                tools = {}
                for name in ('clang.exe', 'ld.lld.exe'):
                    p = root / name
                    p.write_bytes(name.encode())
                    tools[name] = combined.sha(p.read_bytes())
                model = types.SimpleNamespace(PINS={source: combined.sha(source.read_bytes())},
                    CANDIDATE=source, TOOLDIR=root, TOOLS=tools)
                split = types.SimpleNamespace(inputs=lambda: (b'split', {'c': [], 'cpp': []}, elf), split=lambda raw: raw)
                counts = {'command': 0, 'parse': 0, 'inspect': 0}
                def command(args, **kwargs):
                    counts['command'] += 1
                    if phase == 'command' and counts['command'] == 1: raise RuntimeError('command original')
                    Path(args[args.index('-o') + 1]).write_bytes(b'elf')
                    return types.SimpleNamespace(returncode=0, stdout='', stderr='')
                def elf(raw):
                    counts['parse'] += 1
                    if phase == 'parse' and counts['parse'] == 1: raise RuntimeError('parse original')
                    return types.SimpleNamespace(raw=raw)
                def inspection(*objects):
                    counts['inspect'] += 1
                    if counts['inspect'] == 1 and phase in ('inspect', 'diagnostic'): raise RuntimeError('inspection original')
                    return {}
                def diagnostic(*args):
                    raise LookupError('diagnostic original')
                with mock.patch.object(combined.subprocess, 'run', side_effect=command), \
                     mock.patch.object(combined, 'inspect', side_effect=inspection), \
                     mock.patch.object(combined, 'retained', side_effect=diagnostic):
                    rows = combined.run(split, model)
                self.assertEqual(rows['c']['inspection'], 'failed')
                self.assertEqual(rows['c']['error_type'], 'RuntimeError')
                self.assertIn('original', rows['c']['error'])
                self.assertEqual(rows['cpp']['inspection'], 'passed')
                if phase == 'diagnostic':
                    self.assertEqual(rows['c']['diagnostic_error_type'], 'LookupError')
                    self.assertEqual(rows['c']['diagnostic_error'], 'diagnostic original')

    def test_valid_matrix(self):
        probe.check_models(sample())

    def test_wrong_profile_or_witness_rejected(self):
        for mutation in ('profile', 'witness', 'duplicate', 'report', 'missing'):
            data = copy.deepcopy(sample())
            if mutation == 'profile':
                data['cases'][0]['links'][0].update(hex=data['reference_hex'], matches_reference=True)
            elif mutation == 'witness':
                data['cases'][1]['links'][1].update(hex=data['reference_hex'], matches_reference=True)
            elif mutation == 'duplicate':
                data['cases'][0] = copy.deepcopy(data['cases'][1])
            elif mutation == 'report':
                data['cases'][0]['links'][0]['matches_reference'] = True
            else:
                data['cases'].pop()
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                probe.check_models(data)

    def test_tampered_probe_rejected(self):
        with self.assertRaises(ValueError):
            probe.load(probe.SPLIT, b'not the pinned probe')

    def test_split_guards(self):
        module = probe.load(probe.SPLIT, probe.SPLIT.read_bytes())
        raw = module.SRC.read_bytes()
        result = module.split(raw)
        self.assertNotIn(module.BLOCK, result)
        for altered in (raw + b' ', raw.replace(module.BLOCK, b''), raw + module.BLOCK):
            with self.assertRaises(ValueError):
                module.split(altered)


if __name__ == '__main__':
    unittest.main()
