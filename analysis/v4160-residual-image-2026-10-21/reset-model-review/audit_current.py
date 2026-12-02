"""Independent reset contract review; replays only inspected synthetic host EXEs."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import struct
import subprocess

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
MODEL=W/'experiments/tsl9-v4160-reset-contract'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
FW_SHA='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
PINS={
 'README.md':'f7bfadf5aa7b9e2bf15b8d63280c01596a2c7032d6a1ceb4f8c69bf6ff52d5c2',
 'src/reset_contract.h':'7962b5f64a33aae28fa3da209303d7a92b033dfbcb9a2f3e6a093a355a084454',
 'tests/test_reset_contract.c':'2945d0de09a6ec125157ed4bf794e70a553ef719ea3afe56a29fb17d670bbe0d',
 'source-map.json':'30b0aa7912c2323c26167e023f50f6687f3eb53b70c68ad4bee10ca6fad6726b',
 'verify.ps1':'60f8b04028947331b06dd973eab1081bb99c6844cecff5f590689792ce9cab17',
 'src/reset_contract.c':'d42375243fc8ba99de54765da85789bb56459c651d8a23d3caf520a63cdd2359',
}
RECEIPTS={
 'c':('d58d47ba0feb4b1f9fc9c3c4db943115-c','0c27333c7cac11d6c19e686d192367e7c0f1a8ce500b4fc123e5487478eae9e7'),
 'cpp':('7e9fe9b3685b4e1eb2c93d022723924c-cpp','a9f5b6f0a451eb2f6874e6077902b16cb67b9e479ce2f2cd1b4304e8af3a0b78'),
}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_bytes())
sx=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
encode=lambda x:(json.dumps(x,sort_keys=True,indent=2)+'\n').encode()


def original_contract(image):
    assert len(image)==76800 and hashlib.sha256(image).hexdigest()==FW_SHA
    word=lambda pc:struct.unpack_from('<I',image,pc-0x8000)[0]
    half=lambda pc:struct.unpack_from('<H',image,pc-0x8000)[0]
    def pair(pc,rd):
        h,l=word(pc),word(pc+4)
        assert h&127==0x17 and l&0x707f==0x13
        assert(h>>7&31,l>>7&31,l>>15&31)==(rd,rd,rd)
        return(pc+sx(h&0xfffff000,32)+sx(l>>20,12))&0xffffffff
    def addi(pc,rd,rs,imm):
        v=word(pc);assert(v&0x707f,v>>7&31,v>>15&31,sx(v>>20,12))==(0x13,rd,rs,imm)
    def caddi(pc,rd,imm):
        v=half(pc);assert(v&3,v>>13,v>>7&31,sx(((v>>12&1)<<5)|(v>>2&31),6))==(1,0,rd,imm)
    def cli(pc,rd):
        v=half(pc);assert(v&3,v>>13,v>>7&31)==(1,2,rd)
        return sx(((v>>12&1)<<5)|(v>>2&31),6)&0xffffffff
    def branch(pc,f3,rs1,rs2,target):
        v=word(pc);d=sx(((v>>31&1)<<12)|((v>>25&63)<<5)|((v>>8&15)<<1)|((v>>7&1)<<11),13)
        assert(v&127,v>>12&7,v>>15&31,v>>20&31,pc+d)==(0x63,f3,rs1,rs2,target)
    def jal(pc,rd,target):
        v=word(pc);d=sx(((v>>31&1)<<20)|((v>>21&1023)<<1)|((v>>20&1)<<11)|((v>>12&255)<<12),21)
        assert(v&127,v>>7&31,pc+d)==(0x6f,rd,target)
    gp,sp,source=pair(0x186aa,3),pair(0x186b2,2),pair(0x186ba,10)
    assert(gp,sp,source)==(0x20004000,0x20010000,0x1ab60)
    addi(0x186c2,11,3,0);addi(0x186c6,12,3,128)
    branch(0x186ca,7,11,12,0x186de)
    v=word(0x186ce);assert(v&0x707f,v>>7&31,v>>15&31,sx(v>>20,12))==(0x2003,5,10,0)
    v=word(0x186d2);assert(v&0x707f,v>>15&31,v>>20&31,((v>>25)<<5)|(v>>7&31))==(0x2023,11,5,0)
    caddi(0x186d6,10,4);caddi(0x186d8,11,4);branch(0x186da,6,11,12,0x186ce)
    addi(0x186de,10,3,128);bss_end=pair(0x186e2,11)
    branch(0x186ea,7,10,11,0x186f8)
    v=word(0x186ee);assert(v&0x707f,v>>15&31,v>>20&31,((v>>25)<<5)|(v>>7&31))==(0x2023,10,0,0)
    caddi(0x186f2,10,4);branch(0x186f4,6,10,11,0x186ee)
    assert bss_end==0x2000c958 and (bss_end-gp-128)//4==8758
    assert(word(0x18704)&127,word(0x18704)>>7&31)==(0x37,5)
    addi(0x18708,5,5,-1912)
    mstatus=((word(0x18704)&0xfffff000)+sx(word(0x18708)>>20,12))&0xffffffff
    mtvec=pair(0x18710,5)
    v=word(0x18718);assert(v&0x707f,v>>7&31,v>>15&31,sx(v>>20,12))==(0x6013,5,5,3)
    mtvec|=3
    mepc=pair(0x18724,5)
    values=[cli(0x186f8,5),cli(0x186fe,5),mstatus,mtvec,mepc]
    pcs=[0x186fa,0x18700,0x1870c,0x1871c,0x1872c]
    csrs=[]
    for pc,value in zip(pcs,values):
        v=word(pc);assert(v&127,v>>7&31,v>>15&31)==(0x73,0,5)
        f=v>>12&7;assert f in(1,2)
        csrs.append(dict(PC=pc,csr=v>>20,operation='WRITE'if f==1 else'SET',value=value))
    assert [x['value']for x in csrs]==[31,3,0x1888,0x803b,0x9008]
    assert [x['operation']for x in csrs]==['WRITE','WRITE','SET','WRITE','WRITE']
    assert [x['csr']for x in csrs]==[0xbc0,0x804,0x300,0x305,0x341]
    jal(0x18720,1,0x1874a);jal(0x18730,0,0x40000)
    return dict(initial_gp=gp,initial_sp_address_only=sp,initializer_word_count=32,BSS_start=gp+128,BSS_end_exclusive=bss_end,BSS_zero_word_count=8758,CSR_operations=csrs,clock_call=dict(PC=0x18720,target=0x1874a,effects_and_return_unknown=True),terminal_handoff=dict(PC=0x18730,target=0x40000,physical_ROM_acceptance_proved=False))


def map_gate(m,image,contract):
    assert(m['firmware_sha256'],m['source_base'],m['source_bytes'])==(FW_SHA,0x8000,len(image))
    assert [(x['address'],x['bytes'])for x in m['source_ranges']]==[(0x186aa,138),(0x1ab60,128)]
    for r in m['source_ranges']:
        assert hashlib.sha256(image[r['address']-0x8000:r['address']-0x8000+r['bytes']]).hexdigest()==r['sha256']
    for k,v in contract.items():assert m[k]==v,k
    assert not m['original_executed'] and not m['OTA_ready']


def report():
    for name,digest in PINS.items():assert sha(MODEL/name)==digest,name
    image=FW.read_bytes();contract=original_contract(image);source_map=load(MODEL/'source-map.json');map_gate(source_map,image,contract)
    mutations=[]
    for key,change in [('initializer-offset',lambda x:x['source_ranges'][1].update(address=0x1ab64)),('BSS-end',lambda x:x.update(BSS_end_exclusive=0x2000c95c)),('CSR-set-as-write',lambda x:x['CSR_operations'][2].update(operation='WRITE')),('CSR-mask',lambda x:x['CSR_operations'][2].update(value=0x1880)),('clock-target',lambda x:x['clock_call'].update(target=0x18748)),('handoff-target',lambda x:x['terminal_handoff'].update(target=0x40004))]:
        m=copy.deepcopy(source_map);change(m)
        try:map_gate(m,image,contract)
        except AssertionError:mutations.append(dict(kind=key,rejected=True,scope='in-memory source-map comparator, not a compiled model mutation'))
        else:raise AssertionError('Mutation accepted: '+key)
    receipts=[];replays={}
    for mode,(folder,digest)in RECEIPTS.items():
        p=MODEL/'build'/folder/'verification.json';assert sha(p)==digest;r=load(p)
        assert r['passed']and r['mode']==mode and r['firmware_sha256']==FW_SHA
        assert {n.replace('\\','/'):h for n,h in r['source_sha256'].items()}==PINS
        assert not any(r[k]for k in['original_executed','emulation','network','hardware','native_bin','OTA_ready'])
        tests=dict(passed=True,groups=5,checks=459392,synthetic_backend_only=True);assert r['tests']==tests
        exe=Path(r['executable']);compiler=Path(r['compiler']);assert sha(exe)==r['executable_sha256']and sha(compiler)==r['compiler_sha256']
        raw=exe.read_bytes();assert raw[:2]==b'MZ';at=struct.unpack_from('<I',raw,0x3c)[0]
        assert raw[at:at+4]==b'PE\0\0'and struct.unpack_from('<H',raw,at+4)[0]==0x8664 and struct.unpack_from('<H',raw,at+24)[0]==0x20b
        result=subprocess.run([str(exe)],cwd=exe.parent,capture_output=True,timeout=30,check=False)
        assert result.returncode==0 and json.loads(result.stdout.decode('utf-8'))==tests and not result.stderr
        assert sha(exe)==r['executable_sha256']
        receipts.append(dict(path=str(p.relative_to(W)).replace('\\','/'),sha256=digest))
        replays[mode]=dict(receipt_sha256=digest,executable_sha256=r['executable_sha256'],executable_bytes=len(raw),PE_machine='0x8664',compiler_sha256=r['compiler_sha256'],exit_code=result.returncode,tests=tests,host_only=True)
    return dict(schema='ID2966-reset-readable-model-independent-review-v1',passed=True,blocking_findings=[],model_source_sha256=PINS,receipts=receipts,host_replay=replays,original_source=dict(path=str(FW),sha256=FW_SHA,analysis_base=0x8000,source_ranges=source_map['source_ranges']),raw_derived_contract=contract,source_map_negative_checks=mutations,source_order_ledger=[dict(PCs=[0x186ce,0x186d2],effect='32 iterations: live READ32 source1AB60+offset, then WRITE32 GP+offset; known-mask propagated unchanged',operations=64),dict(PCs=[0x186ee],effect='8758 four-byte zero stores in20004080..2000C958',operations=8758),dict(PCs=[0x186fa,0x18700,0x1870c,0x1871c],effect='BC0 WRITE31,804 WRITE3,MSTATUS SET1888,MTVEC WRITE803B',operations=4),dict(PCs=[0x18720],effect='explicit clock provider1874A; stop on HALT/TRANSFER; no MEPC request until ordinary provider return',operations=1),dict(PCs=[0x1872c,0x18730],effect='MEPC WRITE9008 followed by terminal handoff40000; forced source-analysis transfer after ordinary provider return',operations=2)],normal_operation_count=32*2+8758+7,manual_semantic_review=['Own numeric-address/known-mask interface; no target address is cast to a host pointer.','Each source word is read live immediately before its store, including unknown bits; no snapshot substitute.','Zeroing starts after all32 writes, covers8758 words and stops beforeC958.','RC_CSR_SET carries a set-mask distinct from WRITE; actual CSR state and hardware effects are delegated, not executed.','Model counters/last request reset per call while backend memory is not restored; partial effects survive provider halt/transfer and budget stop.','Observation budget is checked before each provider invocation; max0,64,8828 tested. Provider absence halts on the first attempted read.','A provider TRANSFER terminates immediately. HALT or an unsupported non-return flow gives a provider-unknown boundary, with no fabricated later effects.','Clock provider may mutate initialized RAM and its values remain live. Source model does not promise callee-saved GP/SP or physical RAM validity.','Terminal JALx0 has no local fallthrough; RC_ROM_BOUNDARY is an analysis stop, not resident acceptance or successful reset.'],test_coverage=dict(groups=5,checks_per_language=459392,selected_prefix_cut_positions=[1,2,63,64,65,66,8821,8822,8823,8826,8827,8828,8829],HALT_TRANSFER_prefix_cases_per_language=26,every_possible8829cut_tested=False,unknown_data_known_masks=True,live_source_mutation=True,post_clock_RAM_mutation=True,CSR_SET_kind_and_operand_checked=True,physical_CSR_state_preservation_tested=False),reviewed_document_hashes={'experiments/tsl9-v4160-reset-contract/README.md':PINS['README.md']},limits=['Host operation-count/check totals are synthetic assertions, not recovered-functionality percentages.','Original instruction and initializer ranges are hash-bound; static decoding does not observe reset execution.','The provider test harness records CSR request operands and SET kind; real old-bit preservation or physical CSR behavior is not measured.','Clock/ROM effects, original C/caller/IRQ ABI, memory validity, actual GP at registration, resident acceptance and hardware readiness remain unproved.','No compiler, original firmware, emulator, network or hardware operation was run by this review. Only the two inspected synthetic host x64 executables were replayed.'],target_executed=False,emulation=False,network=False,hardware=False,host_executables_replayed=True,compiler_run=False,ROOT_modified=False,D_modified=False,native_BIN=False,OTA_ready=False)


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
    print(json.dumps(dict(passed=True,byte_exact=a.check,review_sha256=sha(target),host_modes=2,checks_per_language=459392,target_executed=False,D_modified=False)))


if __name__=='__main__':main()
