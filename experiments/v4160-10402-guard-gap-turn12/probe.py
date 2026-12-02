#!/usr/bin/env python3
"""Bounded static evidence, not an integration approval."""
import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CALLER = 'src/native/receive/record_field_transitions.c'
GUARD = 'scripts/verify-curated-source.py'
PINS = {
 BIN:'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
 CALLER:'857edc12c65cd1090dca7ac2e0536b30d46277d7784ba771c894a31450f01c6a',
 GUARD:'1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
 'src/source-manifest.json':'30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
 'src/source-build-manifest.json':'466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
 'src/native/receive/state_leaf_reads.c':'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
 'experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c':'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
 'experiments/tsl9-state-callbacks/spec-v1.json':'73b2e7aba699d6b21cfd26f5708588bfb6cab321da7372b5d94b721d0aff906d',
 'experiments/v4160-10402-formal-source-candidate/snapshot/leaf.c':'1738aa9c65a2520f21b0d545f7422a21263962c421b6b54a06b0d308e38b6623',
 'experiments/v4160-10402-formal-source-candidate/snapshot/src/native/receive/record_field_transitions.c':'857edc12c65cd1090dca7ac2e0536b30d46277d7784ba771c894a31450f01c6a',
 'experiments/v4160-10402-formal-guard-delta/probe.py':'1e0323ce04d2e8ede4430204d29c8083dad2c703f6db9aea4088bd799508e95a',
 'experiments/v4160-10402-ordinary-guard-ast/probe.py':'e7015ebda94addac2b4152a8426661c6cf7e684748b67b5932c1881363cfbb8e',
}
ANCHOR = b'.Lrecord_field_transitions_edge_10470:\\n.option push\\n.option norvc\\njal ra,.Lrecord_field_transitions_edge_10470\\n.option pop\\n.reloc .-4,R_RISCV_JAL,tsl9_state_leaf_entry_10402\\n'
ENTRY_ANCHOR = b'/* Original0x10440..0x10470. */\nREGION void tsl9_feature_external_10440(void)'
CHECK = "need(dest.read_bytes() == expected.encode('utf-8'), 'Exact recorded adaptations: ' + item['destination'])"

def require(ok, reason):
    if not ok: raise ValueError(reason)

def digest(data): return hashlib.sha256(data).hexdigest()
def snapshot(): return {p:(ROOT/p).read_bytes() for p in PINS}
def pins(data):
    require(set(data) == set(PINS), 'input inventory mismatch')
    for p, h in PINS.items(): require(digest(data[p]) == h, 'pin mismatch: '+p)

def guard_ast(raw):
    tree = ast.parse(raw)
    functions = [x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == 'metadata']
    require(len(functions)==1, 'metadata scope count')
    target = ast.dump(ast.parse(CHECK).body[0], include_attributes=False)
    loops = [n for n in functions[0].body if isinstance(n, ast.For) and ast.dump(n.iter, include_attributes=False)==ast.dump(ast.parse("manifest['files']", mode='eval').body, include_attributes=False)]
    require(len(loops)==1, 'file loop count')
    hits = [n for n in loops[0].body if ast.dump(n, include_attributes=False)==target]
    require(len(hits)==1, 'exact adaptation guard AST mismatch')
    return {'line':hits[0].lineno, 'statement':CHECK}

def caller_window(raw, source):
    require(len(raw)==76800, 'BIN length mismatch')
    offset = 0x10470-0x8000
    normalized_source = source.replace(b'\r\n', b'\n')
    require(normalized_source.count(ENTRY_ANCHOR)==1, 'caller entry source mismatch')
    # Conditional on the source's entry label and a 16/32-bit RV32C stream.
    pc = 0x10440
    boundaries = []
    while pc < 0x10470:
        boundaries.append(pc)
        half = int.from_bytes(raw[pc-0x8000:pc-0x8000+2], 'little')
        pc += 2 if half & 3 != 3 else 4
    require(pc == 0x10470, 'caller instruction boundary mismatch')
    call = raw[offset:offset+4]
    w = int.from_bytes(call, 'little')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20): imm -= 1 << 21
    require(w & 127 == 0x6f and (w >> 7) & 31 == 1 and 0x10470 + imm == 0x10402, 'caller JAL mismatch')
    require(call.hex() == 'eff03ff9', 'caller bytes mismatch')
    require(raw[0x8402:0x8408].hex() == '03d501058280', 'leaf window mismatch')
    require(source.count(ANCHOR)==1, 'caller source anchor mismatch')
    return {'entry_assumption':'0x10440','entry_source_line':normalized_source[:normalized_source.index(ENTRY_ANCHOR)].count(b'\n')+1,'boundary_range':'0x10440..0x10470','boundaries':[hex(p) for p in boundaries]+['0x10470'],'isa_assumption':'RV32 with compressed and only 16/32-bit instructions','base':'0x8000','file_offset':hex(offset),'pc':'0x10470','bytes':call.hex(),'rd':1,'signed_immediate':imm,'target':'0x10402','leaf_bytes':'03d501058280','source_offset':source.index(ANCHOR)}

def analyze(data):
    guard = guard_ast(data[GUARD]); caller = caller_window(data[BIN], data[CALLER])
    manifest = json.loads(data['src/source-manifest.json']); build = json.loads(data['src/source-build-manifest.json'])
    src='src/native/receive/state_leaf_reads.c'; orig='experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c'
    files=[x for x in manifest['files'] if x.get('destination')==src]
    units=[x for x in manifest['native_units'] if x.get('curated_unit')==src]
    require(len(files)==1 and files[0].get('origin')==orig and files[0].get('replacements')==[] and files[0].get('sha256')==digest(data[src]) and files[0].get('origin_sha256')==digest(data[orig]) and data[src]==data[orig], 'baseline file association mismatch')
    require(len(units)==1 and units[0].get('name')=='state-leaf-reads' and units[0].get('origin_unit')==orig and units[0].get('origin_unit_sha256')==digest(data[orig]) and units[0].get('profile')=='queue-consumer-a0-a5', 'baseline unit mismatch')
    require(len(manifest['files'])==173 and len(manifest['native_units'])==125 and len(build['files'])==173 and len(build['native_units'])==125, 'baseline inventory mismatch')
    return {'caller':caller,'guard':guard,'baseline_file':files[0],'baseline_unit':units[0], 'input_hashes':{p:digest(v) for p,v in data.items()}}

def main():
    result={'passed':False,'model_complete':False,'evidence':None}
    try:
        data=snapshot(); pins(data); evidence=analyze(data)
        require(snapshot()==data, 'input changed during analysis')
        result['evidence']=evidence
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as e:
        result['error']=str(e)
    print(json.dumps(result,indent=2)); return 1
if __name__=='__main__': sys.exit(main())
