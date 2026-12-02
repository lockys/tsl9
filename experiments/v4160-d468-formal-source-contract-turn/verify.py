#!/usr/bin/env python3
"""Offline bounded proposal; never writes input files or executes target code."""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEAF = 'src/native/receive/state_leaf_reads.c'
CALLER = 'src/native/receive/state_events.c'
TRANS = 'src/native/receive/record_field_transitions.c'
ORIGIN = 'experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c'
LAYOUT = 'src/compact-layout.json'
MANIFEST = 'src/source-manifest.json'
BUILD = 'src/source-build-manifest.json'
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {LEAF:'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487', ORIGIN:'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487', CALLER:'c33e586aa7fd0eea2aef5367f3408675aa4615fc5e2d50d2243cc7a3350d55cf', TRANS:'857edc12c65cd1090dca7ac2e0536b30d46277d7784ba771c894a31450f01c6a', LAYOUT:'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b', MANIFEST:'30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479', BUILD:'466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739', BIN:'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'}
OLD = b'''/* Original D468..D472 */
REGION void tsl9_state_leaf_entry_d468(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nauipc a0, 0x1ffff\\n.option pop\\n");
    a0 = *(volatile uint16_t *)(uintptr_t)(a0 - 1288u); LIVE;
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
# Hypothetical symbol is deliberately unresolved: no numeric linker fallback.
NEW = b'''extern volatile uint16_t tsl9_d468_object;
ENTRY uint16_t tsl9_state_leaf_entry_d468(void)
{
    return tsl9_d468_object;
}'''

def need(ok, msg):
    if not ok: raise ValueError(msg)

def sha(x): return hashlib.sha256(x).hexdigest()
def sx(x, n): return x - (1 << n) if x & (1 << (n-1)) else x

def proposal(source):
    need(source.count(OLD)==1, 'source anchor')
    result = source.replace(OLD, NEW, 1)
    before, after = source.split(OLD)
    need(result == before + NEW + after, 'non-target bytes')
    return result

def aliases(raw):
    a = json.loads(raw)['candidate_aliases']
    hits = {k:v for k,v in a.items() if 'd468' in k.lower() or 'd468' in v.lower()}
    need(hits == {'tsl9_events_external_d468':'tsl9_state_leaf_entry_d468'}, 'd468 alias set')
    return hits

def pair(data, pc, rd, kind):
    off = pc - 0x8000
    a = int.from_bytes(data[off:off+4], 'little')
    b = int.from_bytes(data[off+4:off+8], 'little')
    need(a & 0xfff == (rd << 7) | 0x17, 'pair AUIPC fields')
    if kind == 'load':
        need(b & 0xfffff == (rd << 15) | (5 << 12) | (rd << 7) | 3, 'pair LHU fields')
        imm = sx(b >> 20, 12)
    else:
        need(b & 0x1fff07f == (15 << 20) | (rd << 15) | (1 << 12) | 0x23, 'pair SH fields')
        imm = sx(((b >> 25) << 5) | ((b >> 7) & 31), 12)
    addr = (pc + sx(a & 0xfffff000,32) + imm) & 0xffffffff
    need(addr == 0x2000bf60, 'pair address')
    return {'pc':hex(pc),'kind':kind,'imm':imm,'address':hex(addr)}

def reference(data):
    need(len(data)==76800, 'reference length')
    pairs = [pair(data, 0xd450, 14, 'load'), pair(data, 0xd45c, 14, 'store'), pair(data, 0xd468, 10, 'load')]
    need(data[0xd470-0x8000:0xd472-0x8000]==b'\x82\x80', 'leaf return')
    pc=0x13a82; w=int.from_bytes(data[pc-0x8000:pc-0x8000+4], 'little')
    imm=((w>>31)<<20)|(((w>>12)&255)<<12)|(((w>>20)&1)<<11)|(((w>>21)&1023)<<1)
    need(w&0xfff==0xef and pc+sx(imm,21)==0xd468, 'caller JAL fields')
    need(data[0x13a86-0x8000:0x13a90-0x8000]==bytes.fromhex('834791022304a1022181'), 'caller continuation')
    start=0x186aa-0x8000
    reset=data[start:start+0x4e]
    need(reset==bytes.fromhex('97c1fe1f938161951781ff1f1301e194172500001305654a938501001386010863fac5008322050023a0550011059105e3eac5fe138501089745ff1f938565276377b500232005001105e36db5fe'), 'startup bytes')
    def addr(pc, off):
        a=int.from_bytes(reset[off:off+4],'little'); b=int.from_bytes(reset[off+4:off+8],'little')
        return (pc+sx(a&0xfffff000,32)+sx(b>>20,12))&0xffffffff
    gp=addr(0x186aa,0); end=addr(0x186e2,0x38)
    need(gp==0x20004000 and end==0x2000c958 and gp+128<=0x2000bf60 and 0x2000bf62<=end, 'startup range')
    return pairs

def one(items, msg):
    need(len(items)==1,msg)
    return items[0]

def manifest_records(blobs):
    s=json.loads(blobs[MANIFEST]); b=json.loads(blobs[BUILD])
    sr=one([x for x in s['files'] if x['destination']==LEAF], 'source record')
    br=one([x for x in b['files'] if x['destination']==LEAF], 'build record')
    unit=one([x for x in b['native_units'] if x['curated_unit']==LEAF], 'unit record')
    need(sr['origin']==ORIGIN and sr['replacements']==[] and sr['sha256']==sr['origin_sha256']==br['sha256']==sha(blobs[LEAF]) and blobs[LEAF]==blobs[ORIGIN], 'manifest provenance')
    need(unit['name']=='state-leaf-reads' and unit['profile']=='queue-consumer-a0-a5', 'unit fields')

def check(blobs):
    for p,h in PINS.items(): need(sha(blobs[p])==h,'snapshot: '+p)
    manifest_records(blobs)
    need(b'tsl9_events_external_d468' in blobs[CALLER] and b'tsl9_record_field_transitions_block_d45c' in blobs[TRANS], 'source cross references')
    aliases(blobs[LAYOUT]); pairs=reference(blobs[BIN]); out=proposal(blobs[LEAF])
    return pairs, out

def negative(fn, value, expected):
    try: fn(value)
    except ValueError as exc:
        need(str(exc)==expected, 'wrong guard: '+str(exc))
    else: raise ValueError('accepted negative: '+expected)

def main():
    blobs={p:(ROOT/p).read_bytes() for p in PINS}
    pairs,out=check(blobs)
    negative(proposal, blobs[LEAF].replace(b'Original D468..D472',b'Original X468..D472',1), 'source anchor')
    layout=json.loads(blobs[LAYOUT]); layout['candidate_aliases']['injected_d468']='tsl9_state_leaf_entry_d468'
    negative(aliases, json.dumps(layout).encode(), 'd468 alias set')
    bad=bytearray(blobs[BIN]); bad[0xd46f-0x8000]^=1
    negative(reference, bytes(bad), 'pair address')
    # Each mutation starts from the pinned image and reaches the intended guard.
    need(reference(blobs[BIN])==pairs, 'reference baseline')
    for offset, mask, reason in [
        (0x13a82, 0x01, 'caller JAL fields'),  # opcode
        (0x13a82, 0x80, 'caller JAL fields'),  # rd
        (0x13a84, 0x10, 'caller JAL fields'),  # immediate
        (0x13a86, 0x01, 'caller continuation'),
    ] + [(pc, 0x01, 'startup bytes') for pc in range(0x186aa, 0x186aa+0x4e)]:
        bad=bytearray(blobs[BIN]); bad[offset-0x8000]^=mask
        negative(reference, bytes(bad), reason)

    # Mutate parsed copies of the actual pinned manifests, bypassing snapshot pins.
    manifest_records(blobs)
    for document, collection, selector, field, value, reason in [
        (MANIFEST, 'files', 'destination', 'origin', 'wrong-origin', 'manifest provenance'),
        (MANIFEST, 'files', 'destination', 'replacements', ['wrong'], 'manifest provenance'),
        (MANIFEST, 'files', 'destination', 'sha256', '0'*64, 'manifest provenance'),
        (MANIFEST, 'files', 'destination', 'origin_sha256', '0'*64, 'manifest provenance'),
        (BUILD, 'files', 'destination', 'sha256', '0'*64, 'manifest provenance'),
        (BUILD, 'native_units', 'curated_unit', 'name', 'wrong', 'unit fields'),
        (BUILD, 'native_units', 'curated_unit', 'profile', 'wrong', 'unit fields'),
    ]:
        doc=json.loads(blobs[document])
        record=one([x for x in doc[collection] if x[selector]==LEAF], 'negative precondition')
        need(record[field]!=value, 'negative precondition: unchanged field')
        record[field]=value
        altered=dict(blobs); altered[document]=json.dumps(doc).encode()
        negative(manifest_records, altered, reason)
    for document, collection, selector, reason in [
        (MANIFEST, 'files', 'destination', 'source record'),
        (BUILD, 'files', 'destination', 'build record'),
        (BUILD, 'native_units', 'curated_unit', 'unit record'),
    ]:
        for duplicate in (False, True):
            doc=json.loads(blobs[document])
            record=one([x for x in doc[collection] if x[selector]==LEAF], 'negative precondition')
            if duplicate: doc[collection].append(record.copy())
            else: doc[collection].remove(record)
            altered=dict(blobs); altered[document]=json.dumps(doc).encode()
            negative(manifest_records, altered, reason)
    bad=bytearray(blobs[BIN]); bad[0xd46f-0x8000]^=1
    altered=dict(blobs); altered[BIN]=bytes(bad)
    negative(check, altered, 'snapshot: '+BIN)
    need(all((ROOT/p).read_bytes()==v for p,v in blobs.items()), 'input changed during read')
    print(json.dumps({'passed':False,'approval':False,'snapshot_verified':True,'pairs':pairs,'proposal_sha256':sha(out),'non_target_bytes_unchanged':True,'negative_guards':['source anchor','d468 alias set','pair address','caller JAL fields (opcode, rd, immediate)','caller continuation','startup bytes','manifest provenance (origin, replacements, hashes)','unit fields','source record','build record','unit record','snapshot: '+BIN], 'blockers':['unresolved C object and linker symbol provenance/layout','live RAM and alias effects','partial caller and control/data flow','no formal build or integration proof']},indent=2))
    return 1

if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError, OSError, KeyError, UnicodeError) as exc:
        print(json.dumps({'passed':False,'error':str(exc)})); sys.exit(1)
