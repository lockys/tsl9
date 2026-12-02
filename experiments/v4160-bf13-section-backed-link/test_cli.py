#!/usr/bin/env python3
"""Run the probe at an explicitly expected optimization level and save its receipt."""
import hashlib
import json
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ('0', '1'):
        raise ValueError('expected exactly one optimization level: 0 or 1')
    expected = int(sys.argv[1])
    if sys.flags.optimize != expected:
        raise ValueError(f'wrapper python_optimize={sys.flags.optimize}, expected {expected}')
    cmd = [sys.executable, '-I', '-B', *(['-O'] if expected else []), str(HERE / 'probe.py')]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
    if p.returncode != 0 or p.stderr:
        raise ValueError(f'probe exit={p.returncode}, stderr={p.stderr.decode("utf-8", "replace")}')
    report = json.loads(p.stdout)
    if type(report.get('python_optimize')) is not int or report['python_optimize'] != expected:
        raise ValueError(f'probe python_optimize={report.get("python_optimize")!r}, expected {expected}')
    cases = report.get('cases', [])
    required = {'wrong_base','wrong_offset','missing_data','duplicate_carrier','extra_link','raw_section_type','raw_code_byte','raw_pt_load','raw_symbol_shndx','raw_bd5a_relocation_addend','raw_bd64_relocation_addend','raw_bd5a_relocation_symbol','raw_bd64_relocation_symbol','raw_carrier_size','include_raw_injection','include_env_injection','raw_reset_anchor_offset','raw_reset_anchor_shndx','raw_reset_anchor_type'}
    required |= {'raw_'+kind+'_'+suffix for kind in ('carrier','final') for suffix in ('symstr_type','shstr_type','duplicate_global')}
    reasons = {**{'raw_'+kind+'_symstr_type':'symbol string table type' for kind in ('carrier','final')},
               **{'raw_'+kind+'_shstr_type':'section name string table type' for kind in ('carrier','final')},
               'raw_carrier_duplicate_global':'GC globals', 'raw_final_duplicate_global':'unexpected final globals'}
    if (report.get('status') != 'PASS' or len(cases) != 2 or {c['language'] for c in cases} != {'c11', 'c++17'}
            or any(set(c['negatives']) != required or not all(c['negatives'].values())
                   or any(c['negatives'].get(k) != v for k,v in reasons.items()) for c in cases)):
        raise ValueError('probe status or case matrix mismatch')
    name = ('normal' if expected == 0 else 'optimized') + '-opt-' + uuid.uuid4().hex + '.json'
    with (HERE / name).open('xb') as receipt:
        receipt.write(p.stdout)
    print(f'PASS python_optimize={expected} exit={p.returncode} languages=c11,c++17 negatives_per_language=25')
    print(f'receipt={name} sha256={hashlib.sha256(p.stdout).hexdigest()}')
    print(f'probe_sha256_observed={report["probe_sha256_observed"]}')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('FAIL CLOSED: ' + str(exc), file=sys.stderr)
        sys.exit(1)
