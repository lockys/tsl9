#!/usr/bin/env python3
"""Scoped, offline derived-source experiment; no firmware execution."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PIN = '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487'
VERIFIER_PIN = '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832'
PARSER_PIN = '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'
ORIGIN = 'experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c'
CURATED = 'src/native/receive/state_leaf_reads.c'
VERIFIER = 'scripts/verify-curated-source.py'
PARSER = 'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py'
CLANG = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe')
NAME = 'tsl9_state_leaf_entry_a968'
START = b'/* Original A968..A976 */'
END = b'/* Original A976..A99A */'
BEFORE = b'''/* Original A968..A976 */
REGION void tsl9_state_leaf_entry_a968(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nauipc a0, 0x20001\\n.option pop\\n");
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + 1385u); LIVE;
    CALL_PORT(".option push\\n.option norvc\\nsnez a0, a0\\n.option pop\\n");
    CALL_PORT("ret");
    __builtin_unreachable();
}

'''

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def derive(data):
    need(data.count(START) == data.count(END) == data.count(BEFORE) == 1, 'unique exact replacement and markers required')
    need(data.index(START) < data.index(END) and data.index(START) + len(BEFORE) == data.index(END), 'marker boundaries')
    return data.replace(BEFORE, b'', 1)

def compare(original, derived):
    a = original.copy(); b = derived.copy()
    removed = [x for x in a['functions'] if x['name'] == NAME]
    need(len(removed) == 1 and removed[0]['bytes'] == 14, 'original 14-byte function')
    a['functions'] = [x for x in a['functions'] if x['name'] != NAME]
    section = '.text.' + NAME
    removed_sections = [x for x in a['allocated_sections'] if x['name'] == section]
    need(len(removed_sections) == 1 and removed_sections[0]['bytes'] == 14 and removed_sections[0]['flags'] == 6 and removed_sections[0]['type'] == 1 and removed_sections[0]['sha256'] == removed[0]['code_sha256'], 'original exact 14-byte alloc section')
    a['allocated_sections'] = [x for x in a['allocated_sections'] if x['name'] != section]
    a['allocated_bytes'] -= 14
    need(a['UND'] == [] and b['UND'] == [NAME], 'only new A968 undefined')
    a['UND'] = [NAME]
    need(a == b, 'remaining complete verifier facts differ')
    need([r for r in b['relocations'] if r['symbol'] == NAME] == [dict(owner='.text.tsl9_state_leaf_entry_b082', offset=4, type=17, addend=0, symbol=NAME)], 'expected undefined call relocation')
    return {'removed_function': removed[0], 'removed_section': removed_sections[0], 'new_undefined': NAME}

def create(out):
    manifest_bytes = (ROOT / 'src/source-manifest.json').read_bytes()
    manifest = json.loads(manifest_bytes)
    units = [x for x in manifest['native_units'] if x['name'] == 'state-leaf-reads']
    need(len(units) == 1, 'unique manifest unit')
    unit = units[0]
    need(unit['origin_unit'] == ORIGIN and unit['curated_unit'] == CURATED and unit['origin_unit_sha256'] == PIN and unit['profile'] == 'queue-consumer-a0-a5', 'manifest origin pin and profile')
    original = (ROOT / ORIGIN).read_bytes()
    curated = (ROOT / CURATED).read_bytes()
    need(sha(original) == PIN and curated == original, 'pinned source and original curated source')
    verifier = (ROOT / VERIFIER).read_bytes(); parser = (ROOT / PARSER).read_bytes()
    need(sha(verifier) == VERIFIER_PIN and sha(parser) == PARSER_PIN, 'pinned original verifier and parser')
    derived = derive(original)
    # mkdir fails rather than reuse or overwrite an existing output.
    out.mkdir(exist_ok=False)
    for path, data in [('snapshot/original.c', original), ('snapshot/curated-original.c', curated), ('snapshot/verifier.py', verifier), ('snapshot/elf32.py', parser), ('snapshot/source-manifest.json', manifest_bytes), ('derived/origin.c', derived), ('snapshot/curated-split.c', derive(curated))]:
        target = out / path; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
    m = runpy.run_path(str(out / 'snapshot/verifier.py'))
    reader = runpy.run_path(str(out / 'snapshot/elf32.py'))['ELF']
    receipt = {'scope': 'state-leaf-reads only; derived is not original evidence; no firmware or hardware execution', 'original_sha256': sha(original), 'manifest_sha256': sha(manifest_bytes), 'verifier_sha256': sha(verifier), 'parser_sha256': sha(parser), 'compiler_sha256': sha(CLANG.read_bytes()), 'before': BEFORE.decode(), 'after': '', 'derived_sha256': sha(derived), 'modes': {}}
    for mode in ('c', 'cpp'):
        fs = {}
        for label, path in [('original', out/'snapshot/original.c'), ('derived', out/'derived/origin.c'), ('split', out/'snapshot/curated-split.c')]:
            obj = out / (mode + '-' + label + '.o')
            cmd = [str(CLANG), *m['flags'](unit, mode), '-c', str(path), '-o', str(obj)]
            subprocess.run(cmd, check=True, capture_output=True)
            fs[label] = m['facts'](obj, reader)
        need((out/'derived/origin.c').read_bytes() == derived == (out/'snapshot/curated-split.c').read_bytes(), 'derived and split exact source')
        need(fs['derived'] == fs['split'], 'complete original verifier facts equality')
        delta = compare(fs['original'], fs['derived'])
        receipt['modes'][mode] = {'flags': m['flags'](unit, mode), 'facts': fs, 'delta': delta, 'object_sha256': {label: sha((out/(mode+'-'+label+'.o')).read_bytes()) for label in fs}}
    # Detect accidental modification even if it occurred during compilation.
    need((ROOT / ORIGIN).read_bytes() == original and (ROOT / CURATED).read_bytes() == curated and (ROOT / 'src/source-manifest.json').read_bytes() == manifest_bytes and (out/'derived/origin.c').read_bytes() == derived, 'inputs changed during run')
    (out/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    print('PASS:', out)

def audit(out):
    receipt = json.loads((out/'receipt.json').read_bytes())
    original = (ROOT/ORIGIN).read_bytes()
    need(sha(original) == PIN and (out/'snapshot/original.c').read_bytes() == original, 'original changed')
    derived = derive(original)
    need((out/'derived/origin.c').read_bytes() == derived == (out/'snapshot/curated-split.c').read_bytes(), 'derived modified')
    need((ROOT/CURATED).read_bytes() == original == (out/'snapshot/curated-original.c').read_bytes(), 'curated changed')
    need((out/'snapshot/source-manifest.json').read_bytes() == (ROOT/'src/source-manifest.json').read_bytes(), 'manifest changed')
    unit = [x for x in json.loads((ROOT/'src/source-manifest.json').read_bytes())['native_units'] if x['name'] == 'state-leaf-reads']
    need(len(unit) == 1 and unit[0]['origin_unit'] == ORIGIN and unit[0]['curated_unit'] == CURATED and unit[0]['origin_unit_sha256'] == PIN and unit[0]['profile'] == 'queue-consumer-a0-a5', 'manifest unit changed')
    for path, pin in [('verifier.py', VERIFIER_PIN), ('elf32.py', PARSER_PIN)]:
        need(sha((out/'snapshot'/path).read_bytes()) == pin, 'snapshot tool changed')
    need(receipt['original_sha256'] == PIN and receipt['derived_sha256'] == sha(derived) and receipt['before'] == BEFORE.decode() and receipt['after'] == '', 'receipt source facts')
    need(receipt['manifest_sha256'] == sha((out/'snapshot/source-manifest.json').read_bytes()) and receipt['verifier_sha256'] == VERIFIER_PIN and receipt['parser_sha256'] == PARSER_PIN and receipt['compiler_sha256'] == sha(CLANG.read_bytes()), 'receipt inputs')
    m = runpy.run_path(str(out/'snapshot/verifier.py'))
    reader = runpy.run_path(str(out/'snapshot/elf32.py'))['ELF']
    for mode in ('c', 'cpp'):
        saved = receipt['modes'][mode]
        need(saved['flags'] == m['flags'](unit[0], mode), 'compiler flags')
        fs = {}
        for label in ('original', 'derived', 'split'):
            obj = out/(mode+'-'+label+'.o')
            need(obj.is_file(), f'missing object: {obj.name}; audit requires all build objects')
            need(saved['object_sha256'][label] == sha(obj.read_bytes()), 'object changed')
            fs[label] = m['facts'](obj, reader)
        need(fs == saved['facts'] and fs['derived'] == fs['split'] and compare(fs['original'], fs['derived']) == saved['delta'], 'object facts')
    print('AUDIT PASS:', out)

if __name__ == '__main__':
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[1] != '--audit') or Path(sys.argv[-1]).name != sys.argv[-1] or sys.argv[-1] in ('.', '..'):
        raise SystemExit('usage: prototype.py [--audit] OUTPUT_DIRECTORY_NAME')
    (audit if len(sys.argv) == 3 else create)(HERE / sys.argv[-1])
