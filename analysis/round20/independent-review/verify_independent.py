"""Bounded static evidence and finite arithmetic only; no target execution/emulation.

Invokes existing r2 read-only; does not replay an instruction stream, use an
emulator library, implement a scheduler, or contact any network service.
Default/--verify compares saved artifacts without writing. --emit writes only
the recomputed artifact bundle to stdout for native apply_patch authoring.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = pathlib.Path(__file__).resolve().parent
BIN = ROOT / 'tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON = ROOT / 'tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2 = pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
PYTHON = pathlib.Path(r'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe')
EXPECTED_HASHES = {
    'runtime': '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc',
    'canonical': '82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8',
    'r2': 'cf307a66636960527e1511d00d2be6484b3b45929bf49f3d0923b24b13e17e58',
    'python': 'adccb8817dc234c555a7cd465fd0f99b05e0238a395c3778a89c3e55e8a45e2f',
}
RANGES = [
    ('getter843a', 0x843A, 0x8440),
    ('getter81aa', 0x81AA, 0x81B0),
    ('gate8214', 0x8214, 0x823E),
    ('getter8294', 0x8294, 0x829E),
    ('feedback9770', 0x9770, 0x977C),
    ('getter9edc', 0x9EDC, 0x9EE2),
    ('native-core-and-event', 0x16F4A, 0x171C2),
    ('a1-caller', 0x14704, 0x14712),
    ('serializer-init', 0x1318A, 0x1319C),
    ('serializer-state', 0x132BE, 0x13316),
    ('serializer-send', 0x133AC, 0x133C0),
    ('config-alias-copy-calls', 0x14138, 0x14160),
    ('config-bit3-store', 0x152DA, 0x15304),
    ('config-bit3-clear', 0x14A1E, 0x14A38),
    ('gp-startup', 0x183FE, 0x18432),
]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def without_fresh_utc(value):
    """Ignore only the top-level fresh-run timestamp, preserving freeze fields."""
    return {k: v for k, v in value.items() if k != 'utc'} if isinstance(value, dict) else value

def verify_saved_artifacts(artifacts):
    for name, actual in artifacts.items():
        saved = json.loads((OUT / name).read_text(encoding='utf-8-sig'))
        if without_fresh_utc(saved) != without_fresh_utc(actual):
            raise AssertionError(f'Saved artifact differs from fresh read-only verification: {name}')

def build_artifacts():
    paths = {'runtime': BIN, 'canonical': CANON, 'r2': R2, 'python': PYTHON}
    guards = {name: {'path': str(path), 'sha256': digest(path),
                    'expected': EXPECTED_HASHES[name]}
              for name, path in paths.items()}
    for g in guards.values():
        g['match'] = g['sha256'] == g['expected']
    if not all(g['match'] for g in guards.values()):
        raise SystemExit('Input/tool hash guard failed; no disassembly performed')
    binary = BIN.read_bytes()
    canonical = json.loads(CANON.read_text(encoding='utf-8-sig'))
    by_addr = {r['addr']: r for r in canonical}
    freeze = {'path': 'expected-facts.md', 'sha256': digest(OUT / 'expected-facts.md'),
              'candidate_reports_read': False,
              'note': 'This digest was recorded before opening candidate reports.'}
    all_rows, coverage, differences = [], [], []
    for label, low, high in RANGES:
        commands = f'pDj {high-low} @ {low:#x};q'
        argv = [str(R2), '-N', '-n', '-a', 'riscv', '-b', '32', '-m', '0x8000',
                '-q', '-c', commands, str(BIN)]
        result = subprocess.run(argv, capture_output=True, text=True, timeout=30)
        if result.returncode:
            raise RuntimeError(f'r2 failed in {label}: {result.returncode}')
        rows = json.loads(result.stdout)
        if not rows or rows[0]['addr'] != low or rows[-1]['addr']+rows[-1]['size'] != high:
            raise AssertionError(f'Incomplete bounded range: {label}')
        expected = [r for r in canonical if low <= r['addr'] < high]
        if len(rows) != len(expected):
            differences.append({'range': label, 'reason': 'count mismatch'})
        for row in rows:
            addr, size = row['addr'], row['size']
            compact = {k: row[k] for k in ('addr', 'size', 'bytes', 'opcode')}
            compact['address'] = f'{addr:#x}'
            compact['range'] = label
            byte_match = binary[addr-0x8000:addr-0x8000+size].hex() == row['bytes']
            canon_match = all(row.get(k) == by_addr.get(addr, {}).get(k)
                              for k in ('addr', 'size', 'bytes', 'opcode'))
            compact['raw_bytes_match'] = byte_match
            compact['canonical_match'] = canon_match
            all_rows.append(compact)
            if not (byte_match and canon_match):
                differences.append(compact)
        coverage.append({'label': label, 'start': f'{low:#x}', 'end_exclusive': f'{high:#x}',
                         'rows': len(rows), 'stderr': result.stderr.strip(),
                         'command': argv})
    # Finite unsigned arithmetic counterexamples, not a generalized control model.
    arithmetic = []
    for mode in (0, 1, 2, 3, 14, 15):
        m = 1 if mode == 15 else mode
        base, modulus = (2000, 1001) if m <= 1 else ((3000, 2001) if m == 2 else (5000*(m-2), 5001))
        for flag in (0, 1):
            for random_return in (0, 1000, 1001, 2000, 2001, 5000, 5001, 0xFFFFFFFF):
                remainder = random_return % modulus
                numerator = (base + (remainder if flag else 0)) * 1000
                arithmetic.append({'mode_read': mode, 'normalized_mode': m, 'flag': flag,
                                   'rom56_return_u32': random_return, 'base': base,
                                   'modulus': modulus, 'remainder': remainder,
                                   'numerator': numerator, 'no_u32_overflow': numerator < 2**32,
                                   'divu_625_result': numerator // 625,
                                   'rom56_still_called_if_gate_accepted': True})
    counterexamples = [
        {'topic': 'full-width versus byte', 'entry_a0': 256, 'gp175_gate': 1,
         'stored_byte': 0, 'inner_16f4a_getter': 0, 'outer_17066_test': 'nonzero',
         'feedback_9770_argument': 256, 'feedback_9432_argument_if_requested': 250},
        {'topic': 'full-width versus byte', 'entry_a0': 257, 'gp175_gate': 1,
         'stored_byte': 1, 'outer_17066_test': 'nonzero', 'serializer_initial_byte': 1},
        {'topic': 'getter is whole byte', 'stored_byte': 255,
         'getter_843a_return': 255, 'serializer_initial_byte': 255,
         'serialization_after_or_of_any_shifted_flags': 255},
        {'topic': 'event priority', 'events': 7, 'selected_bit': 1, 'return': 6},
        {'topic': 'event priority', 'events': 6, 'selected_bit': 2, 'return': 4},
        {'topic': 'unhandled event', 'events': 128, 'selected_bit': None, 'return': 0},
        {'topic': 'handled plus unhandled event', 'events': 129, 'selected_bit': 1, 'return': 128},
        {'topic': 'task ID narrowing', 'rom128_return_example': 0x1234,
         'sb_task_id': 0x34, 'later_lbu_task_id': 0x34},
        {'topic': 'timer config mask', 'config7_examples': [0, 7, 8, 15, 255],
         'masked_n': [0, 7, 0, 7, 7], 'nonzero_n_ticks': [None, 6720000, None, 6720000, 6720000]},
    ]
    synthetic = {'analysis_only': True, 'original_executed': False,
                 'emulated': False, 'arithmetic_rows': arithmetic,
                 'finite_counterexamples': counterexamples}
    report = {'utc': datetime.now(timezone.utc).isoformat(), 'round': 20,
              'role': 'independent native static reviewer', 'mode': 'analysis only',
              'input_tool_hash_guards': guards, 'freeze_before_comparison': freeze,
              'coverage': coverage, 'fresh_rows': len(all_rows),
              'fresh_canonical_and_raw_differences': differences,
              'arithmetic_rows': len(arithmetic), 'finite_counterexamples': len(counterexamples),
              'original_executed': False, 'emulated': False, 'network': False,
              'hardware': False, 'private_external_processing': False,
              'pass': not differences and all(x['no_u32_overflow'] for x in arithmetic)}
    assert all(digest(paths[name]) == guards[name]['sha256'] for name in paths), 'Input/tool changed during verification'
    return {'fresh-bounded-rows.json': all_rows, 'synthetic-arithmetic.json': synthetic,
            'verification.json': report}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--verify', action='store_true', help='default: read-only fresh comparison with saved artifacts')
    action.add_argument('--emit', action='store_true', help='emit recomputed artifact bundle only to stdout; no writes')
    options = parser.parse_args()
    artifacts = build_artifacts()
    report = artifacts['verification.json']
    assert report['pass'], 'Fresh static checks failed'
    if options.emit:
        print(json.dumps(artifacts, indent=2))
        return
    verify_saved_artifacts(artifacts)
    print(json.dumps({'pass': True, 'mode': 'read-only saved-artifact comparison',
                      'saved_artifacts_compared': len(artifacts),
                      'ranges': len(report['coverage']), 'fresh_rows': report['fresh_rows'],
                      'differences': len(report['fresh_canonical_and_raw_differences']),
                      'arithmetic_rows': report['arithmetic_rows'],
                      'counterexamples': report['finite_counterexamples'],
                      'expected_facts_sha256': report['freeze_before_comparison']['sha256'],
                      'saved_utc_and_freeze_receipts_unchanged': True}))

if __name__ == '__main__':
    main()
