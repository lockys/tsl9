#!/usr/bin/env python3
"""Offline candidate inventory experiment; never promotes or changes existing files."""
import hashlib
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
base = ROOT / 'experiments/v4160-two-leaf-offline/integration_attempt.py'

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('unexpected transformation anchor: ' + old[:80])
    return text.replace(old, new, 1)

# The original imports helpers before its own source pin checks. This wrapper pins
# its immediate script before execution, but does not claim a closed import chain.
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
        require(gate_text.count(anchor) == 1, 'unresolved anchor')
        gate_text = gate_text.replace(anchor, "    print('PROBE unresolved ' + mode + ' ' + json.dumps({'count': len(unresolved), 'extra': sorted(unresolved - set(aliases) - expected), 'missing': sorted((set(aliases) | expected) - unresolved)}), file=sys.stderr, flush=True)\\n" + anchor, 1)
        gate.write_text(gate_text, encoding='utf8')
        layout = {'diagnostic_only': True''')
start = "        for name, root in [('stock', ROOT), ('candidate', copy)]:"
end = "    print('Reproduced the expected failure; integration is NOT approved.')"
if source.count(start) != 1 or source.count(end) != 1:
    raise ValueError('unexpected execution-block anchors')
pos = source.index(start)
stop = source.index(end, pos)
source = source[:pos] + '''        for mode in ('c', 'cpp'):
            env = dict(os.environ, PROBE_MODE=mode)
            cmd = [sys.executable, '-B', str(copy / 'scripts/verify-source-aggregate.py'), '--tool-dir', str(tool), '--out', str(temp / ('out-' + mode)), '--compact-map']
            p = subprocess.run(cmd, cwd=copy, env=env, capture_output=True, text=True, timeout=300)
            print(json.dumps({'mode': mode, 'exit': p.returncode, 'stdout': p.stdout.replace(str(temp), '<TEMP>').replace(str(ROOT), '<ROOT>'), 'stderr': p.stderr.replace(str(temp), '<TEMP>').replace(str(ROOT), '<ROOT>')}))
            require(p.returncode != 0 and 'Unexpected unresolved inventory' in p.stderr and 'PROBE inventory ' + mode + ' 143 exact ordered inputs' in p.stderr, 'unexpected candidate outcome ' + mode)
            prefix = 'PROBE unresolved ' + mode + ' '
            records = [line[len(prefix):] for line in p.stderr.splitlines() if line.startswith(prefix)]
            require(len(records) == 1, 'missing or duplicate unresolved record ' + mode)
            require(json.loads(records[0]) == {'count': 81, 'extra': ['tsl9_ab72_data', 'tsl9_b3da_data'], 'missing': []}, 'unexpected unresolved set ' + mode)
''' + source[stop:]
# Preserve __file__ so original ROOT calculation remains correct.
exec(compile(source, str(base), 'exec'), {'__name__': '__main__', '__file__': str(base)})
