#!/usr/bin/env python3
"""Offline pure-C state-adapter experiment; never executes RISC-V output."""
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PREVIOUS = ROOT/'experiments/v4160-f030-bd46-real-provider-release/verify.py'
PREVIOUS_HASH = 'd5862b157cc5bec9694f818a42306e9e1c4d4cb0c3289bc1414b3d407df6d10c'
CANDIDATE_HASH = '27d4c49e6252e6bd47f7c8fd4d4a41f0827edad4fdeb43b7569d47b955b03800'
LEAF_HASH = 'f9de8533f857df43e14126191ba0042c6eeb95872d596537a6f7a112ab1e48fc'


def load_reference():
    data = PREVIOUS.read_bytes()
    if hashlib.sha256(data).hexdigest() != PREVIOUS_HASH:
        raise ValueError('previous verifier hash')
    m = types.ModuleType('reference')
    m.__file__ = str(PREVIOUS)
    exec(compile(data, str(PREVIOUS), 'exec'), m.__dict__)
    return m


def require(ok, message):
    if not ok:
        raise ValueError(message)


def reject_for(fn, expected):
    try:
        fn()
    except ValueError as error:
        require(str(error) == expected, 'unexpected rejection: ' + str(error))
        return
    raise ValueError('negative accepted: ' + expected)


def leaf_final_check(e, ref, expected):
    require(e.kind == 2 and e.flags == 1, 'leaf final ELF')
    require('.provider' not in e.byname and not [s for s in e.symbols if s['name'] == ref.PROVIDER], 'leaf provider retained')
    require(not [s for s in e.symbols if (s['name'] and s['index'] == 0) or (s['index'] == 0xfff1 and s['info'] & 15 != 4)], 'leaf undefined or ABS')
    alloc = [s for s in e.sections if s['flags'] & 2]
    require(len(alloc) == 1 and alloc[0]['name'] == '.caller', 'leaf alloc inventory')
    sec = e.byname['.caller']
    require((sec['type'], sec['flags'], sec['address'], sec['size']) == (1, 6, 0xf030, len(expected)), 'leaf section layout')
    sym = ref.sym(e, ref.CALLER)
    require((sym['info'], sym['index'], sym['value'], sym['size']) == (0x12, sec['index'], 0xf030, len(expected)), 'leaf final symbol')
    require(e.data(sec) == expected, 'leaf final bytes')


def original_check(image):
    require(len(image) == 76800 and image[0x7030:0x7038].hex() == '23059400efc03fd1', 'original F030')


def reloc_check(e, ref):
    require(e.kind == 1 and e.flags == 1, 'caller ET_REL')
    s = ref.sym(e, ref.CALLER)
    require(s['info'] == 0x12 and s['value'] == 0 and 0 < s['index'] < len(e.sections), 'caller definition')
    sec = e.sections[s['index']]
    require(sec['name'] == '.text.'+ref.CALLER and sec['type'] == 1 and sec['flags'] == 6 and sec['size'] == s['size'], 'caller section')
    rs = [r for r in e.relocations if r['owner'] == sec['name']]
    require(len(rs) == 1 and rs[0]['type'] in (17, 18, 19) and rs[0]['addend'] == 0 and rs[0]['symbol']['name'] == ref.PROVIDER and rs[0]['symbol']['index'] == 0, 'caller call relocation')
    return sec, rs[0]


def final_check(e, image, ref, caller_bytes):
    require(e.kind == 2 and e.flags == 1, 'final ELF')
    require(not [s for s in e.symbols if s['name'] and s['index'] == 0], 'named undefined')
    require(not [s for s in e.symbols if s['index'] == 0xfff1 and s['info'] & 15 != 4], 'non-file ABS')
    require(not [s for s in e.sections if s['type'] in (4, 6, 9, 11, 19)], 'final relocations/dynamic')
    names = [s['name'] for s in e.sections]
    require(len(names) == len(set(names)) and set(names) == {'', '.caller', '.provider', '.comment', '.riscv.attributes', '.symtab', '.strtab', '.shstrtab'}, 'final section inventory')
    require(len([s for s in e.sections if s['type'] == 2]) == 1, 'final symtab')
    require(not [s for s in e.sections if s['flags'] & 4 and not s['flags'] & 2], 'non-alloc executable')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', e.raw)
    require(h[9] == 32 and h[5]+h[9]*h[10] <= len(e.raw), 'phdr bounds')
    require(all(struct.unpack_from('<I', e.raw, h[5]+32*i)[0] != 1 for i in range(h[10])), 'PT_LOAD')
    alloc = [s for s in e.sections if s['flags'] & 2]
    require(len(alloc) == 2 and {s['name'] for s in alloc} == {'.caller', '.provider'}, 'alloc inventory')
    for name, secname, addr, length in ((ref.CALLER, '.caller', 0xf030, len(caller_bytes)), (ref.PROVIDER, '.provider', 0xbd46, 10)):
        sec = e.byname[secname]
        require((sec['type'], sec['flags'], sec['address'], sec['size']) == (1, 6, addr, length), 'final section layout')
        s = ref.sym(e, name)
        require((s['info'], s['index'], s['value'], s['size']) == (0x12, sec['index'], addr, length), 'final symbol')
    caller = e.data(e.byname['.caller'])
    provider = e.data(e.byname['.provider'])
    require(provider == image[0x3d46:0x3d50], 'provider BIN mismatch')
    require(caller == caller_bytes, 'caller final changed unexpectedly')
    return caller, provider


def run():
    r = load_reference()
    raw = {name: r.checked(ROOT/path, r.PINS[name]) for name, path in r.INPUT_PATHS.items()}
    candidate = r.checked(HERE/'candidate.c', CANDIDATE_HASH)
    leaf = r.checked(HERE/'leaf.c', LEAF_HASH)
    image = raw['firmware.bin']; original_check(image)
    corrupt_original = bytearray(image); corrupt_original[0x7030] ^= 1
    r.must_reject(lambda: original_check(corrupt_original), 'F030 BIN byte')
    manifest = json.loads(raw['source-build-manifest.json']); spec = json.loads(raw['spec-v1.json'])
    require(spec['profile'] == 'queue-consumer-a0-a5' and spec['flags'] == manifest['code_profiles'][spec['profile']], 'formal profile')
    edge = [x for x in spec['controls'] if x['owner'] == r.CALLER]
    require(len(edge) == 1 and (edge[0]['offset'], edge[0]['type'], edge[0]['target_PC'], edge[0]['target']) == (4,17,0xbd46,r.PROVIDER), 'formal edge')
    units = {u['curated_unit']:u for u in manifest['native_units']}
    require(all(units['src/native/receive/'+x]['profile'] == spec['profile'] for x in ('record_helpers.c','record_continuations.c')), 'formal units')
    mod = types.ModuleType('elf32'); exec(compile(raw['elf32.py'], 'elf32.py', 'exec'), mod.__dict__); ELF = mod.ELF
    root = Path(os.environ['TSL9_NDK_BIN']).resolve(); clang = root/'clang.exe'; lld = root/'ld.lld.exe'
    header = root.parent/'lib/clang/18/include/stdint.h'; hdr = r.checked(header, r.TOOLS['stdint.h'])
    rows = []; leaves = []
    with tempfile.TemporaryDirectory(prefix='pure-f030-') as temp:
        d = Path(temp); inc = d/'include'; inc.mkdir(); (inc/'stdint.h').write_bytes(hdr)
        (d/'candidate.c').write_bytes(candidate); (d/'leaf.c').write_bytes(leaf); (d/'provider.c').write_bytes(raw['record_continuations.c'])
        for mode in ('c','cpp'):
            flags = manifest['code_profiles'][spec['profile']][mode]
            p = r.tool(clang, ['--no-default-config', *flags, '-nostdinc', '-isystem', inc, '-H', '-c', d/'provider.c', '-o', d/'provider.o'], d)
            require(len(p.stderr.decode().splitlines()) == 1 and Path(p.stderr.decode().splitlines()[0][2:]).resolve() == (inc/'stdint.h').resolve(), 'header trace')
            r.checked(header, r.TOOLS['stdint.h']); r.checked(inc/'stdint.h', r.TOOLS['stdint.h'])
            r.provider_definition(ELF(d/'provider.o'))
            r.tool(clang, ['--no-default-config', *flags, '-nostdinc', '-c', d/'leaf.c', '-o', d/'leaf.o'], d)
            le = ELF(d/'leaf.o'); ls = r.sym(le, r.CALLER); owner = le.sections[ls['index']]
            require(le.kind == 1 and le.flags == 1 and not [x for x in le.relocations if x['owner'] == owner['name']], 'leaf must have no call relocation')
            ld = d/'leaf.ld'; ld.write_text(r.script(), encoding='ascii')
            r.tool(lld, ['--gc-sections','--no-relax','--discard-all','-T',ld,'-e',r.CALLER,d/'leaf.o',d/'provider.o','-o',d/'leaf.elf'], d)
            lf = ELF(d/'leaf.elf')
            leaf_bytes = le.function_bytes(ls)
            require(leaf_bytes.hex() == '2305b5008280', 'leaf object bytes')
            leaf_final_check(lf, r, leaf_bytes)
            mutated_leaf = bytearray(lf.raw)
            mutated_leaf[lf.byname['.caller']['offset']] ^= 1
            (d/'bad-leaf.elf').write_bytes(mutated_leaf)
            parsed_leaf = ELF(d/'bad-leaf.elf')
            require(parsed_leaf.data(parsed_leaf.byname['.caller']) != leaf_bytes, 'leaf mutation not applied')
            reject_for(lambda: leaf_final_check(parsed_leaf, r, leaf_bytes), 'leaf final bytes')
            leaves.append({'mode': mode, 'object': leaf_bytes.hex(), 'call_relocations': 0, 'provider_retained': False})
            # Isolate the cost of a non-tail call under the formal reservations.
            rejected = r.tool(clang, ['--no-default-config', *flags, '-fno-optimize-sibling-calls', '-nostdinc', '-c', d/'candidate.c', '-o', d/'rejected.o'], d, False)
            require(b'Return address register required, but has been reserved' in rejected.stderr and b'Stack pointer required, but has been reserved' in rejected.stderr and not (d/'rejected.o').exists(), 'non-tail reservation diagnosis')
            for profile in ('formal', 'nonformal-unfixed', 'nonformal-no-sibling-unfixed-ra-sp'):
                cf = list(flags)
                if profile == 'nonformal-unfixed':
                    cf = [f for f in cf if not f.startswith('-ffixed-x')]
                if profile == 'nonformal-no-sibling-unfixed-ra-sp':
                    cf = [f for f in cf if f not in ('-ffixed-x1', '-ffixed-x2')]
                    cf.append('-fno-optimize-sibling-calls')
                p = r.tool(clang, ['--no-default-config', *cf, '-nostdinc', '-isystem', inc, '-c', d/'candidate.c', '-o', d/'caller.o'], d)
                require(not p.stderr, 'candidate diagnostic')
                caller = ELF(d/'caller.o'); sec, rel = reloc_check(caller, r)
                rs = [s for s in caller.sections if s['type'] == 4 and caller.sections[s['info']]['name'] == sec['name']]
                require(len(rs) == 1 and rs[0]['size'] == 12, 'relocation section')
                mutation = bytearray(caller.raw); pos = rs[0]['offset']+4; info = struct.unpack_from('<I', mutation, pos)[0]; struct.pack_into('<I', mutation, pos, (info & ~255)|255)
                (d/'mutated.o').write_bytes(mutation)
                changed_reloc = ELF(d/'mutated.o')
                require([x for x in changed_reloc.relocations if x['owner'] == sec['name']][0]['type'] == 255, 'relocation mutation not applied')
                reject_for(lambda: reloc_check(changed_reloc, r), 'caller call relocation')
                # Retarget the real RELA to the defined caller symbol.
                table = caller.symbol_tables[rs[0]['link']]
                indexes = [i for i, s in enumerate(table) if s['name'] == r.CALLER]
                require(len(indexes) == 1, 'wrong target symbol inventory')
                mutation = bytearray(caller.raw); struct.pack_into('<I', mutation, pos, (indexes[0] << 8) | (info & 255))
                (d/'wrong-target.o').write_bytes(mutation)
                changed = ELF(d/'wrong-target.o')
                require([x for x in changed.relocations if x['owner'] == sec['name']][0]['symbol']['name'] == r.CALLER, 'wrong target mutation')
                reject_for(lambda: reloc_check(changed, r), 'caller call relocation')
                ld = d/'selected.ld'; ld.write_text(r.script(), encoding='ascii')
                common = ['--gc-sections','--no-relax','--discard-all','-T',ld,'-e',r.CALLER]
                miss = r.tool(lld, [*common,d/'caller.o','-o',d/'missing.elf'], d, False)
                require(b'undefined symbol' in miss.stderr and r.PROVIDER.encode() in miss.stderr, 'undefined diagnostic')
                r.tool(lld, [*common,d/'caller.o',d/'provider.o','-o',d/'final.elf'], d)
                final = ELF(d/'final.elf')
                expected = bytes.fromhex('411106c62305b50097d0ffffe780e0d0b24041018280' if profile == 'nonformal-no-sibling-unfixed-ra-sp' else '2305b50017d3ffff670023d1')
                cb, pb = final_check(final, image, r, expected)
                # Mutate actual final ELF input; expected bytes are independent
                # constants, not values extracted from the ELF under inspection.
                changed = bytearray(final.raw)
                changed[final.byname['.caller']['offset']] ^= 1
                (d/'bad-caller.elf').write_bytes(changed)
                changed_caller = ELF(d/'bad-caller.elf')
                require(changed_caller.data(changed_caller.byname['.caller']) != expected, 'caller mutation not applied')
                reject_for(lambda: final_check(changed_caller, image, r, expected), 'caller final changed unexpectedly')
                changed = bytearray(final.raw)
                shoff = struct.unpack_from('<I', changed, 32)[0]
                struct.pack_into('<I', changed, shoff + final.byname['.comment']['index'] * 40 + 4, 6)
                (d/'dynamic.elf').write_bytes(changed)
                changed_dynamic = ELF(d/'dynamic.elf')
                require(changed_dynamic.byname['.comment']['type'] == 6, 'dynamic mutation not applied')
                reject_for(lambda: final_check(changed_dynamic, image, r, expected), 'final relocations/dynamic')
                # Decode standard AUIPC/JALR or JAL at actual relocation PC.
                offset = rel['offset']; pc = 0xf030 + offset
                word = struct.unpack_from('<I', cb, offset)[0]
                if rel['type'] in (18,19):
                    second = struct.unpack_from('<I', cb, offset+4)[0]
                    require(word & 0x7f == 0x17 and second & 0x707f == 0x67 and ((word>>7)&31) == ((second>>15)&31), 'AUIPC/JALR encoding')
                    upper = word & 0xfffff000; upper = upper-(1<<32) if upper & 0x80000000 else upper
                    lower = second>>20; lower = lower-4096 if lower & 0x800 else lower
                    target = (pc+upper+lower)&0xffffffff; rd = (second>>7)&31
                else:
                    require(word & 0x7f == 0x6f, 'JAL encoding')
                    imm = ((word>>31)<<20)|(((word>>21)&1023)<<1)|(((word>>20)&1)<<11)|(((word>>12)&255)<<12)
                    target = pc+(imm-(1<<21) if imm & (1<<20) else imm); rd = (word>>7)&31
                require(target == 0xbd46, 'resolved call target')
                for label, name, info, index in [('empty-ABS','',0x10,0xfff1),('named-ABS',r.CALLER[1:],0x10,0xfff1),('undefined',r.CALLER[1:],0x10,0)]:
                    r.mutated_final_symbol(final,d/'symbol.elf',name,info,index)
                    changed_symbol = ELF(d/'symbol.elf')
                    require(any(s['name'] == name and s['info'] == info and s['index'] == index for s in changed_symbol.symbols), 'symbol mutation not applied: ' + label)
                    reject_for(lambda: final_check(changed_symbol,image,r,expected), 'named undefined' if index == 0 else 'non-file ABS')
                bad = bytearray(image); bad[0x3d46] ^= 1
                reject_for(lambda: final_check(final,bad,r,expected), 'provider BIN mismatch')
                ld.write_text(r.script(0xbd48), encoding='ascii')
                r.tool(lld,[*common,d/'caller.o',d/'provider.o','-o',d/'wrong.elf'],d)
                wrong = ELF(d/'wrong.elf')
                require(wrong.byname['.provider']['address'] == 0xbd48, 'wrong target mutation not applied')
                reject_for(lambda: final_check(wrong,image,r,expected), 'final section layout')
                rows.append(dict(mode=mode,profile=profile,caller_object=caller.data(sec).hex(),relocation={'offset':offset,'type':rel['type'],'symbol':rel['symbol']['name'],'addend':rel['addend']},caller_final=cb.hex(),provider_final=pb.hex(),target=hex(target),link_rd=rd,original_8=image[0x7030:0x7038].hex(),matched_caller_bytes=sum(a==b for a,b in zip(cb,image[0x7030:0x7038])),exact_18=(cb==image[0x7030:0x7038] and pb==image[0x3d46:0x3d50]),negative_tests=['raw-relocation','raw-wrong-target','undefined-link','empty-ABS','named-ABS','named-undefined','BIN-byte','wrong-address','caller-byte','SHT_DYNAMIC']))
    return {'adapters': rows, 'store_only_leaves': leaves, 'non_tail_formal_diagnostic': 'reserved return-address and stack-pointer registers'}


def main():
    try:
        result = run()
        print(json.dumps({'completed':True, **result}, indent=2))
        return 0
    except Exception as e:
        print('FAIL: '+str(e), file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
