#!/usr/bin/env python3
"""Offline object experiment: no target execution. All build products in temp."""
import copy, hashlib, json, runpy, struct, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')

def need(x, msg):
    if not x: raise ValueError(msg)
def digest(b): return hashlib.sha256(b).hexdigest()
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
OWNER_SHA = 'ee43f500395bb6bda6d76e11e0e384870dd890b7848ae2b3cc22ecb463729ccb'
ORIGIN = 'experiments/tsl9-irq-initializer/src/irq_initializer.v1.c'
CURATED = 'src/native/irq/irq_initializer.c'

def check_bin(data):
    need(len(data) == 76800 and digest(data) == BIN_SHA, 'firmware identity')

def check_manifest(manifest, spec, flags):
    units = [u for u in manifest['native_units'] if u.get('name') == 'irq-initializer' or u.get('curated_unit') == CURATED or u.get('origin_unit') == ORIGIN]
    need(len(units) == 1, 'manifest unique owner')
    u = units[0]
    need(u.get('name') == 'irq-initializer' and u.get('profile') == 'queue-consumer-a0-a5' and u.get('curated_unit') == CURATED and u.get('origin_unit') == ORIGIN and u.get('origin_unit_sha256') == OWNER_SHA and u.get('evidence') == 'analysis/irq-initializer-2026-10-24/README.md' and u.get('formal_receipts') == ['experiments/tsl9-irq-initializer/build/native-v1/measurement.json'], 'manifest provenance')
    files = [f for f in manifest['files'] if f.get('destination') == CURATED or f.get('origin') == ORIGIN]
    need(len(files) == 1 and files[0].get('origin') == ORIGIN and files[0].get('destination') == CURATED and files[0].get('replacements') == [] and files[0].get('origin_sha256') == OWNER_SHA and files[0].get('sha256') == OWNER_SHA, 'manifest source mapping')
    need(spec['profile'] == u['profile'] and spec['source'] == ORIGIN and spec['source_sha256'] == OWNER_SHA and spec['flags'] == {m: flags(u,m) for m in ('c','cpp')}, 'manifest profile flags')
    return u

def check_candidate(path, ELF):
    e = ELF(path)
    need(e.header[0] == 1 and e.header[1] == 243 and e.header[4] == 0 and e.header[8] == 0 and not e.program_headers, 'candidate ET_REL machine/program headers')
    s = e.section('.text.trial_19124')
    allocated = [x for x in e.sections if x['flags'] & 2 and x['size']]
    need(allocated == [s] and (s['type'],s['flags'],s['address'],s['offset'],s['size'],s['align']) == (1,6,0,52,22,2), 'candidate section identity')
    need(not e.relocations, 'candidate relocations')
    need(e.data(s).hex() == '37160240144e99c1558d21a01345f5ff758d08ce8280', 'candidate bytes')
    syms = [(x['name'], x['value'], x['size'], x['info'], x['other'], x['section']) for x in e.symbols]
    expected = [('',0,0,0,0,0),('candidate.c',0,0,4,0,0xfff1),('$x.0',0,0,0,0,s['index']),('$d.1',0,0,0,0,e.section('.comment')['index']),('$d.2',0,0,0,0,e.section('.riscv.attributes')['index']),('trial_19124',0,22,18,0,s['index'])]
    need(syms == expected, 'candidate symbol inventory')
    return e

def rejected(label, fn, expected):
    try: fn()
    except ValueError as ex:
        need(str(ex) == expected, label + ' wrong rejection: ' + str(ex))
        print('negative rejected:',label, str(ex))
    else: raise ValueError(label + ' accepted')

def candidate_mutants(obj, ELF, temp, mode):
    base = obj.read_bytes(); e = ELF(base)
    table = e.section('.symtab'); sym = e.symbols[-1]
    name_at = table['offset'] + 16*sym['index']
    shoff = struct.unpack_from('<I',base,32)[0]
    def mutant(label, change, expected):
        b = bytearray(base); change(b)
        p = temp/(mode+'-'+label+'.o'); p.write_bytes(b)
        rejected(label, lambda: check_candidate(p, ELF), expected)
    mutant('type', lambda b: struct.pack_into('<H',b,16,2), 'candidate ET_REL machine/program headers')
    mutant('symbol-missing', lambda b: struct.pack_into('<I',b,name_at,0), 'candidate symbol inventory')
    name = struct.unpack_from('<I',base,name_at)[0]
    mutant('symbol-renamed', lambda b: struct.pack_into('<I',b,name_at,name+1), 'candidate symbol inventory')
    mutant('symbol-offset', lambda b: struct.pack_into('<I',b,name_at+4,2), 'candidate symbol inventory')
    mutant('bytes', lambda b: b.__setitem__(e.section('.text.trial_19124')['offset'], b[e.section('.text.trial_19124')['offset']] ^ 1), 'candidate bytes')
    def add_reloc(b):
        s = e.section('.llvm_addrsig'); h = shoff + 40*s['index']
        struct.pack_into('<I',b,h+4,4); struct.pack_into('<I',b,h+16,e.section('.text.trial_19124')['offset'])
        struct.pack_into('<I',b,h+20,12); struct.pack_into('<I',b,h+24,table['index']); struct.pack_into('<I',b,h+28,e.section('.text.trial_19124')['index']); struct.pack_into('<I',b,h+36,12)
        struct.pack_into('<III',b,e.section('.text.trial_19124')['offset'],0,0,0)
    mutant('relocation', add_reloc, 'candidate relocations')

def main():
    spec = json.loads((ROOT/'experiments/tsl9-irq-initializer/spec-v1.json').read_bytes())
    manifest = json.loads((ROOT/'src/source-manifest.json').read_bytes())
    checker = runpy.run_path(str(ROOT/'scripts/verify-curated-source.py'))
    unit = check_manifest(manifest, spec, checker['flags'])
    duplicate = copy.deepcopy(manifest); duplicate['native_units'].append(copy.deepcopy(unit))
    rejected('manifest duplicate', lambda: check_manifest(duplicate,spec,checker['flags']), 'manifest unique owner')
    wrong = copy.deepcopy(manifest); next(u for u in wrong['native_units'] if u.get('name') == 'irq-initializer')['origin_unit'] = 'wrong.c'
    rejected('manifest origin', lambda: check_manifest(wrong,spec,checker['flags']), 'manifest provenance')
    owner = (ROOT/CURATED).read_bytes()
    origin = (ROOT/ORIGIN).read_bytes()
    need(owner == origin and digest(owner) == OWNER_SHA, 'owner/origin identity')
    firmware = (ROOT/spec['firmware']).read_bytes()
    check_bin(firmware)
    badbin = bytearray(firmware); badbin[0] ^= 1
    rejected('BIN identity', lambda: check_bin(badbin), 'firmware identity')
    audit = runpy.run_path(str(ROOT/'experiments/tsl9-irq-initializer/build-v1.py'))['audit_object']
    ELF = runpy.run_path(str(ROOT/spec['reader']))['ELF']
    clang = TOOLS/'clang.exe'; objdump = TOOLS/'llvm-objdump.exe'; ld = TOOLS/'ld.lld.exe'
    need(all(digest(t.read_bytes()) == spec['tools'][t.name] for t in (clang,objdump,ld)), 'tool identity')
    candidate = (HERE/'candidate.c').read_bytes()
    print('owner SHA', digest(owner), 'candidate SHA', digest(candidate), 'BIN SHA', digest(firmware))
    print('original 30 bytes', firmware[0x19124-0x8000:0x19142-0x8000].hex())
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        for mode in ('c','cpp'):
            for name, source in [('owner',owner),('candidate',candidate)]:
                src = temp/(name+'.c'); src.write_bytes(source)
                obj = temp/(mode+'-'+name+'.o')
                cmd = [str(clang), *spec['flags'][mode], '-c', str(src), '-o', str(obj)]
                result = subprocess.run(cmd, capture_output=True, text=True)
                need(result.returncode == 0, 'compile '+mode+' '+name+': '+result.stderr)
                print('\n',mode,name,'COMMAND',json.dumps(cmd))
                if name == 'owner':
                    print('owner audit', json.dumps(audit(obj), sort_keys=True))
                    script = temp/'witness.ld'
                    script.write_text('SECTIONS { .window 0x19124 : { *(.text.tsl9_irq_init_helper_19124) *(.text.tsl9_irq_initializer_block_19126) *(.text.tsl9_irq_initializer_block_19132) } /DISCARD/ : { *(.text.*) } }')
                    linked = temp/'witness.elf'
                    link = subprocess.run([str(ld),'--no-relax','-T',str(script),'-o',str(linked),str(obj)],capture_output=True,text=True)
                    need(link.returncode == 0, 'witness link: '+link.stderr)
                    we = ELF(linked); window = we.section('.window')
                    need(window['address'] == 0x19124 and we.data(window) == firmware[0x19124-0x8000:0x19142-0x8000], 'in-place original window')
                    print('synthetic witness in-place 30 bytes equal:',we.data(window).hex())
                    data = bytearray(obj.read_bytes()); e = ELF(data)
                    sec = e.section('.text.tsl9_irq_initializer_block_19126')
                    data[sec['offset']] ^= 1
                    mutant = temp/(mode+'-mutant.o'); mutant.write_bytes(data)
                    try: audit(mutant)
                    except ValueError as ex: print('real ELF byte mutant rejected:',str(ex))
                    else: raise ValueError('ELF byte mutant accepted')
                else:
                    e = check_candidate(obj, ELF); candidate_mutants(obj, ELF, temp, mode)
                    allocated = [s for s in e.sections if s['flags'] & 2 and s['size']]
                    print('candidate allocated:', [(s['name'], s['size'], e.data(s).hex()) for s in allocated])
                    print('candidate relocations:', [(r['section'],r['offset'],r['type'],r['addend'],e.symbols[r['symbol']]['name']) for r in e.relocations])
                    raw = e.data(e.section('.text.trial_19124'))
                    need(len(allocated) == 1 and allocated[0]['name'] == '.text.trial_19124' and allocated[0]['flags'] == 6 and raw.hex() == '37160240144e99c1558d21a01345f5ff758d08ce8280' and not e.relocations, 'candidate complete allocated section/relocations')
                    print('candidate exact 30-byte original match:',raw == firmware[0x19124-0x8000:0x19142-0x8000])
                r = subprocess.run([str(objdump),'-dr',str(obj)],capture_output=True,text=True)
                need(r.returncode == 0,'objdump'); print(r.stdout)
    print('PASS; static only; temp removed')
if __name__ == '__main__': main()
