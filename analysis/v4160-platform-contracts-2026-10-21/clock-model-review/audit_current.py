"""Original clock/raw and actual host/RV32 artifacts; never executes RV32."""
import argparse
import collections
import copy
import hashlib
import itertools
import json
from pathlib import Path
import struct
import subprocess

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
MODEL=W/'experiments/tsl9-v4160-clock-contract'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
FW_SHA='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
PINS={'src/clock_contract.c':'0d62c88f3d29262c12f6beb8bc9af566b54046eb1066ded33dd2f58c2f494855','src/clock_contract.h':'8e86e2740ab7345cd4c12064778de27c881aeddafa507b063f278ff54e2c4d08','tests/test_clock_contract.c':'b15149a4e8e2f31b54d4b19f5a1942e78951d2d461c116a76350f8c46f56c92e','verify.ps1':'33adff9194b920c1f64dfbacd2af4cd6e25a262713046cc55b57589292be747f','source-map.json':'dca1752dd8c2194ee7df6fb85131ced06d39e9e6d19eea59085fd06b6b5041c5','README.md':'3a24b0a6c145aa0f1281fb598989c6cf933213798d2fabfa4db96557f0534213'}
RECEIPTS={'c':('9cb185b514a24f278c6d2352fc6460d6-c','946d2fbde291e432c5a15a4e2066b8e44127c61da4ab251977cc563a63c23952'),'cpp':('367860aef3864c808b25f4a60e398860-cpp','af5ea1f2534d4c26e0f8a828009ea9963c6000ad49eb57e13870d425f210dd0e')}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
digest=lambda b:hashlib.sha256(b).hexdigest()
load=lambda p:json.loads(p.read_bytes())
sx=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
encode=lambda x:(json.dumps(x,sort_keys=True,indent=2)+'\n').encode()


def elf_bytes(raw):
    assert raw[:7]==b'\x7fELF\x01\x01\x01'
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',raw);assert h[1]==1 and h[2]==243
    sections=[]
    for i in range(h[12]):
        x=dict(zip(('nameoff','type','flags','addr','offset','size','link','info','align','entsize'),struct.unpack_from('<10I',raw,h[6]+i*h[11])));x['index']=i;sections.append(x)
    st=sections[h[13]];strings=raw[st['offset']:st['offset']+st['size']]
    string=lambda s,o:s[o:s.index(0,o)].decode('utf-8')
    for x in sections:x['name']=string(strings,x['nameoff']);x['data']=raw[x['offset']:x['offset']+x['size']]if x['type']!=8 else b''
    symbols=[]
    for x in sections:
        if x['type']!=2:continue
        names=sections[x['link']]['data']
        for off in range(0,x['size'],x['entsize']):
            n,v,z,info,other,index=struct.unpack_from('<IIIBBH',x['data'],off)
            symbols.append(dict(name=string(names,n),value=v,size=z,type=info&15,binding=info>>4,other=other,index=index,record_file_offset=x['offset']+off))
    relocs=[]
    for x in sections:
        if x['type']!=4:continue
        for off in range(0,x['size'],x['entsize']):
            pos,info,addend=struct.unpack_from('<IIi',x['data'],off);relocs.append(dict(section=sections[x['info']]['name'],offset=pos,type=info&255,symbol_index=info>>8,target=symbols[info>>8]['name'],addend=addend))
    return dict(flags=h[7],sections=sections,byname={x['name']:x for x in sections},symbols=symbols,relocations=relocs)


def elf_gate(raw):
    e=elf_bytes(raw);allocated=[x for x in e['sections']if x['flags']&2 and x['size']]
    assert len(allocated)==1 and allocated[0]['name']=='.text'and allocated[0]['type']==1 and allocated[0]['flags']==6
    assert allocated[0]['size']==2158 and e['flags']==1
    und=[x for x in e['symbols']if x['name']and x['index']==0];assert und==[]
    exports=[x for x in e['symbols']if x['name']and x['binding']==1];assert {x['name']for x in exports}=={'vc_init','vc_clock'}
    for x in exports:assert x['index']==allocated[0]['index']and x['type']==2 and x['size']>0 and x['other']==0
    assert {x['name']:x['size']for x in exports}=={'vc_init':40,'vc_clock':1534}
    histogram=collections.Counter(x['type']for x in e['relocations']);assert histogram=={16:35,19:35,44:27,45:18,51:35}
    starts=set();at=0;text=allocated[0]['data']
    while at<len(text):
        starts.add(at);n=4 if int.from_bytes(text[at:at+2],'little')&3==3 else 2;at+=n
    assert at==len(text)
    for r in e['relocations']:
        assert r['section']=='.text'and r['offset']in starts
        s=e['symbols'][r['symbol_index']]
        if r['type']==51:assert r['symbol_index']==0 and s['name']==''and r['addend']==0
        else:assert s['index']==allocated[0]['index']and s['value']+r['addend']in starts
    return e,dict(ELF_class=32,little_endian=True,ET_REL=1,EM_RISCV=243,eflags=e['flags'],executable_text_bytes=2158,defined_exports=[{k:x[k]for k in('name','value','size','type','binding','other','index')}for x in exports],actual_named_UND=[],relocations=len(e['relocations']),relocation_types={str(k):v for k,v in sorted(histogram.items())},null_RELAX_records=histogram[51],all_non_RELAX_targets_real_local_text=True,target_executed=False)


def increment_math():
    # Direct transcription of the reviewed C helper, checked against independent
    # enumeration of every represented concrete low/high eight-bit assignment.
    def abstraction(value,known):
        carry={1};outknown=0
        for i in range(32):
            bits={(value>>i)&1}if known>>i&1 else{0,1};sums={a+c for a in bits for c in carry};values={x&1 for x in sums}
            if len(values)==1:outknown|=1<<i
            carry={x>>1 for x in sums}
        return(value+1)&0xffffffff,outknown
    patterns=concretions=0
    for shift in(0,24):
        for trits in itertools.product((0,1,2),repeat=8):
            known=0xffffffff;value=(1<<24)-1 if shift else 0;unknown=[]
            for i,t in enumerate(trits):
                bit=1<<(shift+i)
                if t==2:known&=~bit;unknown.append(bit)
                elif t:value|=bit
            concrete=[value|sum(bit for bit,b in zip(unknown,choice)if b)for choice in itertools.product((0,1),repeat=len(unknown))]
            outputs=[(x+1)&0xffffffff for x in concrete];ones=0xffffffff;anyones=0
            for x in outputs:ones&=x;anyones|=x
            expected=ones|(~anyones&0xffffffff);rv,rk=abstraction(value,known)
            assert rk==expected and not((rv^ones)&rk)
            patterns+=1;concretions+=len(concrete)
    return dict(passed=True,abstraction_patterns=patterns,concrete_assignments=concretions,bit_positions='low8 and high8 with lower24 ones for wrap/carry',method='Reviewed helper transcription compared against independently enumerated concrete +1 modulo2^32; not an invocation of the private compiled C helper.')


def raw_contract(image,snapshot):
    assert digest(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    rows=snapshot['instructions'];assert len(rows)==93 and snapshot['sha256']=='e0debe8b77025cfb56144045a0aa7524b7a2cd2ad0bd3daa2d880408ad9758f5'
    assert digest(image[0x1874a-0x8000:0x18834-0x8000])==snapshot['sha256']
    pc=0x1874a;by={}
    for x in rows:
        n=4 if int.from_bytes(image[pc-0x8000:pc-0x8000+2],'little')&3==3 else 2
        assert x['addr']==pc and x['size']==n and x['bytes']==image[pc-0x8000:pc-0x8000+n].hex();by[pc]=x;pc+=n
    assert pc==0x18834
    word=lambda p:struct.unpack_from('<I',image,p-0x8000)[0]
    half=lambda p:struct.unpack_from('<H',image,p-0x8000)[0]
    def clui(p,rd):
        h=half(p);assert(h&3,h>>13,h>>7&31)==(1,3,rd);return(sx(((h>>12&1)<<5)|(h>>2&31),6)<<12)&0xffffffff
    def ci(p,rd,funct,imm):
        h=half(p);assert(h&3,h>>13,h>>7&31,sx(((h>>12&1)<<5)|(h>>2&31),6))==(1,funct,rd,imm)
    def branch(p,funct,rs1,rs2,target):
        v=word(p);d=sx(((v>>31&1)<<12)|((v>>25&63)<<5)|((v>>8&15)<<1)|((v>>7&1)<<11),13)
        assert(v&127,v>>12&7,v>>15&31,v>>20&31,p+d)==(0x63,funct,rs1,rs2,target)
    def lui(p,rd):
        v=word(p);assert(v&127,v>>7&31)==(0x37,rd);return v&0xfffff000
    reg=lui(0x1874a,15);assert reg==0x40021000
    for p,rd in[(0x1879c,13),(0x187b8,15),(0x187d2,15),(0x18812,13)]:assert lui(p,rd)==reg
    masks={0x18750:lui(0x18750,13)}
    for p in(0x18768,0x18774,0x18780,0x187d8):ci(p+4,13,0,-1);masks[p]=(lui(p,13)-1)&0xffffffff
    assert list(masks.values())==[0xf8ff0000,0xfef6ffff,0xfffbffff,0xff80ffff,0xffc0ffff]
    assert lui(0x1878a,14)==0x009f0000 and clui(0x18796,13)==0x10000 and clui(0x187a0,14)==0x1000 and lui(0x1875e,12)==0x20000
    assert lui(0x187f4,13)==0x00290000 and lui(0x187fe,13)==0x01000000
    ci(0x18754,2,0,-16);ci(0x187aa,15,0,1);ci(0x1882c,2,0,16);ci(0x187c6,15,2,1);ci(0x187cc,15,2,1);ci(0x18822,14,2,8)
    for p,rd,rs,imm,funct in[(0x18756,14,14,1,6),(0x187e6,14,14,1024,6),(0x1881c,14,14,2,6),(0x187be,14,15,14,1),(0x18808,13,14,6,1)]:
        v=word(p);assert(v&127,v>>12&7,v>>7&31,v>>15&31,sx(v>>20,12))==(0x13,funct,rd,rs,imm)
    branch(0x187b4,1,15,14,0x187a2);branch(0x187c2,5,14,0,0x18830);branch(0x187ce,1,14,15,0x1882c);branch(0x1880c,5,13,0,0x18806);branch(0x18828,1,15,14,0x18824)
    h=half(0x187b0);d=sx(((h>>12&1)<<8)|((h>>10&3)<<3)|((h>>5&3)<<6)|((h>>3&3)<<1)|((h>>2&1)<<5),9)
    assert(h&3,h>>13,8+(h>>7&7),0x187b0+d)==(1,7,15,0x187b8)
    h=half(0x18832);d=sx(((h>>12&1)<<11)|((h>>11&1)<<4)|((h>>9&3)<<8)|((h>>8&1)<<10)|((h>>7&1)<<6)|((h>>6&1)<<7)|((h>>3&7)<<1)|((h>>2&1)<<5),12)
    assert(h&3,h>>13,0x18832+d)==(1,5,0x187ca)
    for pc,rd,imm in[(0x18816,14,-4),(0x18826,15,12)]:
        h=half(pc);assert(h&3,h>>13,h>>10&3,8+(h>>7&7),sx(((h>>12&1)<<5)|(h>>2&31),6))==(1,4,2,rd,imm)
    for pc,rd,rs2,op in[(0x18762,14,13,3),(0x1876e,14,13,3),(0x1877a,14,13,3),(0x18786,14,13,3),(0x18798,14,13,2),(0x187a4,15,12,3),(0x187ee,14,13,3),(0x187f8,14,13,2),(0x18802,14,13,2)]:
        h=half(pc);assert(h&3,h>>13,h>>10&3,h>>12&1,8+(h>>7&7),8+(h>>2&7),h>>5&3)==(1,4,3,0,rd,rs2,op)
    memory=[];written=set()
    for pc,x in sorted(by.items()):
        h=half(pc);q=h&3;f=h>>13
        if x['size']==4:
            v=word(pc)
            if v&127 in(0x37,0x17,3,0x13,0x33,0x6f,0x67,0x73):written.add(v>>7&31)
        elif q==0 and f in(2,6):
            imm=((h>>10&7)<<3)|((h>>6&1)<<2)|((h>>5&1)<<6);base=8+(h>>7&7);operand=8+(h>>2&7)
            memory.append(dict(PC=pc,kind='READ32'if f==2 else'WRITE32',base_register=base,offset=imm,operand_register=operand))
            if f==2:written.add(operand)
        elif q==2 and f in(2,6):
            operand=h>>7&31 if f==2 else h>>2&31
            imm=((h>>12&1)<<5)|((h>>4&7)<<2)|((h>>2&3)<<6)if f==2 else((h>>9&15)<<2)|((h>>7&3)<<6)
            memory.append(dict(PC=pc,kind='READ32'if f==2 else'WRITE32',base_register=2,offset=imm,operand_register=operand))
            if f==2:written.add(operand)
        elif q==1 and f in(0,2,3):written.add(h>>7&31)
        elif q==1 and f==4:written.add(8+(h>>7&7))
    assert 10 not in written and {x['offset']for x in memory if x['base_register']==2}=={8,12}
    assert by[0x18830]['opcode']=='sw zero, 12(sp)'and by[0x18832]['opcode']=='j 0x187ca'and half(0x1882e)==0x8082
    rmw=[dict(read_PC=a,write_PC=b,offset=o,keep=k,set=s)for a,b,o,k,s in[(0x1874e,0x1875a,0,0xffffffff,1),(0x1875c,0x18764,4,0xf8ff0000,0),(0x18766,0x18770,0,0xfef6ffff,0),(0x18772,0x1877c,0,0xfffbffff,0),(0x1877e,0x18788,4,0xff80ffff,0),(0x18794,0x1879a,0,0xffffffff,0x10000),(0x187d6,0x187de,4,0xffffffff,0),(0x187e0,0x187e2,4,0xffffffff,0),(0x187e4,0x187ea,4,0xffffffff,0x400),(0x187ec,0x187f0,4,0xffc0ffff,0),(0x187f2,0x187fa,4,0xffffffff,0x290000),(0x187fc,0x18804,0,0xffffffff,0x1000000),(0x18810,0x18818,4,0xfffffffc,0),(0x1881a,0x18820,4,0xffffffff,2)]]
    for r in rmw:
        a=next(x for x in memory if x['PC']==r['read_PC']);z=next(x for x in memory if x['PC']==r['write_PC']);assert a['kind']=='READ32'and z['kind']=='WRITE32'and a['offset']==z['offset']==r['offset']
    return dict(original_start=0x1874a,original_end_exclusive=0x18834,bytes=234,instructions=93,sha256=snapshot['sha256'],register_base=reg,live_frame_offsets=[8,12],ordinary_unaliased_counter_terminal=4096,first_poll_mask=0x20000,fresh_status_PC=0x187bc,fresh_status_branch_PC=0x187c2,PLL_poll_bit=25,switch_poll_mask=12,switch_poll_expected=8,cold_tail=dict(store_PC=0x18830,return_to_shared_PC=0x187ca),original_a0_explicitly_written=False,original_return_is_success_code_proved=False,memory_accesses=memory,RMW_order=rmw)


def map_gate(m,image,raw):
    assert(m['firmware_sha256'],m['source_base'],m['source_bytes'])==(FW_SHA,0x8000,76800)
    assert len(m['source_ranges'])==1;r=m['source_ranges'][0];assert(r['address'],r['bytes'],r['sha256'])==(0x1874a,234,raw['sha256'])
    for k in['instruction_count','register_base','frame_bytes','live_stack_offsets','first_poll_mask','ordinary_unaliased_counter_terminal','fresh_status_PC','fresh_status_branch_PC','PLL_poll_bit','switch_poll_mask','switch_poll_expected']:
        expected={'instruction_count':93,'frame_bytes':16,'live_stack_offsets':[8,12]}.get(k,raw.get(k));assert m[k]==expected,k
    assert not m['physical_clock_frequency_proved']and not m['original_executed']and not m['OTA_ready']


def report():
    for n,h in PINS.items():assert sha(MODEL/n)==h,n
    image=FW.read_bytes();snapshot=load(HERE/'raw-clock.json');assert digest(image)==FW_SHA
    raw=raw_contract(image,snapshot);m=load(MODEL/'source-map.json');map_gate(m,image,raw)
    negatives=[]
    for name,change in[('counter-as-mask',lambda x:x.update(ordinary_unaliased_counter_terminal=0x20000)),('fresh-read-PC',lambda x:x.update(fresh_status_PC=0x187a2)),('omit-cold-tail',lambda x:x['source_ranges'][0].update(bytes=230)),('PLL-bit',lambda x:x.update(PLL_poll_bit=24)),('stack-offset',lambda x:x.update(live_stack_offsets=[4,8]))]:
        v=copy.deepcopy(m);change(v)
        try:map_gate(v,image,raw)
        except AssertionError:negatives.append(dict(kind=name,rejected=True,scope='in-memory source-map gate, not a compiled model mutation'))
        else:raise AssertionError(name)
    receipts=[];modes={};target_hashes=[]
    for mode,(folder,digest_expected)in RECEIPTS.items():
        p=MODEL/'build'/folder/'verification.json';assert sha(p)==digest_expected;r=load(p)
        assert r['passed']and r['mode']==mode and r['firmware_sha256']==FW_SHA
        assert {n.replace('\\','/'):h for n,h in r['source_sha256'].items()}==PINS
        assert not any(r[k]for k in['target_executed','original_executed','emulation','network','hardware','native_bin','OTA_ready'])
        tests=dict(passed=True,groups=7,checks=36602,synthetic_backend_only=True);assert r['tests']==tests
        exe=Path(r['executable']);compiler=Path(r['compiler']);target=Path(r['target_object']);assert sha(exe)==r['executable_sha256']and sha(compiler)==r['compiler_sha256']and sha(target)==r['target_object_sha256']
        pe=exe.read_bytes();at=struct.unpack_from('<I',pe,0x3c)[0];assert pe[:2]==b'MZ'and pe[at:at+4]==b'PE\0\0'and struct.unpack_from('<H',pe,at+4)[0]==0x8664
        result=subprocess.run([str(exe)],cwd=exe.parent,capture_output=True,timeout=30,check=False);assert result.returncode==0 and json.loads(result.stdout)==tests and not result.stderr
        eraw=target.read_bytes();e,inspection=elf_gate(eraw);countercases=[]
        wrong=bytearray(eraw);struct.pack_into('<H',wrong,18,62)
        try:elf_gate(bytes(wrong))
        except AssertionError:countercases.append(dict(kind='wrong-machine',rejected=True))
        else:raise AssertionError('wrong-machine')
        for name,index in[('captured-own-export-ABS',0xfff1),('own-export-UND',0)]:
            wrong=bytearray(eraw);s=next(x for x in e['symbols']if x['name']=='vc_clock');struct.pack_into('<H',wrong,s['record_file_offset']+14,index)
            try:elf_gate(bytes(wrong))
            except AssertionError:countercases.append(dict(kind=name,rejected=True,changed_raw_field='vc_clock st_shndx only'))
            else:raise AssertionError(name)
        receipts.append(dict(path=str(p.relative_to(W)),sha256=digest_expected));target_hashes.append(r['target_object_sha256'])
        modes[mode]=dict(receipt_sha256=digest_expected,host_executable_sha256=r['executable_sha256'],host_executable_bytes=len(pe),host_PE_machine='0x8664',host_replay_exit_code=0,host_replay=tests,compiler_sha256=r['compiler_sha256'],RV32_object_path=r['target_object'],RV32_object_sha256=r['target_object_sha256'],RV32_compiler_sha256=r['target_compiler_sha256'],RV32_compile_flags=r['target_compile_flags'],RV32_actual_inspection=inspection,RV32_in_memory_negative_cases=countercases)
    assert target_hashes[0]!=target_hashes[1]
    return dict(schema='ID2966-clock-readable-model-independent-review-v1',passed=True,blocking_findings=[],model_source_sha256=PINS,receipts=receipts,modes=modes,original_source=dict(path=str(FW),sha256=FW_SHA),raw_contract=raw,raw_snapshot_sha256=sha(HERE/'raw-clock.json'),source_map_negative_checks=negatives,partial_increment_math=increment_math(),C_CPP_RV32_objects_byte_equal=False,own_vc_API_is_original_clock_ABI_replacement=False,manual_semantic_review=['First MMIO read1874E precedes frame decrement18754; frame_entered remainsfalse if that read cannot return.','All32-bit accesses are explicit numeric-address backend requests; SP8/SP12 map to entrySP-8/-4 modulo2^32 and stay live, including provider mutation and wrap.','Every AND/OR/same-value write is preserved in original order; no folded snapshot replaces the two same-value RMW transactions.','HSE samples store masked0x20000 into liveSP12, increment the fresh liveSP8 word, then re-readSP12 and counter.4096 is only the ordinary coherent-stack equality terminal; aliases may skip it or wrap.','After loop exit187BC is a fresh read; prior ready sample is not reused. Cold18830 writes0 then joins the same liveSP12 read187CA; its value may change again before branch.','PLL bit25 and switch(mask12)==8 polls have no original timeout; host observation budget is a separate pre-invocation boundary.','Known-mask AND/OR/addition and equality/nonzero/single-bit predicates keep unknown only when the branch is undecidable. Partial effects remain at HALT/TRANSFER/unknown/budget; frame is restored only on the represented normal RET path.','Original93 instructions explicitly write no a0. VC_RETURNED is the own model control result, never an invented original success status.','RV32 exportsvc_init/vc_clock are true own FUNC storage, not aliases/providers for original1874A. Zero namedUND in these two objects does not close the native31 original obligations.'],test_coverage=dict(host_groups_per_language=7,host_checks_per_language=36602,normal_path_provider_operations=41,normal_path_HALT_TRANSFER_cuts_per_language=82,all_dynamic_timeout_or_infinite_poll_prefixes_exhaustively_cut=False,ordinary4096_samples=True,fresh_status_reversal=True,live_counter_selector_changes=True,counter_wrap32=True,partial_known_data=True,delayed_ready=True,unbounded_poll_observation_limits=True,missing_backend=True,source_map_gate_negatives=5,actual_ELF_in_memory_negatives_per_language=3),limits=['The private increment helper is mathematically reviewed by independent concrete enumeration; the transcription test is not an execution of that private compiled function. Actual C/C++ host tests independently include partial-known counter behavior.','Host x64 tests and compile-only RV32 artifacts are separate evidence; no RV32/firmware emulation or execution, link/integration/ABI equivalence or physical clock frequency is established.','The null-symbol RELAX records are legal relocation hints, not named external providers. Whole C/C++ object bytes differ, even though the source API is shared.','Crystal, board, registers, IRQ/caller ABI, resident40000 and physical readiness remain unknown. This review changes neither model/ROOT/D nor old seals.'],reviewed_document_hashes={'experiments/tsl9-v4160-clock-contract/README.md':PINS['README.md']},host_executables_replayed=True,target_executed=False,original_executed=False,compiler_run=False,emulation=False,network=False,hardware=False,ROOT_modified=False,D_modified=False,native_BIN=False,OTA_ready=False)


def main():
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args();expected=encode(report());target=HERE/'review.json'
    if a.write:
        assert not(HERE/'final-audit.json').exists();target.write_bytes(expected)
    else:
        assert target.read_bytes()==expected,'review is not byte-exact'
        if(HERE/'final-audit.json').exists():
            s=load(HERE/'final-audit.json');assert s['passed']and s['sealed']and s['review_sha256']==sha(target)
            for x in s['members']:
                q=HERE/x['path'];assert q.stat().st_size==x['bytes']and sha(q)==x['sha256']
    print(json.dumps(dict(passed=True,byte_exact=a.check,review_sha256=sha(target),host_checks_per_language=36602,RV32_named_UND=0,RV32_executed=False)))


if __name__=='__main__':main()
