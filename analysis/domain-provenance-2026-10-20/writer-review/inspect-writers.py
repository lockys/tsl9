"""Static byte/reference evidence only; does not execute or emulate firmware."""
from pathlib import Path
import hashlib,json,struct
W=Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea');D=Path('C:/Users/locky/Documents/projects/re-tsl9')
BIN=W/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
SRC=D/'experiments/tsl9-contract-model/src';LAYOUT=D/'experiments/tsl9-lookup-domain-closure/layout/closure.json';OUT=Path(__file__).parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(x,msg):
    if not x:raise AssertionError(msg)
def sx(x,n):return x-(1<<n) if x&(1<<(n-1)) else x
b=BIN.read_bytes();check(len(b)==76800 and sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc','fixed2581 source')
def raw(pc,n):return b[pc-0x8000:pc-0x8000+n]
def word(pc):return struct.unpack('<I',raw(pc,4))[0]
def pair(pc):
    a,z=word(pc),word(pc+4);check(a&127==0x17 and (z>>15)&31==(a>>7)&31,'PCREL source base')
    imm=sx(z>>20,12) if z&127!=0x23 else sx(((z>>25)<<5)|((z>>7)&31),12)
    return (pc+sx(a&0xfffff000,32)+imm)&0xffffffff
check(pair(0xceba)==0x2000bf34 and raw(0xcecc,4)==bytes.fromhex('a380a700'),'CEBA exact q store')
check(pair(0xcd64)==0x2000bf35,'q load address')
check(pair(0xcdac)==0x19d10 and raw(0xcd9c,2)==bytes.fromhex('1207') and raw(0xcdb8,4)==bytes.fromhex('83470700'),'lookup arithmetic anchor')
check(pair(0xcf22)==0x2000bf34 and raw(0xcf26,4)==bytes.fromhex('2329f700'),'overlapping32bit state writer')
check(pair(0xcf58)==0x2000bf34 and raw(0xcf50,4)==bytes.fromhex('03a38704') and raw(0xcf60,2)==bytes.fromhex('0283'),'ROM indirect region writer boundary')
layout=json.loads(LAYOUT.read_text(encoding='utf-8-sig'));refs=[];calls=[];targets={0xceba,0xceda,0xcd3a,0xcf4c}
for g in layout['output_groups']:
    if g['kind']!='code':continue
    pc=g['original_va'];end=pc+g['bytes']
    while pc<end:
        h=struct.unpack('<H',raw(pc,2))[0];size=4 if h&3==3 else 2;check(pc+size<=end,'code-group instruction widths')
        if size==4:
            a=word(pc)
            if a&127==0x17 and pc+8<=end:
                z=word(pc+4)
                if z&127 in (0x13,0x03,0x23) and (z>>15)&31==(a>>7)&31:
                    t=pair(pc)
                    if 0x2000bf30<=t<=0x2000bf44 or t in targets:refs.append(dict(PC=hex(pc),next_PC=hex(pc+4),target=hex(t),next_opcode=hex(z&127),bytes_hex=raw(pc,8).hex()))
            if a&127==0x6f:
                imm=((a>>31)<<20)|(((a>>12)&255)<<12)|(((a>>20)&1)<<11)|(((a>>21)&1023)<<1);t=(pc+sx(imm,21))&0xffffffff
                if t in targets:calls.append(dict(PC=hex(pc),target=hex(t),link_register=(a>>7)&31,bytes_hex=raw(pc,4).hex()))
        elif h&3==1 and h>>13 in (1,5):
            imm=(((h>>12)&1)<<11)|(((h>>11)&1)<<4)|(((h>>9)&3)<<8)|(((h>>8)&1)<<10)|(((h>>7)&1)<<6)|(((h>>6)&1)<<7)|(((h>>3)&7)<<1)|(((h>>2)&1)<<5);t=(pc+sx(imm,12))&0xffffffff
            if t in targets:calls.append(dict(PC=hex(pc),target=hex(t),compressed=True,bytes_hex=raw(pc,2).hex()))
        pc+=size
expected={0xa148:3,0xab90:3,0xd3d0:5,0xe074:3,0xe572:3}
check({int(c['PC'],16) for c in calls if c['target']=='0xceba'}==set(expected),'all syntactic direct CEBA callers in code cohort')
for pc,q in [(0xa144,3),(0xab88,3),(0xd3cc,5),(0xe072,3),(0xe570,3)]:
    h=struct.unpack('<H',raw(pc,2))[0];check(h&3==1 and h>>13==2 and (h>>7)&31==10 and sx(((h>>2)&31)|(((h>>12)&1)<<5),6)==q,'caller immediate a0')
chunks=[]
for name,lo,hi in [('lookup_cd3a',0xcd3a,0xcdf4),('CEBA_writer',0xceba,0xceda),('CEDA_selector',0xceda,0xcf4c),('ROM_region_call',0xcf4c,0xcf62),('caller_A148',0xa13e,0xa14c),('caller_AB90',0xab88,0xab94),('caller_D3D0',0xd3c6,0xd3d4),('caller_E074',0xe06e,0xe078),('caller_E572',0xe56c,0xe576),('CEDA_callers',0x15afa,0x15b48),('lookup_direct_caller',0x14bb6,0x14bc6),('reset_zero_loop',0x18432,0x1844c)]:
    v=raw(lo,hi-lo);chunks.append(dict(name=name,original_VA=hex(lo),end_exclusive_VA=hex(hi),file_offset=lo-0x8000,bytes=len(v),sha256=hashlib.sha256(v).hexdigest(),bytes_hex=v.hex()))
inputs=[BIN,SRC/'feature.c',SRC/'target_dependency_closure.c',SRC/'target_startup_callbacks.c',LAYOUT]
rom_calls=[c for c in calls if c['target']=='0xcf4c']
r=dict(schema='fixed2581-BF35-writer-domain-review-v1',review_complete=True,strict_q_le_238_proved=False,strict_missing_domain_closed=False,source_hashes=[dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)) for p in inputs],exact_original_slices=chunks,adjacent_AUIPC_LO_address_references=refs,syntactic_direct_callers=calls,discovery_boundary='scan only known original R81 code groups for direct JAL/C.J/C.JAL and adjacent AUIPC+ADDI/load/store references; not a proof excluding computed aliases, longer instruction address construction or ROM/indirect writers',writers=[
 dict(writer='CEBA',store_PC='0xCECC',address='0x2000BF35',value='uint8(a0), no entry upper-bound check',direct_callers=[dict(PC=hex(pc),q=q) for pc,q in expected.items()],conditional_observed_values=[3,5]),
 dict(writer='CEDA',store_PC='0xCF26',address='0x2000BF34',width=4,whole_words=['0x01000501','0x01000201','0x01000401'],BF35_values=[5,2,4],guards='q1/2/4 selector, known non-alt branch after speed helper; alt branch tailcalls FED4 and does not directly write BF35'),
 dict(writer='reset BSS zero loop',store_PC='0x18442',effect='BF35 lies in original zero span20004088..2000C950; yields0 if reset path actually performs this initialization'),
 dict(writer='CF4C resident ROM boundary',indirect_tail_PC='0xCF60',function_pointer_slot='0x40048',args=['a0=0x2000BF34','a1=0','a2=16'],overlaps_q=True,direct_callers=rom_calls,provider_body_available=False,effect='unknown; zero-fill-like arguments do not establish actual ROM implementation, writes or preserved invariants')],
 conditional_invariant='Only under initialized RAM, recognized direct callers, CEDA constants, trusted zeroing behavior of resident-ROM vector and no other alias/external mutation, the recognized q values are a subset of{0,2,3,4,5}. These premises are not closed by the source carrier.',
 lookup=dict(q_load_PC='0xCD68',q_is_unsigned_byte=True,full_q_shift_PC='0xCD9C',frame_field_only_mask_PC='0xCDDA',masked_copy_does_not_bound_original_q=True,counter_formula='(frame_byte4+1)&15',lookup_load_PC='0xCDB8',address='0x19D10 +16*q +counter',known_bytes=3824,last_available='0x1ABFF',first_missing='0x1AC00',missing_tail_bytes=272,sufficient_bound_for_all_counters='q<=238',missing_rows='q239..255,17 rows of16'),
 static_entry_counterexample=dict(kind='entry-contract counterexample, not proof of reachability from the recognized direct callers or an actual device action',CEBA_arguments=['a0=239','a1=2','a2=1'],derived_state='active1,q239,phase255,budget2',subsequent_lookup_precondition='valid frame pointer with low nibble of frame byte4 equal15, CD3A entered without intervening mutation',integer_result='counter0 and table address0x1AC00, outside retained Runtime; no model or firmware execution performed'),
 unknown_stop=['Resident ROM function at vector0x40048 receives the whole16-byte state region; body/ABI and mutation contract are absent','CEBA has an unconstrained RV32 argument at its entry; no closed indirect-caller/ownership proof is provided','No proof that generic memory writes, callback effects or frame/state aliases cannot modify BF35 or invalidate entry conditions','Direct recognized caller bounds cannot be elevated to an all-execution invariant from UI restrictions or a host mock'],recommendation='Do not narrow strict native lookup domain or fabricate its tail. Retain original unresolved19D10 obligation and unknown provider/alias premises; stop this bounded evidence pass.',firmware_executed=False,emulation=False,host_model_added=False,network=False,hardware=False,original_BIN_modified=False,D_modified=False,verifier_or_branch_modified=False)
p=OUT/'review.json';check(not p.exists(),'new evidence only');p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(review_complete=True,strict_q_le_238_proved=False,CEBA_direct_callers=len(expected),recognized_q_values=[0,2,3,4,5],ROM_region_callers=rom_calls,receipt=str(p))))
