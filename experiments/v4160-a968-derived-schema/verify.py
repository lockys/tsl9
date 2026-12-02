#!/usr/bin/env python3
"""A968-only schema experiment; builds objects but never executes target code."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MANIFEST = 'src/source-manifest.json'
MANIFEST_PIN = '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479'
PROTOTYPE = 'experiments/v4160-a968-derived-provenance/prototype.py'
PROTOTYPE_PIN = 'b7ef175f182f5438397d97e107e2473d912056b0ab0942bba2adec79fc71ffec'
RECEIPT = 'experiments/v4160-a968-derived-provenance/run-01/receipt.json'
RECEIPT_PIN = '70d0b6d66941849149aa0ad00406ff56bcc7c3b7807bfa0c97012638f828d3bc'
DERIVED_PIN = '2ea63e56b3cccebd592f2786a927876ee17b4e650de429f7b8a0d6bf6a0467f6'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, 'pinned input: ' + str(path))
    return raw


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            need(key not in result, 'Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique)


def ordinary_guard(item, root):
    # Same per-record guard as verify-curated-source.py metadata(), including normalization.
    origin, dest = root / item['origin'], root / item['destination']
    need(origin.resolve().is_relative_to(root / 'experiments') and dest.resolve().is_relative_to(root / 'src'), 'Bounded source paths')
    need(digest(origin.read_bytes()) == item['origin_sha256'] and digest(dest.read_bytes()) == item['sha256'], 'Source hash: ' + item['destination'])
    expected = origin.read_text(encoding='utf-8').replace('\r\n', '\n').rstrip() + '\n'
    for old, new in item['replacements']:
        need(expected.count(old) == 1, 'Unique recorded source adaptation')
        expected = expected.replace(old, new)
    need(dest.read_bytes() == expected.encode('utf-8'), 'Exact recorded adaptations: ' + item['destination'])


def context():
    manifest = strict_json(pinned(ROOT / MANIFEST, MANIFEST_PIN))
    pinned(ROOT / PROTOTYPE, PROTOTYPE_PIN)
    p = runpy.run_path(str(ROOT / PROTOTYPE))
    receipt = strict_json(pinned(ROOT / RECEIPT, RECEIPT_PIN))
    pinned(ROOT / p['VERIFIER'], p['VERIFIER_PIN'])
    pinned(ROOT / p['PARSER'], p['PARSER_PIN'])
    files = [x for x in manifest['files'] if x['destination'] == p['CURATED']]
    units = [x for x in manifest['native_units'] if x['name'] == 'state-leaf-reads']
    need(len(files) == len(units) == 1, 'unique original manifest records')
    ordinary_guard(files[0], ROOT)
    need(units[0]['origin_unit'] == files[0]['origin'] and units[0]['origin_unit_sha256'] == files[0]['origin_sha256'], 'original unit provenance')
    return p, receipt, files[0], units[0]


def expected_schema(p, original, unit):
    return {'schema': 'a968-derived-provenance-v1', 'original_manifest_sha256': MANIFEST_PIN,
            'original_record': original, 'original_unit': unit,
            'provenance': {'kind': 'exact-single-replacement', 'original_origin': original['origin'],
                           'original_sha256': original['origin_sha256'],
                           'start_marker': p['START'].decode(), 'end_marker': p['END'].decode(),
                           'old': p['BEFORE'].decode(), 'new': '', 'derived_sha256': DERIVED_PIN,
                           'original_receipt_sha256': RECEIPT_PIN},
            'derived_origin': 'derived-origin.c', 'curated': 'curated.c'}


def verify(schema, derived, curated, compile_objects=True):
    p, receipt, original_record, unit = context()
    need(schema == expected_schema(p, original_record, unit), 'schema differs from pinned original record or authorized provenance')
    original = (ROOT / original_record['origin']).read_bytes()
    need(digest(original) == original_record['origin_sha256'], 'original hash')
    expected = p['derive'](original)
    need(digest(expected) == DERIVED_PIN and derived == expected, 'derived origin must be exact replay')
    need(curated == expected, 'curated must be exact derived origin')
    need(receipt['original_sha256'] == original_record['origin_sha256'] and receipt['derived_sha256'] == DERIVED_PIN
         and receipt['before'] == p['BEFORE'].decode() and receipt['after'] == ''
         and receipt['manifest_sha256'] == MANIFEST_PIN, 'pinned receipt provenance')
    if not compile_objects:
        return
    verifier = runpy.run_path(str(ROOT / p['VERIFIER']))
    reader = runpy.run_path(str(ROOT / p['PARSER']))['ELF']
    compiler = p['CLANG']
    need(digest(compiler.read_bytes()) == receipt['compiler_sha256'], 'compiler differs from original receipt')
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for mode in ('c', 'cpp'):
            flags = verifier['flags'](unit, mode)
            saved = receipt['modes'][mode]
            need(flags == saved['flags'], 'original flags differ')
            facts = {}
            for name, source in [('original', original), ('derived', derived), ('split', curated)]:
                src = folder / (name + '.c')
                obj = folder / (name + '.o')
                src.write_bytes(source)
                subprocess.run([str(compiler), *flags, '-c', str(src), '-o', str(obj)], check=True, capture_output=True)
                facts[name] = verifier['facts'](obj, reader)
            need(facts == saved['facts'], 'fresh full facts differ from original pinned receipt')
            need(facts['derived'] == facts['split'], 'derived/curated facts')
            need(p['compare'](facts['original'], facts['derived']) == saved['delta'], 'original/derived delta')


def main():
    schema = strict_json((HERE / 'schema.json').read_bytes())
    verify(schema, (HERE / 'derived-origin.c').read_bytes(), (HERE / 'curated.c').read_bytes())
    print('PASS: scoped provenance and fresh C/C++ full facts')


if __name__ == '__main__':
    main()
