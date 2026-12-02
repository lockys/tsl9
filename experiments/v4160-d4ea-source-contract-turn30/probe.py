#!/usr/bin/env python3
"""Static bounded evidence only; a successful probe is not integration approval."""
import ast
import hashlib
import json
import re
import sys
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'src/native/receive/state_leaf_reads.c'
ORIGIN = 'experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c'
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
MAN = 'src/source-manifest.json'
GUARD = 'scripts/verify-curated-source.py'
SPEC = 'experiments/tsl9-state-callbacks/spec-v1.json'
LAYOUT = 'src/compact-layout.json'
EVENT = 'src/native/receive/state_events.c'
OTA = 'src/native/receive/ota_dispatch_1467a.inc'
OBJ = 'experiments/tsl9-state-callbacks/build/native-v1/c/unit.o'
PINS = {
 SRC:'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
 ORIGIN:'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
 BIN:'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
 MAN:'30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
 GUARD:'1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
 SPEC:'73b2e7aba699d6b21cfd26f5708588bfb6cab321da7372b5d94b721d0aff906d',
 LAYOUT:'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b',
 EVENT:'c33e586aa7fd0eea2aef5367f3408675aa4615fc5e2d50d2243cc7a3350d55cf',
 OTA:'74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35',
 OBJ:'12359c0a2d0d6e27e2a00167c0768fa29f97a9926399ceb0c1a3ec63a207c522',
}
BLOCK = b'''REGION void tsl9_state_leaf_entry_d4ea(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nauipc a0, 0x1ffff\\n.option pop\\n");
    a0 = *(volatile uint16_t *)(uintptr_t)(a0 - 1412u); LIVE;
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
CHECK = "need(dest.read_bytes() == expected.encode('utf-8'), 'Exact recorded adaptations: ' + item['destination'])"

def need(value, why):
    if not value: raise ValueError(why)

def digest(data): return hashlib.sha256(data).hexdigest()
def snapshot(): return {p:(ROOT / p).read_bytes() for p in PINS}
def pins(data):
    for p, h in PINS.items(): need(digest(data[p]) == h, 'pin mismatch: ' + p)

def object_symbols(raw):
    need(raw[:6] == b'\x7fELF\x01\x01', 'ELF32 little endian required')
    shoff=struct.unpack_from('<I',raw,32)[0]
    entsize,count,strings=struct.unpack_from('<HHH',raw,46)
    need(entsize == 40 and shoff+count*entsize <= len(raw) and strings<count, 'ELF section table')
    sections=[struct.unpack_from('<10I',raw,shoff+i*entsize) for i in range(count)]
    def contents(s):
        need(s[4]+s[5]<=len(raw), 'ELF section bounds'); return raw[s[4]:s[4]+s[5]]
    def text(b,i):
        need(i<len(b) and b.find(b'\0',i)>=0, 'ELF string bounds'); return b[i:b.index(b'\0',i)].decode('ascii')
    shnames=contents(sections[strings]); out={}
    for section in sections:
        if section[1]!=2: continue
        need(section[6]<count and section[9]==16, 'ELF symbol table')
        names=contents(sections[section[6]]); table=contents(section)
        for pos in range(0,len(table),16):
            name,value,size,info,other,idx=struct.unpack_from('<IIIBBH',table,pos)
            if name and (info&15)==2 and idx<count:
                n=text(names,name)
                if n in ('tsl9_state_leaf_entry_d4ea','tsl9_state_leaf_entry_d4e0','tsl9_state_leaf_entry_d468'):
                    s=sections[idx]; body=contents(s)
                    need(value+size<=len(body), 'ELF symbol bounds')
                    out[n]={'section':text(shnames,s[0]),'section_index':idx,'symbol_offset':value,'size':size,'bytes':body[value:value+size].hex()}
    need(len(out)==3, 'historical symbols missing')
    return out

def analyze(d):
    source = d[SRC].replace(b'\r\n', b'\n')
    need(source.count(BLOCK) == 1, 'd4ea definition mismatch')
    need(d[SRC] == d[ORIGIN], 'source/origin mismatch')
    names = re.findall(rb'^REGION void (tsl9_state_leaf_\w+)\(void\)', source, re.M)
    need(len(names) == len(set(names)) and b'tsl9_state_leaf_entry_d4e0' in names and b'tsl9_state_leaf_entry_d4ea' in names, 'unit symbols mismatch')
    raw = d[BIN]; off = 0xd4ea - 0x8000
    need(len(raw) == 76800, 'binary size mismatch')
    window = raw[off:off+10]
    need(digest(window) == 'e515d357ecd9533d07b17bd526d2fe91f4c9c9c8d427bd30b4056a5dbd818ed7', 'binary window mismatch')
    manifest = json.loads(d[MAN]); spec = json.loads(d[SPEC])
    f = [x for x in manifest['files'] if x['destination'] == SRC]
    u = [x for x in manifest['native_units'] if x['curated_unit'] == SRC]
    need(len(f)==1 and f[0]['origin']==ORIGIN and f[0]['replacements']==[] and f[0]['sha256']==digest(d[SRC]) and f[0]['origin_sha256']==digest(d[ORIGIN]), 'file record mismatch')
    need(len(u)==1 and u[0]['name']=='state-leaf-reads' and u[0]['profile']=='queue-consumer-a0-a5' and u[0]['origin_unit']==ORIGIN and u[0]['origin_unit_sha256']==digest(d[ORIGIN]), 'unit record mismatch')
    tree = ast.parse(d[GUARD]); meta = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='metadata')
    target = ast.dump(ast.parse(CHECK).body[0], include_attributes=False)
    loops = [n for n in meta.body if isinstance(n,ast.For) and ast.dump(n.iter,include_attributes=False)==ast.dump(ast.parse("manifest['files']",mode='eval').body,include_attributes=False)]
    need(len(loops)==1 and sum(ast.dump(n,include_attributes=False)==target for n in loops[0].body)==1, 'adaptation guard mismatch')
    need(b'tsl9_events_external_d4ea' in d[EVENT] and b'tsl9_dispatch20_leaf_d4ea' in d[OTA], 'reference mismatch')
    layout=json.loads(d[LAYOUT]); need(layout['candidate_aliases']['tsl9_events_external_d4ea']=='tsl9_state_leaf_entry_d4ea', 'alias mismatch')
    historical=object_symbols(d[OBJ])
    need(historical['tsl9_state_leaf_entry_d4ea']['bytes']==window.hex(), 'historical object/reference mismatch')
    return {'historical_c_object_symbols':historical, 'source_definition_line':source[:source.index(BLOCK)].count(b'\n')+1, 'source_definition_bytes':len(BLOCK), 'source_definition_sha256':digest(BLOCK), 'unit_symbols':[n.decode() for n in names], 'binary_base_assumption':'0x8000', 'binary_offset':hex(off), 'reference_range':'0xd4ea..0xd4f4', 'reference_hex':window.hex(), 'reference_sha256':digest(window), 'file_record':f[0], 'unit_record':u[0], 'spec_flags':spec['flags']['c'], 'guard_exact_adaptation_line':next(n.lineno for n in loops[0].body if ast.dump(n,include_attributes=False)==target), 'input_sha256':{p:digest(v) for p,v in d.items()}}

def main():
    result={'passed':False,'model_complete':False}
    before=None
    try:
        before=snapshot(); pins(before); result['evidence']=analyze(before)
    except (OSError,ValueError,KeyError,TypeError,StopIteration,SyntaxError) as e: result['error']=str(e)
    try:
        after=snapshot(); result['prepost_sha256']={'before':{p:digest(v) for p,v in before.items()} if before else None,'after':{p:digest(v) for p,v in after.items()},'identical':before==after}
        if before != after: result.pop('evidence',None); result['error']='inputs changed during probe'
    except OSError as e: result.pop('evidence',None); result['error']='post-read: '+str(e)
    print(json.dumps(result,indent=2)); return 1
if __name__=='__main__': sys.exit(main())
