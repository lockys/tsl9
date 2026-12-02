#!/usr/bin/env python3
"""Read-only derived proof for the specifically recorded isolated CODE/DATA runs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SUMMARY_SHA = 'afc7e84c67cb0ec23e15b50db08ceb062b9b178e8ce6fa69f8d1713836005371'
CODE_SHA = 'd3d3864555753f9c283552404e95b5146985e6a01b8fc41578e0ee028442bfa2'
MANIFEST_SHA = '9a236345dc8618eac74f3d0ed884294d71e1b37b6dead078dafe1bc447d30689'
TAG = 'independent-data-e7c7f370102c4d678f5ce319f3bf70dc'
VERIFIERS = {
    'scripts/verify-curated-source.py': '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
    'experiments/tsl9-original-vectors/build-v1.py': '1093da71234405fb3c575a8e598927f63a0028758e3dec776ca3374cbf937c8b',
    'experiments/tsl9-record-dispatch-tables/build-v1.py': '07ae27df788d4b1591baef89e45dc034c5d8bcc576ce334a61eea9c0de04c9b3',
    'experiments/tsl9-record-copy-windows/build-v3.py': 'a6bf436b337bff61d21ea0022adbee58a091b92dfd5e8ec299098cb958e06c7b',
    'experiments/tsl9-record-sequence-pool/build-v2.py': '7e6a9be9bb8afd3591b88318e112ef9ab07f4581f5872f51054e1bb394edd6d9',
    'experiments/tsl9-grid-read-windows/build-v2.py': 'fc7b861bdc6ded6cc35fcb033ca4a98c969543ada9fcefffbe53be68cb5f55ab',
    'experiments/tsl9-callback-prefix-data/build-v2.py': 'af0ddd0a59f78aece6d4984eb93a08b1cffa9cf8751b3b21c0b22b4c957dae9a',
    'experiments/tsl9-central-callback-tables/build-v2.py': '81b8a17d714817600f5ce9828d664db2fb83fa81e3a7f0737476d9f9fe1a6fdf',
    'experiments/tsl9-secondary-message-data/build-v2.py': 'c6ebb35509ed5dd9e84d21c290d87fb3e4d8d7eba628018859943ce2807a38ca',
}


# Recorded isolated-tree bytes, not a signature or a complete Python import closure.
IMPORT_PINS = {
    'experiments/tsl9-original-startup/build-v1.py': '1f6e3673c24a5d85c62d55ec8d8390b80225577010d81c8aba5c4b6750e208b5',
    'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py': '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
    'experiments/tsl9-feature-dispatch-tree/elf_reader-v3.py': '112e90f7a1786bd1e388718e80086ba937035364d926c89cd5875eba68ce543a',
    'experiments/tsl9-feature-dispatch-tree/elf_reader-v5.py': 'a56503572e8b65308ae1c8978ba5a6d44d0a20cd969315dc1b12103b59a9b43a',
    'experiments/tsl9-remaining-record-dispatch/compare-readers-v1.py': 'ed30870a8862a230a0399fcf7ba273078cba2840d005d61799d17cee8f46b223',
    'experiments/tsl9-record-copy-windows/verify-v1.py': '0198fe4c058f34f7fca41007f593e413fd12dbf8a6d70d6e8bd8bb8f3490e894',
    'experiments/tsl9-record-sequence-pool/build-v1.py': 'e8981e93a39b3e90aab989e0c8e6b9d6eaa1b5e9ce9d3e76c9d4c04451c3064d',
    'experiments/tsl9-grid-read-windows/build-v1.py': 'b2d980a2c6ac958dd605a41cc33a0e5efa81d69a5fcf2853bda274892db51449',
    'experiments/tsl9-grid-read-windows/audit-v1.py': '8ce952f3646b17acda12334b10e1984b1656c01513b64aa034bae5ed710b83e0',
    'experiments/tsl9-callback-prefix-data/build-v1.py': 'f922672de767f33d15c7a96d28fa8a22d6c89b4a2c20f125c3fe6e4f0c0da13e',
    'experiments/tsl9-callback-prefix-data/audit-v1.py': '5d796e1656b8b27b081354861b2ac0f74a00530117098aef5c4e9b36780c6b9f',
    'experiments/tsl9-central-callback-tables/build-v1.py': '33bee27f86bea61c627e60cc2496f831e294bf36d9911c31f816ae83d34389bb',
    'experiments/tsl9-secondary-message-data/build-v1.py': '13e76c41ec7fab0b0befbdefe6d03a2121f092f83111e89d3fc92c9e4b8ccaa6',
    'experiments/tsl9-original-vectors/spec-v1.json': 'd353debf734b748305c80c8977aaad069315924c4c6b3db08a699f21450eb565',
    'experiments/tsl9-record-dispatch-tables/spec-v1.json': 'b9da67a45561bdda18ba9c5e3afa9026dbce905763eeccc6640d9cc1b84f26ad',
    'experiments/tsl9-record-copy-windows/spec-v3.json': '38b9e7093d49f9cde8e7fcad241e2090c28b01ea39425134b700a0b224c68c3a',
    'experiments/tsl9-record-sequence-pool/spec-v2.json': 'aa0d4cb4159ef58fc5f16080e9272abe056c5487b2ed935d567cf6510d73aaa6',
    'experiments/tsl9-grid-read-windows/spec-v2.json': 'edd6646971da614579c5932b27beb51187e348afdf262f83558ca6682f6f4366',
    'experiments/tsl9-callback-prefix-data/spec-v2.json': 'f9bcc6007a27a55a006e19d45e89d28551be212a35979600e732b54a52bc7c59',
    'experiments/tsl9-central-callback-tables/spec-v2.json': '931a189b2f69162a2eb0b11cc09cd0ace6201339bcbc9ef82a00a256faea6f65',
    'experiments/tsl9-secondary-message-data/spec-v2.json': '4c334da197552518ca3a1520391eeece57761735ffa960a90248b2072031d3cd',
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_receipt(path, expected):
    require(digest(path) == expected, 'Wrong receipt: ' + str(path))


def check_run(summary):
    require(summary['complete'] is True and summary['tag'] == TAG and summary['manifest_sha256'] == MANIFEST_SHA,
            'Wrong DATA run')


def artifacts(base, expected):
    actual = {p.relative_to(base).as_posix(): digest(p) for p in base.rglob('*')
              if p.is_file() and p != base / 'verification.json'}
    require(actual == expected, 'CODE artifact inventory or hash mismatch')


def data_artifacts(base, record):
    expected = {}
    for mode in ('c', 'cpp'):
        for variant in ('origin', 'curated'):
            for name, info in record['modes'][mode][variant]['artifacts'].items():
                require(Path(name).name == name, 'Invalid artifact name')
                p = base / mode / variant / name
                require(p.is_file() and p.stat().st_size == info['bytes'] and digest(p) == info['sha256'],
                        'DATA artifact missing or changed: ' + str(p))
                expected[p.relative_to(base).as_posix()] = info['sha256']
    require(len(expected) == 16, 'Unexpected DATA artifact inventory')
    return expected


def run(argv, root):
    result = subprocess.run([str(x) for x in argv], cwd=root, capture_output=True, text=True)
    require(result.returncode == 0, 'Original verifier failed: ' + result.stderr[-1500:])
    return json.loads(result.stdout)


def check_verifiers(root):
    for path, sha in {**VERIFIERS, **IMPORT_PINS}.items():
        require(digest(root / path) == sha, 'Verifier changed: ' + path)


def verify(root, tool):
    root = root.resolve()
    summary_path = HERE / 'receipt.json'
    require(digest(summary_path) == SUMMARY_SHA, 'DATA summary changed')
    summary = json.loads(summary_path.read_bytes())
    check_run(summary)
    manifest_path = root / 'src/source-manifest.json'
    require(digest(manifest_path) == MANIFEST_SHA, 'Wrong isolated manifest')
    manifest = json.loads(manifest_path.read_bytes())
    check_verifiers(root)
    units = manifest['native_data_units']
    rows = summary['rows']
    require(len(units) == len(rows) == 8 and [u['name'] for u in units] == [r['unit'] for r in rows],
            'DATA unit inventory mismatch')
    code_base = root / 'build/curated-source/NEW-ISOLATED-RECEIPT-NOT-HISTORICAL'
    code_receipt = code_base / 'verification.json'
    check_receipt(code_receipt, CODE_SHA)
    code = json.loads(code_receipt.read_bytes())
    require(len(code['artifacts']) == 1501, 'Unexpected CODE inventory')
    artifacts(code_base, code['artifacts'])
    snapshots = []
    for unit, row in zip(units, rows):
        verifier = root / unit['verifier']
        old = root / unit['formal_receipts'][0]
        base = old.parent.parent / TAG
        receipt = base / 'measurement.json'
        require(Path(row['fresh_receipt']).resolve() == receipt.resolve() and row['exit'] == 0
                and row['replay']['exit'] == 0, 'DATA run path mismatch')
        check_receipt(receipt, row['receipt_sha256'])
        record = json.loads(receipt.read_bytes())
        require(record['variants'] == ['origin', 'curated'], 'Wrong DATA variants')
        snapshots.append((base, receipt, row['receipt_sha256'], record, data_artifacts(base, record)))
        result = run([sys.executable, '-B', verifier, '--tool-dir', tool, '--replay', base], root)
        require(result == json.loads(row['replay']['stdout']) and result.get('passed') is True,
                'Wrong DATA replay result')
    result = run([sys.executable, '-B', root / 'scripts/verify-curated-source.py', '--replay', code_receipt], root)
    require(result.get('passed') is True and result.get('mode') == 'read-only-replay'
            and result.get('target_execution') is False and result.get('comparisons') == len(code['results']),
            'Wrong CODE replay result')
    check_verifiers(root)
    require(digest(summary_path) == SUMMARY_SHA and digest(manifest_path) == MANIFEST_SHA
            and digest(code_receipt) == CODE_SHA, 'Inputs changed during replay')
    artifacts(code_base, code['artifacts'])
    for base, receipt, sha, record, before in snapshots:
        require(digest(receipt) == sha and data_artifacts(base, record) == before, 'DATA changed during replay')
    return {'derived_proof': True, 'code_receipt_sha256': CODE_SHA, 'data_summary_sha256': SUMMARY_SHA,
            'data_receipts': len(rows), 'code_artifacts': len(code['artifacts']), 'data_artifacts': 128,
            'original_gate_passed': False, 'hardware_proved': False, 'flashable': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True, help='Original isolated tree, not the working tree')
    p.add_argument('--tool-dir', type=Path, required=True)
    args = p.parse_args()
    try:
        print(json.dumps(verify(args.root, args.tool_dir)))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print('derived proof unavailable: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
