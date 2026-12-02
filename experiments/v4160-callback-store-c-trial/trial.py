#!/usr/bin/env python3
"""Offline trial only: compile copies, compare entire owner and original image."""
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'src/native/receive/callback_table.c'
MANIFEST = ROOT / 'src/source-build-manifest.json'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
LINK = CLANG.with_name('ld.lld.exe')
SOURCE_SHA = '3c5d7a3cb3c02e301c158c136a1cdbb1a70839100f2b54bb89431160d92bfeb2'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
OLD = '    CALL_PORT("sw zero, 4(s1)");\n    CALL_PORT("sw zero, 8(s1)");'
NEW = '    register uint32_t base __asm__("s1");\n    __asm__ volatile("":"=r"(base)::"memory");\n    *(volatile uint32_t *)(uintptr_t)(base + 4u) = 0;\n    *(volatile uint32_t *)(uintptr_t)(base + 8u) = 0;\n    LIVE;'

def need(value, message):
    if not value: raise ValueError(message)

def sha(data): return hashlib.sha256(data).hexdigest()

def check_source(data):
    need(sha(data) == SOURCE_SHA, 'source checksum mismatch')

class CommandFailure(RuntimeError):
    def __init__(self, cmd, result):
        self.result = result
        super().__init__('command: '+repr(list(map(str, cmd)))+'\n'+result.stdout+result.stderr)

def run(cmd, cwd):
    p = subprocess.run([str(x) for x in cmd], cwd=cwd, capture_output=True, text=True, timeout=60)
    if p.returncode: raise CommandFailure(cmd, p)

def compile_trial(cmd, cwd, src, text):
    try:
        run(cmd, cwd)
    except CommandFailure as exc:
        declaration = 'REGION void tsl9_callback_table_block_90e0(void)'
        need(text.count(declaration) == 1, 'trial declaration not unique')
        line = text[:text.index(declaration)].count('\n') + 1
        expected = f'{src}:{line}:13: error: Stack pointer required, but has been reserved.'
        errors = [row for row in (exc.result.stdout+'\n'+exc.result.stderr).splitlines() if re.search(r'\b(?:fatal )?error:', row)]
        if errors != [expected] or declaration not in exc.result.stderr:
            raise RuntimeError('unexpected trial compiler failure; not an expected rejection:\n'+str(exc)) from exc
        print('expected diagnostic:', expected)
        return False
    return True

def check_mutant(baseline, mutant, reference):
    section = '.text.tsl9_callback_table_block_90e0'
    original, changed = baseline[0], mutant[0]
    need(set(original) == set(changed), 'mutant section inventory changed')
    need(all(original[k] == changed[k] for k in original if k != section), 'mutant changed unrelated section')
    before, after = original[section], changed[section]
    need(before[0x22:0x26] == bytes.fromhex('23a40400'), 'mutant original store bytes mismatch')
    need(after[0x22:0x24] == bytes.fromhex('88c4'), 'mutant replacement store bytes mismatch')
    need(after == before[:0x22] + bytes.fromhex('88c4') + before[0x26:], 'mutant target section changed beyond store')
    need(baseline[1] == mutant[1], 'mutant relocations changed')
    need(reference[0xe8:0xec] == bytes.fromhex('23a40400') and mutant[2][0xe8:0xea] == bytes.fromhex('88c4'), 'mutant linked store mismatch')
    need(differences(reference, mutant[2])[0] == '+0xaf:94>93', 'mutant linked branch difference mismatch')

def parse(path):
    data = path.read_bytes()
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    need(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[2] == 243 and h[1] in (1, 2), 'ELF identity')
    sections = [struct.unpack_from('<10I', data, h[6]+i*h[11]) for i in range(h[12])]
    def payload(s): return data[s[4]:s[4]+s[5]]
    def string(buf, n): return buf[n:buf.index(b'\0', n)].decode()
    sn = payload(sections[h[13]])
    names = [string(sn, s[0]) for s in sections]
    code = {names[i]: payload(s) for i,s in enumerate(sections) if s[2] & 4 and s[1] == 1}
    relocs = []
    for s in sections:
        if s[1] != 4: continue
        sym = sections[s[6]]; strings = payload(sections[sym[6]])
        for off in range(s[4], s[4]+s[5], s[9]):
            place, info, add = struct.unpack_from('<IIi', data, off)
            no = struct.unpack_from('<I', data, sym[4]+(info >> 8)*sym[9])[0]
            relocs.append((names[s[7]], place, info & 255, string(strings, no), add))
    return code, sorted(relocs)

def differences(a, b):
    return ['+0x%x:%s>%s' % (i, f'{a[i]:02x}' if i < len(a) else '--', f'{b[i]:02x}' if i < len(b) else '--') for i in range(max(len(a),len(b))) if i >= len(a) or i >= len(b) or a[i] != b[i]]

def main():
    original = SOURCE.read_bytes(); image = BIN.read_bytes()
    check_source(original)
    need(sha(image) == BIN_SHA, 'fixed BIN checksum mismatch')
    need(sha(CLANG.read_bytes()) == '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'clang checksum mismatch')
    need(sha(LINK.read_bytes()) == 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f', 'linker checksum mismatch')
    text = original.decode('utf-8'); need(text.count(OLD) == 1, 'unique original store pair')
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    units = [u for u in manifest['native_units'] if u.get('name') == 'callback-table']
    need(len(units) == 1 and units[0]['curated_unit'] == 'src/native/receive/callback_table.c' and units[0]['profile'] == 'ring-bank', 'manifest owner mismatch')
    blocks = re.findall(r'/\* Original\s*([0-9A-Fa-f]+)\.\.([0-9A-Fa-f]+) \*/\s*REGION void (tsl9_callback_table_\w+)\(void\)', text)
    need(len(blocks) == 20 and int(blocks[0][0],16) == 0x901a and int(blocks[-1][1],16) == 0x9124, 'owner block inventory')
    need(all(int(a[1],16) == int(b[0],16) for a,b in zip(blocks,blocks[1:])), 'owner gap')
    with tempfile.TemporaryDirectory(prefix='callback-store-trial-') as tmp:
        d = Path(tmp).resolve()
        need(not d.is_relative_to(ROOT.resolve()), 'temporary directory must be outside repository')
        envtmp = tempfile.gettempdir()
        print('external temp:', d, '(system temp:', envtmp, ')')
        layout = 'SECTIONS { .owner 0x901a : {\n' + ''.join('KEEP(*(.text.%s))\n' % b[2] for b in blocks) + '} }\n'
        (d/'layout.ld').write_text(layout)
        for mode in ('c','cpp'):
            flags = manifest['code_profiles']['ring-bank'][mode]
            results = {}
            for variant in ('original','trial','negative'):
                src = d/(variant+'.c'); obj = d/(variant+'.o'); elf = d/(variant+'.elf')
                s = text.replace(OLD, NEW) if variant == 'trial' else text
                if variant == 'negative': s = s.replace(OLD, OLD.replace('sw zero, 8(s1)', 'sw a0, 8(s1)'))
                src.write_text(s, encoding='utf-8')
                cmd = [CLANG, *flags, '-c', src, '-o', obj]
                if variant == 'trial':
                    if not compile_trial(cmd, d, src, s):
                        print(mode, 'trial REJECT: expected compilation failure')
                        results[variant] = None
                        continue
                else:
                    run(cmd, d)
                code, reloc = parse(obj)
                expected = {'.text.'+b[2] for b in blocks} | {'.text'}
                if variant != 'trial':
                    need(code.get('.text') == b'', 'nonempty generic text')
                    need(set(code) == expected, 'unexpected executable sections: '+repr(set(code)^expected))
                run([LINK, '--no-relax', '--no-undefined', '-T', d/'layout.ld', '-o', elf, obj], d)
                linked, linked_reloc = parse(elf)
                layout_ok = {k for k,v in linked.items() if v} == {'.owner'} and not linked_reloc
                if variant != 'trial': need(layout_ok, 'linked layout/relocations: '+repr((list(linked), linked_reloc)))
                results[variant] = (code, reloc, linked.get('.owner', b''), layout_ok)
            baseline, candidate, negative = (results[k] for k in ('original','trial','negative'))
            reference = image[0x101a:0x1124]
            need(baseline[2] == reference, mode+' original owner differs from fixed BIN: '+repr(differences(reference,baseline[2])))
            for start, end, name in blocks:
                need(len(baseline[0]['.text.'+name]) == int(end,16)-int(start,16), 'original block size: '+name)
            expected_relocs = sorted([
                ('.text.tsl9_callback_table_block_9026',6,44,'tsl9_callback_table_block_9070',0),
                ('.text.tsl9_callback_table_block_902e',20,44,'tsl9_callback_table_block_905a',0),
                ('.text.tsl9_callback_table_block_9044',10,44,'tsl9_callback_table_block_9058',0),
                ('.text.tsl9_callback_table_block_9070',2,16,'tsl9_callback_table_block_9026',0),
                ('.text.tsl9_callback_table_block_9076',2,45,'tsl9_callback_table_block_9066',0),
                ('.text.tsl9_callback_table_block_90c6',2,16,'tsl9_callback_table_block_9110',0),
                ('.text.tsl9_callback_table_block_90cc',10,44,'tsl9_callback_table_block_90e0',0),
                ('.text.tsl9_callback_table_block_9110',4,16,'tsl9_callback_table_block_90c6',0)])
            need(baseline[1] == expected_relocs, 'original relocation mismatch: '+repr(baseline[1]))
            print(mode, 'original: all 20 sections linked exactly to BIN 0x901a..0x9124; relocations:', len(baseline[1]))
            for label, result in [('trial',candidate),('negative',negative)]:
                if result is None: continue
                changed = {name: differences(baseline[0].get(name,b''),result[0].get(name,b'')) for name in baseline[0].keys() | result[0].keys() if name not in baseline[0] or name not in result[0] or baseline[0][name] != result[0][name]}
                rd = (baseline[1] != result[1]); bd = differences(reference,result[2])
                print(mode, label, 'ACCEPT' if not changed and not rd and not bd and result[3] else 'REJECT')
                print('  changed sections:', changed)
                print('  relocation equal:', not rd, '' if not rd else repr((baseline[1],result[1])))
                print('  linked layout valid:', result[3])
                print('  linked BIN diff:', bd)
                if label == 'negative': check_mutant(baseline, result, reference)
    need(SOURCE.read_bytes() == original and sha(BIN.read_bytes()) == BIN_SHA, 'input changed during trial')

if __name__ == '__main__': main()
