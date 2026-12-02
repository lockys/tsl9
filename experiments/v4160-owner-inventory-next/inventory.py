"""Summarize pinned selected-section ownership without emitting source literals."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
COVERAGE = 'experiments/v4160-current-coverage-fresh-next/coverage.json'
MANIFEST = 'src/source-build-manifest.json'
COVERAGE_SHA = '2eb8ce2c464acfa1834bbfe1d63b1b00b4ecbdc3f493740656d1d17d017dc0f8'
MANIFEST_SHA = '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'
COMPOSITE = 'TX composite (postpass)'
# Whole-file lexical hints, not a parser or measurements of emitted bytes.
PATTERNS = {
    'asm_keyword': re.compile(r'\b(?:__asm__|__asm|asm)\b'),
    'byte_directive': re.compile(r'\.(?:byte|2byte|4byte|short|word|long|incbin)\b'),
    'byte_array_declaration': re.compile(r'\b(?:uint8_t|int8_t|unsigned\s+char|char)\s+(?:const\s+)?\w+\s*\['),
    'naked_attribute': re.compile(r'\bnaked\b'),
}


def checked_bytes(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('SHA-256 mismatch: ' + str(path))
    return data


def hints(text):
    return {name: bool(pattern.search(text)) for name, pattern in PATTERNS.items()}


def inventory(root=ROOT):
    coverage = json.loads(checked_bytes(root / COVERAGE, COVERAGE_SHA))
    manifest = json.loads(checked_bytes(root / MANIFEST, MANIFEST_SHA))
    files = manifest['files']
    hashes = {item['destination']: item['sha256'] for item in files}
    if len(hashes) != len(files) or manifest['schema'] != 'tsl9-source-build-v1':
        raise ValueError('Unexpected manifest')
    groups = {}
    for record in coverage['records']:
        owner = record['owner']
        group = groups.setdefault(owner, {'owner': owner, 'bytes': 0, 'sections': 0,
                                          'coverage_classification_bytes': collections.Counter()})
        group['bytes'] += record['bytes']
        group['sections'] += 1
        group['coverage_classification_bytes'][record['classification']] += record['bytes']
    if sum(x['bytes'] for x in groups.values()) != coverage['bytes'] or sum(x['sections'] for x in groups.values()) != coverage['sections']:
        raise ValueError('Coverage totals disagree')
    for owner, group in groups.items():
        group['coverage_classification_bytes'] = dict(sorted(group['coverage_classification_bytes'].items()))
        if owner == COMPOSITE:
            group.update(kind='synthetic-postpass-composite', source_sha256=None, source_format=None, hints=None)
            continue
        if owner not in hashes or not owner.startswith('src/'):
            raise ValueError('Owner missing from pinned manifest: ' + owner)
        path = (root / owner).resolve()
        if not path.is_relative_to((root / 'src').resolve()):
            raise ValueError('Owner escapes source directory')
        data = checked_bytes(path, hashes[owner])
        group.update(kind='source-file', source_sha256=hashes[owner],
                     source_format=path.suffix.lower() or 'unknown',
                     hints=hints(data.decode('utf-8')))
    return {
        'scope': 'selected prelink owner attribution; hints describe whole source files, not attributed bytes',
        'coverage_sha256': COVERAGE_SHA, 'manifest_sha256': MANIFEST_SHA,
        'sections': coverage['sections'], 'bytes': coverage['bytes'],
        'owner_count': len(groups),
        'owners': sorted(groups.values(), key=lambda x: (-x['bytes'], x['owner'])),
    }


def main():
    try:
        print(json.dumps(inventory(), indent=2))
    except (ValueError, OSError, KeyError, UnicodeError) as exc:
        print('inventory failed: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
