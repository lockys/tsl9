import importlib.util
import json
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'analysis/wch-resident-candidate-2026-10-21/carrier-dec2023'
spec = importlib.util.spec_from_file_location('sparse_resident_evidence', ROOT / 'scripts/sparse_resident_evidence.py')
evidence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evidence)

class SparseEvidenceTests(unittest.TestCase):
    def test_real_fixed_hex_and_all_segments(self):
        segments = evidence.validate(ROOT, REF.resolve())
        self.assertEqual((segments[-1]['start'], segments[-1]['end_exclusive'], segments[-1]['bytes']), (0x6eaa4, 0x6eb2c, 136))

    def test_corrupted_inputs_rejected(self):
        original = Path.read_bytes
        for target in ('wchble_rom.hex', 'source-map.json', 'REFERENCE-CANDIDATE-ONLY-0006EAA4-0006EB2C.bin'):
            def corrupt(path):
                data = original(path)
                return data[:-1] + bytes([data[-1] ^ 1]) if path.name == target else data
            with self.subTest(target=target), patch.object(Path, 'read_bytes', corrupt), self.assertRaises(ValueError):
                evidence.validate(ROOT, REF.resolve())

    def test_strict_hex_parser_rejects_overlap_checksum_overflow_and_missing_eof(self):
        parser = runpy.run_path(str(REF / 'intel_hex.py'))
        record, parse = parser['make_record'], parser['parse']
        eof = record(1)
        data = record(0, 0, b'ab')
        cases = {
            'duplicate': [data, data, eof],
            'overlap': [data, record(0, 1, b'c'), eof],
            'checksum': [data[:-2] + b'00', eof],
            'offset_overflow': [record(0, 0xffff, b'ab'), eof],
            'absolute_overflow': [record(4, data=b'\xff\xff'), record(0, 0xffff, b'ab'), eof],
            'missing_eof': [data],
        }
        for name, rows in cases.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                parse(b'\n'.join(rows) + b'\n')
        self.assertEqual(parse(b'\n'.join([record(0, 0, b'a'), record(0, 2, b'b'), eof]))['segments'], [(0, b'a'), (2, b'b')])

    def test_git_blob_pin_is_independent(self):
        with patch.object(evidence, 'HEX_GIT_BLOB', '0' * 40), self.assertRaisesRegex(ValueError, 'HEX hash'):
            evidence.validate(ROOT, REF.resolve())

    def test_rehashed_contaminated_tail_rejected(self):
        original = Path.read_bytes
        m = json.loads(original(REF / 'source-map.json'))
        name = m['segments'][-1]['path']
        data = original(REF / name)
        contaminated = bytes([data[0] ^ 1]) + data[1:]
        m['segments'][-1]['sha256'] = evidence.hashlib.sha256(contaminated).hexdigest()
        forged = json.dumps(m).encode()
        def replace(path):
            if path.name == 'source-map.json': return forged
            if path.name == name: return contaminated
            return original(path)
        with patch.object(Path, 'read_bytes', replace), patch.object(evidence, 'MAP_SHA', evidence.hashlib.sha256(forged).hexdigest()), self.assertRaisesRegex(ValueError, 'differs from HEX'):
            evidence.validate(ROOT, REF.resolve())

    def test_forged_map_cannot_add_gap_or_reorder_overlap(self):
        original = Path.read_bytes
        raw_map = original(REF / 'source-map.json')
        for mutation in ('gap', 'overlap'):
            m = json.loads(raw_map)
            if mutation == 'gap':
                m['segments'][-1]['end_exclusive'] += 4
                m['segments'][-1]['bytes'] += 4
            else:
                m['segments'][1]['start'] = m['segments'][0]['start']
                m['segments'][1]['end_exclusive'] = m['segments'][0]['start'] + m['segments'][1]['bytes']
            forged = json.dumps(m).encode()
            def replace(path):
                return forged if path.name == 'source-map.json' else original(path)
            # Simulate a re-pinned but malicious manifest; semantic checks must still reject it.
            with self.subTest(mutation=mutation), patch.object(Path, 'read_bytes', replace), patch.object(evidence, 'MAP_SHA', evidence.hashlib.sha256(forged).hexdigest()), self.assertRaises(ValueError):
                evidence.validate(ROOT, REF.resolve())

if __name__ == '__main__':
    unittest.main()
