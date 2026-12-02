"""Read-only original-literal review. No target execution, producer or linker."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
RECEIPT=ROOT/'build/data-anchor-extension-6120e1adb9f944db95d8a72ddfd9e955/gatt-ingress-verification.json'
RECEIPT_SHA='be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29'
PARSER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
PARSER_SHA='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
FW_SHA='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
NAME='__tsl9v4160_address_1ab1c'
LITERAL=b'CH32V20x_BLE_LIB_V1.3\0'
CALLER=bytes.fromhex('b70700209c471d71a2cc23a0f118370404005c5c485886ce55469715000093850512829711e101a0')
def sha(b):return hashlib.sha256(b).hexdigest()
def j(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def sx(n,b):return n-(1<<b) if n&(1<<(b-1)) else n
def required(v,msg):
    if not v:raise AssertionError(msg)

def check_caller(b):
    required(b==CALLER,'original bounded caller bytes')
    hi=int.from_bytes(b[26:30],'little');lo=int.from_bytes(b[30:34],'little')
    required((hi&127,(hi>>7)&31)==(0x17,11),'AUIPC into a1')
    required((lo&0x707f,(lo>>7)&31,(lo>>15)&31)==(0x13,11,11),'own ADDI a1,a1')
    required((0x199fc+sx(hi&0xfffff000,32)+sx(lo>>20,12))&0xffffffff==0x1ab1c,'expected address')
    li=int.from_bytes(b[24:26],'little')
    required((li&0xe003,(li>>7)&31)==(0x4001,12),'C.LI a2')
    required(sx(((li>>12)&1)<<5|((li>>2)&31),6)==21,'length immediate21')
    required(b[34:36]==bytes.fromhex('8297'),'C.JALR a5 follows pair without argument rewrite')

def provider_predicate(p,alloc):
    required(p['name']==NAME and p['type']==1 and p['binding']==1 and p['other']==0,'canonical GLOBAL OBJECT')
    required(p['size']==22 and p['value']==0,'exact reconstructed array22 offset0')
    required(p['section']=='.rodata.tsl9v4160.expected_literal_1ab1c','dedicated real new RO section')
    required(p['section_type']==1 and p['flags']==2 and p['alignment']==1,'allocated read-only PROGBITS')
    required(p['originalVA']==0x1ab1c and p['bytes']==22 and p['raw_hex']==LITERAL.hex(),'original exact bytes and VA')
    required(p['section_relative'] is True and p['ABS'] is False,'not numeric ABS alias')
    required(not any(a['originalVA']<0x1ab32 and a['originalVA']+a['bytes']>0x1ab1c for a in alloc.values()),'no old storage overlap')

def build():
    required(sha(PARSER.read_bytes())==PARSER_SHA,'independent parser identity')
    spec=importlib.util.spec_from_file_location('independent_elf',PARSER)
    em=importlib.util.module_from_spec(spec);spec.loader.exec_module(em)
    required(sha(RECEIPT.read_bytes())==RECEIPT_SHA,'current receipt identity')
    r=j(RECEIPT);required(r['passed'] is True,'current receipt passed')
    raw=FW.read_bytes();required(len(raw)==76800 and sha(raw)==FW_SHA,'original image identity')
    literal=raw[0x1ab1c-0x8000:0x1ab32-0x8000]
    required(literal==LITERAL,'22 original bytes including terminal NUL')
    check_caller(raw[0x199e2-0x8000:0x19a0a-0x8000])
    required(len(r['allocations'])==640,'current allocation count')
    overlap=[n for n,a in r['allocations'].items() if a['originalVA']<0x1ab32 and a['originalVA']+a['bytes']>0x1ab1c]
    required(overlap==[],'original assumption of old RO storage is false')
    modes=[]
    for mode in ['c','cpp']:
        mr=r['modes'][mode];op=Path(mr['integrated_object']);wp=op.parent/'ADDRESS-WITNESS-ONLY.elf'
        required(sha(op.read_bytes())==mr['integrated_sha256'],'actual object hash')
        required(sha(wp.read_bytes())==mr['numeric_witness_sha256'],'actual witness hash')
        e=em.ELF32(op);wit=em.ELF32(wp)
        required(e.kind==1 and wit.kind==2,'actual object/witness kinds')
        alloc=[s for s in e.sections if s['flags']&2 and s['size']]
        empty_alloc=[s['name'] for s in e.sections if s['flags']&2 and not s['size']]
        required(empty_alloc==['.text'],'only extra allocated empty text section')
        und=[s for s in e.symbols if s['name'] and s['index']==0]
        required((len(alloc),len(e.relocations),len(und))==(640,8107,31),'actual baseline counts')
        canonical=e.symbol(NAME)
        required((canonical['type'],canonical['binding'],canonical['index'],canonical['value'],canonical['size'])==(0,1,0,0,0),'current canonical truly undefined')
        refs=[x for x in e.relocations if x['symbol']['name']==NAME]
        required(len(refs)==1 and refs[0]['type']==23 and refs[0]['addend']==0,'one actual canonical HI reference')
        hi=refs[0];a=r['allocations'][hi['section']]
        required(a['originalVA']+hi['offset']==0x199fc,'actual HI source PC')
        sec=e.bysection[hi['section']]
        lows=[x for x in e.relocations if x['section']==hi['section'] and x['type'] in (24,25)
              and x['symbol']['index']==sec['index'] and x['symbol']['value']==hi['offset']]
        required(len(lows)==1 and lows[0]['type']==24 and lows[0]['offset']==30 and lows[0]['addend']==0,'one own LOW_I at19A00')
        ws=wit.bysection[hi['section']]
        required(ws['address']==a['originalVA'] and ws['data'][:len(CALLER)]==CALLER,'actual originalVA witness caller bytes')
        required(not any(s['flags']&2 and s['address']<0x1ab32 and s['address']+s['size']>0x1ab1c for s in wit.sections),'no witness allocated literal storage')
        modes.append({'mode':mode,'object':pin(op),'witness':pin(wp),'allocation_sections':len(alloc),'empty_allocated_sections':empty_alloc,'RELA':len(e.relocations),
                      'UND':len(und),'canonical':canonical,'HI':hi,'own_LOW':lows[0],
                      'caller_section':hi['section'],'caller_section_originalVA':a['originalVA']})
    required(modes[0]['object']['sha256']==modes[1]['object']['sha256'],'C/CPP same object')
    # Raw halfword-aligned adjacent AUIPC/ADDI candidates only. This is not a
    # global pointer-alias or arbitrary control-flow proof.
    adjacent=[]
    for off in range(0,len(raw)-7,2):
        h=int.from_bytes(raw[off:off+4],'little');l=int.from_bytes(raw[off+4:off+8],'little')
        if h&127!=0x17 or l&0x707f!=0x13 or ((h>>7)&31)!=((l>>15)&31):continue
        target=(0x8000+off+sx(h&0xfffff000,32)+sx(l>>20,12))&0xffffffff
        if target==0x1ab1c:adjacent.append({'HI_PC':0x8000+off,'LOW_PC':0x8004+off,'HI_raw_hex':raw[off:off+4].hex(),'LOW_raw_hex':raw[off+4:off+8].hex(),'destination_register':(l>>7)&31})
    required(len(adjacent)==1 and adjacent[0]['HI_PC']==0x199fc,'one adjacent raw candidate')
    abswords=[0x8000+i for i in range(0,len(raw)-3,2) if raw[i:i+4]==(0x1ab1c).to_bytes(4,'little')]
    p={'name':NAME,'section':'.rodata.tsl9v4160.expected_literal_1ab1c','type':1,'binding':1,'other':0,'value':0,'size':22,
       'section_type':1,'flags':2,'alignment':1,'originalVA':0x1ab1c,'bytes':22,'raw_hex':LITERAL.hex(),'section_relative':True,'ABS':False}
    provider_predicate(p,r['allocations'])
    neg=[]
    for key,value in [('type',0),('type',2),('size',21),('size',23),('value',1),('ABS',True),('flags',3),('raw_hex',('00'+LITERAL[1:].hex()))]:
        q=dict(p);q[key]=value
        try:provider_predicate(q,r['allocations'])
        except AssertionError as ex:neg.append({'field':key,'value':value,'rejected':True,'reason':str(ex)})
        else:raise AssertionError('proposal mutation accepted')
    for pos,label in [(24,'length immediate'),(26,'HI destination'),(30,'LOW destination')]:
        b=bytearray(CALLER);b[pos]^=4
        try:check_caller(b)
        except AssertionError:neg.append({'raw_caller_offset':pos,'case':label,'rejected':True})
        else:raise AssertionError('caller mutation accepted')
    return {'schema':'independent-original-literal-provider-assessment-v1','passed':True,'blocking_findings':[],
      'decision':'Existing-section alias is impossible. A new exact22B GLOBAL OBJECT RO byte-array provider is justified for original literal storage/identity only; not ROM read extent or ABI closure.',
      'receipt':pin(RECEIPT),'source':pin(FW),'parser':pin(PARSER),'actual_modes':modes,
      'existing_storage_overlap':overlap,'literal':{'VA':0x1ab1c,'end_exclusive':0x1ab32,'bytes':22,'raw_hex':LITERAL.hex(),'sha256':sha(LITERAL),
      'compared_prefix_bytes':21,'terminator_offset':21,'terminator_read_by_original_ROM_proved':False,'original_whole_C_object_proved':False},
      'caller':{'start_VA':0x199e2,'end_exclusive':0x19a0a,'raw_hex':CALLER.hex(),'a1':0x1ab1c,'a2':21,'version_pointer_slot':0x40034,'callee_slot':0x4003c,'call_PC':0x19a04,
      'register_values_are_numeric_observations_not_original_function_signature':True,'post_call_nonzero_branch':0x19a0a,'post_call_zero_selfloop':0x19a08},
      'scan':{'actual_RELA_scope':'all8107 current relocations per language','raw_scope':'all76800 image bytes; halfword-aligned adjacent AUIPC+own-ADDI candidates only',
      'adjacent_AUIPC_ADDI_candidates':adjacent,'halfword_aligned_absolute_word_occurrences':abswords,'arbitrary_alias_or_all_runtime_references_closed':False},
      'proposed_new_provider':p,'proposal_and_raw_snapshot_negative_fixtures':neg,
      'new_stage_requirements':['actual GLOBAL STT_OBJECT22 section-relative offset0, non-ABS, exact22 source bytes, alignment1 flagsALLOC-only',
      'exact641allocated sections; old640 section data/flags/VA unchanged; no old range or bytes duplicated',
      'all8107 semantic relocations retained; only canonical1ab1c UND resolved, exact oldUND minus this name =30',
      'C/CPP actual object agreement; originalVA witness new22B plus every old code/RO byte unchanged',
      'reject wrong section/type/offset/size/bytes/ABS and any extra provider; preserve canonical ROM and other30 obligations'],
      'limitations':['21 is an original call argument, not independently proven maximum callee read length.',
      'The22B array is a reconstructed representation of exact prefix+observedNUL, not recovered original source type or full-object boundary.',
      'No inference from candidate ROM, SDK header, or marker similarity is needed for this data provider.',
      'No provider or new ELF was created by this review; current actual31UND remains unchanged.',
      'No arbitrary alias/write/lifetime or original ROM ABI proof is claimed.'],
      'target_executed':False,'emulation':False,'network':False,'hardware':False,'native_modified':False,'D_modified':False,'BIN_generated':False,'OTA_ready':False}

if __name__=='__main__':
    report=build()
    if '--check' in sys.argv:
        required(j(HERE/'review.json')==report,'readonly review replay')
        seal=j(HERE/'final-audit.json');required(seal['passed'] and seal['sealed'],'seal flags')
        for row in seal['members']:
            p=HERE/row['path'];required((p.stat().st_size,sha(p.read_bytes()))==(row['bytes'],row['sha256']),'sealed member')
        required(seal['review_sha256']==sha((HERE/'review.json').read_bytes()),'review hash')
        print(json.dumps({'passed':True,'readonly_byteexact_replay':True,'members':len(seal['members'])}))
    else:
        (HERE/'review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
        print(json.dumps({'passed':True,'existing_alias':False,'proposed_new_literal_bytes':22,'current_UND':31}))
