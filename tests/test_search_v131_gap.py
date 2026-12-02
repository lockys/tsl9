import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import shutil

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('gap', ROOT / 'scripts/search_v131_gap.py')
gap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gap)


class GapSearch(unittest.TestCase):
    def test_pinned_results(self):
        a, b, c = gap.scan()
        self.assertEqual((a['overlap_bytes'], a['mismatch_bytes']), (191244, 0))
        self.assertEqual((b['overlap_bytes'], b['mismatch_bytes']), (191244, 186680))
        self.assertEqual((c['overlap_bytes'], c['mismatch_bytes']), (0, 0))
        self.assertEqual(b['gap_covered'], [['0x6eb2c', '0x6eb30']])
        self.assertTrue(all(not x['exact_overlap_and_gap'] for x in (a, b, c)))

    def test_comparison_requires_overlap_and_full_gap(self):
        r = {1: 5}
        candidate = {1: 5, **{a: 7 for a in gap.GAP}}
        self.assertTrue(gap.compare(r, candidate)['exact_overlap_and_gap'])
        candidate[1] = 6
        self.assertFalse(gap.compare(r, candidate)['exact_overlap_and_gap'])
        self.assertFalse(gap.compare(r, {a: 7 for a in gap.GAP})['exact_overlap_and_gap'])
        del candidate[min(gap.GAP)]
        self.assertFalse(gap.compare(r, candidate)['exact_overlap_and_gap'])

    def test_discovery_bounded_and_mapping(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in (gap.PARSER, gap.REFERENCE[0]):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, root / path)
            import runpy
            parse = runpy.run_path(str(root / gap.PARSER))['parse']
            segments = parse((root / gap.REFERENCE[0]).read_bytes())['segments']
            address, data = segments[0]
            def record(addr, kind, data):
                row = bytes([len(data), addr >> 8, addr & 255, kind]) + data
                return b':' + (row + bytes([-sum(row) & 255])).hex().encode() + b'\n'
            first = record(address & 0xffff, 0, data[:1])
            hexdata = (record(0, 4, (address >> 16).to_bytes(2, 'big')) + first + record(0, 4, b'\x00\x06') +
                       record(0xeb2c, 0, b'1234') + record(0, 1, b''))
            (root / 'good.hex').write_bytes(hexdata)
            (root / 'bad.hex').write_bytes(b'not hex')
            (root / 'unknown.bin').write_bytes(b'1234')
            (root / 'large.hex').write_bytes(b'x' * (gap.MAX_SIZE + 1))
            (root / 'conflict.hex').write_bytes(hexdata.replace(first, record(address & 0xffff, 0, bytes([data[0] ^ 1]))))
            names = b'good.hex\0bad.hex\0unknown.bin\0large.hex\0conflict.hex\0'
            with mock.patch.object(gap.subprocess, 'check_output', return_value=names):
                found = {x['path']: x for x in gap.discover(root)}
            self.assertEqual(found['good.hex']['classification'], 'matching_overlap_full_gap_candidate')
            self.assertEqual(found['conflict.hex']['classification'], 'conflicting_overlap')
            self.assertEqual(found['bad.hex']['classification'], 'noncanonical_or_non_intel_hex')
            self.assertEqual(found['large.hex']['classification'], 'skipped_oversize')
            self.assertEqual(found['unknown.bin']['classification'], 'unmapped_bin')
            self.assertNotIn('overlap_bytes', found['unknown.bin'])
            self.assertEqual(len(found['good.hex']['sha256']), 64)

    def test_explicit_map_identity_and_rejection(self):
        import hashlib
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in (gap.PARSER, gap.REFERENCE[0]):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, root / path)
            data = b'abcd'
            (root / 'mapped.bin').write_bytes(data)
            doc = {'schema': 'WCH-reference-candidate-carrier-v1', 'passed': True,
                   'segments': [{'path': 'mapped.bin', 'start': min(gap.GAP),
                                 'end_exclusive': max(gap.GAP) + 1, 'bytes': 4,
                                 'sha256': hashlib.sha256(data).hexdigest()}]}
            raw = json.dumps(doc).encode()
            (root / 'map.json').write_bytes(raw)
            maps = [('map.json', hashlib.sha256(raw).hexdigest())]
            with mock.patch.object(gap, 'MAPS', maps), mock.patch.object(gap.subprocess, 'check_output', return_value=b'mapped.bin\0'):
                result = gap.discover(root)[0]
                self.assertEqual(result['gap_covered'], [['0x6eb2c', '0x6eb30']])
                self.assertEqual(result['classification'], 'no_overlap')
                (root / 'mapped.bin').write_bytes(b'xxxx')
                self.assertEqual(gap.discover(root)[0]['classification'], 'mapping_identity_mismatch')
                (root / 'map.json').write_bytes(raw + b' ')
                with self.assertRaises(ValueError):
                    gap.discover(root)

    def test_identity_inheritance_and_collision_fail_closed(self):
        import hashlib
        data = b'abcd'
        sha = hashlib.sha256(data).hexdigest()
        mappings = {'fixed.bin': (min(gap.GAP), 4, sha, 'sealed-map')}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in (gap.PARSER, gap.REFERENCE[0]):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, root / path)
            for name, content in [('copy.bin', data), ('short.bin', data[:3]),
                                  ('changed.bin', b'abce'), ('fixed.bin', b'abce')]:
                (root / name).write_bytes(content)
            names = b'copy.bin\0short.bin\0changed.bin\0fixed.bin\0'
            with mock.patch.object(gap, 'explicit_mappings', return_value=mappings), mock.patch.object(gap.subprocess, 'check_output', return_value=names):
                found = {x['path']: x for x in gap.discover(root)}
                self.assertEqual(found['copy.bin']['mapping_method'], 'identity_inherit')
                self.assertEqual(found['copy.bin']['identity_source'], 'fixed.bin')
                self.assertEqual(found['copy.bin']['gap_covered'], [['0x6eb2c', '0x6eb30']])
                for name in ('short.bin', 'changed.bin'):
                    self.assertEqual(found[name]['classification'], 'unmapped_bin')
                    self.assertNotIn('overlap_bytes', found[name])
                self.assertEqual(found['fixed.bin']['classification'], 'mapping_identity_mismatch')
                mappings['other.bin'] = (0, 4, sha, 'other-map')
                self.assertEqual({x['path']: x for x in gap.discover(root)}['copy.bin']['classification'], 'unmapped_bin')
        # Even a simulated digest collision cannot bypass length or hash matching.
        index = gap.identity_mappings({'fixed.bin': (0, 4, sha, 'map')})
        self.assertNotIn((3, sha), index)
        self.assertNotIn((4, '0' * 64), index)

    def test_boot_payload_inherits_only_exact_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in (gap.PARSER, gap.REFERENCE[0], gap.BOOT_INHERIT):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, root / path)
            payload = root / gap.BOOT_INHERIT
            names = (gap.BOOT_INHERIT + '\0').encode()
            with mock.patch.object(gap.subprocess, 'check_output', return_value=names):
                result = gap.discover(root)[0]
                self.assertEqual(result['mapping_method'], 'inherit')
                self.assertEqual(result['mapping_source'], gap.BOOT_SOURCE)
                self.assertEqual(result['mapping_start'], '0x0')
                self.assertEqual(result['classification'], 'no_overlap')
                self.assertEqual(result['gap_missing'], [['0x6eb2c', '0x6eb30']])
                data = bytearray(payload.read_bytes())
                data[0] ^= 1
                payload.write_bytes(data)
                rejected = gap.discover(root)[0]
                self.assertEqual(rejected['classification'], 'mapping_identity_mismatch')
                self.assertNotIn('overlap_bytes', rejected)
                self.assertNotIn('mapping_start', rejected)

    def test_candidate_elf_load_segment_matches_binary(self):
        import hashlib
        import struct
        elf = (ROOT / 'candidate-bin/ch32v208-2026-10-20/tsl9-ch32v208-candidate.elf').read_bytes()
        binary = (ROOT / gap.CANDIDATE_BIN).read_bytes()
        self.assertEqual(hashlib.sha256(elf).hexdigest(), '43466ef03bd09c9613ff4840684c502b11adc6d5cc9acbe8c8cd7e2d89567fc7')
        self.assertEqual(elf[:7], b'\x7fELF\x01\x01\x01')
        header = struct.unpack_from('<HHIIIIIHHHHHH', elf, 16)
        self.assertEqual((header[0], header[1], header[3], header[8], header[9]), (2, 243, 0x8000, 32, 3))
        segment = struct.unpack_from('<IIIIIIII', elf, header[4])
        self.assertEqual(segment[:6], (1, 4096, 0x8000, 0x8000, 76800, 76800))
        self.assertEqual(elf[segment[1]:segment[1] + segment[4]], binary)
        self.assertEqual(hashlib.sha256(binary).hexdigest(), gap.CANDIDATE_SHA)

    def test_candidate_manifest_and_binary_are_pinned(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in (gap.PARSER, gap.REFERENCE[0], gap.CANDIDATE_MANIFEST, gap.CANDIDATE_BIN):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, root / path)
            with mock.patch.object(gap.subprocess, 'check_output', return_value=(gap.CANDIDATE_BIN + '\0').encode()):
                result = gap.discover(root)[0]
                self.assertEqual(result['mapping_source'], gap.CANDIDATE_MANIFEST)
                self.assertEqual(result['mapping_start'], '0x8000')
                self.assertEqual(result['classification'], 'no_overlap')
                self.assertEqual(result['gap_missing'], [['0x6eb2c', '0x6eb30']])
                binary = root / gap.CANDIDATE_BIN
                data = bytearray(binary.read_bytes())
                data[0] ^= 1
                binary.write_bytes(data)
                self.assertEqual(gap.discover(root)[0]['classification'], 'mapping_identity_mismatch')
                manifest = root / gap.CANDIDATE_MANIFEST
                manifest.write_bytes(manifest.read_bytes() + b' ')
                with self.assertRaises(ValueError):
                    gap.discover(root)

    def test_strict_rejection_is_not_invalidity_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in (gap.PARSER, gap.REFERENCE[0]):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, root / path)
            (root / 'bom.hex').write_bytes(b'\xef\xbb\xbf:00000001FF\n')
            (root / 'bad.hex').write_bytes(b':00000001FE\n')
            with mock.patch.object(gap.subprocess, 'check_output', return_value=b'bom.hex\0bad.hex\0'):
                result = {x['path']: x for x in gap.discover(root)}
            self.assertEqual(result['bom.hex']['classification'], 'noncanonical_or_non_intel_hex')
            self.assertEqual(result['bad.hex']['classification'], 'hex_rejected_by_strict_parser')
            self.assertIn('checksum', result['bad.hex']['reason'])

    def test_hash_and_strict_parser(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'x'
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                gap.pinned(Path(tmp), 'x', '0' * 64)
        import runpy
        parser = runpy.run_path(str(ROOT / gap.PARSER))
        parser['self_test']()
        with self.assertRaises(ValueError):
            parser['parse'](b':00000001FE\n')

if __name__ == '__main__':
    unittest.main()
