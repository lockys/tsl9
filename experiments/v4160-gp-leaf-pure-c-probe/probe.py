#!/usr/bin/env python3
"""Offline compiler/linker experiment; no target execution."""
import argparse, hashlib, json, os, struct, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')

def section(data, name):
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    if h[0][:7] != b'\x7fELF\x01\x01\x01' or h[1] != 2 or h[2] != 243:
        raise ValueError('not RV32 executable')
    sections = [struct.unpack_from('<10I', data, h[6] + i*h[11]) for i in range(h[12])]
    names = sections[h[13]]
    strings = data[names[4]:names[4]+names[5]]
    found = [s for s in sections if strings[s[0]:].split(b'\0',1)[0].decode() == name]
    if len(found) != 1: raise ValueError('section not unique: '+name)
    s = found[0]
    if s[1] != 1 or s[2] & 6 != 6 or s[4]+s[5] > len(data): raise ValueError('invalid section')
    ph = [struct.unpack_from('<8I', data, h[5]+i*h[9]) for i in range(h[10])]
    if not any(p[0] == 1 and p[6] & 1 and p[2] <= s[3] and s[3]+s[5] <= p[2]+p[4] and s[4]-p[1] == s[3]-p[2] for p in ph): raise ValueError('not mapped executable')
    return s[3], data[s[4]:s[4]+s[5]]

# Each cell is (d190 exact, f992 exact), ordered normal, wrong_gp,
# wrong_witness, shifted_pair, wrong_semantics. Applies to both C and C++.
TT, FF = (True, True), (False, False)
EXPECTED = {
    ('hidden', 'static_gp'):   (TT, FF, FF, TT, FF),
    ('default', 'static_gp'):  (TT, FF, FF, TT, FF),
    ('hidden', 'static_nogp'): (FF, FF, FF, FF, FF),
    ('default', 'static_nogp'):(FF, FF, FF, FF, FF),
    ('hidden', 'pic_gp'):      (FF, FF, FF, FF, FF),
    ('default', 'pic_gp'):     (FF, FF, FF, FF, FF),
    ('hidden', 'static_zero'): (TT, FF, FF, TT, FF),
    ('default', 'static_zero'):(TT, FF, FF, TT, FF),
}
VARIANT_NAMES = ('normal', 'wrong_gp', 'wrong_witness', 'shifted_pair', 'wrong_semantics')

def check_results(cases, expected=EXPECTED):
    errors = []
    ids = set()
    for case in cases:
        key = case['id']
        if key in ids: errors.append('duplicate case: ' + key)
        ids.add(key)
        try:
            visibility, config, variant = case['visibility'], case['config'], case['variant']
            if key not in (f'c_{visibility}_{config}_{variant}', f'cpp_{visibility}_{config}_{variant}'):
                raise ValueError('case id disagrees with configuration')
            wanted = expected[(visibility, config)][VARIANT_NAMES.index(variant)]
            actual = tuple(case['results'][n]['exact'] for n in ('d190', 'f992'))
            if any(type(v) is not bool for v in wanted + actual) or actual != wanted:
                errors.append(f'{key}: expected {wanted}, got {actual}')
        except (KeyError, ValueError, IndexError, TypeError) as exc:
            errors.append(f'{key}: invalid expectation/result: {exc}')
    required = {f'{lang}_{vis}_{config}_{variant}' for lang in ('c', 'cpp')
                for vis in ('hidden', 'default') for config in ('static_gp', 'static_nogp', 'pic_gp', 'static_zero')
                for variant in VARIANT_NAMES}
    if ids != required: errors.append(f'case coverage: missing={sorted(required-ids)}, extra={sorted(ids-required)}')
    if set(expected) != {(v, c) for v in ('hidden', 'default') for c in ('static_gp', 'static_nogp', 'pic_gp', 'static_zero')} or any(len(row) != 5 for row in expected.values()):
        errors.append('invalid expectation matrix coverage')
    return errors

def main():
    p = argparse.ArgumentParser(); p.add_argument('--ndk-bin', type=Path, default=TOOLS); p.add_argument('--out', type=Path, required=True, help='new, nonexistent output directory'); args = p.parse_args()
    def tool(n): return args.ndk_bin / (n + ('.exe' if os.name == 'nt' else ''))
    clang, ld, readelf, objdump = (tool(n) for n in ('clang','ld.lld','llvm-readelf','llvm-objdump'))
    def run(cmd):
        r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
        if r.returncode: raise RuntimeError(f'{cmd}: {r.stderr}')
        return r.stdout + r.stderr
    original = BIN.read_bytes()
    if len(original) != 76800 or hashlib.sha256(original).hexdigest() != SHA: raise ValueError('firmware identity mismatch')
    if original[0x186aa-0x8000:0x186b2-0x8000].hex() != '97c1fe1f93816195': raise ValueError('startup mismatch')
    out = args.out
    out.mkdir()  # atomic refusal if the directory or any file already exists
    summary = {'firmware_sha256': SHA, 'gp_startup': '0x20004000', 'tools': {str(x): run([x,'--version']).splitlines()[0] for x in (clang,ld,readelf,objdump)}, 'cases': []}
    variants = [('normal',0x20004000,0x20004115,0x200040e8,False), ('wrong_gp',0x20004004,0x20004115,0x200040e8,False), ('wrong_witness',0x20004000,0x20004116,0x200040e9,False), ('shifted_pair',0x20004100,0x20004215,0x200041e8,False), ('wrong_semantics',0x20004000,0x20004115,0x200040e8,True)]
    configs = [('static_gp',['-fno-pic','-msmall-data-limit=8'],['--relax','--relax-gp']), ('static_nogp',['-fno-pic','-msmall-data-limit=8'],['--no-relax-gp']), ('pic_gp',['-fpic','-msmall-data-limit=8'],['--relax','--relax-gp']), ('static_zero',['-fno-pic','-msmall-data-limit=0'],['--relax','--relax-gp'])]
    for lang, standard in [('c','c11'),('c++','c++17')]:
      for visibility in ('hidden','default'):
       for config, flags, ldflags in configs:
        for variant, gp, load, addr, bad in variants:
         key = f'{lang.replace("+","p")}_{visibility}_{config}_{variant}'
         d = out/key; d.mkdir(exist_ok=True)
         script = f'__global_pointer$ = 0x{gp:x}; load_witness = 0x{load:x}; address_witness = 0x{addr:x}; SECTIONS {{ .leaf_d190 0xd190 : {{ *(.leaf_d190) }} .leaf_f992 0xf992 : {{ *(.leaf_f992) }} }}\n'
         (d/'layout.ld').write_text(script)
         cmd = [clang,'--target=riscv32-unknown-elf','-x',lang,'-std='+standard,'-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-Oz',*flags]
         if visibility == 'hidden': cmd += ['-DHIDDEN']
         if bad: cmd += ['-DBAD_SEMANTICS']
         cmd += ['-c',HERE/'leaf.c','-o',d/'leaf.o']
         link = [ld,*ldflags,'--emit-relocs','-T',d/'layout.ld','-o',d/'leaf.elf',d/'leaf.o']
         run(cmd); run(link)
         log = 'COMPILE: '+ ' '.join(map(str,cmd))+'\nLINK: '+' '.join(map(str,link))+'\n'
         for label, command in [('OBJECT ALL ELF', [readelf,'-aW',d/'leaf.o']), ('OBJECT DISASSEMBLY',[objdump,'-dr',d/'leaf.o']), ('LINKED ALL ELF',[readelf,'-aW',d/'leaf.elf']), ('LINKED DISASSEMBLY',[objdump,'-dr',d/'leaf.elf'])]:
             log += '\n==== '+label+' ====\n'+run(command)
         (d/'evidence.txt').write_text(log, encoding='utf-8')
         elf=(d/'leaf.elf').read_bytes(); results={}
         for name, va in [('d190',0xd190),('f992',0xf992)]:
             a, b = section(elf,'.leaf_'+name); ref=original[va-0x8000:va-0x8000+6]
             if a != va: raise ValueError('wrong section VA')
             results[name]={'va':hex(a),'bytes':b.hex(),'reference':ref.hex(),'exact':b==ref,
                            'expected_exact': EXPECTED[(visibility, config)][VARIANT_NAMES.index(variant)][('d190','f992').index(name)]}
         summary['cases'].append({'id':key,'visibility':visibility,'config':config,'variant':variant,'gp':hex(gp),'load_witness':hex(load),'address_witness':hex(addr),'results':results})
    summary['errors'] = check_results(summary['cases'])
    summary['passed'] = not summary['errors']
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
    if summary['errors']: raise SystemExit(1)
if __name__ == '__main__': main()
