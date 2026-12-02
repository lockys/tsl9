#!/usr/bin/env python3
"""Offline negative controls for the modified conditional diagnostic gate."""
import hashlib
import json
import os
import subprocess
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from witness_inventory import inventory, exact_delta
HERE = Path(__file__).resolve().parent
if 'NEGATIVE_CASE' not in os.environ:
    failures = []
    baselines = {}
    for case in ('positive', 'extra-undefined', 'missing-witness', 'wrong-alias', 'swap', 'duplicate'):
        env = dict(os.environ, NEGATIVE_CASE=case, WITNESS_BASELINES=json.dumps(baselines))
        cmd = [sys.executable, '-B'] + (['-O'] if sys.flags.optimize else []) + [str(Path(__file__).resolve()), *sys.argv[1:]]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=900)
        print(p.stdout, end='', flush=True)
        if p.returncode:
            print(json.dumps({'case': case, 'driver_exit': p.returncode, 'error': p.stderr.replace(str(HERE.parents[1]), '<ROOT>').replace(str(Path.home()), '<HOME>')}), flush=True)
            failures.append(case)
        elif case == 'positive':
            try:
                rows = [json.loads(line) for line in p.stdout.splitlines() if line.startswith('{')]
                rows = [row for row in rows if row.get('case') == 'positive']
                if len(rows) != 2 or {row.get('mode') for row in rows} != {'c', 'cpp'} or not all(row.get('verified') is True for row in rows):
                    raise ValueError('positive results missing or duplicate')
                baselines = {row['mode']: sorted(inventory(row['stderr'], 'PROBE undefined', row['mode'], 81)) for row in rows}
            except (ValueError, TypeError, KeyError) as exc:
                print('Positive baseline failure: ' + str(exc), flush=True)
                failures.append('positive-baseline')
    if failures:
        raise SystemExit('Failed cases: ' + ', '.join(failures))
    raise SystemExit(0)
probe = (HERE / 'alias_witness_probe.py').read_text(encoding='utf8').replace('\r\n', '\n')
# Pin the immediate transformation source; its upstream helper-import caveat remains.
EXPECTED = '963227229712c59a811eaa0067688b1de6092bbf6995c8b90118b1d31e06e1ac'
if hashlib.sha256((HERE / 'alias_witness_probe.py').read_bytes()).hexdigest() != EXPECTED:
    raise ValueError('alias witness probe pin')

def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError('transformation anchor mismatch: ' + old[:100])
    return s.replace(old, new, 1)

# These changes apply solely to the temporary copy of the already modified gate.
anchor = "        gate.write_text(gate_text, encoding='utf8')"
insert = '''        case = __import__('os').environ['NEGATIVE_CASE']
        def patch(old, new):
            nonlocal gate_text
            require(gate_text.count(old) == 1, 'negative gate anchor')
            gate_text = gate_text.replace(old, new, 1)
        if case in ('swap', 'duplicate'):
            action = "objects[0], objects[1] = objects[1], objects[0]" if case == 'swap' else "objects[1] = objects[0]"
            patch("    expected_units = manifest['native_units'] + data + [window, opaque]", "    " + action + "\\\\n    expected_units = manifest['native_units'] + data + [window, opaque]")
        if case in ('extra-undefined', 'missing-witness'):
            code = ('extern volatile int negative_extra; __attribute__((used)) int negative_read(void) { return negative_extra; }' if case == 'extra-undefined' else 'volatile unsigned char tsl9_ab72_data;')
            injection = """    control_src = out / ('control-' + mode + '.c')
    control_obj = out / ('control-' + mode + '.o')
    merged = out / ('control-merged-' + mode + '.o')
    control_src.write_text(CONTROL, encoding='utf8')
    run([tools['clang'], '--target=riscv32', '-march=rv32imac', '-mabi=ilp32', '-c', control_src, '-o', control_obj])
    run([tools['ld.lld'], '-m', 'elf32lriscv', '-r', '--no-relax', objects[0], control_obj, '-o', merged])
    objects[0] = merged
    print('CONTROL injected ' + MODE_CASE, file=sys.stderr, flush=True)
""".replace('CONTROL,', repr(code) + ',').replace('MODE_CASE', repr(case))
            patch("    aggregate = out / ('NOT-FLASHABLE-unplaced-' + mode + '.o')", injection + "    aggregate = out / ('NOT-FLASHABLE-unplaced-' + mode + '.o')")
            patch("    witnesses = {'tsl9_ab72_data', 'tsl9_b3da_data'}", "    print('CONTROL unresolved ' + mode + ' ' + json.dumps(sorted(unresolved)), file=sys.stderr, flush=True)\\\\n    witnesses = {'tsl9_ab72_data', 'tsl9_b3da_data'}")
        if case == 'wrong-alias':
            old = "*['--defsym=' + k + '=' + v for k, v in aliases.items()], aggregate"
            new = "*['--defsym=' + k + '=' + (next(x for x in aliases.values() if x != v) if k == next(iter(aliases)) else v) for k, v in aliases.items()], aggregate"
            patch(old, new)
        gate.write_text(gate_text, encoding='utf8')'''
probe = once(probe, anchor, insert)
start = probe.index("source = source[:pos] + '''")
end = probe.index("source = replace_once(source, end,", start)
block = '''source = source[:pos] + \'\'\'
        from witness_inventory import inventory as parse_witness_inventory, exact_delta
        failures = []
        cases = {'positive': None, 'extra-undefined': 'Unexpected exact witness unresolved inventory',
                 'missing-witness': 'Unexpected exact witness unresolved inventory',
                 'wrong-alias': 'Candidate alias or unresolved inventory changed',
                 'swap': 'Unexpected candidate object inventory', 'duplicate': 'Unexpected candidate object inventory'}
        for case in (os.environ['NEGATIVE_CASE'],):
            reason = cases[case]
            for mode in ('c', 'cpp'):
                env = dict(os.environ, PROBE_MODE=mode, NEGATIVE_CASE=case)
                cmd = [sys.executable, '-B', str(copy / 'scripts/verify-source-aggregate.py'), '--tool-dir', str(tool), '--out', str(temp / ('out-' + case + '-' + mode)), '--compact-map']
                p = subprocess.run(cmd, cwd=copy, env=env, capture_output=True, text=True, timeout=300)
                clean = lambda s: s.replace(str(temp), '<TEMP>').replace(str(ROOT), '<ROOT>').replace(str(tool), '<TOOL>').replace(str(Path.home()), '<HOME>')
                ok = (p.returncode == 0 and json.loads(p.stdout)['results'] == [{'mode': mode, 'fresh_objects': 143, 'candidate_aliases': 72, 'remaining_undefined': 9}]) if reason is None else (p.returncode != 0 and reason in p.stderr)
                if case in ('extra-undefined', 'missing-witness'):
                    try:
                        baselines = json.loads(os.environ['WITNESS_BASELINES'])
                        if set(baselines) != {'c', 'cpp'}:
                            raise ValueError('baseline modes')
                        baseline = parse_witness_inventory('BASE ' + mode + ' ' + json.dumps(baselines[mode]), 'BASE', mode, 81)
                        observed = parse_witness_inventory(p.stderr, 'CONTROL unresolved', mode, 82 if case == 'extra-undefined' else 80)
                        ok = ok and ('CONTROL injected ' + case) in p.stderr and exact_delta(baseline, observed, case)
                    except (ValueError, TypeError, KeyError):
                        ok = False
                if case == 'wrong-alias':
                    ok = ok and ('PROBE undefined ' + mode + ' ') in p.stderr
                print(json.dumps({'case': case, 'mode': mode, 'exit': p.returncode, 'expected_reason': reason, 'verified': bool(ok), 'stderr': clean(p.stderr)}), flush=True)
                if not ok:
                    failures.append(case + '/' + mode)
        if failures:
            raise SystemExit('Negative controls failed: ' + ', '.join(failures))
\'\'\' + source[stop:]
'''
probe = probe[:start] + block + probe[end:]
exec(compile(probe, str(HERE / 'alias_witness_probe.py'), 'exec'), {'__name__': '__main__', '__file__': str(HERE / 'alias_witness_probe.py')})
