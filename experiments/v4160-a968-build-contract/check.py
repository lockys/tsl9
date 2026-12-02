#!/usr/bin/env python3
"""First-stage offline A968 source/object contract; not a build manifest."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'experiments/v4160-a968-derived-provenance/prototype.py': 'b7ef175f182f5438397d97e107e2473d912056b0ab0942bba2adec79fc71ffec',
    'scripts/verify-curated-source.py': '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
    'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py': '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
    'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    'experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c': '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
    'src/native/receive/state_leaf_reads.c': '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
    'experiments/v4160-a968-pic-split/leaf.c': '9011f780da9a96f71e486a46bfa89e0f92f3f93e2197c21d92a5760ccbb58200',
}
CLANG = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe')
CLANG_PIN = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
DERIVED_PIN = '2ea63e56b3cccebd592f2786a927876ee17b4e650de429f7b8a0d6bf6a0467f6'
RECEIPT = 'experiments/v4160-a968-derived-provenance/run-01/receipt.json'
RECEIPT_PIN = '70d0b6d66941849149aa0ad00406ff56bcc7c3b7807bfa0c97012638f828d3bc'
BASELINE_PIN = 'aeb9894860c97d40149da8a7f8bcbf07b3ef3bedbc244774e029d22c634bda68'
PIC_SECTION = '.text.tsl9_state_leaf_entry_a968'
PIC_UND = dict(name='state_byte', value=0, size=0, info=16, other=2, index=0)
PIC_LOCAL = dict(name='.Lpcrel_hi0', value=0, size=0, info=0, other=0, index=3)
PIC = dict(sections=[dict(name='.text', type=1, flags=6, size=0, data=''),
                     dict(name=PIC_SECTION, type=1, flags=6, size=14, data='17050000034505003335a0008280')],
           symbols=[dict(name='', value=0, size=0, info=0, other=0, index=0),
                    dict(name='<source>', value=0, size=0, info=4, other=0, index=65521),
                    dict(PIC_LOCAL, index=PIC_SECTION),
                    dict(name='$x.0', value=0, size=0, info=0, other=0, index=PIC_SECTION),
                    dict(name='$d.1', value=0, size=0, info=0, other=0, index='.comment'),
                    dict(name='$d.2', value=0, size=0, info=0, other=0, index='.riscv.attributes'),
                    dict(name='tsl9_state_leaf_entry_a968', value=0, size=14, info=18, other=0, index=PIC_SECTION), PIC_UND],
           relocations=[dict(owner=PIC_SECTION, offset=0, type=23, addend=0, symbol=PIC_UND),
                        dict(owner=PIC_SECTION, offset=4, type=24, addend=0, symbol=PIC_LOCAL)])


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_inputs():
    for path, expected in PINS.items():
        need(sha((ROOT / path).read_bytes()) == expected, 'pinned input: ' + path)
    need(sha(CLANG.read_bytes()) == CLANG_PIN, 'pinned compiler')


def exact_facts(path, reader):
    e = reader(path)
    need(e.kind == 1 and e.flags == 1, 'ELF object kind')
    sections = [dict(name=s['name'], type=s['type'], flags=s['flags'], size=s['size'],
                     data=None if s['type'] == 8 else e.data(s).hex())
                for s in e.sections if s['flags'] & 2]
    symbols = []
    for s in e.symbols:
        x = dict(s)
        if x['info'] & 15 == 4:  # STT_FILE depends on the temporary filename.
            x['name'] = '<source>'
        if 0 < x['index'] < len(e.sections):
            x['index'] = e.sections[x['index']]['name']
        if x['info'] & 15 == 2 and x['size']:
            e.function_bytes(s)  # validates section bounds
        symbols.append(x)
    relocs = [dict(owner=r['owner'], offset=r['offset'], type=r['type'], addend=r['addend'], symbol=r['symbol']) for r in e.relocations]
    return dict(sections=sections, symbols=symbols, relocations=relocs)


def check_facts(facts, saved, baseline, pic):
    need(facts['origin']['verifier'] == facts['curated']['verifier'] and facts['origin']['exact'] == facts['curated']['exact'], 'original origin/curated exact facts')
    for label, expected in [('origin', 'original'), ('curated', 'original'), ('derived', 'derived'), ('split', 'split')]:
        need(facts[label]['verifier'] == saved['facts'][expected], label + ' receipt facts')
        need(facts[label]['exact'] == baseline[expected], label + ' fixed exact facts')
    need(facts['leaf']['exact'] == pic, 'PIC leaf exact facts')


def run():
    check_inputs()
    p = runpy.run_path(str(ROOT / 'experiments/v4160-a968-derived-provenance/prototype.py'))
    v = runpy.run_path(str(ROOT / 'scripts/verify-curated-source.py'))
    elf = runpy.run_path(str(ROOT / p['PARSER']))['ELF']
    raw_receipt = (ROOT / RECEIPT).read_bytes()
    need(sha(raw_receipt) == RECEIPT_PIN, 'pinned receipt')
    receipt = json.loads(raw_receipt)
    raw_baseline = Path(__file__).with_name('baseline.json').read_bytes()
    need(sha(raw_baseline) == BASELINE_PIN, 'pinned local baseline')
    baseline = json.loads(raw_baseline)
    manifest = json.loads((ROOT / 'src/source-manifest.json').read_bytes())
    units = [u for u in manifest['native_units'] if u['name'] == 'state-leaf-reads']
    need(len(units) == 1 and units[0]['origin_unit'] == p['ORIGIN'] and units[0]['curated_unit'] == p['CURATED'] and units[0]['profile'] == 'queue-consumer-a0-a5', 'pinned unit')
    orig = (ROOT / p['ORIGIN']).read_bytes()
    curated = (ROOT / p['CURATED']).read_bytes()
    derived = p['derive'](orig)
    need(sha(derived) == DERIVED_PIN and p['derive'](curated) == derived, 'exact derived source')
    leaf = (ROOT / 'experiments/v4160-a968-pic-split/leaf.c').read_bytes()
    with tempfile.TemporaryDirectory(prefix='a968-contract-') as tmp:
        folder = Path(tmp)
        for mode in ('c', 'cpp'):
            facts = {}
            for label, source in [('origin', orig), ('curated', curated), ('derived', derived), ('split', p['derive'](curated)), ('leaf', leaf)]:
                src, obj = folder / (mode + '-' + label + '.c'), folder / (mode + '-' + label + '.o')
                src.write_bytes(source)
                flags = v['flags'](units[0], mode) + (['-fpic'] if label == 'leaf' else [])
                subprocess.run([str(CLANG), *flags, '-c', str(src), '-o', str(obj)], check=True, capture_output=True)
                facts[label] = {'verifier': v['facts'](obj, elf), 'exact': exact_facts(obj, elf)}
            saved = receipt['modes'][mode]
            need(v['flags'](units[0], mode) == saved['flags'], 'receipt compiler flags')
            check_facts(facts, saved, baseline[mode], PIC)
            need(p['compare'](facts['origin']['verifier'], facts['derived']['verifier']) == saved['delta'], 'receipt scoped delta')
            print('PASS', mode, 'original pair, derived pair, scoped delta, fresh PIC leaf')
    check_inputs()


if __name__ == '__main__':
    run()
