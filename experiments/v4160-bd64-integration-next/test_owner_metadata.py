import copy
import json
from pathlib import Path
import subprocess
import struct
import sys
import tempfile
import unittest

import owner_metadata as m


class Fake:
    def __init__(self):
        self.header = [1]
        self.sections = [dict(index=0, name='', flags=0, type=0),
                         dict(index=1, name='.text', flags=2, type=1, align=1, size=1),
                         dict(index=2, name='.symtab', flags=0, type=2, link=4),
                         dict(index=3, name='.llvm_addrsig', flags=0, type=0x6fff4c03, link=2, info=0, align=1, entsize=0, size=1),
                         dict(index=4, name='.strtab', flags=0, type=3),
                         dict(index=5, name='.rela.text', flags=0, type=4, link=2, info=1, align=4, entsize=12, size=12)]
        self.symbols = [dict(index=0, name='', info=0, section=0, value=0, size=0),
                        dict(index=1, name='foo', info=0x12, section=1, value=0, size=1),
                        dict(index=2, name='bar', info=0x10, section=0, value=0, size=0)]
        self.relocations = [dict(section=1, offset=0, type=1, addend=0, symbol=1)]
        self.content = {1: b'X', 3: b'\x01'}
    def data(self, section):
        return self.content[section['index']]


class ProjectionTests(unittest.TestCase):
    def test_invalid(self):
        for raw in (b'\x80', b'\xff\xff\xff\xff\x10'):
            with self.assertRaises(ValueError): m.uleb(raw)
        e = Fake(); e.content[3] = b'\x03'
        with self.assertRaises(ValueError): m.projection(e)
        e = Fake(); e.sections[3]['link'] = 1
        with self.assertRaises(ValueError): m.projection(e)
        e = Fake(); e.symbols[2]['name'] = 'foo'
        with self.assertRaises(ValueError): m.projection(e)

    def test_uleb_boundaries(self):
        self.assertEqual(m.uleb(b'\x00\x7f\x80\x01\xff\xff\xff\xff\x0f'), [0, 127, 128, 0xffffffff])
        for raw in (b'\x80\x00', b'\x81\x00', b'\x80\x80\x00', b'\xff\xff\xff\xff\x1f', b'\x80\x80\x80\x80\x80\x00'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): m.uleb(raw)

    def test_real_elf_symtab_link_mutation(self):
        probe = m.probe
        ns = {'__name__': 'reader'}
        exec(compile((probe.ROOT / probe.READER).read_bytes(), '<reader>', 'exec'), ns)
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            source, obj = d / 'owner.c', d / 'owner.o'
            source.write_bytes((probe.ROOT / probe.SRC).read_bytes())
            spec = json.loads((probe.ROOT / probe.SPEC).read_bytes())
            self.assertEqual(probe.run([probe.CLANG, *spec['flags']['c'], '-c', source, '-o', obj], d)['returncode'], 0)
            raw = bytearray(obj.read_bytes())
            elf = ns['ELF'](raw)
            m.projection(elf)
            symtab = next(s for s in elf.sections if s['type'] == 2)
            # Point sh_link to a PROGBITS section containing the same string
            # bytes, so the legacy reader accepts it despite the wrong type.
            target = next(s for s in elf.sections if s['type'] == 1 and not s['flags'] & 2)
            strings = elf.sections[symtab['link']]
            shoff = struct.unpack_from('<I', raw, 32)[0]
            struct.pack_into('<II', raw, shoff + 40 * target['index'] + 16, strings['offset'], strings['size'])
            struct.pack_into('<I', raw, shoff + 40 * symtab['index'] + 24, target['index'])
            malformed = ns['ELF'](raw)
            with self.assertRaises(ValueError): m.projection(malformed)

    def test_presence_headers_and_privacy(self):
        e = Fake(); e.content[1] = b'secret-private-payload'; e.sections[1]['size'] = len(e.content[1])
        p = m.projection(e)
        output = json.dumps(p)
        self.assertNotIn(e.content[1].decode(), output)
        self.assertNotIn(e.content[1].hex(), output)
        absent = copy.deepcopy(e); absent.sections[3]['name'] = '.other'
        empty = copy.deepcopy(e); empty.content[3] = b''; empty.sections[3]['size'] = 0
        self.assertNotEqual(m.projection(absent)['addrsig'], m.projection(empty)['addrsig'])
        absent = copy.deepcopy(e); absent.sections[5]['type'] = 1; absent.relocations = []
        empty = copy.deepcopy(e); empty.sections[5]['size'] = 0; empty.relocations = []
        self.assertNotEqual(m.projection(absent)['rela_sections'], m.projection(empty)['rela_sections'])
        changed = copy.deepcopy(e); changed.sections[5]['flags'] = 1
        self.assertNotEqual(p['rela_sections'], m.projection(changed)['rela_sections'])
        changed = copy.deepcopy(e); changed.sections[3]['align'] = 8
        self.assertNotEqual(p['addrsig'], m.projection(changed)['addrsig'])

    def test_wrong_symbol_and_bytes(self):
        e = Fake(); baseline = m.projection(e)
        wrong = copy.deepcopy(e); wrong.content[3] = b'\x02'
        self.assertNotEqual(baseline['addrsig'], m.projection(wrong)['addrsig'])
        wrong = copy.deepcopy(e); wrong.relocations[0]['symbol'] = 2
        self.assertNotEqual(baseline['relocations'], m.projection(wrong)['relocations'])
        wrong = copy.deepcopy(e); wrong.content[1] = b'Y'
        self.assertNotEqual(baseline['allocated_sections'], m.projection(wrong)['allocated_sections'])

    def test_fresh_objects_both_modes(self):
        script = Path(__file__).with_name('owner_metadata.py')
        for optimize in ([], ['-O']):
            run = subprocess.run([sys.executable, '-B', *optimize, str(script)], capture_output=True, text=True, timeout=120)
            self.assertEqual(run.returncode, 1)
            self.assertEqual(run.stderr, '')
            report = json.loads(run.stdout)
            self.assertEqual(report['status'], 'INCOMPLETE_FAIL_CLOSED')
            self.assertNotIn(str(Path.home()), run.stdout)
            for lang in ('c', 'cpp'):
                case = report['cases'][lang]
                for form in ('original', 'split'):
                    p = case['objects'][form]['full']
                    self.assertTrue(p['allocated_sections'])
                    self.assertTrue(p['symbols'])
                    self.assertTrue(p['relocations'])
                    self.assertTrue(p['addrsig'])
                self.assertEqual(case['equal_by_projection']['relocations'], True)


if __name__ == '__main__':
    unittest.main()
