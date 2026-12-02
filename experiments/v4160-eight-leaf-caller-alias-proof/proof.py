#!/usr/bin/env python3
"""Local observation only; never approves an image or build."""
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
POLICY_PIN = '640d28131a7b0cf7ff742dfbb83e1f70d7a7c603eaaa54571765a2a4564cdfda'
PRIOR = ROOT / 'experiments/v4160-eight-leaf-object-delta/diagnose.py'
PRIOR_PIN = '8b2582cde55949ca3bce35b5bb7109f4a20c1390b46c6e2ecf050e8b92315329'
REF = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
REF_PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pinned(raw, pin, label):
    require(hashlib.sha256(raw).hexdigest() == pin, label + ' hash mismatch')
    return raw


def observe(data, policy, case):
    require(len(data) >= 52, 'header bounds')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    require(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:4] == (1, 243, 1), 'ELF identity')
    require(h[8] == 52 and h[11] == 40 and 0 < h[12] < 0xff00 and 0 < h[13] < h[12] and h[6]+40*h[12] <= len(data), 'section table')
    ss = [struct.unpack_from('<10I', data, h[6]+40*i) for i in range(h[12])]
    def contents(s):
        require(s[1] != 8 and s[4]+s[5] <= len(data), 'section bounds')
        return data[s[4]:s[4]+s[5]]
    def name(blob, n):
        require(n < len(blob), 'string offset')
        end = blob.find(b'\0', n)
        require(end >= 0, 'string terminator')
        return blob[n:end].decode('ascii')
    require(ss[h[13]][1] == 3, 'section names type')
    names = [name(contents(ss[h[13]]), s[0]) for s in ss]
    def unique(n):
        hits = [i for i, x in enumerate(names) if x == n]
        require(len(hits) == 1, 'section identity: ' + n)
        return hits[0]
    source = unique(policy['source_section'])
    require(0 < source < 0xff00 and ss[source][1] == 1, 'source section index/type')
    code = contents(ss[source])
    require(len(code) >= 8, 'source instruction bounds')
    word = struct.unpack_from('<I', code, 4)[0]
    require(word & 0x7f == 0x6f and (word >> 7) & 31 == 1, 'raw JAL opcode/rd')
    tabs = [i for i,s in enumerate(ss) if s[1] in (2,11)]
    require(len(tabs) == 1 and ss[tabs[0]][1] == 2, 'symbol table types/count')
    ti = tabs[0]; tab = ss[ti]
    require(tab[9] == 16 and tab[5] % 16 == 0 and 0 < tab[6] < len(ss) and ss[tab[6]][1] == 3, 'symbol table link/size')
    blob = contents(tab); strings = contents(ss[tab[6]])
    syms = [struct.unpack_from('<IIIBBH', blob, i) for i in range(0, len(blob), 16)]
    require(syms and syms[0] == (0,0,0,0,0,0) and 0 < tab[7] <= len(syms), 'symbol table info')
    sn = [name(strings,s[0]) for s in syms]
    hits = [i for i,n in enumerate(sn) if n == policy['target_name']]
    require(len(hits) == 1, 'target symbol uniqueness')
    target = hits[0]; sym = syms[target]; expected = policy['cases'][case]
    ix = sym[5]
    if expected['section'] == 'UND':
        require(ix == 0, 'target section expected UND')
    else:
        require(0 < ix < 0xff00 and ix < len(ss) and names[ix] == expected['section'] and unique(expected['section']) == ix, 'target section mismatch')
    require((sym[1],sym[2],sym[3] >> 4,sym[3] & 15,sym[4]) == (expected['value'],expected['size'],expected['binding'],expected['symbol_type'],0), 'target attributes mismatch: '+repr(sym[1:]))
    refs = []
    for ri, r in enumerate(ss):
        if r[1] not in (4,9):
            continue
        size = 12 if r[1] == 4 else 8
        require(r[6] == ti and 0 < r[7] < len(ss) and r[7] < 0xff00, 'relocation link/info')
        require(r[9] == size and r[5] % size == 0, 'relocation entry size')
        raw = contents(r)
        for j in range(0,len(raw),size):
            off, info = struct.unpack_from('<II',raw,j)
            idx, typ = info >> 8, info & 255
            require(idx < len(syms), 'relocation symbol index')
            if expected['section'] != 'UND' and idx != target and typ in (17,18,19) and syms[idx][5] == ix and syms[idx][1] == sym[1]:
                raise ValueError('extra call to alias identity: '+repr((names[r[7]], off, typ, sn[idx])))
            if idx == target:
                add = struct.unpack_from('<i',raw,j+8)[0] if size == 12 else None
                refs.append((names[r[7]], off, typ, add, r[1], ri, j, info))
    require(len(refs) == 1, 'target references count: '+repr(refs))
    ref = refs[0]
    require(ref[:5] == (policy['source_section'], expected['offset'], expected['type'], expected['addend'], 4), 'target reference mismatch: '+repr(ref))
    return {'source': ref[0], 'offset': ref[1], 'type': ref[2], 'addend': ref[3], 'raw_jal': '%08x' % word, 'target': {'name': sn[target], 'section': expected['section'], 'shndx': ix, 'symbol_index': target, 'st_info': sym[3], 'binding': sym[3] >> 4, 'type': sym[3] & 15, 'visibility': sym[4] & 3, 'other': sym[4], 'value': sym[1], 'size': sym[2]}, 'relocation_section': names[ref[5]], 'relocation_section_index': ref[5], 'relocation_section_type': ref[4], 'relocation_entry_index': ref[6] // (12 if ref[4] == 4 else 8), 'relocation_entry_file_offset': ss[ref[5]][4]+ref[6], 'r_info': ref[7], 'r_sym': ref[7] >> 8, 'relocation_sh_link': ss[ref[5]][6], 'relocation_sh_info': ss[ref[5]][7], 'symtab_index': ti, 'symtab_sh_link': tab[6], 'symtab_sh_info': tab[7], 'mutation_offsets': {'instruction': ss[source][4]+4, 'relocation': ss[ref[5]][4]+ref[6], 'symbol': tab[4]+target*16, 'section_type': h[6]+40*source+4, 'null_section_type': h[6]+4}, '_ref': ref, '_sym': sym}


def main():
    out = {'passed': False, 'bounded_checks_passed': False, 'python_optimize': sys.flags.optimize, 'cases': {}, 'mutations': {}}
    try:
        ref = REF.read_bytes()
        require(len(ref) == 76800, 'reference size mismatch')
        pinned(ref, REF_PIN, 'reference')
        raw_word = ref[0x139aa-0x8000:0x139ae-0x8000]
        require(raw_word.hex() == 'efc0ffa5', 'reference caller bytes mismatch')
        word = int.from_bytes(raw_word, 'little')
        imm = ((word >> 31) << 20) | (((word >> 12) & 255) << 12) | (((word >> 20) & 1) << 11) | (((word >> 21) & 1023) << 1)
        displacement = imm - (1 << 21) if imm & (1 << 20) else imm
        rd = (word >> 7) & 31
        require(word & 127 == 0x6f and rd == 1 and 0x139aa + displacement == 0x10408, 'reference JAL decode mismatch')
        out['reference'] = {'path': str(REF.relative_to(ROOT)), 'size': len(ref), 'sha256': hashlib.sha256(ref).hexdigest(), 'site': 0x139aa, 'bytes': raw_word.hex(), 'rd': rd, 'signed_displacement': displacement, 'target': 0x139aa + displacement, 'scope': 'reference BIN only; not an ELF final link'}
        policy = json.loads(pinned((HERE/'policy.json').read_bytes(), POLICY_PIN, 'policy'))
        raw = pinned(PRIOR.read_bytes(), PRIOR_PIN, 'prior diagnostic')
        ns = {'__file__': str(PRIOR), '__name__': 'pinned_prior'}
        exec(compile(raw, str(PRIOR), 'exec'), ns)
        _, _, objects = ns['load']()
        for (version, case), data in objects.items():
            result = observe(data, policy, case)
            ref_tuple = result.pop('_ref'); sym = result.pop('_sym')
            run = 'v4160-seven-leaf-aggregate/run-normal' if version == 'seven' else 'v4160-eight-leaf-aggregate/run-work-01'
            result['object'] = {'source': 'experiments/'+run+'/aggregate/NOT-FLASHABLE-'+case+'.o', 'sha256': hashlib.sha256(data).hexdigest()}
            out['cases'][version+'/'+case] = result
            bad_ref = list(ref_tuple); bad_ref[1] ^= 1
            bad_add = list(ref_tuple); bad_add[3] ^= 1
            bad_sym = list(sym[1:]); bad_sym[2] ^= 1
            bad_binding = list(sym[1:]); bad_binding[2] ^= 16
            tests = [('instruction','instruction',0,'raw JAL opcode/rd'),
                     ('offset','relocation',0,'target reference mismatch: '+repr(tuple(bad_ref))),
                     ('addend','relocation',8,'target reference mismatch: '+repr(tuple(bad_add))),
                     ('type','symbol',12,'target attributes mismatch: '+repr(tuple(bad_sym))),
                     ('binding','symbol',12,'target attributes mismatch: '+repr(tuple(bad_binding))),
                     ('section','symbol',14,'target section expected UND' if sym[5] == 0 else 'target section mismatch'),
                     ('source_section_type','section_type',0,'source section index/type'),
                     ('duplicate_table','null_section_type',0,'symbol table types/count')]
            for label, field, delta, reason in tests:
                changed = bytearray(data); changed[result['mutation_offsets'][field]+delta] ^= 16 if label == 'binding' else 2 if label == 'duplicate_table' else 1
                try:
                    observe(changed, policy, case)
                except ValueError as e:
                    require(str(e) == reason, 'mutation wrong reason: '+str(e))
                    out['mutations'][version+'/'+case+'/'+label] = str(e)
                else:
                    raise ValueError('mutation accepted: '+label)
        for version in ('seven','eight'):
            for variant in ('unplaced','candidate-aliases'):
                a = out['cases'][version+'/'+variant+'-c']; b = out['cases'][version+'/'+variant+'-cpp']
                require({k:a[k] for k in ('source','offset','type','addend','raw_jal')} == {k:b[k] for k in ('source','offset','type','addend','raw_jal')} and {k:v for k,v in a['target'].items() if k not in ('shndx', 'symbol_index')} == {k:v for k,v in b['target'].items() if k not in ('shndx', 'symbol_index')}, 'C/C++ mismatch: '+version+'/'+variant)
        out['bounded_checks_passed'] = True
    except (OSError, ValueError, KeyError, struct.error, UnicodeError) as e:
        out['error'] = str(e)
    print(json.dumps(out, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
