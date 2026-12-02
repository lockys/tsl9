import copy
import json
import runpy
from pathlib import Path
from unittest.mock import patch

m = runpy.run_path(str(Path(__file__).with_name('check.py')))
p = runpy.run_path(str(m['ROOT'] / 'experiments/v4160-a968-derived-provenance/prototype.py'))


def rejects(fn, message):
    try:
        fn()
    except ValueError as e:
        if str(e) != message:
            raise
    else:
        raise RuntimeError('accepted negative: ' + message)

original = (m['ROOT'] / p['ORIGIN']).read_bytes()
rejects(lambda: p['derive'](original.replace(p['BEFORE'], b'')), 'unique exact replacement and markers required')
rejects(lambda: p['derive'](original + p['BEFORE']), 'unique exact replacement and markers required')
# Exercise the fixed input guard without modifying any shared input.
fake = copy.copy(m['PINS'])
fake['src/native/receive/state_leaf_reads.c'] = '0' * 64
with patch.dict(m['check_inputs'].__globals__, PINS=fake):
    rejects(m['check_inputs'], 'pinned input: src/native/receive/state_leaf_reads.c')
receipt = json.loads((m['ROOT'] / m['RECEIPT']).read_bytes())
baseline = json.loads(Path(__file__).with_name('baseline.json').read_bytes())
for mode in ('c', 'cpp'):
    saved, base = receipt['modes'][mode], baseline[mode]
    facts = {label: {'verifier': copy.deepcopy(saved['facts'][source]), 'exact': copy.deepcopy(base[source])}
             for label, source in [('origin', 'original'), ('curated', 'original'), ('derived', 'derived'), ('split', 'split')]}
    facts['leaf'] = {'exact': copy.deepcopy(m['PIC'])}
    def check(f):
        m['check_facts'](f, saved, base, m['PIC'])
    check(facts)
    def negative(change, reason):
        f = copy.deepcopy(facts)
        change(f)
        rejects(lambda: check(f), reason)
    negative(lambda f: f['curated']['exact']['sections'].pop(), 'original origin/curated exact facts')
    def both_bad(f):
        for label in ('origin', 'curated'):
            f[label]['verifier']['allocated_bytes'] += 1
    negative(both_bad, 'origin receipt facts')
    negative(lambda f: f['derived']['exact']['sections'][1].update(data='00'), 'derived fixed exact facts')
    negative(lambda f: f['derived']['exact']['relocations'][0].update(type=99), 'derived fixed exact facts')
    negative(lambda f: f['derived']['verifier']['functions'].pop(), 'derived receipt facts')
    negative(lambda f: f['leaf']['exact']['sections'][1].update(data='00'), 'PIC leaf exact facts')
    for index in (0, 1):
        for field, value in [('type', 99), ('offset', 99), ('addend', 99),
                             ('symbol', dict(name='wrong'))]:
            negative(lambda f, i=index, k=field, v=value:
                     f['leaf']['exact']['relocations'][i].update({k: v}), 'PIC leaf exact facts')
    negative(lambda f: f['leaf']['exact']['symbols'][-2].update(info=2), 'PIC leaf exact facts')
    negative(lambda f: f['leaf']['exact']['symbols'].pop(), 'PIC leaf exact facts')
# Exercise the actual entry points while intercepting reads or external dependencies.
g = m['run'].__globals__
read_bytes = Path.read_bytes
for path in (p['PARSER'], m['RECEIPT'], 'src/source-manifest.json'):
    # Receipt has its own guard in run(), not the input-pin table.
    if path == m['RECEIPT']:
        continue
    with patch.dict(g, PINS={path: '0' * 64}):
        rejects(m['check_inputs'], 'pinned input: ' + path)
with patch.dict(g, PINS={}, CLANG_PIN='0' * 64):
    rejects(m['check_inputs'], 'pinned compiler')

manifest_path = m['ROOT'] / 'src/source-manifest.json'
manifest = json.loads(manifest_path.read_bytes())
unit = next(u for u in manifest['native_units'] if u['name'] == 'state-leaf-reads')
real_run_path = runpy.run_path
v = real_run_path(str(m['ROOT'] / 'scripts/verify-curated-source.py'))


def run_negative(reason, *, mutate_manifest=None, derive=None, flags=None, delta=None,
                 receipt_bytes=None, baseline_bytes=None):
    altered_manifest = copy.deepcopy(manifest)
    if mutate_manifest:
        mutate_manifest(altered_manifest)
    pp = dict(p)
    if derive:
        pp['derive'] = derive
    vv = dict(v)
    if flags:
        vv['flags'] = flags
    if delta:
        pp['compare'] = delta
    def load(path):
        if str(path).endswith('prototype.py'):
            return pp
        if str(path).endswith('verify-curated-source.py'):
            return vv
        return {'ELF': None}
    def read(path):
        if path == manifest_path:
            return json.dumps(altered_manifest).encode()
        if path == m['ROOT'] / m['RECEIPT'] and receipt_bytes is not None:
            return receipt_bytes
        if path.name == 'baseline.json' and baseline_bytes is not None:
            return baseline_bytes
        return read_bytes(path)
    # Later guards receive pre-existing pinned facts, not freshly invented evidence.
    def verifier_facts(obj, elf):
        mode, label = obj.stem.split('-', 1)
        return copy.deepcopy(receipt['modes'][mode]['facts'][{'origin': 'original', 'curated': 'original', 'derived': 'derived', 'split': 'split', 'leaf': 'original'}[label]])
    def exact(obj, elf):
        mode, label = obj.stem.split('-', 1)
        return copy.deepcopy(m['PIC'] if label == 'leaf' else baseline[mode][{'origin': 'original', 'curated': 'original', 'derived': 'derived', 'split': 'split'}[label]])
    vv['facts'] = verifier_facts
    with patch.dict(g, check_inputs=lambda: None, exact_facts=exact), \
         patch.object(runpy, 'run_path', side_effect=load), \
         patch.object(Path, 'read_bytes', read), \
         patch.object(m['subprocess'], 'run'):
        rejects(m['run'], reason)


run_negative('pinned receipt', receipt_bytes=b'changed')
run_negative('pinned local baseline', baseline_bytes=b'changed')
for field in ('origin_unit', 'curated_unit', 'profile'):
    def change_unit(doc, field=field):
        next(u for u in doc['native_units'] if u['name'] == 'state-leaf-reads')[field] = 'wrong'
    run_negative('pinned unit', mutate_manifest=change_unit)
run_negative('pinned unit', mutate_manifest=lambda doc: doc['native_units'].append(copy.deepcopy(unit)))
run_negative('pinned unit', mutate_manifest=lambda doc: doc['native_units'].remove(next(u for u in doc['native_units'] if u['name'] == 'state-leaf-reads')))
run_negative('exact derived source', derive=lambda source: b'changed')
def changed_second_derive():
    calls = iter((False, True))
    return lambda source: b'changed' if next(calls) else p['derive'](source)
run_negative('exact derived source', derive=changed_second_derive())
for target in ('c', 'cpp'):
    run_negative('receipt compiler flags', flags=lambda unit, mode:
                 v['flags'](unit, mode) + (['-wrong'] if mode == target else []))
    calls = iter(('c', 'cpp'))
    run_negative('receipt scoped delta', delta=lambda origin, derived:
                 {'wrong': True} if next(calls) == target else p['compare'](origin, derived))
print('PASS: source guards, mocked entry-point guards and in-memory exact-facts mutation rejection')
