import base64
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / 'observe.py'
spec = importlib.util.spec_from_file_location('turn6_observe', SCRIPT)
observe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observe)

# These are fixed independently of the implementation's EXPECTED_* constants.
A = '.text.tsl9_feature_external_10944'
B = '.text.tsl9_feature_state_records_block_10bde'
S = 'tsl9_feature_state_records_provider_105c4'
T = '.text.' + S
DEF = [
    (A, 8, 23, 0, S, 1, 2, 0, 0, ('section', T, 0)),
    (A, 12, 24, 0, '.Lfeature_state_records_literal_1094c', 0, 0, 0, 0, ('section', A, 8)),
    (A, 18, 17, 0, 'tsl9_feature_external_1083c', 1, 0, 0, 0, ('UND', None, 0)),
    (B, 6, 23, 0, S, 1, 2, 0, 0, ('section', T, 0)),
    (B, 10, 24, 0, '.Lfeature_state_records_literal_10be4', 0, 0, 0, 0, ('section', B, 6)),
    (B, 24, 45, 0, 'tsl9_feature_state_records_block_10bbe', 1, 2, 0, 0, ('section', '.text.tsl9_feature_state_records_block_10bbe', 0)),
]
UNDEF = [
    (A, 8, 23, 0, S, 1, 0, 0, 0, ('UND', None, 0)),
    (A, 12, 24, 0, '.Lfeature_state_records_literal_1094c', 0, 0, 0, 0, ('section', A, 8)),
    (A, 18, 17, 0, 'tsl9_feature_external_1083c', 1, 0, 0, 0, ('UND', None, 0)),
    (B, 6, 23, 0, S, 1, 0, 0, 0, ('UND', None, 0)),
    (B, 10, 24, 0, '.Lfeature_state_records_literal_10be4', 0, 0, 0, 0, ('section', B, 6)),
    (B, 24, 45, 0, 'tsl9_feature_state_records_block_10bbe', 1, 2, 0, 0, ('section', '.text.tsl9_feature_state_records_block_10bbe', 0)),
]

# Run in a child so the mocked I/O cannot affect the test runner. Capture actual
# compiler operands and outputs while the real temporary directory still exists.
HARNESS = r'''
import base64, importlib.util, json, pathlib, subprocess, sys
from unittest.mock import patch
spec = importlib.util.spec_from_file_location('obs', sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
scenario = sys.argv[2]
real_read, real_run = pathlib.Path.read_bytes, subprocess.run
calls = []; captures = {}; source_reads = 0
enc = lambda b: base64.b64encode(b).decode('ascii')
def read(path):
    global source_reads
    data = real_read(path)
    if path == m.SOURCE:
        source_reads += 1
        if scenario == 'corrupt' or (scenario == 'late' and source_reads == 2):
            return data + b'corruption'
    return data
def run(cmd, **kwargs):
    calls.append(cmd)
    if scenario == 'corrupt':
        raise AssertionError('subprocess called for corrupted input')
    result = real_run(cmd, **kwargs)
    if '-c' in cmd and result.returncode == 0:
        src = pathlib.Path(cmd[cmd.index('-c') + 1])
        obj = pathlib.Path(cmd[cmd.index('-o') + 1])
        captures[obj.name] = {'source': enc(real_read(src)), 'object': enc(real_read(obj))}
    return result
with patch.object(pathlib.Path, 'read_bytes', read), patch.object(m.subprocess, 'run', run):
    record = m.run_split()
print(json.dumps({'record': record, 'calls': len(calls), 'captures': captures, 'source_reads': source_reads}))
'''


def child(scenario):
    proc = subprocess.run([sys.executable, '-c', HARNESS, str(SCRIPT), scenario],
                          capture_output=True, text=True, timeout=180, check=True)
    return json.loads(proc.stdout)


class SplitCallerTests(unittest.TestCase):
    def test_cli_normal_and_optimized(self):
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                p = subprocess.run([sys.executable, *flags, str(SCRIPT)], capture_output=True, text=True, timeout=180)
                self.assertEqual(p.returncode, 1, p.stderr)
                result = json.loads(p.stdout)
                self.assertIs(result['passed'], False)
                for key in ('actual_split_caller_reloc_checks_passed', 'split_compile_succeeded', 'non_target_alloc_match', 'symbol_check'):
                    self.assertIs(result[key], True)
                self.assertEqual(set(result['modes']), {'c', 'cpp'})
                for mode in ('c', 'cpp'):
                    comparison = result['modes'][mode]['caller_relocations']['comparison']
                    self.assertEqual(comparison['definition'], json.loads(json.dumps(DEF)))
                    self.assertEqual(comparison['undefined'], json.loads(json.dumps(UNDEF)))

    def test_real_compiler_objects_and_mutations(self):
        result = child('capture')
        record = result['record']
        self.assertEqual(result['calls'], 8)
        self.assertIs(record['actual_split_caller_reloc_checks_passed'], True)
        self.assertIs(record['passed'], False)
        source = observe.SOURCE.read_bytes()
        self.assertEqual(source.count(observe.BLOCK), 1)
        expected_split = source.replace(observe.BLOCK, observe.DECL, 1)
        self.assertEqual(set(result['captures']), {f'{m}-{v}.o' for m in ('c', 'cpp') for v in ('original', 'split')})
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                objects = {}
                for variant, expected_source in (('original', source), ('split', expected_split)):
                    capture = result['captures'][f'{mode}-{variant}.o']
                    self.assertEqual(base64.b64decode(capture['source']), expected_source)
                    objects[variant] = base64.b64decode(capture['object'])
                    self.assertEqual(observe.digest(objects[variant]), record['modes'][mode][variant]['compile']['object_sha256'])
                self.assertNotEqual(objects['original'], objects['split'])
                original = observe.parse(objects['original'], 'def')
                split = observe.parse(objects['split'], 'undef')
                self.assertEqual(original['caller_bytes'], split['caller_bytes'])
                self.assertEqual(set(original['caller_bytes']), {A, B})
                self.assertEqual([r['canonical'] for r in original['relocs']], DEF)
                self.assertEqual([r['canonical'] for r in split['relocs']], UNDEF)
                self.assertEqual((original['target']['kind'], original['target']['type'], original['target']['size']), (('section', T), 2, 12))
                self.assertEqual((split['target']['kind'], split['target']['type'], split['target']['size']), (('UND', None), 0, 0))
                for variant in ('original', 'split'):
                    actual = record['modes'][mode]['caller_relocations']['mutations'][variant]
                    expected = []
                    for section in (A, B):
                        for typ in (23, 24):
                            for kind in ('type', 'offset', 'symbol_index', 'addend', 'instruction') + (('anchor_other',) if typ == 24 else ()):
                                error = {'type': 'unsupported relocation type', 'instruction': 'caller instruction mismatch'}.get(kind, 'caller relocation mismatch')
                                expected.append({'section': section, 'relocation_type': typ, 'mutation': kind, 'rejection': error})
                    for section, typ in ((A, 24), (A, 17), (B, 24), (B, 45)):
                        expected.append({'section': section, 'relocation_type': typ, 'mutation': 'symbol_type', 'rejection': 'caller relocation mismatch'})
                    expected.append({'mutation': 'target_symbol_type', 'rejection': 'target symbol mismatch'})
                    self.assertEqual(len(actual), 27)
                    self.assertEqual(actual, expected)

    def test_late_posthash_failure_clears_results(self):
        result = child('late')
        record = result['record']
        self.assertEqual(result['calls'], 8)
        self.assertEqual(len(result['captures']), 4)
        self.assertGreaterEqual(result['source_reads'], 2)
        self.assertEqual(record['error'], 'input changed during observation')
        self.assertIs(record['passed'], False)
        for key in ('actual_split_caller_reloc_checks_passed', 'split_compile_succeeded', 'non_target_alloc_match', 'symbol_check'):
            self.assertIs(record[key], False)
        self.assertEqual(record['modes'], {})
        self.assertNotIn('replacement', record)
        self.assertNotEqual(record['pre']['source'], observe.digest(observe.SOURCE.read_bytes() + b'corruption'))

    def test_corrupt_pinned_input_before_subprocess(self):
        result = child('corrupt')
        self.assertEqual(result['calls'], 0)
        self.assertEqual(result['captures'], {})
        self.assertEqual(result['record']['error'], 'pinned input mismatch')
        self.assertIs(result['record']['actual_split_caller_reloc_checks_passed'], False)
        self.assertEqual(result['record']['modes'], {})


if __name__ == '__main__':
    unittest.main()
