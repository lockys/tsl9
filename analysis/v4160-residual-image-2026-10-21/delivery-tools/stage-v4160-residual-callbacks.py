"""Create-only staging of sealed source-bound callbacks; no target execution."""
from pathlib import Path
import argparse, hashlib, json, runpy, shutil

W = Path(__file__).resolve().parents[1]
ROOT = W / 'experiments/tsl9-v4160-startup'
PART = W / 'apk-analysis/tsl9-v4160-residual-image-2026-10-21/native-triage'
PREVIOUS = ROOT / 'build/data-anchor-extension-ffd4a69b972f49c49ac160191624e4ba/gatt-ingress-verification.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: json.loads(p.read_bytes())


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--seal-sha256', required=True)
    args = parser.parse_args()
    assert sha(PREVIOUS) == '8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852'
    before = read(PREVIOUS)
    for n, h in before['source_files'].items(): assert sha(ROOT / Path(n.replace('\\', '/'))) == h, n
    assert sha(ROOT / 'evidence/gatt-ingress-integration.json') == '7cf784bcca2c2b92187b900e3c37cdd8e8e477b7090ae9e1010b738b9a56e448'
    assert sha(PART / 'seal.json') == args.seal_sha256
    seal = read(PART / 'seal.json')
    assert seal['passed'] and seal['writers_stopped']
    for n, h in seal['files'].items():
        p = (PART / n).resolve()
        assert p.is_relative_to(PART.resolve()) and sha(p) == h, n
    plan = read(PART / 'plan.json'); cfg = read(PART / 'cfg-proof.json')
    assert cfg['passed'] and plan['CFG_review_sha256'] == sha(PART / 'cfg-proof.json')
    assert (plan['code_bytes'], plan['RO_bytes'], len(plan['sections']), len(plan['defined_symbols']), len(plan['relocations'])) == (318, 0, 2, 2, 24)
    for key in ('existing_code_views', 'existing_data_anchors', 'new_RAM_views', 'relative32_expressions'):
        assert not plan.get(key), key
    assert all(s['elf_type'] == 0 and s['size'] == 0 for s in plan['defined_symbols'])
    spec = read(ROOT / 'evidence/gatt-ingress-integration.json')
    assert plan['source_firmware_sha256'] == spec['firmware_sha256']
    ELF = runpy.run_path(str(ROOT / 'verify.py'))['ELF']
    old = ELF(Path(before['modes']['c']['integrated_object']))
    for mode in ('c', 'cpp'):
        assert sha(Path(before['modes'][mode]['integrated_object'])) == before['modes'][mode]['integrated_sha256']
    real = {s['name']: s for s in old.symbols if s['name'] and s['index'] not in (0, 0xfff1) and old.sections[s['index']]['flags'] & 2}
    new = {s['name'] for s in plan['defined_symbols']}
    assert len(new) == 2 and not new & (set(real) | set(spec['expected_undefined_symbols']))
    assert set(plan['expected_undefined_symbols']) == {'__tsl9v4160_call_8b6e', '__tsl9v4160_gatt_code_13e0e'}
    for n, row in plan['expected_undefined_symbols'].items():
        symbol = real[n]
        assert before['allocations'][old.sections[symbol['index']]['name']]['originalVA'] + symbol['value'] == row['originalVA']
    for s in plan['sections']:
        for o in before['allocations'].values():
            assert not (s['originalVA'] < o['originalVA'] + o['bytes'] and o['originalVA'] < s['originalVA'] + s['bytes'])
    base = 'residual_callbacks_native'
    module = dict(name='residual-callbacks', source=f'src/{base}.c', header=f'src/{base}.h', plan='evidence/residual-callbacks-plan.json', cfg_evidence='evidence/residual-callbacks-cfg.json', source_sha256=sha(PART / f'src/{base}.c'), header_sha256=sha(PART / f'src/{base}.h'), plan_sha256=sha(PART / 'plan.json'), cfg_sha256=sha(PART / 'cfg-proof.json'))
    spec['name'] = 'residual-callbacks-original-VA-storage-with-ROM-and-callback-contracts-open'
    spec['modules'].append(module)
    spec['required_providers'] = sorted(set(spec['required_providers']) | new)
    old_counts = before['modes']['c']
    spec['expected_counts'] = dict(code_bytes=old_counts['code_bytes'] + 318, RO_bytes=old_counts['RO_bytes'], allocation_sections=old_counts['allocation_sections'] + 2, relocations=old_counts['relocations'] + 24)
    spec['preserved_gatt_ingress_stage_sha256'] = sha(PREVIOUS)
    spec['residual_callback_producer_seal_sha256'] = args.seal_sha256
    assert spec['expected_relative32_expression_count'] == 5
    pairs = [(PART / f'src/{base}.c', ROOT / f'src/{base}.c'), (PART / f'src/{base}.h', ROOT / f'src/{base}.h'), (PART / 'plan.json', ROOT / 'evidence/residual-callbacks-plan.json'), (PART / 'cfg-proof.json', ROOT / 'evidence/residual-callbacks-cfg.json')]
    target = ROOT / 'evidence/residual-callbacks-integration.json'
    assert not target.exists() and all(p.is_file() and (not q.exists() or sha(q) == sha(p)) for p, q in pairs)
    for p, q in pairs:
        if not q.exists(): shutil.copyfile(p, q)
        assert sha(p) == sha(q)
    data = json.dumps(spec, indent=2) + '\n'
    print('*** Begin Patch\n*** Add File: ' + target.relative_to(W).as_posix())
    print('\n'.join('+' + x for x in data.splitlines())); print('*** End Patch')


if __name__ == '__main__': main()
