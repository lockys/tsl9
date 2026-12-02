#!/usr/bin/env python3
"""Offline two-unit ET_REL alias experiment; never executes target code."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
EVENT = 'src/native/receive/state_events.c'
LEAF = 'src/native/receive/state_leaf_reads.c'
MAN = 'src/source-build-manifest.json'
LAY = 'src/compact-layout.json'
READER = 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'
BIN = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CLANG, LD = BIN / 'clang.exe', BIN / 'ld.lld.exe'
PINS = {EVENT:'c33e586aa7fd0eea2aef5367f3408675aa4615fc5e2d50d2243cc7a3350d55cf', LEAF:'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487', MAN:'466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739', LAY:'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b', READER:'2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15', str(CLANG):'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', str(LD):'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
RESOURCE = BIN.parent / 'lib' / 'clang' / '18' / 'include' / 'stdint.h'
PINS[str(RESOURCE)] = '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'
ALIAS = 'tsl9_events_external_d472'
TARGET = 'tsl9_state_leaf_entry_d472'
CALLER = 'tsl9_events_13a50'

def require(ok, msg):
    if not ok: raise ValueError(msg)

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def check_pins():
    for p, h in PINS.items():
        require(digest(ROOT / p) == h, 'input hash mismatch: ' + p)

def flags(regs, cpp):
    return ['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-Oz','-mllvm','-enable-machine-outliner=never','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-relax','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror','-x'] + (['c++','-std=c++17','-fno-exceptions'] if cpp else ['c','-std=c11']) + ['-ffixed-x%d' % n for n in regs]

def run(args):
    p = subprocess.run([str(a) for a in args], cwd=ROOT, capture_output=True, text=True)
    require(p.returncode == 0, 'command failed: ' + repr(args) + '\n' + p.stdout + p.stderr)

def symbol(e, name):
    s = [s for s in e.symbols if s['name'] == name]
    require(len(s) == 1, 'symbol count: ' + name)
    return s[0]

def defined(s): return 0 < s['section'] < 0xff00 and s['info'] >> 4 == 1

def executable_function(e, s):
    require(defined(s) and s['info'] & 15 == 2, 'not a defined global function')
    require(s['section'] < len(e.sections), 'function section out of bounds')
    section = e.sections[s['section']]
    require(section['type'] == 1 and section['flags'] & 4, 'function section not executable PROGBITS')
    require(s['size'] > 0 and s['value'] < section['size'] and s['size'] <= section['size'] - s['value'], 'function extent out of bounds')

def inspect(e):
    require(e.header[0] == 1 and not e.program_headers, 'not ET_REL')
    s = symbol(e, CALLER)
    require(defined(s), 'caller not defined global')
    executable_function(e, s)
    rs = [r for r in e.relocations if r['section'] == s['section'] and r['offset'] >= s['value'] and r['offset'] < s['value'] + s['size'] and r['type'] == 17]
    require(len(rs) == 1, 'caller JAL relocation count')
    r = rs[0]; ref = e.symbols[r['symbol']]
    require(r['offset'] - s['value'] == 4, 'JAL offset')
    require(r['offset'] + 4 <= s['value'] + s['size'] and r['offset'] + 4 <= e.sections[s['section']]['size'], 'JAL out of bounds')
    require(sum(1 for x in e.relocations if x['section'] == s['section'] and r['offset'] <= x['offset'] < r['offset'] + 4) == 1, 'additional relocation starts at JAL')
    word = int.from_bytes(e.data(e.sections[s['section']])[r['offset']:r['offset']+4], 'little')
    require(word == 0x000000ef, 'JAL bytes')
    return r, ref, word

def original(e):
    r, ref, word = inspect(e)
    require(ref['name'] == ALIAS and ref['section'] == 0 and r['addend'] == 0, 'wrong original JAL target/addend')
    return r, ref, word

def linked(e):
    a, t = symbol(e, ALIAS), symbol(e, TARGET)
    require(defined(a), 'alias not defined global')
    require(defined(t), 'provider not defined global')
    executable_function(e, t)
    require((a['section'],a['value']) == (t['section'],t['value']), 'alias/provider mismatch')
    r, ref, word = inspect(e)
    require(ref['section'] == t['section'] and ref['value'] + r['addend'] == t['value'], 'JAL effective target mismatch')
    return r, ref, word

def negative(label, expected, fn):
    try: fn()
    except ValueError as exc:
        if str(exc) == expected: return label
        raise
    raise ValueError('negative control unexpectedly passed: ' + label)

def dependency_paths(text, expected_paths):
    # Deliberately restricted subset, not a general Make parser.
    for path in expected_paths:
        require(not any(c.isspace() or c in '#$' for c in str(path)), 'unsupported dependency path')
    text = text.replace('\\\r\n', ' ').replace('\\\n', ' ')
    require(text.startswith('unit.o:'), 'dependency target')
    body = text[len('unit.o:'):]
    require(not any(c in body for c in '#$'), 'unsupported dependency syntax')
    paths = body.split()
    require(len(paths) == 2, 'dependency count')
    return paths

def main():
    check_pins()
    m = json.loads((ROOT / MAN).read_bytes())
    require(json.loads((ROOT / LAY).read_bytes())['candidate_aliases'].get(ALIAS) == TARGET, 'alias map')
    for name, path, profile, regs in [('state-events', EVENT, 'ring-bank', [1,2,3,4,5,7,8,9,*range(18,28),29,30,31]), ('state-leaf-reads', LEAF, 'queue-consumer-a0-a5', [*range(1,10),*range(16,32)])]:
        require([u for u in m['native_units'] if u.get('name') == name or u.get('curated_unit') == path] == [{'curated_unit':path,'name':name,'profile':profile}], 'unit selection')
        require([f for f in m['files'] if f.get('destination') == path] == [{'destination':path,'sha256':PINS[path]}], 'source manifest hash')
        require(m['code_profiles'][profile] == {lang:flags(regs, lang == 'cpp') for lang in ('c','cpp')}, 'profile flags')
    ns = {'__name__':'bounded_reader'}
    exec(compile((ROOT / READER).read_bytes(), str(ROOT / READER), 'exec'), ns)
    ELF = ns['ELF']
    results = {}
    deps = {}
    with tempfile.TemporaryDirectory(prefix='d472-event-reloc-') as tmp:
        tmp = Path(tmp)
        for lang in ('c','cpp'):
            objs = []
            for name, source, profile in [('event',EVENT,'ring-bank'),('leaf',LEAF,'queue-consumer-a0-a5')]:
                obj, dep = tmp / (lang+name+'.o'), tmp / (lang+name+'.d')
                run([CLANG, *m['code_profiles'][profile][lang], '-c','-MD','-MF',dep,'-MT','unit.o',ROOT / source,'-o',obj])
                resource = BIN.parent / 'lib' / 'clang' / '18' / 'include' / 'stdint.h'
                paths = dependency_paths(dep.read_text(), [ROOT / source, resource])
                actual = {str(Path(p).resolve()).lower() for p in paths}
                expected = {str((ROOT / source).resolve()).lower(), str(resource.resolve()).lower()}
                require(actual == expected, 'unexpected dependency closure: ' + repr(paths))
                for p in [ROOT / source, resource]:
                    key = str(p.resolve()); h = digest(p)
                    require(key not in deps or deps[key] == h, 'dependency changed between compiles')
                    deps[key] = h
                objs.append(obj)
            ev, leaf = map(ELF, objs)
            r0, ref0, w0 = original(ev)
            require(defined(symbol(leaf,TARGET)), 'leaf provider absent')
            un, out = tmp / (lang+'un.o'), tmp / (lang+'alias.o')
            run([LD,'-m','elf32lriscv','-r','--no-relax',*objs,'-o',un])
            ue = ELF(un); original(ue); require(defined(symbol(ue,TARGET)), 'unplaced provider absent')
            run([LD,'-r','--no-relax','--defsym='+ALIAS+'='+TARGET,un,'-o',out])
            final = ELF(out); r, ref, word = linked(final)
            # Change only the provider's definition in a validated linked object.
            missing = ELF(out)
            require(defined(symbol(missing, ALIAS)) and defined(symbol(missing, TARGET)), 'missing-provider setup')
            symbol(missing, TARGET)['section'] = 0
            wrong = tmp / (lang+'wrong.o')
            run([LD,'-r','--no-relax','--defsym='+ALIAS+'='+CALLER,un,'-o',wrong])
            controls = [negative('missing-provider','provider not defined global',lambda: linked(missing)), negative('wrong-alias','alias/provider mismatch',lambda: linked(ELF(wrong)))]
            # Mutate only in-memory relocation metadata; exercise both missing and wrong-type cases.
            for mode in ('missing-relocation','wrong-relocation'):
                mutant = ELF(objs[0]); match = [x for x in mutant.relocations if x['section'] == r0['section'] and x['offset'] == r0['offset'] and x['type'] == 17]
                require(len(match) == 1, 'negative mutation selection')
                if mode == 'missing-relocation': mutant.relocations.remove(match[0])
                else: match[0]['type'] = 18
                controls.append(negative(mode,'caller JAL relocation count',lambda: original(mutant)))
            undef = sorted(s['name'] for s in final.symbols if s['section'] == 0 and s['name'])
            results[lang] = {'original_relocation':{'section':ev.sections[r0['section']]['name'],'offset':r0['offset'],'type':r0['type'],'addend':r0['addend'],'symbol':ref0['name'],'instruction_hex':w0.to_bytes(4,'little').hex()}, 'linked_relocation':{'section':final.sections[r['section']]['name'],'offset':r['offset'],'type':r['type'],'addend':r['addend'],'symbol':ref['name'],'instruction_hex':word.to_bytes(4,'little').hex()}, 'provider':{'section':final.sections[symbol(final,TARGET)['section']]['name'],'value':symbol(final,TARGET)['value']}, 'undefined':undef, 'negative_controls':controls}
        for p,h in deps.items(): require(digest(Path(p)) == h, 'dependency changed: '+p)
        check_pins()
    return {'status':'PASS','scope':'two original units, ET_REL only; not flashable; no ABI, runtime, placement or full-image claim','dependencies_sha256':deps,'results':results}

if __name__ == '__main__':
    try: print(json.dumps(main(), sort_keys=True))
    except Exception as exc:
        print('FAIL: '+str(exc), file=sys.stderr)
        sys.exit(1)
