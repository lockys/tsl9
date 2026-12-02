#!/usr/bin/env python3
"""Offline exploratory compiler variants; success is not assumed."""
import json
from pathlib import Path
import re
import runpy
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
t = runpy.run_path(str(ROOT / 'experiments/v4160-callback-store-c-trial/trial.py'))
need = t['need']
OLD = t['OLD']
BIND = '    register uint32_t base __asm__("s1");\n    __asm__ volatile("":"=r"(base)::"memory");\n'
VARIANTS = {
    'single-first': BIND + '    *(volatile uint32_t *)(uintptr_t)(base + 4u) = 0;\n    CALL_PORT("sw zero, 8(s1)");',
    'single-second': BIND + '    CALL_PORT("sw zero, 4(s1)");\n    *(volatile uint32_t *)(uintptr_t)(base + 8u) = 0;\n    LIVE;',
    'pointer-index': BIND + '    volatile uint32_t *p = (volatile uint32_t *)(uintptr_t)base;\n    p[1] = 0;\n    p[2] = 0;\n    LIVE;',
    'byte-pointer': BIND + '    volatile unsigned char *p = (volatile unsigned char *)(uintptr_t)base;\n    *(volatile uint32_t *)(p + 4) = 0;\n    *(volatile uint32_t *)(p + 8) = 0;\n    LIVE;',
    'helper-call': BIND + '    trial_store(base);\n    LIVE;',
}
HELPER = '__attribute__((noinline, used)) static void trial_store(uint32_t base) {\n    volatile uint32_t *p = (volatile uint32_t *)(uintptr_t)base;\n    p[1] = 0;\n    p[2] = 0;\n}\n'
DECL = 'REGION void tsl9_callback_table_block_90e0(void)'

def classify(stderr, src, text, name):
    need(text.count(DECL) == 1, 'declaration not unique')
    line = text[:text.index(DECL)].count('\n') + 1
    prefix = f'{src}:{line}:13: error: '
    sp = prefix + 'Stack pointer required, but has been reserved.'
    ra = prefix + 'Return address register required, but has been reserved.'
    expected = [ra, sp] if name == 'helper-call' else [sp]
    rows = stderr.splitlines()
    errors = [x for x in rows if re.search(r'\b(?:fatal )?error:', x)]
    excerpt = f'  {line} | {DECL}'
    return errors == expected and any(rows[i] == expected[0] and i + 1 < len(rows) and rows[i+1] == excerpt for i in range(len(rows)))

def compare(base, candidate, reference):
    sections = {k: t['differences'](base[0].get(k, b''), candidate[0].get(k, b'')) for k in base[0].keys() | candidate[0].keys() if k not in base[0] or k not in candidate[0] or base[0][k] != candidate[0][k]}
    return sections, base[1] == candidate[1], t['differences'](reference, candidate[2]), candidate[3]

def main():
    # Original experiment enforces pinned inputs, complete baseline and mutant checks.
    t['main']()
    original = t['SOURCE'].read_bytes(); image = t['BIN'].read_bytes()
    t['check_source'](original); need(t['sha'](image) == t['BIN_SHA'], 'BIN hash')
    text = original.decode('utf-8'); need(text.count(OLD) == 1 and text.count(DECL) == 1, 'source anchors')
    manifest = json.loads(t['MANIFEST'].read_text(encoding='utf-8'))
    blocks = re.findall(r'/\* Original\s*([0-9A-Fa-f]+)\.\.([0-9A-Fa-f]+) \*/\s*REGION void (tsl9_callback_table_\w+)\(void\)', text)
    with tempfile.TemporaryDirectory(prefix='callback-variants-') as temp:
        d = Path(temp).resolve(); need(not d.is_relative_to(ROOT.resolve()), 'temp inside repo')
        (d/'layout.ld').write_text('SECTIONS { .owner 0x901a : {\n'+''.join('KEEP(*(.text.%s))\n' % b[2] for b in blocks)+'} }\n')
        reference = image[0x101a:0x1124]
        for mode in ('c', 'cpp'):
            flags = manifest['code_profiles']['ring-bank'][mode]
            base = None
            for name, replacement in [('baseline', OLD), *VARIANTS.items()]:
                source = text.replace(OLD, replacement)
                if name == 'helper-call': source = source.replace(DECL, HELPER + DECL)
                src = d/(name+'.c'); obj = d/(name+'.o'); elf = d/(name+'.elf')
                src.write_text(source, encoding='utf-8')
                cmd = [str(t['CLANG']), *flags, '-c', str(src), '-o', str(obj)]
                p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=60)
                print('\n', mode, name, 'compile exit', p.returncode)
                if p.stdout or p.stderr: print((p.stdout+p.stderr).rstrip())
                if p.returncode:
                    need(name != 'baseline', 'baseline compile failed')
                    need(classify(p.stdout+p.stderr, src, source, name), mode+' '+name+' unexpected compiler failure:\n'+p.stdout+p.stderr)
                    print('classification:', 'reserved-RA and reserved-SP exact' if name == 'helper-call' else 'reserved-SP exact')
                    continue
                code, relocs = t['parse'](obj)
                link = subprocess.run([str(t['LINK']), '--no-relax', '--no-undefined', '-T', str(d/'layout.ld'), '-o', str(elf), str(obj)], cwd=d, capture_output=True, text=True, timeout=60)
                print('link exit', link.returncode)
                if link.stdout or link.stderr: print((link.stdout+link.stderr).rstrip())
                if link.returncode:
                    need(name != 'baseline', 'baseline link failed')
                    print('REJECT: link failure'); continue
                linked, lr = t['parse'](elf)
                layout = {k for k,v in linked.items() if v} == {'.owner'} and not lr
                result = (code, relocs, linked.get('.owner', b''), layout)
                if name == 'baseline':
                    need(result[2] == reference and layout, 'baseline mismatch'); base = result
                    continue
                changes, same_reloc, diff, valid = compare(base, result, reference)
                print('selected executable sections changed:', changes)
                print('all relocations equal:', same_reloc, '' if same_reloc else repr((base[1], result[1])))
                print('linked layout valid:', valid, 'BIN differences:', diff)
                print('ACCEPT' if not changes and same_reloc and not diff and valid else 'REJECT')
    need(t['SOURCE'].read_bytes() == original and t['BIN'].read_bytes() == image, 'input changed')

if __name__ == '__main__': main()
