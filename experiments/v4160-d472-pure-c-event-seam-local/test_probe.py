import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
import probe

probe.initialize()


def fixture():
    sec = {'index': 2, 'name': probe.combined.SECTION, 'type': 1, 'flags': 6, 'size': 10, 'align': 2, 'entsize': 0, 'address': 0, 'link': 0, 'info': 0}
    e = SimpleNamespace(header=[1], program_headers=[], sections=[{'name':''}, {'name':'.caller','size':8,'type':1,'flags':6}, sec], symbols=[
        {'index':0,'name':probe.event.CALLER,'section':1,'info':0x12,'value':0,'size':8,'other':0},
        {'index':1,'name':probe.event.ALIAS,'section':2,'info':16,'value':0,'size':0,'other':0},
        {'index':2,'name':probe.event.TARGET,'section':2,'info':0x12,'value':0,'size':10,'other':0},
        {'index':3,'name':'witness','section':0,'info':0x10,'value':0,'size':0,'other':2},
        {'index':4,'name':'$d.2','section':0xfff1,'info':0,'value':0,'size':0,'other':0},
    ], relocations=[{'section':1,'offset':4,'type':17,'symbol':1,'addend':0}, {'section':2,'offset':0,'type':26,'symbol':3,'addend':0}, {'section':2,'offset':4,'type':27,'symbol':3,'addend':0}])
    e.section = lambda name: e.sections[2] if name == probe.combined.SECTION else None
    e.data = lambda section: probe.combined.EXPECTED_BYTES if section['index'] == 2 else bytes.fromhex('00000000ef000000')
    e.sections[1]['index'] = 1
    return e


class SeamTests(unittest.TestCase):
    def test_success_and_controls(self):
        e = fixture(); probe.event.linked(e); probe.candidate(e)
        for mutation, expected in [
            (lambda x: x.symbols[2].update(section=0), 'provider not defined global'),
            (lambda x: x.symbols[1].update(value=1), 'alias/provider mismatch'),
            (lambda x: x.relocations.pop(0), 'caller JAL relocation count'),
            (lambda x: x.relocations[0].update(type=18), 'caller JAL relocation count')]:
            m = copy.deepcopy(e); mutation(m)
            probe.event.negative('control', expected, lambda: probe.event.linked(m))
        m = copy.deepcopy(e); m.relocations[1]['type'] = 27
        probe.event.negative('witness', 'candidate witness relocations', lambda: probe.candidate(m))

    def test_caller_and_provider_function_guards(self):
        for symbol, section in ((0, 1), (2, 2)):
            for change, expected in (
                (lambda e: e.symbols[symbol].update(info=0x10), 'not a defined global function'),
                (lambda e: e.sections[section].update(type=8), 'function section not executable PROGBITS'),
                (lambda e: e.sections[section].update(flags=2), 'function section not executable PROGBITS'),
                (lambda e: e.symbols[symbol].update(size=0), 'function extent out of bounds'),
                (lambda e: e.symbols[symbol].update(size=e.sections[section]['size'] + 1), 'function extent out of bounds'),
            ):
                e = fixture(); change(e)
                with self.subTest(symbol=symbol, expected=expected):
                    with self.assertRaises(ValueError) as caught:
                        probe.event.linked(e)
                    self.assertEqual(str(caught.exception), expected)

    def test_witness_and_provider_fail_closed(self):
        for mutation, expected in [
            (lambda x: x.symbols[3].update(other=0), 'witness identity'),
            (lambda x: x.symbols.append(dict(x.symbols[2])), 'symbol count'),
            (lambda x: x.symbols[2].update(size=9), 'candidate provider section'),
            (lambda x: x.relocations[1].update(addend=1), 'candidate witness relocations')]:
            m = fixture(); mutation(m)
            with self.assertRaisesRegex(ValueError, expected): probe.candidate(m)

    def test_relocation_evidence_and_target_mutations(self):
        e = fixture(); r, ref, word = probe.event.linked(e)
        row, provider = probe.relocation_evidence(e, r, ref, word)
        self.assertEqual(row['caller']['section_name'], '.caller')
        self.assertEqual(row['referenced_symbol']['index'], 1)
        self.assertEqual(row['referenced_symbol']['value'], 0)
        self.assertEqual(row['effective_target'], {'section': 2, 'section_name': probe.combined.SECTION, 'value': 0})
        self.assertEqual(provider['name'], probe.event.TARGET)
        for mutation in (lambda x: x.relocations[0].update(addend=1),
                         lambda x: x.relocations[0].update(symbol=0)):
            m = fixture(); mutation(m)
            with self.assertRaisesRegex(ValueError, 'JAL effective target mismatch'): probe.event.linked(m)

    def test_environment_and_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'input'; p.write_bytes(b'actual')
            self.assertEqual(probe.digest_file(p), hashlib.sha256(b'actual').hexdigest())
            p.write_bytes(b'changed')
            self.assertNotEqual(probe.digest_file(p), hashlib.sha256(b'actual').hexdigest())
            os.environ['SEAM_SENTINEL'] = 'secret'
            try:
                env = probe.tool_environment(tmp)
                self.assertNotIn('SEAM_SENTINEL', env)
                self.assertEqual(env['TMP'], tmp)
            finally: del os.environ['SEAM_SENTINEL']

    def test_dependency_and_command_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp); a = d / 'a'; b = d / 'b'; extra = d / 'extra'
            for p in (a, b, extra): p.write_bytes(p.name.encode())
            rows = probe.checked_dependencies('unit.o: '+str(a)+' '+str(b), a, b)
            self.assertEqual(rows[0]['sha256'], hashlib.sha256(b'a').hexdigest())
            with self.assertRaisesRegex(ValueError, 'unexpected dependency closure'):
                probe.checked_dependencies('unit.o: '+str(a)+' '+str(extra), a, b)
            commands = []
            args = [sys.executable, '-c', 'import sys; sys.exit(7)']
            with self.assertRaisesRegex(ValueError, 'command failed'):
                probe.run_command(args, d, probe.tool_environment(tmp), commands)
            self.assertEqual(commands[0]['argv'], args)
            self.assertEqual(commands[0]['returncode'], 7)

    def test_module_load_errors_are_structured(self):
        source = Path(probe.__file__).read_text(encoding='utf-8')
        original = next(iter(probe.PINS))
        with tempfile.TemporaryDirectory() as tmp:
            for name, contents in [('missing.py', None), ('changed.py', 'changed')]:
                module = Path(tmp) / name
                if contents is not None: module.write_text(contents)
                script = Path(tmp) / 'probe.py'
                script.write_text(source.replace(original, module.as_posix(), 1), encoding='utf-8')
                p = subprocess.run([sys.executable, '-B', str(script)], capture_output=True, text=True)
                self.assertNotEqual(p.returncode, 0)
                self.assertEqual(p.stdout, '')
                result = json.loads(p.stderr)
                self.assertEqual(result['status'], 'ERROR_FAIL_CLOSED')
                self.assertEqual(result['error_type'], 'FileNotFoundError' if contents is None else 'ValueError')
                self.assertIn(module.name, result['error'])
                if contents is not None:
                    self.assertIn('module hash mismatch', result['error'])

    def test_mapping_abs_and_references_are_raw(self):
        e = fixture(); e.relocations.append({'section':1,'offset':0,'type':1,'symbol':4,'addend':3})
        rows = probe.mappings(e)
        self.assertEqual(rows[0]['owner'], 'ABS')
        self.assertEqual(rows[0]['name'], '$d.2')
        self.assertEqual(rows[0]['references'], [{'section':'.caller','offset':0,'type':1,'addend':3}])

    def test_negative_requires_exact_reason(self):
        with self.assertRaisesRegex(ValueError, 'different'):
            probe.event.negative('control','expected',lambda: probe.need(False,'different'))
        with self.assertRaisesRegex(ValueError, 'unexpectedly passed'):
            probe.event.negative('control','expected',lambda: None)

if __name__ == '__main__': unittest.main()
