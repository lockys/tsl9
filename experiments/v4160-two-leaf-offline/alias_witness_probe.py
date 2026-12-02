#!/usr/bin/env python3
"""Conditional offline alias witness; never promotes a gate or assigns addresses."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
base = ROOT / 'experiments/v4160-two-leaf-offline/integration_attempt.py'

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('unexpected transformation anchor: ' + old[:80])
    return text.replace(old, new, 1)

raw = base.read_bytes()
if hashlib.sha256(raw).hexdigest() != 'bcf4564f0296ab237a48f1bd451fb48bedfbd0898a86bbe40125977f7b6f0577':
    raise ValueError('integration attempt pin')
source = raw.decode('utf8').replace('\r\n', '\n')
source = replace_once(source, "        layout = {'diagnostic_only': True", '''        gate = copy / 'scripts/verify-source-aggregate.py'
        gate_text = gate.read_text(encoding='utf8')
        mode_anchor = "for mode in ('c', 'cpp'):\\n    objects = []"
        require(gate_text.count(mode_anchor) == 1, 'mode anchor')
        gate_text = gate_text.replace(mode_anchor, "for mode in (__import__('os').environ['PROBE_MODE'],):\\n    objects = []", 1)
        anchor = "    if len(objects) != 140:\\n        raise ValueError('Unexpected source unit count')"
        inventory = """    expected_units = manifest['native_units'] + data + [window, opaque]
    names = [u['name'] for u in expected_units]
    if use_tx or len(names) != 143 or len(set(names)) != 143:
        raise ValueError('Unexpected candidate manifest inventory')
    expected_paths = [built[name, mode].with_name('localized.o') if name in ('adc', 'resident-memory') else built[name, mode] for name in names]
    if len(objects) != 143 or objects != expected_paths or len(set(objects)) != 143:
        raise ValueError('Unexpected candidate object inventory')
    print('PROBE inventory ' + mode + ' 143 exact ordered inputs', file=sys.stderr, flush=True)"""
        require(gate_text.count(anchor) == 1, 'inventory anchor')
        gate_text = gate_text.replace(anchor, inventory, 1)
        anchor = "    if len(aliases) != 72 or not set(aliases).issubset(unresolved)"
        inject = """    witnesses = {'tsl9_ab72_data', 'tsl9_b3da_data'}
    if len(aliases) != 72 or len(set(aliases) | expected | witnesses) != 81 or unresolved != set(aliases) | expected | witnesses:
        raise ValueError('Unexpected exact witness unresolved inventory')
    print('PROBE undefined ' + mode + ' ' + json.dumps(sorted(unresolved)), file=sys.stderr, flush=True)
    expected = expected | witnesses  # unresolved test witnesses only, not definitions or addresses
"""
        require(gate_text.count(anchor) == 1, 'unresolved anchor')
        gate_text = gate_text.replace(anchor, inject + anchor, 1)
        anchor = "    results.append({'mode': mode, 'fresh_objects': len(objects)"
        inject = """    print('PROBE aliases ' + mode + ' ' + json.dumps({k: {'target': v, 'alias_index': symbols[k]['index'], 'alias_value': symbols[k]['value'], 'target_index': symbols[v]['index'], 'target_value': symbols[v]['value']} for k, v in sorted(aliases.items())}), file=sys.stderr, flush=True)
    print('PROBE remaining ' + mode + ' ' + json.dumps(sorted(remaining)), file=sys.stderr, flush=True)
"""
        require(gate_text.count(anchor) == 1, 'alias reporting anchor')
        gate_text = gate_text.replace(anchor, inject + anchor, 1)
        gate.write_text(gate_text, encoding='utf8')
        layout = {'diagnostic_only': True''')
start = "        for name, root in [('stock', ROOT), ('candidate', copy)]:"
end = "    print('Reproduced the expected failure; integration is NOT approved.')"
if source.count(start) != 1 or source.count(end) != 1:
    raise ValueError('unexpected execution-block anchors')
pos = source.index(start)
stop = source.index(end, pos)
source = source[:pos] + '''        failures = []
        for mode in ('c', 'cpp'):
            env = dict(os.environ, PROBE_MODE=mode)
            cmd = [sys.executable, '-B', str(copy / 'scripts/verify-source-aggregate.py'), '--tool-dir', str(tool), '--out', str(temp / ('out-' + mode)), '--compact-map']
            try:
                p = subprocess.run(cmd, cwd=copy, env=env, capture_output=True, text=True, timeout=300)
                clean = lambda s: s.replace(str(temp), '<TEMP>').replace(str(ROOT), '<ROOT>').replace(str(tool), '<TOOL>').replace(str(Path.home()), '<HOME>')
                print(json.dumps({'mode': mode, 'exit': p.returncode, 'stdout': clean(p.stdout), 'stderr': clean(p.stderr)}), flush=True)
                records = lambda label: [x[len(label):] for x in p.stderr.splitlines() if x.startswith(label)]
                require(p.returncode == 0, 'candidate gate subprocess failed')
                result = json.loads(p.stdout)
                require(result['passed'] is True and result['results'] == [{'mode': mode, 'fresh_objects': 143, 'candidate_aliases': 72, 'remaining_undefined': 9}], 'unexpected result')
                require(len(records('PROBE inventory ' + mode + ' ')) == 1, 'inventory record')
                undefined = records('PROBE undefined ' + mode + ' ')
                aliases = records('PROBE aliases ' + mode + ' ')
                remaining = records('PROBE remaining ' + mode + ' ')
                require(len(undefined) == len(aliases) == len(remaining) == 1, 'missing or duplicate records')
                u, a, r = json.loads(undefined[0]), json.loads(aliases[0]), json.loads(remaining[0])
                require(len(u) == 81 and len(set(u)) == 81 and len(a) == 72 and len(r) == 9 and set(u) == set(a) | set(r), 'record inventory mismatch')
                require(all(x['alias_index'] == x['target_index'] and x['alias_value'] == x['target_value'] and x['alias_index'] not in (0, 65521) for x in a.values()), 'alias target mismatch')
            except Exception as exc:
                failures.append(mode)
                print(json.dumps({'mode': mode, 'failure': str(exc).replace(str(temp), '<TEMP>').replace(str(ROOT), '<ROOT>').replace(str(tool), '<TOOL>').replace(str(Path.home()), '<HOME>')}), flush=True)
        if failures:
            raise SystemExit('Conditional witness failed: ' + ', '.join(failures))
''' + source[stop:]
source = replace_once(source, end, "    print('Conditional witness only; original gate NOT approved; no address or ABI evidence.')")
exec(compile(source, str(base), 'exec'), {'__name__': '__main__', '__file__': str(base)})
