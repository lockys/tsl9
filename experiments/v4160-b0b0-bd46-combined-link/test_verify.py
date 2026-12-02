#!/usr/bin/env python3
"""Independent synthetic fixtures; no target execution."""
import contextlib
import copy
import hashlib
import importlib.util
import io
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from types import SimpleNamespace

spec = importlib.util.spec_from_file_location('combined_verify', Path(__file__).with_name('verify.py'))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def dependencies():
    decoded = v.load(v.ROOT / 'experiments/v4160-b0b0-decoded-reference-link/verify.py',
                     '43e58a75ed24b59eef371ff675c743d51aeab6e52511e56835ff55c680181479', 'decoded_test')
    ref = decoded.load_pinned(decoded.REFERENCE, decoded.REFERENCE_SHA, 'ref_test')
    bd = v.load(v.ROOT / 'experiments/v4160-bd46-symbolic-c/verify.py',
                '7ac1fbac0030863ce2114789816528eb33d8bc2b2c9f42a0273618b5fb3f6f88', 'bd_test')
    parser = bd.pinned(v.ROOT / 'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py',
                       '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141')
    ns = {}
    exec(compile(parser, '<pinned parser>', 'exec'), ns)
    return ref, bd, ns['ELF']


def fixture():
    # 68 disjoint selected regions totaling 910 bytes, and an independent
    # provider. This ELF is synthetic, not derived from the reference BIN.
    regions = [dict(name='r%02d' % i, start=0x10000 + i * 0x40,
                    end=0x10000 + i * 0x40 + (44 if i == 66 else 13),
                    bytes=44 if i == 66 else 13) for i in range(67)]
    regions.append(dict(name='callsite', start=0xf030, end=0xf038, bytes=8))
    extra = dict(name=v.BD, start=v.ADDR, end=v.ADDR + 10, bytes=10)
    witness = {'w%02d' % i: 0x20001000 + i * 4 for i in range(17)}
    witness.update(destination=0x2000beeb, **{v.FLAG: v.VALUE})
    image = bytearray(76800)
    image[v.ADDR-v.BASE:v.ADDR-v.BASE+10] = v.REFERENCE
    image[0xf034-v.BASE:0xf038-v.BASE] = bytes.fromhex('efc03fd1')
    section_names = b'\0'
    def addname(buf, name):
        off = len(buf)
        return buf + name.encode('ascii') + b'\0', off
    names = []
    for r in regions + [extra]:
        section_names, n = addname(section_names, '.text.' + r['name'])
        names.append(n)
    for n in ('.strtab', '.symtab', '.shstrtab'):
        section_names, off = addname(section_names, n)
        names.append(off)
    strings = b'\0'
    syms = [struct.pack('<IIIBBH', 0, 0, 0, 0, 0, 0)]
    for i, r in enumerate(regions + [extra], 1):
        strings, off = addname(strings, r['name'])
        syms.append(struct.pack('<IIIBBH', off, r['start'], r['bytes'], 0x12, 0, i))
    for name, value in witness.items():
        strings, off = addname(strings, name)
        syms.append(struct.pack('<IIIBBH', off, value, 0, 0x10, 0, 0xfff1))
    data = bytearray(52)
    rows = [(0,) * 10]
    def section(no, typ, flags, addr, content, link=0, entsize=0):
        at = len(data)
        data.extend(content)
        rows.append((no, typ, flags, addr, at, len(content), link, 0, 1, entsize))
    for i, r in enumerate(regions + [extra]):
        section(names[i], 1, 6, r['start'], image[r['start']-v.BASE:r['end']-v.BASE])
    stridx = len(rows)
    section(names[69], 3, 0, 0, strings)
    section(names[70], 2, 0, 0, b''.join(syms), stridx, 16)
    shstridx = len(rows)
    section(names[71], 3, 0, 0, section_names)
    shoff = len(data)
    for row in rows:
        data.extend(struct.pack('<10I', *row))
    struct.pack_into('<16sHHIIIIIHHHHHH', data, 0, b'\x7fELF\x01\x01\x01' + b'\0'*9,
                     2, 243, 1, 0, 0, shoff, 1, 52, 0, 0, 40, len(rows), shstridx)
    return bytes(data), regions, bytes(image), witness


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref, cls.bd, cls.ELF = dependencies()

    def parsed(self):
        raw, regions, image, witness = fixture()
        class Snapshot:
            def read_bytes(self):
                return raw
        self.ref.preflight_elf(raw)
        return self.ELF(Snapshot()), regions, image, witness

    def check(self, elf, regions, image, witness):
        with contextlib.redirect_stdout(io.StringIO()):
            v.final_checks(self.ref, elf, regions, image, witness)

    def test_positive_synthetic_elf(self):
        with contextlib.redirect_stdout(io.StringIO()):
            receipt = v.final_checks(self.ref, *self.parsed())
        self.assertEqual(len(receipt['comparisons']), 69)
        self.assertEqual(receipt['totals'], dict(matched=920, mismatched=0, missing=0))
        self.assertEqual(receipt['target_func']['name'], v.BD)
        self.assertEqual(receipt['data_witness']['name'], v.FLAG)
        self.assertEqual(receipt['unresolved'], [])
        self.assertEqual(set(receipt['forbidden_sections']), {'REL', 'RELA', 'RELR', 'DYNSYM'})
        self.assertTrue(all(not x for x in receipt['forbidden_sections'].values()))
        self.assertEqual(v.jal_target(bytes.fromhex('efc03fd1'), 0xf034), 0xbd46)

    def test_bad_function_and_section(self):
        for target, field, bad in [('symbol', 'index', 0xfff1), ('symbol', 'value', v.ADDR+2),
                                   ('symbol', 'size', 9), ('symbol', 'info', 0x10),
                                   ('section', 'address', v.ADDR+2), ('section', 'size', 9),
                                   ('section', 'type', 8), ('section', 'flags', 2)]:
            with self.subTest(target=target, field=field):
                elf, regions, image, witness = self.parsed()
                item = v.one(elf.symbols if target == 'symbol' else elf.sections,
                             v.BD if target == 'symbol' else '.text.' + v.BD)
                item[field] = bad
                with self.assertRaises(ValueError):
                    self.check(elf, regions, image, witness)

    def test_missing_duplicate_extra_and_wrong_witness(self):
        for change in ('missing', 'duplicate', 'extra', 'flag', 'external'):
            with self.subTest(change=change):
                elf, regions, image, witness = self.parsed()
                sym = v.one(elf.symbols, v.BD)
                if change == 'missing': elf.symbols.remove(sym)
                if change == 'duplicate': elf.symbols.append(copy.copy(sym))
                if change == 'extra': elf.symbols.append(dict(name='extra', info=0x10, other=0, index=0xfff1, value=1, size=0))
                if change == 'flag': v.one(elf.symbols, v.FLAG)['value'] += 1
                if change == 'external': v.one(elf.symbols, 'w00')['value'] += 1
                with self.assertRaises(ValueError): self.check(elf, regions, image, witness)

    def test_bytes_and_jal_changes(self):
        for addr in (v.ADDR, 0x10000, 0xf034):
            with self.subTest(addr=hex(addr)):
                elf, regions, image, witness = self.parsed()
                sec = next(s for s in elf.sections if s['flags'] & 2 and s['address'] <= addr < s['address'] + s['size'])
                raw = bytearray(elf.raw)
                raw[sec['offset'] + addr - sec['address']] ^= 1
                elf.raw = bytes(raw)
                with self.assertRaises(ValueError): self.check(elf, regions, image, witness)
        # Even matching BIN/ELF bytes are not enough if the JAL resolves elsewhere.
        elf, regions, image, witness = self.parsed()
        sec = v.one(elf.sections, '.text.callsite')
        raw, changed_image = bytearray(elf.raw), bytearray(image)
        raw[sec['offset']+4:sec['offset']+8] = bytes.fromhex('ef000000')
        changed_image[0xf034-v.BASE:0xf038-v.BASE] = bytes.fromhex('ef000000')
        elf.raw = bytes(raw)
        with self.assertRaisesRegex(ValueError, 'f034 JAL'):
            self.check(elf, regions, bytes(changed_image), witness)
        with self.assertRaises(ValueError): v.jal_target(b'\x00'*4, 0xf034)
        self.assertNotEqual(v.jal_target(bytes.fromhex('efc03fd1'), 0xf036), v.ADDR)

    def test_forbidden_section_and_headers(self):
        for typ in (4, 9, 11, 19):
            elf, regions, image, witness = self.parsed()
            v.one(elf.sections, '.strtab')['type'] = typ
            with self.subTest(typ=typ), self.assertRaises(ValueError): self.check(elf, regions, image, witness)
        raw, _, _, _ = fixture()
        altered = bytearray(raw); struct.pack_into('<I', altered, 24, 2)
        with self.assertRaises(ValueError): self.ref.check_headers(bytes(altered))
        altered = bytearray(raw)
        struct.pack_into('<I', altered, 28, len(altered))
        struct.pack_into('<HH', altered, 42, 32, 1)
        altered.extend(struct.pack('<8I', 1, 0, 0, 0, 0, 0, 0, 0))
        with self.assertRaisesRegex(ValueError, 'PT_LOAD'): self.ref.check_headers(bytes(altered))

    def test_bd46_anchor_mutation(self):
        sec = dict(index=1, name='.leaf', type=1, flags=6, address=0, size=10)
        syms = [dict(index=0, name='', value=0, size=0, info=0, other=0, section=0),
                dict(index=1, name=v.BD, value=0, size=10, info=0x12, other=0, section=1),
                dict(index=2, name=v.FLAG, value=0, size=0, info=0x10, other=0, section=0),
                dict(index=3, name='.Lanchor', value=0, size=0, info=0, other=0, section=1)]
        class Obj:
            header = [1, 243, 1, 0]
            program_headers = []
            sections = [dict(index=0, type=0), sec, dict(index=2, type=3),
                        dict(index=3, type=2, entsize=16, size=64, link=2),
                        dict(index=4, type=4, info=1, size=24)]
            symbols = syms
            relocations = [dict(section=1, offset=0, type=23, symbol=2, addend=0),
                           dict(section=1, offset=4, type=24, symbol=3, addend=0)]
            def section(self, name): return sec
        obj = Obj()
        self.bd.check_object(obj)
        syms[3]['value'] = 4
        with self.assertRaisesRegex(ValueError, 'anchor'): self.bd.check_object(obj)

    def isolated_preflight(self):
        # All external inputs/tool checks are mocked; the actual decoded_witness
        # implementation still consumes decoder.verify's result in v.run.
        decoded_real = v.load(v.ROOT / 'experiments/v4160-b0b0-decoded-reference-link/verify.py',
                              '43e58a75ed24b59eef371ff675c743d51aeab6e52511e56835ff55c680181479', 'decoded_fixture')
        external = decoded_real.EXTERNAL
        values = {name: 0x10000 + 4*i for i, name in enumerate(sorted(external - {v.BD}))}
        values[v.BD] = v.ADDR
        values['destination'] = 0x2000beeb
        image = bytes(76800)
        stack = contextlib.ExitStack()
        tmp = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(mock.patch.object(v, 'ROOT', tmp))
        for name in ('source', 'origin', 'manifest', 'rela', 'comment', 'leaf', 'spec'):
            (tmp / name).write_bytes(b'input')
        (tmp / 'bin').write_bytes(image)
        decoder = mock.Mock()
        decoder.verify.return_value = {'passed': True, 'external_targets':
                                       {k: {'address': values[k]} for k in external}}
        decoder.parse_spec.return_value = {'regions': []}
        ref = SimpleNamespace(EXTERNAL=external, STRICT_SHA=decoded_real.STRICT_SHA,
                              STRICT=Path('strict'), run_modes=self.ref.run_modes,
                              witnesses=mock.Mock(return_value=values))
        p = mock.Mock(SOURCE='source', ORIGIN='origin', MANIFEST=tmp / 'manifest',
                      RELA_GUARD=tmp / 'rela', RELA_GUARD_SHA='guard',
                      FLAGS_SCRIPT=Path('flags'), FLAGS_SHA='flags', PARSER=Path('parser'), PARSER_SHA='parser')
        p.split.return_value = b'split'
        p.load_pinned.return_value = SimpleNamespace(flags=lambda *x: [], ELF=object)
        q = mock.Mock(PARTIAL='unused', COMMENT_GUARD=tmp / 'comment', COMMENT_GUARD_SHA='guard',
                      LEAF=tmp / 'leaf', LEAF_SHA='leaf', CLANG_SHA='clanghash', LLD_SHA='lldhash')
        q.load_previous.return_value = p
        q.checked.return_value = b'leaf'
        layout = mock.Mock(SPEC_PATH=tmp / 'spec', BIN_PATH=tmp / 'bin')
        layout.validate_windows.return_value = []
        layout.source_inventory.return_value = []
        strict = mock.Mock(PARTIAL=Path('partial'), PARTIAL_SHA='partial', LAYOUT=Path('layout'), LAYOUT_SHA='layout')
        strict.load.side_effect = lambda path, sha, name: {'partial': q, 'layout': layout}[name]
        bd = mock.Mock(SOURCE_SHA='bd', BIN_SHA=hashlib.sha256(image).hexdigest())
        bd.pinned.return_value = b'bd'
        decoded = SimpleNamespace(REFERENCE=Path('ref'), REFERENCE_SHA='ref', DECODER=Path('decoder'),
                                  DECODER_SHA='decoder', STRICT_SHA=decoded_real.STRICT_SHA, EXTERNAL=external,
                                  load_pinned=lambda path, sha, name: {'reference': ref, 'decoder': decoder, 'strict': strict}[name],
                                  decoded_witness=decoded_real.decoded_witness)
        stack.enter_context(mock.patch.object(v, 'load', side_effect=lambda path, digest, name: {'decoded': decoded, 'bdcheck': bd}[name]))
        return stack, decoder, q, values

    def test_failed_mode_not_success(self):
        for failing in ('c', 'cpp'):
            with self.subTest(failing=failing):
                stack, decoder, q, values = self.isolated_preflight()
                calls, out, err = [], io.StringIO(), io.StringIO()
                def run_mode(mode, *args):
                    calls.append(mode)
                    expected = {k: val for k, val in values.items() if k != v.BD}
                    expected[v.FLAG] = v.VALUE
                    self.assertEqual(args[18], expected)
                    if mode == failing: raise ValueError('synthetic failure')
                    return {'mode': mode}
                with stack, mock.patch.object(v, 'run_mode', side_effect=run_mode), \
                     contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    with self.assertRaisesRegex(ValueError, 'one or more language modes failed'):
                        v.run(Path('clang'), Path('lld'))
                self.assertEqual(calls, ['c', 'cpp'])
                self.assertEqual(q.tool.call_count, 2)
                decoder.verify.assert_called_once_with(b'input', bytes(76800))
                self.assertIn(failing + ': FAIL: synthetic failure', err.getvalue())
                self.assertNotIn('PASS: both modes', out.getvalue())
                self.assertNotIn('"passed":true', out.getvalue())

    def test_decoder_mismatch_stops_before_modes(self):
        stack, decoder, q, values = self.isolated_preflight()
        name = next(k for k in values if k not in (v.BD, 'destination'))
        decoder.verify.return_value['external_targets'][name]['address'] += 2
        with stack, mock.patch.object(v, 'run_mode') as mode:
            with self.assertRaisesRegex(ValueError, 'spec/decoded mismatch'):
                v.run(Path('clang'), Path('lld'))
        decoder.verify.assert_called_once_with(b'input', bytes(76800))
        mode.assert_not_called()

    def test_bad_tool_isolated_hits_actual_hash_check(self):
        # Exercise the pinned q.tool itself, while isolating all earlier checks.
        strict_module = v.load(v.ROOT / 'experiments/v4160-b0b0-combined-strict-link/verify.py',
                               'b064147def4b10a016108c834174720572708a9ac11941863c32502827cfb1c1', 'strict_test')
        real_q = strict_module.load(strict_module.PARTIAL, strict_module.PARTIAL_SHA, 'partial_test')
        with tempfile.TemporaryDirectory() as tmp:
            tool = Path(tmp) / 'tool'
            tool.write_bytes(b'correct tool bytes')
            expected = hashlib.sha256(b'correct tool bytes').hexdigest()
            real_q.tool(tool, expected)  # The same expected hash accepts the actual bytes.
            tool.write_bytes(b'wrong tool bytes')
            stack, decoder, q, values = self.isolated_preflight()
            q.tool.side_effect = real_q.tool
            q.CLANG_SHA = expected
            with stack, self.assertRaisesRegex(ValueError, 'tool .*SHA-256 mismatch'):
                v.run(tool, tool)
            q.tool.assert_called_once_with(tool, expected)
            decoder.verify.assert_not_called()
            tool.write_bytes(b'correct tool bytes')
            real_q.tool(tool, expected)

    def test_cli_rejects_bad_tool(self):
        command = [sys.executable, '-I', '-S', '-B']
        if sys.flags.optimize:
            command.append('-O')
        command += [str(v.HERE / 'verify.py'), '--clang', sys.executable, '--lld', sys.executable]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertRegex(result.stderr, r'FAIL: tool .*SHA-256 mismatch')
        self.assertNotIn('PASS: both modes', result.stdout)

    def test_bounded_bin_and_generated_elf(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'input'
            for size, accepted in ((v.BIN_SIZE - 1, False), (v.BIN_SIZE, True), (v.BIN_SIZE + 1, False)):
                path.write_bytes(b'x' * size)
                with self.subTest(kind='bin', size=size):
                    if accepted:
                        self.assertEqual(len(v.bounded_read(path, v.BIN_SIZE, exact=True)), size)
                    else:
                        with self.assertRaisesRegex(ValueError, 'file size outside bound'):
                            v.bounded_read(path, v.BIN_SIZE, exact=True)
            for size in (v.ELF_LIMIT, v.ELF_LIMIT + 1):
                path.write_bytes(b'x' * size)
                fake_ref = SimpleNamespace(parse_elf=lambda reader, snapshot: snapshot.read_bytes())
                with self.subTest(kind='elf', size=size):
                    if size == v.ELF_LIMIT:
                        self.assertEqual(len(v.parse_bounded_elf(fake_ref, None, path)), size)
                    else:
                        with self.assertRaisesRegex(ValueError, 'file size outside bound'):
                            v.parse_bounded_elf(fake_ref, None, path)
            stream = mock.MagicMock()
            stream.__enter__.return_value.read.return_value = b'x' * 8
            with mock.patch.object(Path, 'open', return_value=stream):
                with self.assertRaisesRegex(ValueError, 'file size outside bound'):
                    v.bounded_read(path, 7)
            stream.__enter__.return_value.read.assert_called_once_with(8)

    def test_script_keeps_provider_and_no_bd_witness(self):
        # Small fake script producer; the actual script is independently linked by replay.
        class Ref:
            @staticmethod
            def script_for(strict, regions): return 'PHDRS { x PT_NULL; }\nSECTIONS {\n}'
        script = v.script_for(Ref, None, [])
        self.assertIn('KEEP(*(.leaf))', script)
        self.assertIn('0xbd46', script)
        self.assertNotIn('= 0xbd46', script)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() and result.testsRun > 0 else 1)
