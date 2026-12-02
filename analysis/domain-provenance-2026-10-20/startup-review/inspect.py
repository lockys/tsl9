"""Independent offline ELF-byte review. Does not import/run the component verifier."""
import hashlib, json, re, struct
from pathlib import Path

W=Path(__file__).resolve().parents[3]
P=W/'experiments/tsl9-v4160-startup'
B=P/'build/a4b87fca17594dafbe264674de6bfef1'
OUT=Path(__file__).parent
def sha(b): return hashlib.sha256(b).hexdigest()
def hashed(p): return sha(p.read_bytes())
def sx(v,n): return v-(1<<n) if v>>(n-1) else v
def elf(p):
    b=p.read_bytes(); assert b[:7]==b'\x7fELF\x01\x01\x01'
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',b)
    assert h[2]==243
    sections=[]
    for i in range(h[12]):
        z=struct.unpack_from('<10I',b,h[6]+i*h[11]); sections.append(dict(zip(('nameoff','type','flags','addr','offset','size','link','info','align','entsize'),z)))
    names=sections[h[13]]; st=b[names['offset']:names['offset']+names['size']]
    def cstr(t,o): return t[o:t.index(0,o)].decode()
    for s in sections:
        s['name']=cstr(st,s['nameoff']); s['data']=b[s['offset']:s['offset']+s['size']] if s['type']!=8 else b''
    syms=[]; rel=[]
    for s in sections:
        if s['type']==2:
            t=sections[s['link']]['data']
            for k in range(0,s['size'],s['entsize']):
                n,v,z,i,o,x=struct.unpack_from('<IIIBBH',s['data'],k)
                syms.append(dict(name=cstr(t,n),value=v,size=z,info=i,other=o,shndx=x))
    for s in sections:
        if s['type']==4:
            for k in range(0,s['size'],s['entsize']):
                off,info,a=struct.unpack_from('<IIi',s['data'],k); idx=info>>8
                rel.append(dict(section=sections[s['info']]['name'],offset=off,type=info&255,target=syms[idx]['name'],symbol_index=idx,addend=a))
    return dict(kind=h[1],entry=h[4],sections=sections,symbols=syms,relocations=rel,sha256=sha(b))
def section(e,name): return next(s for s in e['sections'] if s['name']==name)
def symbol(e,name): return next(s for s in e['symbols'] if s['name']==name)

receipt=json.loads((B/'verification.json').read_text())
ev=json.loads((P/'evidence/startup-evidence.json').read_text())
fw=W/'apk-analysis/tsl9-version-download-2026-10-20/all-returned-options/ID-2966-V4.1.60/ID-2966-V4.1.60-decoded.bin'
raw=fw.read_bytes()
assert len(raw)==76800 and sha(raw)==receipt['source_firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
for name,h in receipt['source_files'].items(): assert hashed(P/name.replace('\\','/'))==h
for name,h in receipt['tools'].items(): assert hashed(Path(name))==h
reset=raw[0x106aa:0x10734]; init=raw[0x12b60:0x12be0]
assert sha(reset)=='9507502c874a03e2c64a28b186a1f56aba9e85c9989dbf0cc053dabc4045bb4d'
assert sha(init)=='d2f2eac71b3c4f04686d1179aebb430b70088394c46552914bec908c98558e0c'
def word(off): return struct.unpack_from('<I',reset,off)[0]
def pair(off,reg):
    a,b=word(off),word(off+4)
    assert a&127==0x17 and a>>7&31==reg
    assert b&0x707f==0x13 and b>>7&31==reg and b>>15&31==reg
    return (0x186aa+off+sx(a&0xfffff000,32)+sx(b>>20,12))&0xffffffff
pairs={0:(3,0x20004000),8:(2,0x20010000),16:(10,0x1ab60),56:(11,0x2000c958),102:(5,0x8038),122:(5,0x9008)}
for off,(r,v) in pairs.items(): assert pair(off,r)==v
def jal(off,rd):
    v=word(off); assert v&127==0x6f and (v>>7&31)==rd
    d=((v>>31)<<20)|((v>>12&255)<<12)|((v>>20&1)<<11)|((v>>21&1023)<<1)
    return 0x186aa+off+sx(d,21)
assert jal(118,1)==0x1874a and jal(134,0)==0x40000
# Literal opcodes decoded here, not copied from the verifier's loop predicate.
loop={24:'93850100',28:'13860108',32:'63fac500',36:'83220500',40:'23a05500',44:'1105',46:'9105',48:'e3eac5fe',52:'13850108',64:'6377b500',68:'23200500',72:'1105',74:'e36db5fe'}
for off,h in loop.items(): assert reset[off:off+len(bytes.fromhex(h))]==bytes.fromhex(h)
def branch(off):
    v=word(off); assert v&127==0x63
    imm=(v>>31)<<12 | ((v>>7)&1)<<11 | ((v>>25)&63)<<5 | ((v>>8)&15)<<1
    return dict(offset=off,funct3=v>>12&7,rs1=v>>15&31,rs2=v>>20&31,target_offset=off+sx(imm,13))
br=[branch(o) for o in (32,48,64,74)]
assert [(q['funct3'],q['rs1'],q['rs2'],q['target_offset']) for q in br]==[(7,11,12,52),(6,11,12,36),(7,10,11,78),(6,10,11,68)]
expected_und=sorted('__tsl9v4160_'+n for n in ('clock_init','main','rom_entry','vector_base'))
expected_roles={0:(23,'__tsl9v4160_gp',0),4:(24,'.Lreset_000',0),8:(23,'',0x20010000),12:(24,'.Lreset_008',0),16:(23,'__tsl9v4160_initializer',0),20:(24,'.Lreset_010',0),56:(23,'__tsl9v4160_bss_end',0),60:(24,'.Lreset_038',0),102:(23,'__tsl9v4160_vector_base',0),106:(24,'.Lreset_066',0),118:(17,'__tsl9v4160_clock_init',0),122:(23,'__tsl9v4160_main',0),126:(24,'.Lreset_07a',0),134:(17,'__tsl9v4160_rom_entry',0)}
results={}
for mode in ('c','cpp'):
    e=elf(B/mode/'startup.o'); w=elf(B/mode/'ADDRESS-WITNESS-ONLY.elf'); rr=receipt['modes'][mode]
    assert e['kind']==1 and w['kind']==2 and w['entry']==0x186aa
    assert e['sha256']==rr['object_sha256'] and w['sha256']==rr['numeric_witness_sha256']
    assert sorted(s['name'] for s in e['symbols'] if s['shndx']==0 and s['name'])==expected_und
    assert section(e,'.text.tsl9v4160.reset')['data']==reset
    assert section(e,'.rodata.tsl9v4160.initializer')['data']==init
    ram=section(e,'.bss.tsl9v4160.ram'); assert ram['type']==8 and ram['size']==35160
    sp=symbol(e,'__tsl9v4160_sp_address'); assert (sp['shndx'],sp['size'],sp['value'])==(0xfff1,0,0x20010000)
    assert len(e['relocations'])==14
    for r in e['relocations']:
        assert r['section']=='.text.tsl9v4160.reset'
        assert (r['type'],r['target'],r['addend'])==expected_roles[r['offset']]
        if r['type']==24:
            anchor=symbol(e,r['target'])
            assert e['sections'][anchor['shndx']]['name']==r['section'] and anchor['value']==r['offset']-4
        if r['offset']==8: assert r['symbol_index']==0
    strict=(B/mode/'strict-final-link.log').read_bytes()
    errors=sorted(set(re.findall(r'undefined symbol: ([^\s]+)',strict.decode())))
    assert errors==expected_und and not (B/mode/'strict-incomplete.elf').exists()
    assert rr['commands'][1]['exit']!=0 and sha(strict)==rr['commands'][1]['log_sha256']
    for name,addr,sz,typ,data in (('.text.reset',0x186aa,138,1,reset),('.rodata.initializer',0x1ab60,128,1,init),('.bss.ram',0x20004000,35160,8,b'')):
        s=section(w,name); assert (s['addr'],s['size'],s['type'],s['data'])==(addr,sz,typ,data)
    assert {s['name'] for s in w['sections'] if s['flags']&2 and s['size']}=={'.text.reset','.rodata.initializer','.bss.ram'}
    assert not w['relocations'] and not [s for s in w['symbols'] if s['shndx']==0 and s['name']]
    for suffix,v in [('vector_base',0x8038),('clock_init',0x1874a),('main',0x9008),('rom_entry',0x40000)]:
        s=symbol(w,'__tsl9v4160_'+suffix); assert (s['shndx'],s['value'],s['size'])==(0xfff1,v,0)
    results[mode]=dict(object_sha256=e['sha256'],witness_sha256=w['sha256'],relocations=e['relocations'],undefined_symbols=expected_und,strict_log_sha256=sha(strict),strict_output_absent=True,LO_anchor_values_verified=True)
assert results['c']['object_sha256']==results['cpp']['object_sha256']
assert results['c']['witness_sha256']==results['cpp']['witness_sha256']
report=dict(schema='independent-ID2966-startup-review-v1',passed=True,blocking_findings=[],review_method='Independent stdlib ELF32/symbol/RELA parsing and original-RV32 numeric decoding; component verifier not imported or executed; no build rerun',receipt=str(B/'verification.json'),receipt_sha256=hashed(B/'verification.json'),firmware_sha256=sha(raw),source_files=receipt['source_files'],README_sha256=hashed(P/'README.md'),evidence_sha256=hashed(P/'evidence/startup-evidence.json'),loop_template_checked_rows=sum(x.get('loop_template_checked') is True for x in ev['rows']),reset_sha256=sha(reset),initializer_sha256=sha(init),pairs={hex(o):hex(v) for o,(r,v) in pairs.items()},copy=dict(source='0x1AB60..0x1ABE0',destination='0x20004000..0x20004080',bytes=128,word_stride=4),zero=dict(destination='0x20004080..0x2000C958',bytes=35032,word_stride=4),branches=br,ram_NOBITS_bytes=35160,modes=results,limits=['138B native reset representation with inline RV32 assembly; not a high-level whole-program reconstruction','Initializer has untyped raw pointers and is not dependency-closed or arbitrarily relocatable','Four UND are reset explicit references only, not whole-firmware gap total','Absolute assignments in witness are address assumptions, not code/data providers','No BIN, target execution/emulation, hardware, MCU/RAM/stack proof, ROM ABI proof, or OTA acceptance claim'],network=False,target_execution=False,build_rerun=False,D_mutation=False)
report['limits'].append('Full original product-option labels were not retained; ID2966 applicability to the user hardware is unproved and V4.1.60 label alone does not establish it')
(OUT/'review.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(dict(passed=True,receipt_sha256=report['receipt_sha256'],evidence_sha256=report['evidence_sha256'],review_json_sha256=hashed(OUT/'review.json'),loops_rows=report['loop_template_checked_rows']),indent=2))
